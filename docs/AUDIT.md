# RelayFix 2.5 · Verification notes

**Submission status** — The earlier pilot is documented below. The supplied event checklist requires a publicly accessible repository with setup instructions and a walkthrough shorter than five minutes. A public Render deployment is optional. Verify the latest commit in CI and the video URL signed out.

## Follow-up regression checks

Test retirement followed by a new publication timeout and an old-only result. Check that metadata-only search responses cannot count as recall. Require nonempty steps, consistent counters and a typed failure list when scoring. Browser tests cover compact totals, the reviewer key draft, and source-to-recipient handoffs. Provider responses in these tests are simulated. The pilot measurements below remain historical. See the submission guide in ContextCon-Checklist.md for the deck and demo link.

## What changed

- Reviewer corrections, publication and recovery check configured AMP compatibility. A corrected decision references its parent without inheriting the original message ID.
- The comparison service cancels sibling work on failure. Performance separates incomplete requests, retrievals, matching files and joint withholding. The scorer checks the source decision, ticket, model, provider, measurements and deterministic file output.
- Try an unlabelled CSV in Performance. This isolated deterministic check deliberately withholds ambiguous candidates.
- The historical #102 conversation reference was corrected using the committed screenshot. Check it against the original export before relying on it as an external link. Native portal traces are separate from the timeline rendered by RelayFix.
- The pilot report object has been reconstructed with the original floating-point precision. Its SHA-256 matches the recorded artifact identifier. This is an offline consistency check. The original raw export and remote artifact were not retrieved during this revision. No new live performance measurements are claimed.
- Evidence images were cropped for privacy. Older commits can retain the original images.

## Version 2.5 local checks

The prior release suite contained 45 Python tests and 9 frontend tests. Four additional offline tests check the pilot arithmetic and 19 unlabelled sample cases, including three checks of identifier width after other repairs. Browser coverage includes the guided handoff, correction, retirement, export history and unlabelled samples at 320, 390, 768, 1024 and 1440 pixels. The service smoke test runs against a disposable PostgreSQL database. Cloud tests use mock responses. A passing local test is separate from hosted deployment verification.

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

## Historical 2.4 test evidence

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

## Owner-reported live verification evidence (27 December 2026)

- **Live Meko datapack (`relayfix-contextcon`, `7b1b440a-c387-4eed-857e-0308998c993e`):** `docs/PLAYBOOK.md` indexed (`1` chunk), `13` conversations logged, `2` collective memories promoted (`RF-01` from `#101`, `RF-02` human correction from `#103`), and `track_token_usage` verified (`usageTracked: true`).
- **Live guided runs:** `#101` (`Atlas`, `1,270` tokens, `38.27s`) -> `#102` (`Nova` reused `RF-01`, `566` tokens, `22.03s`, `-55.4%` tokens). `#103` (`Lumen`, `RF-01` withheld) -> `Reviewer` (`RF-02` published) -> `#107` (`Atlas` reused `RF-02`, `962` tokens, `24.82s`).
- **Live paired comparison (`#102`, `#103`, `#107`, see [docs/live-report.json](live-report.json)):** `3` completed pairs, `0` recall misses, `0` output disagreements; median tokens `1,345 -> 759` (`-43.6%`), median latency `54.55 s -> 21.99 s` (`-59.7%`), model calls `2 -> 1` (`-50%`).
- **Artifact & self-learning ([docs/live-selflearning.json](live-selflearning.json)):** `artifact_put` + `artifact_get` read-back verified (`relayfix-395d614d24b2.json`, SHA-256 `395d614d24b25bb90199f8b4e97690546ab5da477473649fed514e4bec7c83fb`). `selflearning_verify` on `2c9f67c9-a334-4fb6-9072-22f7178eb3d8` improved from `mid` (`0.539`) to `high` (`0.8189`, `"outcome": "improved"`). Live UI and Meko Portal screenshots are stored in `docs/evidence/`.
- **Frontend & Windows verification:** `npm ci`, Prettier, strict TypeScript (`tsc --noEmit`), Vitest (`5/5`), Vite production build, `ruff check .`, `ruff format --check .`, `tests.test_outputs` + `tests.test_scores` (`5/5`), and `Start-Windows.bat` against external Render PostgreSQL 16 all passed.

## Submission gates for the current release

1. Verify GitHub Actions (`RelayFix checks`) passes cleanly on `https://github.com/Akashkapoor11/Relayfix` and confirm the repository is Public when signed out.
2. *(Optional)* Deploy on Render using [docs/RENDER.md](RENDER.md) and run `tests/hosted.py`; configure `amp.sql` on an AMP PostgreSQL database if demonstrating `AMP_DATABASE_URL`.
3. *(Optional)* Expand live paired comparisons from 3 pairs to 24 pairs across all 8 families following [docs/EXPERIMENT.md](EXPERIMENT.md) (`score_pairs.py` + `meko_evidence.py publish`).
4. Record the < 5-minute walkthrough video showing both the RelayFix UI and Meko Portal (`Conversations -> DECISION TRACE`, `Analytics`, `Artifacts`, `Self-learning`), keeping secrets hidden, and submit on HackerEarth.

