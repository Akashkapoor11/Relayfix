import asyncio
import logging
import os
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from contracts import Measurement, Revision, Sample, SampleCheck, Workspace
from engine import TICKETS, bench, classify_sample, content, investigate, rule, verify
from storage import StaleRevision, Store

LIVE = os.getenv("RELAY_MODE") == "live"
ROOT = Path(__file__).parent / "web" / "dist"


@asynccontextmanager
async def lifespan(app):
    if os.getenv("RELAY_MODE", "sandbox") not in {"sandbox", "live"}:
        raise RuntimeError("RELAY_MODE must be sandbox or live")
    if LIVE and not all(
        os.getenv(k)
        for k in (
            "DATABASE_URL",
            "REVIEW_KEY",
            "MEKO_DATAPACK_ID",
            "MEKO_API_KEY",
            "OPENAI_MODEL",
            "OPENAI_API_KEY",
        )
    ):
        raise RuntimeError("Missing live configuration")
    app.state.store = await run_in_threadpool(Store, os.getenv("DATABASE_URL", ""))
    try:
        yield
    finally:
        await run_in_threadpool(app.state.store.close)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


def live_request(req):
    # Visitors can opt out of live operations. One decision controls both
    # authorization and storage scope, so sandbox sessions never call providers.
    return LIVE and req.headers.get("x-relay-mode") != "sandbox"


def root_error(exc):
    while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
        exc = exc.exceptions[0]
    return type(exc).__name__


async def compare_live(ticket, approved):
    import cloud

    # Cancel and await the sibling if either arm fails.
    async with asyncio.TaskGroup() as group:
        fresh = group.create_task(cloud.run(ticket, None, control=True))
        shared = group.create_task(cloud.run(ticket, approved))
    return fresh.result(), shared.result()


async def check_compatibility(candidate):
    if not os.getenv("AMP_DATABASE_URL"):
        return []
    import cloud

    try:
        compatible = await asyncio.wait_for(
            cloud.compatible_version(candidate["code"], candidate["version"]), 10
        )
    except Exception:
        raise HTTPException(
            502, "Compatibility check unavailable. Try again."
        ) from None
    if not compatible:
        raise HTTPException(409, "This rule is unsupported for the importer version.")
    return [
        [
            "AMP version check",
            candidate["code"] + " supported for " + candidate["version"],
        ]
    ]


def auth(req):
    if live_request(req) and not secrets.compare_digest(
        req.headers.get("x-review-key", "").encode(), os.environ["REVIEW_KEY"].encode()
    ):
        raise HTTPException(403, "Reviewer key required for live operations.")


def scope(req):
    if live_request(req):
        return "live-" + os.environ["MEKO_DATAPACK_ID"]
    try:
        return str(uuid.UUID(req.cookies.get("relay", "")))
    except ValueError:
        raise HTTPException(401, "Refresh to open a workspace.") from None


@app.exception_handler(StaleRevision)
async def conflict(request, exc):
    return JSONResponse(
        {"detail": "Another tab updated this workspace. Refresh before continuing."},
        status_code=409,
    )


@app.exception_handler(SQLAlchemyError)
async def unavailable(request, exc):
    logging.error(
        "Database failure %s %s", request.state.request_id, type(exc).__name__
    )
    return JSONResponse(
        {"detail": "Database temporarily unavailable. Please retry."}, status_code=503
    )


@app.middleware("http")
async def headers(req, call_next):
    req.state.request_id = uuid.uuid4().hex
    start = time.perf_counter()
    if req.method == "POST" and req.headers.get("x-relay") != "1":
        return Response(status_code=403)
    resp = await call_next(req)
    resp.headers.update(
        {
            "X-Request-ID": req.state.request_id,
            "Server-Timing": f"app;dur={(time.perf_counter() - start) * 1000:.2f}",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'; base-uri 'self'",
            "Referrer-Policy": "no-referrer",
        }
    )
    if req.url.path.startswith("/api"):
        resp.headers["Cache-Control"] = "no-store"
    elif req.url.path == "/":
        resp.headers["Cache-Control"] = "no-cache"
    elif req.url.path.startswith("/assets/"):
        resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return resp


@app.get("/health")
def health(request: Request):
    request.app.state.store.ping()
    return {
        "database": "connected",
        "engine": "postgresql",
        "mode": "live" if LIVE else "sandbox",
    }


