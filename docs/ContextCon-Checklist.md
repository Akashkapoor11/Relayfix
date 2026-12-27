# RelayFix 2.4 | ContextCon submission review

**Challenge 02 — Never Solve It Twice**  
Reviewed against the supplied 429-line ContextCon overview and detailed Challenge 02 brief. The project is ready for local rehearsal. A live Meko demonstration and public submission links are outstanding.

## What the brief requires

Pick one theme. The eight themes are alternatives. The example fraud investigation, coding integrations, playground chart and sponsor token percentages describe examples or sponsor results. They are not performance targets for this support project.

| Requirement | Implementation | Evidence still needed |
|---|---|---|
| Meko context layer | Live mode calls Meko over MCP for each investigation. Sandbox is a separate local simulation. | Confirm a real datapack, API scope and agent identities in the portal. |
| Search before solving | cloud.py calls context_search and knowledgebase_search before model diagnosis. Only a matching approved fix can skip diagnosis. The reviewer receives the matching allowlisted playbook clause when found. | Record the retrieval and check the policy text in the trace. |
| Learn from every fix | Each new verified rule can be reviewed, stored with memory_add and promoted with memory_promote. Repeat applications record outcomes in conversations rather than duplicating the rule. | Show a confirmed promotion and retrieval in another agent session. Pending publications cannot authorize reuse. |
| Learn from people | #103 first rejects the semicolon fix. A reviewer tests the quoted address correction before approval. #107 can then recall RF-02. | Capture this handoff in the live datapack. |
| At least 30 recurring tickets | The inbox has 48 synthetic tickets in eight families, with 24 planned repeats and 16 misleading matches. | Local fixtures tested. The separate 300 checks are verifier regression cases. |
| Compare first vs repeat | Performance shows the linked source and repeat, time, token count and steps. The same-ticket experiment separately controls permission to reuse. | Measure live results and preserve failures. Human corrections have no standalone model cost. |
| Show another agent reusing a solution | Atlas to Nova on #101 and #102. Lumen to reviewer to Atlas on #103 and #107. | Local browser flow passed. Record live Meko interactions for submission. |
| Human approval encouraged | Explicit preview, reviewer secret and confirmation before promotion. Retirement blocks future use in this app. | Verify the owner or maintainer role and exact shared text. Meko can independently extract user facts from conversations. The registry gates reuse. |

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

The supplied overview gives 17 January 2027 at 11:59 PM Pacific, equivalent to 18 January at 1:29 PM IST. Verify the organizer portal for updates. Teams may have one to four members and participants must be at least 18. Registration and submission are separate account actions.

- Required by the overview — a shareable link to a recorded walkthrough under five minutes and a public or open-source GitHub repository with setup instructions. Check both links signed out.
- Optional in the overview checklist — architecture, Meko usage and measured metrics. These are included in the documentation where available. The timeline mentions documentation too, so include it.
- Render is the chosen hosting target. The supplied overview does not state that Render or slides are mandatory. Check any additional fields on the actual submission form.
- The existing 61-second sandbox video is a rehearsal. Do not present it as proof of actual Meko usage. No public submission, publication or paid provider run was performed here.

Reference: https://docs.mekodata.ai/reference/mcp-server/
