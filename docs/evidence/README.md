# RelayFix · Meko evidence

**Start with [ticket #103](#the-mismatch).** The agent retrieved a real, approved fix for a similar complaint. Testing it on a copy caught the mistake before it reached the customer.

[First resolution vs. repeat](#first-resolution-vs-repeat) · [Paired comparisons](#same-ticket-comparisons) · [Meko Portal](#meko-portal) · [Desktop and mobile](#desktop-and-mobile)

The live screenshots document the project owner’s December 2026 pilot. The three comparisons below show RelayFix’s application traces. The [Meko Portal screenshots](#meko-portal) show the provider’s records.

## First resolution vs. repeat

Atlas used 1,270 model tokens, 38.27 seconds and six steps to resolve #101. Nova reused that approved fix on #102 in 566 tokens, 22.03 seconds and five steps. The two tickets have different inputs. The next section controls for that difference.

The reviewer’s correction on #103 has no recorded model token count or duration. The dashes in the table mean missing data. The 96 checks below the table are a separate local simulation.

![First and repeat tickets, with the human correction measurements left blank](live-performance-pairs.png)

## Same-ticket comparisons

Both runs searched Meko. Only the right-hand run could reuse an approved fix. Each row links to the original comparison panel, cropped for readability.

| Ticket | Model tokens, fresh → recall | Seconds, fresh → recall | Steps, fresh → recall | Outcome |
|---|---:|---:|---:|---|
| [#102](compare-102.jpg) | 1,345 → 759 | 35.45 → 20.70 | 6 → 5 | Same verified CSV |
| [#103](compare-103.jpg) | 2,659 → 693 | 59.73 → 35.56 | 5 → 5 | Both escalated |
| [#107](compare-107.jpg) | 1,267 → 847 | 54.55 → 21.99 | 6 → 5 | Same verified CSV |

These are separate runs from the [first resolution and repeat table](live-performance-pairs.png). Across the three comparisons, median model tokens fell from 1,345 to 759 (43.6%). The sample includes one escalation. It is too small to estimate general accuracy.

### The mismatch

On #103 the recalled semicolon rule from #101 produced one field where three were required. The verifier rejected it. The fresh run also escalated, for a different reason. The [reviewer correction](live-103-lumen-correction.jpg) preserved the quoted city as one field.

![Ticket 103 showing both escalations and the failed field count](compare-103.jpg)

### Reusing the human correction

On #107, Atlas retrieved RF-02 from #103. Both outputs preserve the comma in `"Pune, IN"` and the leading zero in `05`.

![Ticket 107 showing RF-02 retrieval and matching verified outputs](compare-107.jpg)

### Reusing another agent’s fix

[Atlas verified the semicolon rule on #101](live-101-atlas.jpg). [Nova reused it on #102](live-102-nova-reuse.jpg). The paired run below shows where recall removed a model call.

![Ticket 102 showing RF-01 retrieval and matching output with one fewer model call](compare-102.jpg)

## Meko Portal

**Decision trace.** The #101 conversation shows nine Meko trace steps and one memory promoted to the knowledge base. RelayFix counts its own workflow steps separately.

![Meko conversation for Atlas on ticket 101](meko-decision-trace.png)

**Collective learning.** The overview shows 13 conversations, two collective memories and three shared knowledge items.

![Meko collective learning overview](meko-collective-learning.png)

**Review status.** Analytics shows two promoted memories and five pending review. Pending items are excluded from the promoted count.

![Meko memory breakdown and knowledge base](meko-analytics.png)

**How to read the savings.** The [portal snapshot](../live-selflearning.json) records 26% less context sent per query against Meko’s baseline (about 1.3K vs. 1.8K tokens). RelayFix measures model tokens per ticket across two workflows. Its 43.6% reduction compares medians across three pairs. The percentages have different denominators and cannot be added.

**Retrieval quality.** In the owner’s separate Analytics screenshot, 5 of 60 results scored high, 32 mid and 23 low. Meko grouped high and mid together for a 62% match score. This measures retrieval relevance. Ticket outcomes require separate verification. The [quoted-address query](../live-selflearning.json) improved from 0.539 to 0.8189 in one replay.

**Report artifact.** The filename matches the prefix of the digest in the [pilot report](../live-report.json). The screenshot shows the listing. The report documents the owner’s historical read-back and its limitations.

![Meko artifact listing for relayfix-395d614d24b2.json](meko-artifact.png)

[Self-learning result](../live-selflearning.json) · [Experiment protocol](../EXPERIMENT.md) · [Verification notes](../AUDIT.md)

## Desktop and mobile

These [Chromium test](../../tests/browser.py) screenshots show two separate **local sandbox** sessions. Each session approves #101 and reuses RF-01 on #102. Check the Memory handoff card for the source and recipient, then check the CSV for the preserved quantity `09`. The sandbox uses local rules and makes no live Meko calls.

[Desktop · 1440 px](sandbox-1440.jpg) · [Mobile · 390 px](sandbox-390.jpg)

![Desktop view with tickets, verified output and memory handoff side by side](sandbox-1440.jpg)

<details>
<summary>Mobile view · expand to inspect the handoff below the ticket</summary>

![Mobile view showing Nova’s verified CSV followed by the shared rule and trace](sandbox-390.jpg)

</details>
