from linelist_check.checks import Issue, read_rows, validate
from linelist_check.cli import main

HEADER = "line_no,service,size_in,spec,design_pressure,design_temp\n"


def rows(*lines):
    return [dict(zip(["line_no", "service", "size_in", "spec", "design_pressure", "design_temp"], l.split(","))) for l in lines]


def test_clean_list():
    assert validate(rows('6"-P-1001-A1A,Process,6,A1A,10,120')) == []


def test_duplicate_line_numbers_case_insensitive():
    issues = validate(rows('6"-P-1001-A1A,P,6,A1A,10,120', '6"-p-1001-a1a,P,6,A1A,10,120'))
    assert any("duplicate of row 1" in i.message for i in issues)


def test_bad_line_number_format():
    issues = validate(rows("BADLINE,P,6,A1A,10,120"))
    assert any(i.column == "line_no" for i in issues)


def test_empty_required_value():
    issues = validate(rows('6"-P-1001-A1A,,6,A1A,10,120'))
    assert Issue(1, "service", "empty") in issues


def test_non_numeric_and_out_of_range():
    issues = validate(rows('6"-P-1001-A1A,P,six,A1A,10,120', '8"-P-1002-A1A,P,8,A1A,5000,120'))
    msgs = [i.message for i in issues]
    assert any("not a number" in m for m in msgs)
    assert any("outside" in m for m in msgs)


def test_allowed_values():
    issues = validate(rows('6"-P-1001-A1A,P,6,ZZZ,10,120'), allowed={"spec": ["A1A", "B2B"]})
    assert any(i.column == "spec" for i in issues)


def test_missing_column_reported_once_per_column():
    issues = validate([{"line_no": "x"}])
    assert {i.column for i in issues} >= {"service", "spec"}


def test_no_rows():
    assert validate([])[0].message == "no data rows"


def test_read_rows_normalises_headers(tmp_path):
    f = tmp_path / "l.csv"
    f.write_text(" Line_No ,Service,SIZE_IN,Spec,Design_Pressure,Design_Temp\nX,P,1,A,1,1\n")
    assert read_rows(f)[0]["line_no"] == "X"


def test_cli_ok_and_fail(tmp_path, capsys):
    good = tmp_path / "good.csv"
    good.write_text(HEADER + '6"-P-1001-A1A,Process,6,A1A,10,120\n')
    assert main([str(good)]) == 0
    bad = tmp_path / "bad.csv"
    bad.write_text(HEADER + 'oops,Process,6,A1A,10,120\n')
    assert main([str(bad)]) == 1
    assert "issue(s) found" in capsys.readouterr().out
    assert main([str(tmp_path / "none.csv")]) == 2
