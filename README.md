# eot-cdx-to-parquet
Scripts used to transform CDXJ files from the End of Term Web Archive into the Parquet format.

The two scripts use plain TSV: one record per line, tabs between fields, and
literal double quotes. The writer replaces runs of tabs and line breaks in a
field with a space, trims it and uses `-` for missing values. Regenerate TSV
from CDXJ before running the new reader on an older export.

If the reader rejects a row it exits with a nonzero status. Check
`<output>.parquet-errors.csv` (the output filename plus `-errors.csv`) and
discard the partial Parquet file before rerunning.

Run `python -m unittest discover -s tests` with `orjson`, `tldextract`, Bash
and the DuckDB CLI installed to exercise the round trip.
