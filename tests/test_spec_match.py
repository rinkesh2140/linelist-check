from linelist_check.checks import validate
from linelist_check.cli import main

HEADER = "line_no,service,size_in,spec,design_pressure,design_temp\n"


def rows(*lines):
    cols = ["line_no", "service", "size_in", "spec", "design_pressure", "design_temp"]
    return [dict(zip(cols, l.split(","))) for l in lines]


def test_matching_spec_is_clean():
    assert validate(rows('6"-P-1001-A1A,P,6,A1A,10,120')) == []


def test_spec_mismatch_is_reported():
    issues = validate(rows('6"-P-1001-A1A,P,6,B2B,10,120'))
    assert [i.column for i in issues] == ["spec"]
    assert "does not match the spec 'A1A'" in issues[0].message


def test_spec_compare_ignores_case():
    assert validate(rows('6"-P-1001-a1a,P,6,A1A,10,120'), line_pattern=r'^.+$') == []


def test_line_number_without_trailing_spec_is_not_compared():
    issues = validate(rows("P-1005,P,8,A1A,10,120"), line_pattern=r"^P-\d{4}$")
    assert issues == []


def test_cli_reports_spec_mismatch(tmp_path, capsys):
    f = tmp_path / "lines.csv"
    f.write_text(HEADER + '6"-P-1001-A1A,P,6,B2B,10,120\n')
    assert main([str(f)]) == 1
    assert "[spec]" in capsys.readouterr().out
