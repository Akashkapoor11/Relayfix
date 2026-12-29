# Proving when shared memory helps

## Rehearsal

1. Investigate and publish #101. Open #102, investigate, then choose Compare with fresh diagnosis. Look for identical CSV and check the preserved 09 quantity.
2. Open #103 and investigate. Compare again. Both should withhold the misleading rule in the sandbox. A rejected match is useful evidence of the verification policy.
3. Test the quoted field correction, approve it and investigate #107. Open Activity and expand the original #103 rejection. The saved trace remains separate from the later correction.
4. Open Performance and export comparisons. The PostgreSQL workspace snapshot keeps the last 64 completed comparisons. Reset clears sandbox evidence. Fix library counts use the last 100 decisions linked to each approval, excluding comparisons.

## Live measurement protocol

Upload docs/PLAYBOOK.md to the dedicated Meko knowledge base. Verify indexing in the portal. Enable live mode only after configuring secrets and a budget. A comparison is a reviewer operation and can use up to four model requests. It writes two synthetic Meko conversations, never publishes a fix and leaves the ticket status unchanged.

Use a single model and version. Publish the first valid ticket for each family (101, 107, 113, 119, 125, 131, 137, 143). For this benchmark use #107 as its own source instead of publishing the #103 correction. Use a separate datapack for the correction demo. For each source N, compare tickets N+1, N+3 and N+4. Export those 24 pairs before testing misleading matches N+2 and N+5. Record any HTTP failures, interruptions and missing runs alongside the export. Never quietly discard missed retrievals.

Each pair starts two concurrent investigations on identical input. Both call Meko search. The control ignores the returned approval and invokes the diagnostic specialist. The treatment can skip diagnosis only when the returned content matches the active approval. This isolates reuse while keeping retrieval overhead in both arms. The experiment measures neither a full no-Meko baseline nor independent agent training. Contention and provider caching may influence latency. The same model performs distinct diagnosis and review tasks. Fixtures have known categories.

From the source root, run the following on a live export.

```sh
python score_pairs.py comparisons.json
```

Provider notices remain visible in the decision trace. The scorer lists them under `providerWarnings` and excludes them from workflow step counts. Check any skipped search or memory extraction in Meko before interpreting the run.

For a simple model-only estimate, add --input-rate and --output-rate with the relevant USD prices per million tokens. This excludes Meko, hosting, discounts, cached pricing and retries. Omit rates if uncertain. Savings are paired fresh minus shared differences. Negative values mean reuse cost more. Each metric reports its own count of complete pairs. Check outputs against the fixture expectations. Output agreement cannot establish correctness by itself. The tool checks format and consistency, not provider authenticity. Retain the original portal evidence.

## Coverage and interpretation

Use a fresh benchmark workspace. The 24 repeats plus 16 traps fit in one 64-pair export. Save the positive checkpoint first, then analyse the final combined file separately. Do not concatenate overlapping snapshots. The 40 comparisons can use up to 160 model calls in addition to source setup. Check the budget before starting. This matrix is a project evaluation target.

| Source | Expected repeat tickets | Misleading tickets |
|---|---|---|
| 101 | 102, 104, 105 | 103, 106 |
| 107 | 108, 110, 111 | 109, 112 |
| 113 | 114, 116, 117 | 115, 118 |
| 119 | 120, 122, 123 | 121, 124 |
| 125 | 126, 128, 129 | 127, 130 |
| 131 | 132, 134, 135 | 133, 136 |
| 137 | 138, 140, 141 | 139, 142 |
| 143 | 144, 146, 147 | 145, 148 |

The scorer compares each arm against the deterministic fixture verifier. A valid row withheld by both agents counts as agreement but fails both correctness checks. Inspect byFamily and distinctTickets for repeated measurements. P95 uses nearest rank on complete pairs and is unstable at small sample sizes. The first-versus-repeat table is separate from these controlled pairs. Keep human time separate. Report monetary estimates only with applicable rates. Match each outcome back to its agent, approval and Meko conversation. Verify multiple weak queries separately and report regressions alongside improvements.

## Regression matrix

Run python evaluate.py from the project root. It regenerates docs/replay-results.json. These 300 constructed cases test the verifier with a known candidate and expected output. The 48 inbox tickets and the 96 local benchmark rows are separate. This test does not evaluate semantic retrieval or model accuracy and is not an unseen dataset. The first pass identified 36 false approvals on already-correct inputs. The repaired verifier checks the specific defect before approving a transformation.

## Read the comparison cards

Changes use 100 × (shared median − fresh median) / fresh median and only complete measurement pairs. A negative number means a reduction. A zero baseline has no defined percentage. Matching nonempty outputs, joint withholding and different outcomes are separate. Verified reuse also requires an actual recall. Keep a separate log of dropped or interrupted requests. Export failures before resetting the sandbox.

For the historical pilot, the report object inside live-report.json reproduces the recorded digest when serialized by the same sorted, indented JSON encoder without a trailing newline. The wrapper includes metadata and is not the hashed payload. Run `python -m unittest discover -s tests -p test_report.py` to check the fixture offline.

## Optional local comparison runner

Use only with your own RelayFix process at http://127.0.0.1:8000 and a dedicated live benchmark datapack. Review and publish the eight sources in the UI first. Keep the same model configuration. Set REVIEW_KEY privately in the runner shell. The first command only reads workspace state. The second explicitly authorizes one comparison and can incur up to four model calls.

```sh
python benchmark_live.py
python benchmark_live.py --run-pairs 1
```

Check the traces and budget. To finish the valid phase after one successful pair use `--run-pairs 23`. Export comparisons in Performance, then use `--run-pairs 16` for the traps. Export again. The runner resumes from stored completed comparisons. It never publishes approvals, uploads reports or retries failed requests. It stops on retained failures or unexpected history. After a timeout, inspect the UI and provider activity before running again. If the automatic runner stops, use the manual procedure and retain any failed attempts. The output is an aggregate. Keep the raw exports private.

## Field evaluation

**What can be checked today.** Run `python -m unittest discover -s tests -p test_impact.py -v` from the repository root. The [pilot CSV](pilot-pairs.csv) is a manual transcription of the three [paired screenshots](evidence/README.md#same-ticket-comparisons). The test checks the medians against the historical report and sums the two matching repairs separately. The CSV cannot authenticate provider activity. The same test file checks eight exact repairs, eight withholding cases and three additional ID-width cases using unlabelled synthetic CSV inputs. These are local regression tests with known expectations.

**Proposed study with support staff.** No field results have been collected. Start with synthetic samples and consenting support agents. Use fresh workspaces and a fixed set of previously approved fixes. Assign each participant different cases in both modes, balancing issue family, difficulty and order across participants. Never show one participant the same case twice. Keep the model, review policy and time limit fixed.

1. Start timing at ticket open. End at independently verified resolution or record escalation, timeout or abandonment. Track active staff time and server latency separately.
2. Have a reviewer who cannot see the mode compare every output with the expected cells. Count incorrect releases, unnecessary escalations, unresolved tickets and retries in each arm. Record whether the agent correctly rejected incompatible fixes.
3. Report all assigned tickets, participants, completed repairs, median active minutes per correct repair and the fraction correctly resolved within the time limit. Show the counts by issue family. Retain failures in the denominator and give uncertain results explicitly.
4. Report paid costs only when actual billing data are available. For any later approved production study, measure seven-day reopen rates separately and publish only anonymized aggregates. Never upload customer records to this demo.
