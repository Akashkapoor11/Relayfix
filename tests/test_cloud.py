from contextlib import asynccontextmanager
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

import httpx

import cloud
from engine import TICKETS, content, rule


class MockCloud(IsolatedAsyncioTestCase):
    async def test_handoff(self):
        approved = rule(TICKETS[101])
        calls = []
        published = []

        @asynccontextmanager
        async def fixture():
            async def call(name, /, **kw):
                calls.append(name)
                if name in ("memory_add", "memory_promote", "conversation_add_message"):
                    self.assertEqual(kw["conversation_id"], "c")
                    self.assertIn(kw["agent_id"], ("Atlas", "Nova", "Lumen"))
                if name == "memory_add":
                    self.assertEqual(kw["text"], content(approved))
                    return {"memory_id": "m1"}
                if name == "memory_promote":
                    self.assertEqual(kw["memory_ids"], ["m1"])
                    published.append(content(approved))
                if name == "knowledgebase_search":
                    return published + [cloud.POLICIES["RF-01"]]
                if name == "conversation_create":
                    return {"conversation_id": "c"}
                if name == "conversation_add_message":
                    return {"status": "accepted", "message_id": "msg-1"}
                if name == "track_token_usage":
                    self.assertEqual(kw["message_id"], "msg-1")
                return {}

            yield call

        async def model(*args, **kwargs):
            return httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.invalid"),
                json={
                    "choices": [
                        {
                            "message": {
                                "content": '{"test":true,"op":0,"reason":"matching delimiter"}'
                            }
                        }
                    ],
                    "usage": {
                        "total_tokens": 8,
                        "prompt_tokens": 5,
                        "completion_tokens": 3,
                    },
                },
            )

        with (
            patch.dict(
                "os.environ",
                {
                    "OPENAI_MODEL": "mock",
                    "OPENAI_API_KEY": "mock",
                    "AMP_DATABASE_URL": "",
                },
            ),
            patch.object(cloud, "client", fixture),
            patch.object(httpx.AsyncClient, "post", model),
        ):
            initial = await cloud.run(TICKETS[101], None)
            self.assertEqual(initial["messageId"], "msg-1")
            self.assertEqual(initial["retrieval"]["policyCode"], "RF-01")
            self.assertEqual(
                calls[:3],
                ["conversation_create", "context_search", "knowledgebase_search"],
            )
            self.assertEqual(initial["usage"], 16)
            self.assertTrue(initial["usageTracked"])
            await cloud.publish(
                approved, agent="Atlas", conversation=initial["conversation"]
            )
            repeat = await cloud.run(TICKETS[102], approved)
            self.assertEqual(repeat["status"], "Reused")
            self.assertEqual(repeat["usage"], 8)
            self.assertEqual(
                (await cloud.run(TICKETS[103], approved))["status"], "Escalated"
            )
            self.assertEqual(calls.count("context_search"), 3)
            control = await cloud.run(TICKETS[102], approved, control=True)
            self.assertFalse(control["recalled"])
            self.assertEqual(control["modelCalls"], 2)
            self.assertEqual(control["output"], repeat["output"])
            published.clear()
            self.assertFalse((await cloud.run(TICKETS[102], approved))["recalled"])

    async def test_old_approval_cannot_confirm_new_publication(self):
        approved = dict(rule(TICKETS[101]), approvalId="current")
        calls = []

        @asynccontextmanager
        async def fixture():
            async def call(name, /, **kw):
                calls.append(name)
                if name == "conversation_create":
                    return {"conversation_id": "c"}
                self.assertEqual(kw["conversation_id"], "c")
                return [content(dict(approved, approvalId="previous"))]

            yield call

        with patch.object(cloud, "client", fixture):
            self.assertFalse(await cloud.check_publication(approved))
            self.assertFalse(await cloud.check_publication(approved, conversation="c"))
        self.assertEqual(
            calls,
            ["conversation_create", "knowledgebase_search", "knowledgebase_search"],
        )

    async def test_null_usage_does_not_crash(self):
        @asynccontextmanager
        async def fixture():
            async def call(name, /, **kw):
                if name == "conversation_create":
                    return {"conversation_id": "c"}
                if name == "knowledgebase_search":
                    return [cloud.POLICIES["RF-01"]]
                return {}

            yield call

        async def model(*args, **kwargs):
            return httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.invalid"),
                json={
                    "choices": [
                        {"message": {"content": '{"test":true,"op":0,"reason":"ok"}'}}
                    ],
                    "usage": None,
                },
            )

        with (
            patch.dict(
                "os.environ",
                {
                    "OPENAI_MODEL": "mock",
                    "OPENAI_API_KEY": "mock",
                    "AMP_DATABASE_URL": "",
                },
            ),
            patch.object(cloud, "client", fixture),
            patch.object(httpx.AsyncClient, "post", model),
        ):
            result = await cloud.run(TICKETS[101], None)
            self.assertEqual(result["status"], "Verified")
            self.assertIsNone(result["usage"])
            self.assertIsNone(result.get("usageTracked"))

    async def test_custom_openai_base_url(self):
        seen_urls = []

        @asynccontextmanager
        async def fixture():
            async def call(name, /, **kw):
                if name == "conversation_create":
                    return {"conversation_id": "c"}
                if name == "knowledgebase_search":
                    return [cloud.POLICIES["RF-01"]]
                return {}

            yield call

        async def model(self_client, url, *args, **kwargs):
            seen_urls.append(url)
            return httpx.Response(
                200,
                request=httpx.Request("POST", url),
                json={
                    "choices": [
                        {"message": {"content": '{"test":true,"op":0,"reason":"ok"}'}}
                    ],
                    "usage": {
                        "total_tokens": 5,
                        "prompt_tokens": 3,
                        "completion_tokens": 2,
                    },
                },
            )

        with (
            patch.dict(
                "os.environ",
                {
                    "OPENAI_MODEL": "openai/gpt-4o-mini",
                    "OPENAI_API_KEY": "mock",
                    "OPENAI_BASE_URL": "https://openrouter.ai/api/v1/",
                    "AMP_DATABASE_URL": "",
                },
            ),
            patch.object(cloud, "client", fixture),
            patch.object(httpx.AsyncClient, "post", model),
        ):
            result = await cloud.run(TICKETS[101], None)
            self.assertEqual(
                seen_urls,
                [
                    "https://openrouter.ai/api/v1/chat/completions",
                    "https://openrouter.ai/api/v1/chat/completions",
                ],
            )
            self.assertEqual(result["provider"], "Meko + OpenRouter")

    async def test_publish_accepts_meko_results_array(self):
        approved = dict(rule(TICKETS[101]), approvalId="a1")
        promoted = []

        @asynccontextmanager
        async def fixture():
            async def call(name, /, **kw):
                if name == "memory_add":
                    return {
                        "results": [
                            {
                                "id": "m-results-1",
                                "memory": content(approved),
                                "event": "ADD",
                                "actor_id": None,
                                "role": "user",
                            }
                        ]
                    }
                if name == "memory_promote":
                    promoted.append(kw["memory_ids"])
                    return {"ok": True}
                if name == "knowledgebase_search":
                    return [content(approved)]
                return {}

            yield call

        with patch.object(cloud, "client", fixture):
            mid = await cloud.publish(approved, agent="Atlas", conversation="c1")
        self.assertEqual(mid, "m-results-1")
        self.assertEqual(promoted, [["m-results-1"]])

    def test_unreported_usage_is_never_zero_filled(self):
        for raw in (
            None,
            "unknown",
            {"total_tokens": True},
            {"total_tokens": -1},
            {"total_tokens": 5, "completion_tokens": 1, "prompt_tokens": 1},
        ):
            self.assertEqual(cloud.measured_usage(raw), {})
        self.assertEqual(cloud.measured_usage({"total_tokens": 0}), {"total_tokens": 0})

    def test_search_records_require_content(self):
        r = dict(rule(TICKETS[101]), remoteId="first", approvalId="current")
        text = content(r)
        for response in (
            {"results": [], "metadata": text},
            {"query": text},
            {"results": [{"metadata": {"text": text}}]},
            {"results": [{"text": text, "memory_id": "other"}]},
            {"error": "denied", "results": [text]},
        ):
            self.assertIsNone(
                cloud.retrieval(response, response, r, r["code"], False)[0]
            )
        hits = {"results": [{"content": text, "memory_id": "first"}]}
        self.assertEqual(cloud.retrieval({}, hits, r, r["code"], False)[0], r)
        self.assertEqual(
            cloud.measured_usage({"prompt_tokens": 500, "total_tokens": 0}), {}
        )

    async def test_proposal_and_test_are_distinct(self):
        from unittest.mock import AsyncMock

        @asynccontextmanager
        async def fixture():
            yield AsyncMock(return_value={"conversation_id": "c"})

        def response(value):
            return httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.invalid"),
                json={"choices": [{"message": {"content": value}}]},
            )

        for op, expected in ((-1, None), (1, "Respect double-quoted cells")):
            with (
                patch.dict(
                    "os.environ",
                    {
                        "OPENAI_MODEL": "mock",
                        "OPENAI_API_KEY": "mock",
                        "AMP_DATABASE_URL": "",
                    },
                ),
                patch.object(cloud, "client", fixture),
                patch.object(
                    httpx.AsyncClient,
                    "post",
                    side_effect=[
                        response('{"op":%d}' % op),
                        response('{"test":true,"reason":"test"}'),
                    ],
                ),
                patch.object(cloud, "investigate") as verify,
            ):
                result = await cloud.run(TICKETS[101], None)
                self.assertEqual(result["proposedFix"], expected)
                self.assertIsNone(result["testedFix"])
                self.assertEqual(result["status"], "Escalated")
                verify.assert_not_called()
