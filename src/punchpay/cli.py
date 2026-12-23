"""Command line: punches, employees and rules in; payslips as JSON out.

All punches in the file are treated as one pay period.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path

from punchpay.hours import weekly_hours
from punchpay.kernel import Employee, compute_payslip
from punchpay.punches import PunchError, pair_shifts, read_punches
from punchpay.rules import load_rules


def read_employees(path: str | Path) -> dict[str, Employee]:
    with open(path, newline="", encoding="utf-8") as handle:
        return {
            row["employee_id"].strip(): Employee(
                row["employee_id"].strip(),
                row["name"].strip(),
                Decimal(row["hourly_rate"].strip()),
            )
            for row in csv.DictReader(handle)
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="punchpay", description=__doc__)
    parser.add_argument("--punches", required=True, help="CSV: employee_id,timestamp,kind")
    parser.add_argument("--employees", required=True, help="CSV: employee_id,name,hourly_rate")
    parser.add_argument("--rules", required=True, help="JSON rule set")
    args = parser.parse_args(argv)

    rules = load_rules(args.rules)
    employees = read_employees(args.employees)
    try:
        shifts = pair_shifts(read_punches(args.punches))
    except PunchError as error:
        print(f"punch error: {error}", file=sys.stderr)
        return 1

    weeks = weekly_hours(shifts, threshold=rules.weekly_overtime_threshold)
    payslips = []
    for employee_id in sorted({w.employee_id for w in weeks}):
        if employee_id not in employees:
            print(f"unknown employee in punches: {employee_id}", file=sys.stderr)
            return 1
        own_weeks = [w for w in weeks if w.employee_id == employee_id]
        payslips.append(compute_payslip(employees[employee_id], own_weeks, rules).to_dict())

    json.dump(payslips, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
