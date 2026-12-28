# linelist-check

A small command-line checker for **piping line list** CSV files. It catches the
mistakes that usually slip through before a line list is issued:

- required columns missing or empty values
- duplicate line numbers (case-insensitive)
- line numbers that do not match your naming convention (regex)
- non-numeric or out-of-range size, design pressure and design temperature
- values outside an allowed list (for example piping spec)
- a size at the start of the line number that differs from the `size_in` column
- a spec at the end of the line number that differs from the `spec` column

Python 3.9+, standard library only. Exit code is `0` when clean, `1` when issues
are found, `2` for usage errors, so it works in scripts and CI.

## Install

```bash
pip install .
```

## Usage

Required columns (header names are case-insensitive):
`line_no, service, size_in, spec, design_pressure, design_temp`. Extra columns are ignored.

```bash
linelist-check examples/sample_line_list.csv
linelist-check lines.csv --allow spec=A1A,B2B --pattern '^\d+"-[A-Z]-\d{4}-[A-Z0-9]{3}$'
linelist-check lines.csv --report-csv issues.csv
```

`--report-csv` writes the same issues to a CSV with columns `row`, `column` and `message`. A clean list writes only the header. The report path must not be the line list itself.

Sample output:

```
row 3 [line_no]: duplicate of row 2
row 4 [line_no]: 'BAD' does not match the line-number pattern
2 issue(s) found
```

The default pattern expects numbers like `6"-P-1001-A1A` and the default ranges
are generic (pressure 0..1000 barg, temperature -270..1000 degC). Change the
pattern with `--pattern`; the ranges live in `checks.py` (`DEFAULT_RANGES`).

## Development

```bash
pip install -e . pytest
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under the [MIT License](LICENSE).
