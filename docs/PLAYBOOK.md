# Importer v2 support policy

This knowledge document is for a dedicated synthetic demonstration datapack. Use it to review import support cases. Never modify a source file. A valid sample has a header and exactly one complete record. Preserve numeric text, including leading zeros. Escalate incomplete records, version conflicts and ambiguous dates.

| Symptom | Candidate | Evidence required |
|---|---|---|
| Column count | RF-01 | A semicolon separates fields in both header and row |
| Quoted fields | RF-02 | A comma inside a quoted city survives the round trip |
| Date format | RF-03 | Day exceeds 12 and the day-first date exists |
| Decimal separator | RF-04 | A semicolon separates ID and amount, which has exactly two decimal digits |
| Encoding | RF-05 | A leading UTF-8 signature is present |
| Header alias | RF-06 | The first column is customer_id |
| Empty rows | RF-07 | An empty record is present. No partial records may be deleted |
| Identifier width | RF-08 | A numeric identifier is shorter than six digits |

A matching symptom alone cannot authorize a fix. Require an active approval and a successful test. If an address caused a column-count error, escalate for quote-aware review. Publish only after human confirmation. A retired approval cannot authorize another ticket.
