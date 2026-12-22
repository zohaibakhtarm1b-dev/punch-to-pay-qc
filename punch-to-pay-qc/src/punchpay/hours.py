"""Weekly paid hours and the overtime split.

A shift belongs to the work week in which it starts. Hours beyond the weekly
threshold (40 in Quebec's standard work week) are overtime.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from punchpay.punches import Shift

SUNDAY = 6  # datetime.weekday(): Monday is 0, Sunday is 6
STANDARD_WEEK = Decimal("40")


@dataclass(frozen=True)
class WeekHours:
    employee_id: str
    week_start: date
    regular: Decimal
    overtime: Decimal

    @property
    def total(self) -> Decimal:
        return self.regular + self.overtime


def week_start(day: date, week_starts_on: int = SUNDAY) -> date:
    """First day of the work week that contains `day`."""
    return day - timedelta(days=(day.weekday() - week_starts_on) % 7)


def weekly_hours(
    shifts: list[Shift],
    threshold: Decimal = STANDARD_WEEK,
    week_starts_on: int = SUNDAY,
) -> list[WeekHours]:
    totals: dict[tuple[str, date], Decimal] = defaultdict(Decimal)
    for shift in shifts:
        key = (shift.employee_id, week_start(shift.start.date(), week_starts_on))
        totals[key] += shift.hours

    weeks = []
    for (employee_id, start), total in sorted(totals.items()):
        regular = min(total, threshold)
        weeks.append(WeekHours(employee_id, start, regular, total - regular))
    return weeks
