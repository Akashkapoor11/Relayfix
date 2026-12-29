# AI-assisted usability testing

**Automated browser checks · 5 tasks · 2 viewport sizes · 0 human participants**

[GitHub Actions run 52510475480](https://github.com/Akashkapoor11/Relayfix/actions/runs/52510475480) · [Test code](../tests/usability.py)

The run completed all five tasks at both 1280 × 844 and 390 × 844 in Chromium. Each width started with a new browser context. The tasks within one context share a sandbox so that later tickets can reuse earlier approvals. The mobile check changes viewport size only. At the end of each task, the script also checks that the page fits horizontally.

| Task | What the browser verified | 1280 px | 390 px |
|---|---|---|---|
| 1. Repair a copy | The downloaded result for #101 parsed as three cells with quantity `09`. The original semicolon file was byte-identical before and after investigation. | Pass | Pass |
| 2. Cancel and resume | Escape closed the publication dialog. After reload the fix was still available to publish. After approval and another reload, #102 reused #101 and preserved `Kanpur` and `09`. | Pass | Pass |
| 3. Reject a mismatch | #103 recalled a rule and escalated. The evidence contained no output and the browser exposed no publish button. | Pass | Pass |
| 4. Transfer a correction | After the scripted reviewer approved quote handling on #103, Atlas reused that correction on #107. The CSV parser read `Pune, IN` as one field and retained `05`. | Pass | Pass |
| 5. Recover from missing data | Removing quantity `07` immediately cleared the preview. Checking the incomplete row prompted review. Entering `06` and retrying displayed the updated value. | Pass | Pass |

**Interpretation.** The checks verify concrete actions and data preservation with synthetic inputs. A script already knows which controls to use. This run cannot measure whether a person would find them easily, how long a support team would save, or whether customers would adopt RelayFix. It runs without live provider calls. The [recorded Meko pilot](evidence/README.md) is separate.

## Reproduce

Use the [local setup](../README.md#start-locally-with-postgresql-16) to start the app at port 8000. From the repository root in another terminal with Python 3.12, run

```sh
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python tests/usability.py
```

In GitHub Actions, expand **Exercise the shipped container against PostgreSQL** and search for `Usability PASS`. Each line follows the assertions for one task and one width. A failed assertion stops the run. The ten lines represent five tasks repeated twice.
