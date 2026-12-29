# Can the importer preserve unfamiliar city names?

A support team importing a CSV needs the right columns and the original text. In this check, losing the zero in `05`, dropping an accent, splitting a quoted address or accepting a partial record counts as a failure.

## Recorded results

The [offline runner](../city_check.py) tested all 34,313 place records from a pinned World Cities file. 7,136 names contained non-ASCII characters. Each record supplied four single-row imports. The verifier received only raw CSV text, with no ticket ID, classification label or hint about the right rule.

| Input per place | Expected result | Correct outcomes | Outputs returned |
|---|---|---:|---:|
| Semicolon export | RF-01 with the original ID, name and quantity | 34,313 | 34,313 |
| Quoted city and country | RF-02 with a single address cell | 34,313 | 34,313 |
| Missing quantity | Hold for review | 34,313 | 0 |
| Unclosed quote | Hold for review | 34,313 | 0 |

[Machine-readable totals](city-results.json) · [Regression tests](../tests/test_city_check.py)

The check reparses each proposed repair and compares the header, row count, rule and every cell with the source values. It counts any released invalid row as a failure. Each case is a separate one-row sample. The four templates share place records, so the 137,252 checks are correlated. They cover two repair families. The quoted-field check tests preservation even when the serialized input and output are identical.

## Reproduce from the project root

Download the [pinned CSV](https://raw.githubusercontent.com/datasets/world-cities/9e0e56d9ee26f21ff46684f87061b82ee9b2a68c/data/world-cities.csv) as `world-cities.csv` without opening and resaving it in a spreadsheet. The runner checks its SHA-256 before processing. Python 3.12 is sufficient. No credentials or database are needed.

```sh
python city_check.py world-cities.csv --verify
python -m unittest discover -s tests -p test_city_check.py -v
```

The first command checks the full file against the stored totals. CI runs small, independent examples including punctuation, Unicode, a changed input file and deliberately incorrect outputs. CI does not fetch the full dataset.

## Scope and attribution

The place names, countries and identifiers come from [World Cities](https://github.com/datasets/world-cities/tree/9e0e56d9ee26f21ff46684f87061b82ee9b2a68c), based on [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [source attribution](https://github.com/datasets/world-cities/blob/9e0e56d9ee26f21ff46684f87061b82ee9b2a68c/ATTRIBUTION.txt). We selected fields, combined place and country, supplied a fixed quantity and generated delimiter, quoting and omission cases. This repository stores aggregate results only.

These are constructed import cases using public geographic data. The run tests the local verifier. It makes no Meko calls and measures no customer outcomes, retrieval rates, staff time or model cost. The [three live comparisons](evidence/README.md#same-ticket-comparisons) are a separate experiment.
