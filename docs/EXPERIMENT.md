# Proving when shared memory helps

## Rehearsal

1. Investigate and publish #101. Open #102, investigate, then choose Compare with fresh diagnosis. Look for identical CSV and check the preserved 09 quantity.
2. Open #103 and investigate. Compare again. Both should withhold the misleading rule in the sandbox. A rejected match is useful evidence of the verification policy.
3. Test the quoted field correction, approve it and investigate #107. Open Activity and expand the original #103 rejection. The saved trace remains separate from the later correction.
4. Open Performance and export comparisons. The PostgreSQL workspace snapshot keeps the last 24 completed comparisons. Reset clears sandbox evidence. Fix library counts use the last 100 decisions linked to each approval, excluding comparisons.

## Live measurement protocol

Upload docs/PLAYBOOK.md to the dedicated Meko knowledge base. Verify indexing in the portal. Enable live mode only after configuring secrets and a budget. A comparison is a reviewer operation and can use up to four model requests. It writes two synthetic Meko conversations, never publishes a fix and leaves the ticket status unchanged.

Use a single model and version. Publish the first valid ticket for each family (101, 107, 113, 119, 125, 131, 137, 143). For this benchmark use #107 as its own source instead of publishing the #103 correction. Use a separate datapack for the correction demo. For each source N, compare tickets N+1, N+3 and N+4. Export those 24 pairs before testing misleading matches N+2 and N+5. Record any HTTP failures, interruptions and missing runs alongside the export. Never quietly discard missed retrievals.

Each pair starts two concurrent investigations on identical input. Both call Meko search. The control ignores the returned approval and invokes the diagnostic specialist. The treatment can skip diagnosis only when the returned content matches the active approval. This isolates reuse while keeping retrieval overhead in both arms. The experiment measures neither a full no-Meko baseline nor independent agent training. Contention and provider caching may influence latency. The same model performs distinct diagnosis and review tasks. Fixtures have known categories.

From the source root, run the following on a live export.

```sh
python score_pairs.py comparisons.json
```

For a simple model-only estimate, add --input-rate and --output-rate with the relevant USD prices per million tokens. This excludes Meko, hosting, discounts, cached pricing and retries. Omit rates if uncertain. Savings are paired fresh minus shared differences. Negative values mean reuse cost more. Each metric reports its own count of complete pairs. Check outputs against the fixture expectations. Output agreement cannot establish correctness by itself. The tool checks format and consistency, not provider authenticity. Retain the original portal evidence.

## Regression matrix

Run python evaluate.py from the project root. It regenerates docs/replay-results.json. These 300 constructed cases test the verifier with a known candidate and expected output. The 48 inbox tickets and the 96 local benchmark rows are separate. This test does not evaluate semantic retrieval or model accuracy and is not an unseen dataset. The first pass identified 36 false approvals on already-correct inputs. The repaired verifier checks the specific defect before approving a transformation.

## Read the comparison cards

Changes use 100 × (shared median − fresh median) / fresh median and only complete measurement pairs. A negative number means a reduction. A zero baseline has no defined percentage. Matching nonempty outputs, joint withholding and different outcomes are separate. Verified reuse also requires an actual recall. Keep a separate log of dropped or interrupted requests. Export failures before resetting the sandbox.

For the historical pilot, the report object inside live-report.json reproduces the recorded digest when serialized by the same sorted, indented JSON encoder without a trailing newline. The wrapper includes metadata and is not the hashed payload. Run `python -m unittest discover -s tests -p test_report.py` to check the fixture offline.
