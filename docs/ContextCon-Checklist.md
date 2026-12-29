# RelayFix 2.5 | ContextCon submission review

**Challenge 02 — Never Solve It Twice**  
The public repository contains a three-pair Meko and OpenRouter pilot. Version 2.5 adds local regression checks. Verify the revised live flow and CI after publishing this revision, then attach the required recording. Render hosting and the wider 24-pair experiment are optional.

## What the brief requires

Pick one theme. The eight themes are alternatives. The example fraud investigation, coding integrations, playground chart and sponsor token percentages describe examples or sponsor results. They are not performance targets for this support project.

| Requirement | Implementation | Verified Live Evidence |
|---|---|---|
| Meko context layer | Live mode calls Meko over MCP (`https://mcp.mekodata.ai/mcp`) for each investigation. Sandbox is a separate local simulation. | Verified on `relayfix-contextcon` (`7b1b440a-c387-4eed-857e-0308998c993e`): 13 conversations, 5 memories, 2 collective memories, 3 shared knowledge items, 1 artifact. |
| Search before solving | `cloud.py` calls `context_search` and `knowledgebase_search` before model diagnosis. Only a matching approved fix can skip diagnosis. The reviewer receives the matching allowlisted playbook clause when found. | `docs/PLAYBOOK.md` indexed; the guided examples show `Knowledge check` + `Context search` before model calls. |
| Learn from every fix | Each new verified rule can be reviewed, stored with `memory_add` and promoted with `memory_promote`. Repeat applications record outcomes in conversations rather than duplicating the rule. | `#101` promoted `RF-01` (`49f5e64a-21bb-4bfc-901b-70026ad98911`) -> `knowledgebase_search` rerank score `0.999` -> reused by Nova on `#102`. |
| Learn from people | `#103` first rejects the semicolon fix. A reviewer tests the quoted address correction before approval. `#107` can then recall `RF-02`. | Verified live: Lumen withheld `#103`, Reviewer published `RF-02`, and Atlas recalled `RF-02` on `#107` (`21f6a99ce78b4898b15f92170f5414e0`). |
| At least 30 recurring tickets | The inbox has 48 synthetic tickets in eight families, with 24 planned repeats and 16 misleading matches. | Local checks cover 48 tickets and 300 regression cases. The separate [public data check](CITY-CHECK.md) uses generated errors. Only the three paired tickets below have recorded live comparisons. |
| Compare first vs repeat | Performance shows the linked source and repeat, time, token count and steps. The same-ticket experiment separately controls permission to reuse. | 3 live pairs (`#102`, `#103`, `#107`) in [docs/live-report.json](live-report.json): median `1,345 -> 759` tokens (`-43.6%`), `54.55 s -> 21.99 s` (`-59.7%`), `0` misses, `0` disagreements. |
| Show another agent reusing a solution | Atlas to Nova on `#101` and `#102` (`1,270 -> 566` tokens, `-55.4%`). Lumen to reviewer to Atlas on `#103` and `#107`. | Verified live with `track_token_usage` (`usageTracked: true`) and Meko Portal `DECISION TRACE · 9 steps · 1 mem · 4 chunks`. |
| Human approval encouraged | Explicit preview, reviewer secret and confirmation before promotion. Retirement blocks future use in this app. | Enforced via `REVIEW_KEY`, preview modal, `memory_promote`, and `pending`/`reconcile` recovery. |

## Judging evidence

- **Meko, 30%.** Show conversation, retrieval, approval, learning, trace, report artifact and optional AMP query together. Preserve the original Meko trace or conversation ID. Missing native trace IDs must stay marked unavailable.
- **Impact, 25%.** Demonstrate the actual importer output and preserved leading zero. Report completed pairs, misses and withheld fixes. Test with target users before claiming real-world savings.
- **Technical execution, 20%.** Include setup, reproducible tests, Render smoke test and an explanation of PostgreSQL isolation. Verify the container on a second machine before claiming hosted availability.
- **Innovation, 15%.** Use the same input twice with different permission to reuse. Show the incorrect match alongside the successful one.
- **Presentation, 10%.** Record the workflow with legible captions. Avoid exposing URLs containing credentials or reviewer keys.

## Architecture and data flow

