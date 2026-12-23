from datetime import datetime
from decimal import Decimal

import pytest

from punchpay.punches import IN, OUT, PLANT_TZ, Punch, PunchError, pair_shifts


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=PLANT_TZ)


def test_day_shift_pairs_into_one_shift():
    shifts = pair_shifts(
        [Punch("E1", at("2026-03-02T07:00"), IN), Punch("E1", at("2026-03-02T15:30"), OUT)]
    )
    assert len(shifts) == 1
    assert shifts[0].hours == Decimal("8.5")


def test_night_shift_crosses_midnight():
    shifts = pair_shifts(
        [Punch("E1", at("2026-03-02T22:00"), IN), Punch("E1", at("2026-03-03T06:00"), OUT)]
    )
    assert shifts[0].hours == Decimal("8")


def test_spring_forward_night_is_seven_real_hours():
    # Clocks jump from 02:00 to 03:00 on 2026-03-08, so 22:00 to 06:00 is 7 hours.
    shifts = pair_shifts(
        [Punch("E1", at("2026-03-07T22:00"), IN), Punch("E1", at("2026-03-08T06:00"), OUT)]
    )
    assert shifts[0].hours == Decimal("7")


def test_fall_back_night_is_nine_real_hours():
    # Clocks fall from 02:00 back to 01:00 on 2026-11-01.
    shifts = pair_shifts(
        [Punch("E1", at("2026-10-31T22:00"), IN), Punch("E1", at("2026-11-01T06:00"), OUT)]
    )
    assert shifts[0].hours == Decimal("9")


def test_punch_order_in_the_file_does_not_matter():
    shifts = pair_shifts(
        [Punch("E1", at("2026-03-02T15:00"), OUT), Punch("E1", at("2026-03-02T07:00"), IN)]
    )
    assert shifts[0].hours == Decimal("8")


def test_missing_out_is_rejected():
    with pytest.raises(PunchError, match="has no OUT"):
        pair_shifts([Punch("E1", at("2026-03-02T07:00"), IN)])


def test_double_in_is_rejected():
    with pytest.raises(PunchError, match="two IN"):
        pair_shifts(
            [Punch("E1", at("2026-03-02T07:00"), IN), Punch("E1", at("2026-03-02T07:01"), IN)]
        )


def test_out_without_in_is_rejected():
    with pytest.raises(PunchError, match="has no IN"):
        pair_shifts([Punch("E1", at("2026-03-02T15:00"), OUT)])


def test_open_shift_of_one_employee_is_not_closed_by_another():
    with pytest.raises(PunchError, match="E1.*has no OUT"):
        pair_shifts(
            [Punch("E1", at("2026-03-02T07:00"), IN), Punch("E2", at("2026-03-02T15:00"), OUT)]
        )


def test_naive_timestamp_is_rejected():
    with pytest.raises(PunchError, match="no time zone"):
        Punch("E1", datetime(2026, 3, 2, 7, 0), IN)
