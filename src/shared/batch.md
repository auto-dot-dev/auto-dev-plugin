**For a list,** run `python3 scripts/vins.py list.csv` first. Spend lookups only on `ready`; ask about `maybe`, `check_digit` and bad rows, and
reuse one answer for duplicates. Say how many lookups the job takes{{claude}} and what they cost{{end}}, and **wait for a yes** above 25{{claude}} or $1{{end}}. Try the
tool the job depends on with one VIN. Above ten rows, run three and show them before the rest. Mark every cell `ok`, `partial`,
`none on file`, `unknown` (an error after one retry) or `not included`. Every input row appears once in the result, bad ones too, with
a `checked_on` date. In a CSV, put an apostrophe before text starting with `=`, `+`, `-` or `@`. Over 100 vehicles, suggest writing a script on the API; `auto_docs` has the details.