@app.get("/api/state", response_model=Workspace, response_model_exclude_unset=True)
def state(request: Request, response: Response):
    try:
        sid = scope(request)
    except HTTPException:
        sid = str(uuid.uuid4())
        response.set_cookie(
            "relay",
            sid,
            httponly=True,
            samesite="strict",
            secure=bool(os.getenv("RENDER")),
            max_age=604800,
        )
    rev, s = request.app.state.store.read(sid)
    return dict(
        **s,
        rev=rev,
        tickets=sorted(TICKETS.values(), key=lambda t: t["id"]),
        live=live_request(request),
        liveAvailable=LIVE,
    )


@app.get("/api/benchmark", response_model=list[Measurement])
def benchmark():
    return bench()


@app.post("/api/sample", response_model=SampleCheck)
def sample_check(sample: Sample):
    # Stateless diagnostic. Never creates a shared rule or a provider conversation.
    return classify_sample(sample.raw, six_digit_ids=sample.sixDigitIds)


@app.post("/api/{action}/{tid}", response_model=Revision)
async def update(
    action: Literal[
        "resolve", "run", "publish", "retire", "reset", "reconcile", "compare"
    ],
    tid: int,
    request: Request,
    rev: Annotated[int, Query(ge=0)],
):
    live = live_request(request)
    auth(request)
    sid = scope(request)
    store = request.app.state.store
    old, s = await run_in_threadpool(store.read, sid)
    if rev != old:
        raise HTTPException(409, "Workspace changed. Refresh this page.")
    if tid not in TICKETS:
        raise HTTPException(404, "Unknown ticket")
    t = TICKETS[tid]
    k = str(tid)
    topic = t["topic"]
    prior = s["runs"].get(k)
    corrected_topic = "Quoted fields"
    # Restrict decisions to the schema and operation a reviewer actually verified.
    pending = s.get("pending", {})
    if prior and prior["runId"] in pending.values() and action != "reconcile":
        raise HTTPException(
            409, "Check the pending publication before changing this ticket."
        )
    if action == "resolve":
        if not prior or prior["status"] != "Escalated" or topic != "Column count":
            raise HTTPException(
                409, "Only an escalated column-count issue can use this correction."
            )
        alternate = dict(t, topic=corrected_topic)
        candidate = rule(alternate)
        if live:
            candidate["approvalId"] = uuid.uuid4().hex
        checks = await check_compatibility(candidate) if live else []
        out, note = verify(alternate, candidate)
        if not out:
            raise HTTPException(
                409, "The quote-aware check failed. Leave this issue escalated."
            )
        result = dict(
            prior,
            rule=candidate,
            output=out,
            note=note,
            status="Verified",
            preview=content(candidate),
            recalled=False,
            human=True,
            proposedFix=candidate["fix"],
            testedFix=candidate["fix"],
            trace=prior["trace"]
            + [["Reviewer correction", candidate["fix"]]]
            + checks
            + [["Retested", note]],
            runId=str(uuid.uuid4()),
            parentRun=prior["runId"],
        )
        for field in (
            "usage",
            "elapsedMs",
            "modelCalls",
            "remoteTrace",
            "messageId",
            "conversation",
            "us",
            "matchedMemory",
            "retrieval",
            "model",
            "provider",
            "prompt_tokens",
            "completion_tokens",
            "usageTracked",
        ):
            result.pop(field, None)
        s["runs"][k] = result
        s["decisions"] = ([dict(ticket=tid, **result)] + s.get("decisions", []))[:100]
        s["history"] = (
            [dict(at=int(time.time()), ticket=tid, action=action, agent="Reviewer")]
            + s["history"]
        )[:100]
        await run_in_threadpool(store.save, sid, rev, s)
        return {"rev": rev + 1}
    if action in ("publish", "retire", "reconcile") and prior:
        topic = prior["rule"]["topic"]
    if action == "reset" and not live:
        s = dict(runs={}, bank={}, history=[])
    elif action == "compare":
        approved = s["bank"].get(topic)
        if not approved or approved["source"] == tid or not approved.get("originRun"):
            raise HTTPException(
                409, "Select a repeat ticket with an active approved source."
            )
        if live:
            try:
                # Both arms use the same search, model and review path. Only one
                # is allowed to use the approved memory. Neither can publish.
                fresh, shared = await asyncio.wait_for(
                    compare_live(t, approved),
                    95,
                )
            except Exception as exc:
                logging.error(
                    "Remote compare failed %s: %s",
                    request.state.request_id,
                    root_error(exc),
                )
                failures = s.setdefault("failedComparisons", [])
                failures.insert(
                    0,
                    dict(
                        ticket=tid,
                        at=int(time.time()),
                        originRun=approved["originRun"],
                        requestId=request.state.request_id,
                    ),
                )
                del failures[100:]
                await run_in_threadpool(store.save, sid, rev, s)
                raise HTTPException(
                    502,
                    "Pair incomplete. Check usage and refresh before retrying.",
                ) from None
        else:
            fresh, shared = investigate(t, None), investigate(t, approved)
        for arm in (fresh, shared):
            arm.update(runId=str(uuid.uuid4()), preview=content(arm["rule"]))
        trial = dict(
            ticket=tid,
            at=int(time.time()),
            originRun=approved["originRun"],
            fresh=fresh,
            shared=shared,
        )
        s["trials"] = ([trial] + s.get("trials", []))[:64]
    elif action == "run":
        if any(item["source"] == tid for item in s["bank"].values()):
            raise HTTPException(
                409, "Retire this approved source before running a new investigation."
            )
        hit = s["bank"].get(topic)
        if live:
            import cloud

            try:
                result = await asyncio.wait_for(cloud.run(t, hit), 95)
            except Exception as exc:
                logging.error(
                    "Remote run failed %s: %s",
                    request.state.request_id,
                    root_error(exc),
                )
                raise HTTPException(
                    502,
                    "Remote investigation failed. Check Meko access, AMP, model and quotas.",
                ) from None
        else:
            result = investigate(t, hit)
        # Keep the evidence from each decision available after reruns.
        if live and result["status"] == "Verified":
            result["rule"]["approvalId"] = uuid.uuid4().hex
        result.update(preview=content(result["rule"]), runId=str(uuid.uuid4()))
        s["runs"][k] = result
        s["decisions"] = ([dict(ticket=tid, **result)] + s.get("decisions", []))[:100]
    elif (
        action in ("publish", "reconcile")
        and prior
        and prior["status"] == "Verified"
        and topic not in s["bank"]
    ):
        if prior.get("retired"):
            raise HTTPException(
                409, "Retired approval. Investigate again before publishing."
            )
        r = dict(prior["rule"])
        if action == "reconcile":
            if not live or pending.get(topic) != prior["runId"]:
                raise HTTPException(409, "No pending publication for this decision.")
            import cloud

            try:
                found = await asyncio.wait_for(
                    cloud.check_publication(r, conversation=prior.get("conversation")),
                    40,
                )
            except Exception as exc:
                logging.error(
                    "Remote reconcile failed %s: %s",
                    request.state.request_id,
                    root_error(exc),
                )
                raise HTTPException(
                    502,
                    "Could not check shared knowledge. The publication remains pending.",
                ) from None
            if not found:
                raise HTTPException(
                    409,
                    "No matching shared fix yet. Check indexing and promotion in Meko.",
                )
            await check_compatibility(r)
            del pending[topic]
        elif live:
            import cloud

            s.setdefault("pending", {})
            if topic in s["pending"]:
                raise HTTPException(
                    409, "Reconcile the previous publication in Meko first."
                )
            await check_compatibility(r)
            s["pending"][topic] = prior["runId"]
            await run_in_threadpool(store.save, sid, rev, s)
            rev += 1
            try:
                r["remoteId"] = await asyncio.wait_for(
                    cloud.publish(
                        r,
                        agent="Reviewer" if prior.get("human") else t["agent"],
                        conversation=prior.get("conversation"),
                    ),
                    75,
                )
            except Exception as exc:
                logging.error(
                    "Remote publish failed %s: %s",
                    request.state.request_id,
                    root_error(exc),
                )
                raise HTTPException(
                    502,
                    "Publication uncertain. Refresh and choose Check publication. Verify the record in Meko.",
                ) from None
            del s["pending"][topic]
        r["originRun"] = prior["runId"]
        r["human"] = bool(prior.get("human"))
        s["bank"][topic] = r
    elif action == "retire":
        matches = [name for name, entry in s["bank"].items() if entry["source"] == tid]
        if len(matches) != 1:
            raise HTTPException(409, "No active source to retire.")
        del s["bank"][matches[0]]
        if prior:
            prior["retired"] = True
    else:
        raise HTTPException(
            409, "Action unavailable. Refresh or check the ticket status."
        )
    s["history"] = (
        [
            dict(
                at=int(time.time()),
                ticket=tid,
                action=action,
                agent=t["agent"] if action in ("run", "compare") else "Reviewer",
            )
        ]
        + s["history"]
    )[:100]
    await run_in_threadpool(store.save, sid, rev, s)
    return {"rev": rev + 1}


if ROOT.is_dir():

    @app.get("/logo.svg")
    def logo():
        return FileResponse(ROOT / "logo.svg")

    app.mount("/assets", StaticFiles(directory=ROOT / "assets"))

    @app.get("/")
    def index():
        return FileResponse(ROOT / "index.html")
