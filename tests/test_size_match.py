from linelist_check.checks import validate
from linelist_check.cli import main

HEADER = "line_no,service,size_in,spec,design_pressure,design_temp\n"


def rows(*lines):
    cols = ["line_no", "service", "size_in", "spec", "design_pressure", "design_temp"]
    return [dict(zip(cols, l.split(","))) for l in lines]


def test_matching_size_is_clean():
    assert validate(rows('6"-P-1001-A1A,P,6,A1A,10,120')) == []


def test_size_mismatch_is_reported():
    issues = validate(rows('6"-P-1001-A1A,P,8,A1A,10,120'))
    assert [i.column for i in issues] == ["size_in"]
    assert "does not match the size" in issues[0].message


def test_fractional_sizes_match():
    pattern = r'^(\d+-)?\d+(/\d+)?(\.\d+)?"?-[A-Z]-\d{4}-[A-Z0-9]{3}$'
    issues = validate(rows('1-1/2"-P-1003-A1A,P,1.5,A1A,10,120', '3/4"-P-1004-A1A,P,0.75,A1A,10,120'), line_pattern=pattern)
    assert issues == []
    bad = validate(rows('1-1/2"-P-1003-A1A,P,2,A1A,10,120'), line_pattern=pattern)
    assert [i.column for i in bad] == ['size_in']


def test_line_number_without_leading_size_is_not_compared():
    issues = validate(rows('P-1005-A1A,P,8,A1A,10,120'), line_pattern=r"^P-\d{4}-[A-Z0-9]{3}$")
    assert issues == []


def test_cli_reports_mismatch(tmp_path, capsys):
    f = tmp_path / "lines.csv"
    f.write_text(HEADER + '6"-P-1001-A1A,P,8,A1A,10,120\n')
    assert main([str(f)]) == 1
    assert "[size_in]" in capsys.readouterr().out
