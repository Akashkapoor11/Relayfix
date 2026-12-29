# RelayFix 2.5

**ContextCon · Challenge 02 - Agentic Support ("Never Solve It Twice")**

[Support impact](#support-impact) · [All 15 screenshots](#evidence-gallery) · [Setup](#start-locally-with-postgresql-16) · [Challenge 02 requirements, live evidence and recording plan](docs/ContextCon-Checklist.md) · [Compare the same ticket with and without reuse](docs/EXPERIMENT.md) · [Verification report](docs/AUDIT.md) 

**A support team should remember a fix and know when to reject it.** RelayFix lets a reviewer approve a tested CSV repair. Another agent can retrieve it through Meko, but the repair must still pass a copy-only check on the new sample.

**Start with the failure on #103.** Run `docker compose up --build` from the project root and open [the recorded pilot](http://127.0.0.1:8000/?demo=1&evidence=1). No provider keys are required. Select #103 to inspect the rejected repair, then #107 to see the corrected rule work. Each ticket opens its original paired trace. [View the same evidence on GitHub](docs/evidence/README.md#the-mismatch).

## Support impact

**[AI-assisted usability testing](docs/USABILITY.md)** · Five automated tasks passed at both desktop and mobile widths in Chromium. The checks covered copy-only repair, approval and reuse after reload, mismatch rejection, correction transfer and recovery from a missing quantity. These sandbox checks used synthetic inputs and no human participants. [Inspect the ten task results in GitHub Actions](https://github.com/Akashkapoor11/Relayfix/actions/runs/52510475480).

A support agent can reuse a teammate’s repair without diagnosing the same CSV problem again. For example, [#107](docs/evidence/compare-107.jpg) reused a reviewer’s correction to keep `"Pune, IN"` in one column and preserve `05`. The earlier semicolon fix would have produced the wrong field count on [#103](docs/evidence/compare-103.jpg). RelayFix caught that mismatch on a copy and escalated it.

**Two completed repairs, one escalation.** The historical pilot used synthetic tickets and live providers. For [#102](docs/evidence/compare-102.jpg) and #107, both approaches returned identical verified files. The table sums those two completed repairs. Both approaches escalated #103, so it contributes no completed repair to this table.

| Combined work for two repairs | Fresh diagnosis | Approved reuse | Reduction |
|---|---:|---:|---:|
| Model calls | 4 | 2 | 2 (50%) |
| Model tokens | 2,612 | 1,606 | 1,006 (38.5%) |
| Server processing time | 90.00 s | 42.68 s | 47.32 s (52.6%) |
| Workflow steps | 12 | 10 | 2 (16.7%) |

The three-pair pilot below includes the escalation and compares medians. Server time excludes reviewer work. The pilot did not measure customer wait time, staff hours, paid costs or reopen rates.

[Per-ticket measurements transcribed from screenshots](docs/pilot-pairs.csv) · [Verify the arithmetic and 19 unlabelled CSV cases](tests/test_impact.py) · [Field evaluation plan](docs/EXPERIMENT.md#field-evaluation)

### Public data check

We tested the unlabelled verifier on 34,313 place records from [World Cities](https://github.com/datasets/world-cities) and [GeoNames](https://www.geonames.org/). The two valid formats preserved all expected cells in 68,626 cases. The verifier withheld all 68,626 examples with missing quantities or unclosed quotes. The names and identifiers are public data. We generated the CSV errors and quantities. These checks exercise two local repair rules and do not extend the live pilot.

[Reproduce the check and see attribution](docs/CITY-CHECK.md) · [Recorded totals](docs/city-results.json)

### Three minutes with RelayFix

1. **Teach Atlas** - Investigate #101 and publish the verified semicolon rule. Open #102 to see Nova reuse it without losing the leading zero in `09`.
2. **Challenge the memory** - Open #103. Its address contains a comma inside quotes. Lumen retrieves the earlier fix, but the verifier withholds it. Test and publish the reviewer’s correction. Open #107 to see Atlas use that correction.
3. **Inspect the result** - In Performance, compare a repeat against fresh diagnosis. Inspect the two traces, the sample sizes and the withheld outcomes. Try an unlabelled synthetic CSV and select Ambiguous to see why overlapping rules need review.

The guided inbox uses 48 preclassified fixtures across eight families. Atlas, Nova and Lumen are named support roles with one configured model. ID padding in the unlabelled demo requires an explicit six-digit schema. The separate unlabelled sample check uses deterministic verification on the server, writes no workspace records and sends nothing to the AI providers.

## ContextCon architecture & Meko integration

```mermaid
flowchart LR
    UI["React + TS UI (3-Layer Scene)"] -->|"/api/state, /api/{action}/{tid}"| API["FastAPI + Pydantic (main.py)"]
    API -->|"Revisions & 100-decision history"| PG["PostgreSQL 16 (storage.py + Alembic)"]
    API -->|"Live mode MCP over Streamable HTTP"| Meko["Meko Context Engine"]
    Meko -->|"context_search + knowledgebase_search"| Recall["Shared Memory & Playbook"]
    Meko -->|"conversation_create + add_message + track_token_usage"| Trace["Conversations & Token Traces"]
    Meko -->|"memory_add -> memory_promote"| Promote["Human-Approved Promotion"]
    API -->|"Optional version gate (amp.sql)"| AMP["Meko AMP PostgreSQL"]
    API -->|"Bounded JSON op + review"| LLM["OpenRouter or OpenAI (cloud.py)"]
    API -->|"Copy-only deterministic check"| Verifier["CSV Verifier (engine.py)"]
    Evidence["Owner CLI (meko_evidence.py)"] -->|"artifact_put/get + selflearning_*"| Meko
```

| Meko / Data Capability | Where Used | Purpose in RelayFix |
|---|---|---|
| **Conversations & Traces** | `cloud.py` (`conversation_create`, `conversation_add_message`, `track_token_usage`) | Stores investigation messages. Native trace and message IDs depend on the provider response. Token tracking reports confirmation separately. |
| **Search Before Solving** | `cloud.py` (`context_search`, `knowledgebase_search`) | Checks collective memory and `docs/PLAYBOOK.md` before invoking diagnosis |
| **Learn From Every Fix & People** | `cloud.py` + `main.py` (`memory_add`, `memory_promote`, `resolve`, `reconcile`) | Promotes only reviewer-confirmed fixes (including `#103` human correction -> `#107` reuse) with pending-index recovery |
| **Artifacts & Self-Learning** | `meko_evidence.py` (`artifact_put`, `artifact_get`, `selflearning_status`, `selflearning_query_log`, `selflearning_verify`) | Uploads SHA-256 verified aggregate comparison reports and replays weak queries |
| **Postgres Inside Context (AMP)** | `amp.sql`, `cloud.py` (`compatible_version`) | Optional read-only AMP PostgreSQL check gating rule compatibility by importer version |
| **Same-Ticket Proof** | `main.py` (`compare`), `score_pairs.py`, `Comparison.tsx` | Runs identical tickets with and without recall permission (`fresh` vs `shared`) to isolate reuse savings and safety |

## Three-pair pilot · Meko, OpenRouter and PostgreSQL

The project owner recorded this pilot on live datapack `relayfix-contextcon` with `nvidia/nemotron-3.5-super-vl:free` across 3 paired comparisons (`#102`, `#103`, `#107`), scored via `score_pairs.py` and attached in [docs/live-report.json](docs/live-report.json) and [docs/live-selflearning.json](docs/live-selflearning.json) (read-back verified in Meko via `artifact_put` / `artifact_get`, SHA-256 `395d614d24b25bb90199f8b4e97690546ab5da477473649fed514e4bec7c83fb`):

| Metric | Fresh Diagnosis (Control) | Shared Memory (Meko Recall) | Measured Difference |
|---|---:|---:|---|
| **Median tokens / ticket** | 1,345 | 759 | **-586 tokens (-43.6%)** |
| **Median latency** | 54.55 s | 21.99 s | **-59.7% median latency (24.17 s median paired saving)** |
| **Model calls / ticket** | 2 | 1 | **-50%** |
| **Recall misses / Disagreements** | — | 0 / 0 | **2 matching CSV outputs and 1 joint withholding** |

**Separate self-learning check.** One [quoted-fields query](docs/live-selflearning.json) improved from 0.539 to 0.8189 (+51.9% relative) after the knowledge update. This is a before-and-after score for one query.

Both arms searched Meko. The experiment isolates permission to reuse a fix. The percentages compare medians, while the median of paired latency differences is a separate measure. These three cases cannot establish general accuracy or dollar savings. The screenshots show the original pilot UI. The historical report stores the full precision needed to reproduce its SHA-256. See [verification notes](docs/AUDIT.md) for provenance and limits.


## Evidence gallery

[Live workflow](#live-workflow) · [Performance](#performance) · [Paired traces](#paired-traces) · [Meko Portal](#meko-portal) · [Desktop and mobile](#desktop-and-mobile) · [Measurement notes](docs/evidence/README.md)

[Akash Kapoor’s G2 review of Meko](https://www.g2.com/products/meko/reviews/meko-review-14540026) describes the RelayFix pilot and the challenge of retrieving the right fix when two tickets sound alike.

### Live workflow

**#101 · Atlas learns a fix.** Atlas tests a semicolon delimiter on a copy. The reviewer publishes the verified rule as RF-01.

![Atlas verifying the semicolon delimiter on ticket 101](docs/evidence/live-101-atlas.jpg)

**#102 · Nova reuses it.** Nova retrieves RF-01 from #101. The repaired CSV preserves the leading zero in `09`.

![Nova reusing the approved rule from ticket 101](docs/evidence/live-102-nova-reuse.jpg)

**#103 · A similar complaint needs a different fix.** The semicolon rule fails verification. A reviewer tests and approves RF-02 to preserve commas inside quoted cells.

![Lumen’s failed copy check followed by the reviewer’s correction on ticket 103](docs/evidence/live-103-lumen-correction.jpg)

**#107 · Atlas applies the correction.** The quoted city stays in one field and the quantity remains `05`.

![Atlas reusing the reviewer’s rule from ticket 103 on ticket 107](docs/evidence/live-107-atlas-reuse.jpg)

### Performance

**First resolution vs. repeat.** From #101 to #102, model tokens fell from 1,270 to 566 and workflow steps fell from six to five. Dashes indicate missing measurements for the human correction. The 96 checks below the table are a separate local simulation.

![Linked first and repeat tickets above the local policy benchmark](docs/evidence/live-performance-pairs.png)

**Same-ticket comparison.** Both runs searched Meko using the same input. Only the right-hand run could reuse an approved fix.

![Performance lab showing the paired comparison for ticket 107](docs/evidence/live-performance-compare.jpg)

### Paired traces

**#102 · Matching output.** Recall removed one model call and reduced model tokens from 1,345 to 759.

![Fresh and recall traces for ticket 102 with identical verified output](docs/evidence/compare-102.jpg)

**#103 · Both runs escalated.** The recall trace shows why the copy check rejected RF-01. It found one field where three were required.

![Both ticket 103 traces showing why each run withheld the fix](docs/evidence/compare-103.jpg)

**#107 · Matching output after human review.** The recall trace links RF-02 back to #103.

![Ticket 107 traces showing the same verified CSV with and without reuse](docs/evidence/compare-107.jpg)

### Meko Portal

**Decision trace.** Meko recorded nine trace steps for #101 and one memory promotion. RelayFix counts its application steps separately.

![Meko conversation and decision trace for Atlas on ticket 101](docs/evidence/meko-decision-trace.png)

**Collective learning.** The overview shows 13 conversations, two collective memories and three shared knowledge items.

![Meko collective learning overview](docs/evidence/meko-collective-learning.png)

**Review status.** Two memories were promoted and five were pending review.

![Meko analytics showing the memory breakdown and indexed knowledge](docs/evidence/meko-analytics.png)

**Report artifact.** The filename contains the first 12 characters of the digest in the [pilot report](docs/live-report.json).

![Meko listing for relayfix-395d614d24b2.json](docs/evidence/meko-artifact.png)

### Desktop and mobile

These [browser test](tests/browser.py) captures show separate local sandbox sessions. Both show the handoff from Atlas to Nova on #102. The sandbox uses local rules without calling Meko.

**Desktop · 1440 px**

![Desktop workspace with ticket 102, verified output and the memory handoff side by side](docs/evidence/sandbox-1440.jpg)

**Mobile · 390 px**

![Mobile workspace with the shared rule and decision trace below ticket 102](docs/evidence/sandbox-390.jpg)

## Start locally with PostgreSQL 16

Extract the whole archive. On Windows start Docker Desktop and double-click Start-Windows.bat. With no DATABASE_URL set, the launcher uses Docker Compose. On macOS or Linux run the same stack from the project root.

```sh
docker compose up --build
```

Open http://127.0.0.1:8000 after startup. Check http://127.0.0.1:8000/health for a connected PostgreSQL engine. Stop with Ctrl+C. The named volume keeps database state between starts. Compose uses development credentials on a private network and publishes only the web service on loopback. Keep this profile local. Use the Render Blueprints for public access.

## Use an existing PostgreSQL server

Create a dedicated database named relayfix and a login with permission to create tables in its schema. Supply the connection string to the server process. Replace the sample login and password, URL-encoding special characters.

```powershell
$env:DATABASE_URL = "postgresql://user:password@localhost:5432/relayfix"
.\Start-Windows.bat
```

This path requires the Windows Python 3.12 launcher. A GitHub source download requires Node.js 24 and npm for the first build. A packaged build with web/dist can start without Node. With npm available, the Windows launcher rebuilds when frontend inputs are newer than the built page. Use `Start-Windows.bat --rebuild` with Node installed to force a clean build after a deletion or a checkout with preserved timestamps. For Linux or macOS use the following environment setting before the source build.

```sh
export DATABASE_URL='postgresql://user:password@localhost:5432/relayfix'
```

PostgreSQL is required even in sandbox mode. Missing or unsupported connections stop startup. Existing PostgreSQL deployments use Alembic automatically. Older file-based demo sessions stay in the previous installation. Export evidence there before switching. This release does not import those sessions.

## Build from source

Use Python 3.12 and Node 24. In a clean Python virtual environment run the following commands from the project root.

```sh
python -m pip install -r requirements.txt
cd web
npm ci
npm run build
cd ..
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

During development, run npm run dev in web in another terminal. Vite proxies /api to the local server. Alembic upgrades the database on startup. The SQLAlchemy store writes a revision-checked workspace snapshot and separate decision records in one transaction. See [engineering notes](docs/ENGINEERING.md) before upgrading an existing deployment. The last 100 decisions and actions are retained. Sandbox state is browser-specific and eligible for deletion after seven days of inactivity. One process is sufficient for the synthetic demo. This implementation runs requests inline and has no separate worker or distributed job queue.

## Guided demo

1. Open #101 and choose Investigate. Inspect the semicolon conversion. Choose Review & publish and confirm. In live mode this is a one-way promotion into your selected datapack.
2. Choose Reuse it, then Investigate. Nova should retrieve RF-01 from Atlas. Check that 09 stays intact. Download Evidence.
3. Choose Catch a mismatch. The quoted address uses commas. The retrieved semicolon rule fails validation. Inspect the withheld decision.
4. In #103 select Reviewer · Test quoted fields. The correction must preserve the quoted city cell before it can be approved. Confirm publication, then select Test on #107 and investigate. Check that RF-02 came from #103. In Performance inspect both resolution pairs. A human correction has no model usage, so its time and token values are left blank.
5. Open Fix library, select RF-01 from #101 and retire it. Rerun #102 and inspect the fresh diagnosis. Open Activity to export the decision history.
6. Open Performance and run both local arms. Export the CSV. Reset is available only for sandbox mode.

## Render

Commit the source contents to a GitHub repository with render.yaml in the root. The generated dist is intentionally ignored in Git. On Render select New → Blueprint, connect the repository, review the paid web and database plans before confirming, and inspect /health after the build. The Dockerfile builds React and serves it through FastAPI on PORT. The API and UI share one origin. The Blueprint requests Singapore, paid compute, internal Postgres and no public database access. There is no need to expose a database URL to Vite. Never commit .env files. Run CI on this revision and verify the public address separately.

## Live sponsor integration checklist

Repeat the account smoke test on your demonstration deployment. Local sandbox success does not establish Meko access. Use a disposable synthetic datapack. Upload docs/PLAYBOOK.md to the Meko knowledge base. Keep any real customer information out of this app. Configure server secrets through Render.

| Variable | Use |
|---|---|
| DATABASE_URL | Render provides the internal connection string |
| RELAY_MODE | Change sandbox to live in the Blueprint and resync after configuring secrets |
| MEKO_API_KEY | Meko API key with scoped access and promotion rights |
| MEKO_DATAPACK_ID | Dedicated synthetic support datapack ID |
| REVIEW_KEY | Long random reviewer secret. Enter via the key icon only over HTTPS on your own deployment |
| OPENAI_API_KEY | API billing and model access required separately (OpenAI or OpenRouter) |
| OPENAI_MODEL | Available chat completions model with JSON object support (e.g. `gpt-4o-mini` or `openai/gpt-4o-mini` on OpenRouter) |
| OPENAI_BASE_URL | Optional OpenAI-compatible base URL (defaults to `https://api.openai.com/v1`; set to `https://openrouter.ai/api/v1` for OpenRouter) |
| AMP_DATABASE_URL | Optional TLS URL to an AMP database with read access to the table initialized using amp.sql |

Open /?demo=1 to use a separate browser sandbox even on a live deployment. The live workspace is shared, with publicly readable synthetic decisions and reviewer-key protected mutations. Restrict deployment access if these traces are private. The UI intentionally never asks for Meko or model keys. Activate only for a bounded demonstration. Configure usage limits with your providers.

The MCP adapter discovers schemas and calls conversation_create, context_search, knowledgebase_search, conversation_add_message, memory_add and memory_promote. It checks returned content against an approved local registry. A missing exact match forces fresh diagnosis. Candidate text must come from returned records. Metadata and query echoes are excluded. Retired decisions require a fresh investigation before publication. The model selects a bounded diagnostic on misses and reviews proposed operations. The fixture family is already classified. No generated scripts run. Provider token counts and elapsed milliseconds appear only when available. When input and output usage are reported, the adapter attempts track_token_usage and records usageTracked in the exported evidence. The live metrics include retrieval through conversation save, excluding subsequent accounting and human wait time. The local trace and JSON export are distinct from Meko's native records. Inspect the original Meko conversation to verify retrieval. Check agent_id format, tool schemas, response IDs and search indexing on your account. A remote exception fails closed. If promotion becomes uncertain, refresh the source ticket and choose Check publication. See docs/ENGINEERING.md for recovery. Use a fresh datapack for an independent rehearsal. Retiring a rule blocks local reuse but does not erase its remote record.

AMP is optional. Use the service's actual outbound ranges and check Meko allowlist support before creating the endpoint. Test a supported version and a missing version. Keep an independent database owner for setup. The runtime should have read-only access to the compatibility table.

## Testing and evidence

Use a disposable PostgreSQL database with permission to create schemas. Set TEST_DATABASE_URL in the test shell or point DATABASE_URL at the disposable database. Clear production secrets and use sandbox mode. Each database test creates its own schema and removes it at teardown. Browser tests use the running server on port 8000.

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m playwright install chromium
# With the built application running in sandbox mode on port 8000
python tests/browser.py
python tests/usability.py
```

The checked-in GitHub Actions workflow also builds the container. The cloud handoff test mocks the provider and MCP calls.

docs/local-results.csv is a sample of the local deterministic benchmark. Eight predefined categories each have one initial, three repeat and two deceptive inputs. Both arms process all 48. Shared mode assumes the first passing fix is approved. Counts are programmed stages, including failed tests on recalled solutions. They are not measured LLM calls. Raw timings are microseconds of local Python processing, exclude network and reviewer time, and are too small to infer real speedups. No model tokens are claimed.

Before submission, capture live first and repeat results with the same model. Use the Activity export and compare elapsedMs, usage, modelCalls and trace lengths. Track time waiting for human approvals separately. Check correctness against preserved output and log every failure. Attach real Meko trace evidence with sensitive IDs removed. Use meko_evidence.py for reviewed report upload and optional self-learning verification. Bulk live runs remain manual. The 64-pair window fits a full 40-comparison experiment. The scorer reports per-family fixture checks, median and nearest-rank p95. See [the experiment plan](docs/EXPERIMENT.md). Do not present the simulation as sponsor evidence.

## References

[Meko tools](https://docs.mekodata.ai/reference/mcp-server/) · [AMP](https://docs.mekodata.ai/use-meko/amp/) · [Render Blueprint](https://render.com/docs/blueprint-spec) · [Event](https://www.hackerearth.com/community/challenges/hackathon/contextcon-remember-everything/)

## 3D interface

The three projected layers correspond to Atlas (upper, violet), Nova (middle, cyan) and Lumen (lower, pink). Select a guided ticket to change the active layer. The scene responds to pointer movement. Pause it with the control in the lower right or use your device's reduced motion preference. It uses Canvas and local fonts with no WebGL or third-party runtime calls.

The compact mobile view puts the ticket first. Use Browse tickets to expand search and filtering. The interface includes CSV download, an evidence timeline and measured local stage counts. Active highlights identify the assigned agent and do not imply an external AI connection. [View desktop and mobile screenshots](#desktop-and-mobile).
