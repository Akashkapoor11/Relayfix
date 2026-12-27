# RelayFix 2.4 | PostgreSQL release review
27 December 2026 · ContextCon Challenge 02 · Synthetic CSV support

**Verdict** — The local demonstration passed. Public deployment and live Meko evidence remain open. Use this release for rehearsal. Keep the original archive as a rollback copy.

## Changes in 2.4

The live reviewer receives matching indexed policy clauses. The trace identifies the source of reuse. An owner CLI checks playbook retrieval, publishes reviewed aggregate reports with read-back and can replay weak searches where enabled. Tests use mocked Meko responses and real local PostgreSQL for the AMP query. See ContextCon-Checklist.md for live gates.

## Changes in 2.3

- Same-ticket experiment with fresh diagnosis and shared memory, JSON export, per-approval reuse counts and historical decision replay.
- Live model review receives the specialist’s selected operation. The trace includes the proposal, review and actual outcome. Search and token tracking require live account validation.
- 300 local verifier cases passed after corrections. 152 valid inputs produced exact expected outputs. 76 misleading matches and 72 incompatible versions were withheld. These cases were used during development.
- See docs/EXPERIMENT.md for the evaluation design and limitations.

## Changes in 2.2

- PostgreSQL is mandatory across the local app, Windows launcher, Docker Compose, test fixtures, CI and both Render profiles. The server rejects empty and unsupported database URLs. The health probe reports the engine.
- Every database test uses an isolated PostgreSQL schema. The legacy schema upgrade is exercised twice. A new test checks URL handling.
- Local Compose provisions PostgreSQL 16 with a persistent named volume. No database port is exposed. The Windows launcher uses Compose unless DATABASE_URL is defined.
- Previous local file sessions are not imported automatically. Keep the original installation for exports. The frontend bundle is unchanged from 2.1.

## Earlier 2.1 corrections retained

| Finding in 2.0 | Resolution in 2.1 | Evidence |
|---|---|---|
| A valid quoted city outside India could fail a literal suffix check | Parse strict CSV, require the embedded comma and reparse the saved cells | #103 also passes with Portland, OR and quantity 08 |
| Loose validation could accept malformed numbers or a whitespace-only city | Validate numeric ID and quantity formats, decimal-comma scale and nonblank fields | Eight invalid inputs, plus exact expectations across all 48 tickets |
| A delayed promotion could strand a decision and permit a rerun | Reserve its run ID, lock the source and offer a read-only index check | Mock timeout, delayed match, one publish call and blocked duplicate |
| Earlier publication text could match a later approval | Give new live approvals a unique reference in the preview and check it in shared knowledge | Older reference rejected in a mocked search |
| A nested unrelated identifier could be chosen | Limit ID lookup to supported response shapes and reject conflicting IDs | Nested metadata, competing IDs and valid result tested |
| A mistyped runtime mode could silently select sandbox | Fail startup on unknown mode | Invalid configuration test |
| A human fix could be credited to the assigned agent and a missing source hidden | Name the reviewer, count withheld matches and missing sources, recover exact source IDs from current snapshots | Export checks on five browser sizes, including the rejected match |
| Live and local durations had a common fallback | Live rows use provider workflow milliseconds only | Checked client logic and removed local duration from new cloud results |

## Test evidence

- Backend suite, 28 tests on PostgreSQL 16.2 including the legacy migration fixture and a run from the extracted release. Competing writers, stale revisions, reviewer controls, guest isolation, reset and evidence history are covered.
- Frontend, clean npm install from the lockfile, five Vitest tests, strict TypeScript, Prettier, production Vite build. Python lint and formatting passed.
- HTTP smoke test on a local PostgreSQL-backed server with separate visitors. Chromium ran the guided story at 320, 390, 768, 1024 and 1440 pixels. It covered search, motion controls, downloads, cancel, publish, reuse, escalation, correction, retirement and reset.
- The API client test library issued a deprecation warning. The bundler ignored a dependency directive. Both suites and the build completed. Plan a test client compatibility check before upgrading dependencies.

## What to demonstrate

Show #101 → #102 and then #103 → #107. The first pair establishes reuse. The second shows an incorrect suggestion being withheld, a reviewer testing a different operation and a later agent reusing the correction. Download the evidence before resetting.

| Local policy | Verified fresh | Reused | Withheld | Programmed stages |
|---|---:|---:|---:|---:|
| Isolated | 32 | 0 | 16 | 288 |
| Shared | 8 | 24 | 16 | 168 |

Both arms use the same 48 preclassified fixtures. The shared arm assumes approval of each first success. Its 41.7% reduction measures programmed stages only. It gives no estimate of production accuracy, live latency, token savings or cost. The model roles use one configured model. CSV operations apply to the supported synthetic examples only.

## Submission gates

1. Run the container workflow and both-device smoke test on the chosen Render URL. Use a dedicated test database. Windows launcher execution, Docker, GitHub Actions, Render deployment, mobile hardware and other browser engines remain unverified.
2. Connect a dedicated synthetic Meko datapack and model account. Verify real response IDs, role attribution, search results, publication rights and indexing. Capture the Meko portal alongside the exported local decisions. AMP remains optional and untested. The live workspace is public to read. Keep secrets server-side and use synthetic data only.
3. Run all eight families with one fixed model. Compare each first success with its three planned repeats. Keep failures, skipped pairs and human interventions visible. Report median paired elapsed time, provider tokens and trace steps with sample sizes. Do not convert missing values to zero. Report spend only with verified pricing and input/output counts. A new datapack avoids contamination from rehearsals.
4. If the index is delayed, refresh the original ticket and select Check publication. If no matching record exists, inspect Meko manually. No automatic retry is attempted. Earlier approvals made in 2.0 lack the new marker. See docs/ENGINEERING.md before upgrading.
5. Confirm public repository access and a short recorded demonstration. The package does not include a live sponsor trace or independent live cost measurements.

