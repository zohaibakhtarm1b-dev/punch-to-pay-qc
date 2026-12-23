"""Payroll kernel: paid hours and a rule set in, a payslip out.

Pure functions, no I/O and no web framework. Year-to-date amounts are passed
in by the caller, so the same inputs always give the same payslip.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from punchpay.hours import WeekHours
from punchpay.money import ZERO, cents
from punchpay.rules import Contribution, RuleSet


@dataclass(frozen=True)
class Employee:
    employee_id: str
    name: str
    hourly_rate: Decimal


@dataclass(frozen=True)
class Payslip:
    employee_id: str
    regular_hours: Decimal
    overtime_hours: Decimal
    gross: Decimal
    deductions: dict[str, Decimal] = field(default_factory=dict)

    @property
    def total_deductions(self) -> Decimal:
        return sum(self.deductions.values(), ZERO)

    @property
    def net(self) -> Decimal:
        return self.gross - self.total_deductions

    def to_dict(self) -> dict:
        return {
            "employee_id": self.employee_id,
            "regular_hours": str(self.regular_hours),
            "overtime_hours": str(self.overtime_hours),
            "gross": str(self.gross),
            "deductions": {code: str(amount) for code, amount in self.deductions.items()},
            "net": str(self.net),
        }


def gross_pay(employee: Employee, weeks: list[WeekHours], rules: RuleSet) -> Decimal:
    regular = sum((w.regular for w in weeks), Decimal(0))
    overtime = sum((w.overtime for w in weeks), Decimal(0))
    regular_pay = cents(regular * employee.hourly_rate)
    overtime_pay = cents(overtime * employee.hourly_rate * rules.overtime_multiplier)
    return regular_pay + overtime_pay


def contribution_amount(
    contribution: Contribution, earnings: Decimal, paid_year_to_date: Decimal
) -> Decimal:
    """Amount due this period, never taking the year past the annual maximum."""
    due = cents(earnings * contribution.rate)
    room = max(contribution.annual_max - paid_year_to_date, ZERO)
    return min(due, room)


def compute_payslip(
    employee: Employee,
    weeks: list[WeekHours],
    rules: RuleSet,
    year_to_date: dict[str, Decimal] | None = None,
) -> Payslip:
    """Build one payslip from an employee's weeks in a pay period.

    `year_to_date` maps a contribution code to the amount already deducted
    this year, before this period.
    """
    year_to_date = year_to_date or {}
    foreign = [w.employee_id for w in weeks if w.employee_id != employee.employee_id]
    if foreign:
        raise ValueError(f"weeks for {foreign[0]} passed to payslip of {employee.employee_id}")

    gross = gross_pay(employee, weeks, rules)
    deductions = {
        c.code: contribution_amount(c, gross, year_to_date.get(c.code, ZERO))
        for c in rules.contributions
    }
    return Payslip(
        employee_id=employee.employee_id,
        regular_hours=sum((w.regular for w in weeks), Decimal(0)),
        overtime_hours=sum((w.overtime for w in weeks), Decimal(0)),
        gross=gross,
        deductions=deductions,
    )
