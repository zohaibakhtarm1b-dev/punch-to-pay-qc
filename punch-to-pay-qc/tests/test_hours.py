from datetime import date, datetime
from decimal import Decimal

from punchpay.hours import week_start, weekly_hours
from punchpay.punches import PLANT_TZ, Shift


def shift(employee_id: str, start: str, end: str) -> Shift:
    return Shift(
        employee_id,
        datetime.fromisoformat(start).replace(tzinfo=PLANT_TZ),
        datetime.fromisoformat(end).replace(tzinfo=PLANT_TZ),
    )


def test_week_starts_on_sunday_by_default():
    assert week_start(date(2026, 3, 4)) == date(2026, 3, 1)  # Wednesday
    assert week_start(date(2026, 3, 1)) == date(2026, 3, 1)  # Sunday itself
    assert week_start(date(2026, 3, 7)) == date(2026, 3, 1)  # Saturday


def test_week_start_can_be_monday():
    assert week_start(date(2026, 3, 1), week_starts_on=0) == date(2026, 2, 23)


def test_hours_past_forty_are_overtime():
    shifts = [shift("E1", f"2026-03-0{d}T07:00", f"2026-03-0{d}T16:00") for d in range(2, 7)]
    (week,) = weekly_hours(shifts)
    assert week.regular == Decimal("40")
    assert week.overtime == Decimal("5")


def test_exactly_forty_hours_has_no_overtime():
    shifts = [shift("E1", f"2026-03-0{d}T07:00", f"2026-03-0{d}T15:00") for d in range(2, 7)]
    (week,) = weekly_hours(shifts)
    assert week.regular == Decimal("40")
    assert week.overtime == Decimal("0")


def test_overtime_is_counted_per_week_not_per_period():
    # 36 hours in each of two weeks: 72 in the period, but no overtime.
    week_one = [shift("E1", f"2026-03-0{d}T07:00", f"2026-03-0{d}T16:00") for d in range(2, 6)]
    week_two = [shift("E1", f"2026-03-{d:02d}T07:00", f"2026-03-{d:02d}T16:00") for d in range(9, 13)]
    weeks = weekly_hours(week_one + week_two)
    assert [w.week_start for w in weeks] == [date(2026, 3, 1), date(2026, 3, 8)]
    assert all(w.overtime == 0 for w in weeks)


def test_shift_belongs_to_the_week_it_starts_in():
    (week,) = weekly_hours([shift("E1", "2026-03-07T22:00", "2026-03-08T06:00")])
    assert week.week_start == date(2026, 3, 1)


def test_employees_are_kept_apart():
    weeks = weekly_hours(
        [
            shift("E1", "2026-03-02T07:00", "2026-03-02T15:00"),
            shift("E2", "2026-03-02T07:00", "2026-03-02T11:00"),
        ]
    )
    assert {(w.employee_id, w.total) for w in weeks} == {("E1", Decimal("8")), ("E2", Decimal("4"))}
