import csv

from linelist_check.cli import main

HEADER = "line_no,service,size_in,spec,design_pressure,design_temp\n"


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh))


def test_report_lists_issues(tmp_path):
    src = tmp_path / "lines.csv"
    src.write_text(HEADER + 'oops,Process,6,A1A,10,120\n')
    report = tmp_path / "issues.csv"
    assert main([str(src), "--report-csv", str(report)]) == 1
    rows = _read(report)
    assert rows[0] == ["row", "column", "message"]
    assert any(r[1] == "line_no" and "does not match" in r[2] for r in rows[1:])


def test_report_header_only_when_clean(tmp_path):
    src = tmp_path / "lines.csv"
    src.write_text(HEADER + '6"-P-1001-A1A,Process,6,A1A,10,120\n')
    report = tmp_path / "issues.csv"
    assert main([str(src), "--report-csv", str(report)]) == 0
    assert _read(report) == [["row", "column", "message"]]


def test_report_refuses_to_overwrite_input(tmp_path, capsys):
    src = tmp_path / "lines.csv"
    original = HEADER + '6"-P-1001-A1A,Process,6,A1A,10,120\n'
    src.write_text(original)
    assert main([str(src), "--report-csv", str(src)]) == 2
    assert src.read_text() == original
    assert "must not be the line list file" in capsys.readouterr().err
