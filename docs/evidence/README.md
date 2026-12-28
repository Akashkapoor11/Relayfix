# RelayFix · Meko evidence

**Start with [ticket #103](#the-mismatch).** The agent retrieved a real, approved fix for a similar complaint. Testing it on a copy caught the mistake before it reached the customer.

These screenshots document the project owner’s December 2026 pilot. The three comparisons below show RelayFix’s application traces. The [Meko Portal screenshots](#meko-portal) show the provider’s records.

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

**Report artifact.** The filename matches the prefix of the digest in the [pilot report](../live-report.json). The screenshot shows the listing. The report documents the owner’s historical read-back and its limitations.

![Meko artifact listing for relayfix-395d614d24b2.json](meko-artifact.png)

[Self-learning result](../live-selflearning.json) · [Experiment protocol](../EXPERIMENT.md) · [Verification notes](../AUDIT.md)