React calls FastAPI. PostgreSQL stores current approvals, revisions, paired experiments and historical evidence. Meko is the shared context layer in live mode. A bounded model selects an operation on a miss and reviews the proposed test. A deterministic verifier checks a synthetic copy. Only a reviewer can promote new verified knowledge. The optional Meko AMP database gates version compatibility with a separate PostgreSQL query. Render PostgreSQL alone does not prove AMP integration.

## Owner runbook

1. Configure a dedicated synthetic datapack and model credentials as described in README.md. Upload docs/PLAYBOOK.md through Meko and let it index. Run the following from the source environment with MEKO_API_KEY and MEKO_DATAPACK_ID set. Never put secrets in Git or a video.

       python meko_evidence.py check

   This lists matching policy clauses in the returned search results. If RF-01 is absent, inspect indexing before recording. A single search can return a subset of the document.

2. For the optional database demonstration initialize amp.sql as the schema owner, grant the app only SELECT on the compatibility table and configure AMP_DATABASE_URL. Show a supported and unsupported version. Local integration tests exercise the SQL on PostgreSQL. No hosted AMP test has been performed.

3. Run the guided story and export Activity decisions plus Performance pairs. Use docs/EXPERIMENT.md for the separate same-ticket comparisons. Run the following on the live comparisons.json export.

       python score_pairs.py comparisons.json
       python meko_evidence.py preview comparisons.json

   Review the aggregate JSON. If approved for sharing, replace REVIEWED_HASH with the hash printed by preview. This writes the reviewed summary to the configured datapack and checks retrieved bytes. A failed read-back does not establish that the upload failed. Inspect the portal before retrying.

       python meko_evidence.py publish comparisons.json --confirm-hash REVIEWED_HASH

4. Where self-learning is enabled, inspect search quality with these owner commands. Query logs can contain sensitive content. Keep them private.

       python meko_evidence.py learning
       python meko_evidence.py weak

   After adding relevant approved knowledge, replace LOG_ID with one real weak search ID. The command saves and replays that test prompt. Record the actual outcome, including regressions. If it times out, inspect the latest run before retrying.

       python meko_evidence.py verify LOG_ID --confirm

## Recording plan | 3 minutes 40 seconds

| Time | Show |
|---|---|
| 0:00–0:20 | A support analyst sees recurring CSV failures. Identify the 48 synthetic tickets and the selected theme. |
| 0:20–1:00 | Atlas searches Meko, verifies #101 on a copy and requests approval. Show the approved knowledge in the portal. |
| 1:00–1:35 | Nova handles #102. Show the source rule, original conversation and preserved 09 quantity. |
| 1:35–2:20 | Lumen withholds #103. A reviewer corrects the diagnosis. Atlas uses the correction on #107. |
| 2:20–3:05 | Open the first-versus-repeat table, actual tokens, elapsed time and trace steps. Compare the same input with reuse disabled. State any missing measurements. |
| 3:05–3:40 | Show the saved report, original trace and any verified AMP or learning evidence. Close with the measured outcome. |

## Submission gates

**G2 Review Submission Link** — [Published Meko review by Akash K.](https://www.g2.com/products/meko/reviews/meko-review-14540026) · 28 December 2026. Use this individual review URL in the submission form.

The submission form requires a presentation, video URL, repository URL and source archive. It also includes a demo link field. Check that reviewers can open shared links while signed out.

The supplied overview gives 17 January 2027 at 11:59 PM Pacific, equivalent to 18 January at 1:29 PM IST. Verify the organizer portal for updates. Teams may have one to four members and participants must be at least 18. Registration and submission are separate account actions.

- Required by the overview — a shareable link to a recorded walkthrough under five minutes (pending final recording) and a public GitHub repository with setup instructions (`https://github.com/Akashkapoor11/Relayfix`, check signed out).
- Optional in the overview checklist — architecture, Meko usage and measured metrics. Live report and self-learning evidence are attached in [docs/live-report.json](live-report.json) and [docs/live-selflearning.json](live-selflearning.json).
- Render is the chosen hosting target (optional; live testing was performed locally against Render PostgreSQL 16 + live Meko Cloud).
- Keep the deterministic local benchmark ([docs/local-results.csv](local-results.csv)) clearly distinct from the live Meko paired measurements ([docs/live-report.json](live-report.json)).

Reference: https://docs.mekodata.ai/reference/mcp-server/
