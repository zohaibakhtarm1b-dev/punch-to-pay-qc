import json
from pathlib import Path

from punchpay.cli import main

ROOT = Path(__file__).parent.parent
ARGS = [
    "--employees", str(ROOT / "examples" / "employees.csv"),
    "--rules", str(ROOT / "data" / "demo_rules.json"),
]


def test_example_files_produce_two_payslips(capsys):
    code = main(["--punches", str(ROOT / "examples" / "punches.csv"), *ARGS])
    assert code == 0
    slips = {s["employee_id"]: s for s in json.loads(capsys.readouterr().out)}

    # E001: four 8.5 hour days and one 10.5 hour day, 44.5 hours in the week.
    assert slips["E001"]["regular_hours"] == "40"
    assert slips["E001"]["overtime_hours"] == "4.5"
    assert slips["E001"]["gross"] == "1145.38"

    # E002: two 8 hour nights and one 7 hour night across the clock change.
    assert slips["E002"]["regular_hours"] == "23"
    assert slips["E002"]["gross"] == "713.00"


def test_bad_punches_exit_with_an_error(tmp_path, capsys):
    bad = tmp_path / "punches.csv"
    bad.write_text("employee_id,timestamp,kind\nE001,2026-03-02T07:00,IN\n", encoding="utf-8")
    assert main(["--punches", str(bad), *ARGS]) == 1
    assert "has no OUT" in capsys.readouterr().err


def test_unknown_employee_exits_with_an_error(tmp_path, capsys):
    punches = tmp_path / "punches.csv"
    punches.write_text(
        "employee_id,timestamp,kind\nE999,2026-03-02T07:00,IN\nE999,2026-03-02T15:00,OUT\n",
        encoding="utf-8",
    )
    assert main(["--punches", str(punches), *ARGS]) == 1
    assert "E999" in capsys.readouterr().err
