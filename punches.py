"""Time-clock punches and their pairing into shifts.

This first version is strict: punches must alternate IN, OUT per employee.
Missing and duplicate punches raise PunchError instead of being repaired.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

PLANT_TZ = ZoneInfo("America/Toronto")  # Quebec plants observe Eastern time
IN = "IN"
OUT = "OUT"
SECONDS_PER_HOUR = Decimal(3600)


class PunchError(ValueError):
    """A punch stream that cannot be turned into shifts."""


@dataclass(frozen=True)
class Punch:
    employee_id: str
    at: datetime
    kind: str

    def __post_init__(self) -> None:
        if self.at.tzinfo is None:
            raise PunchError(f"punch for {self.employee_id} has no time zone: {self.at}")
        if self.kind not in (IN, OUT):
            raise PunchError(f"unknown punch kind {self.kind!r} for {self.employee_id}")


@dataclass(frozen=True)
class Shift:
    employee_id: str
    start: datetime
    end: datetime

    @property
    def hours(self) -> Decimal:
        """Elapsed hours actually worked.

        Both ends are converted to UTC first. Subtracting two datetimes that
        share a tzinfo compares wall-clock time, which is wrong by an hour on
        the nights the clocks change.
        """
        elapsed = self.end.astimezone(timezone.utc) - self.start.astimezone(timezone.utc)
        return Decimal(int(elapsed.total_seconds())) / SECONDS_PER_HOUR


def read_punches(path: str | Path, tz: ZoneInfo = PLANT_TZ) -> list[Punch]:
    """Read punches from a CSV with columns employee_id, timestamp, kind.

    Timestamps are local plant time in ISO format, for example 2026-03-02T07:00.
    """
    punches: list[Punch] = []
    with open(path, newline="", encoding="utf-8") as handle:
        for line_number, row in enumerate(csv.DictReader(handle), start=2):
            try:
                local = datetime.fromisoformat(row["timestamp"].strip())
            except (KeyError, ValueError) as exc:
                raise PunchError(f"{path}:{line_number}: bad timestamp") from exc
            if local.tzinfo is None:
                local = local.replace(tzinfo=tz)
            punches.append(
                Punch(row["employee_id"].strip(), local, row["kind"].strip().upper())
            )
    return punches


def pair_shifts(punches: list[Punch]) -> list[Shift]:
    """Pair each IN with the next OUT of the same employee."""
    ordered = sorted(punches, key=lambda p: (p.employee_id, p.at.astimezone(timezone.utc)))
    shifts: list[Shift] = []
    open_punch: Punch | None = None

    for punch in ordered:
        if open_punch is not None and punch.employee_id != open_punch.employee_id:
            raise PunchError(f"{open_punch.employee_id}: IN at {open_punch.at} has no OUT")

        if punch.kind == IN:
            if open_punch is not None:
                raise PunchError(f"{punch.employee_id}: two IN punches in a row at {punch.at}")
            open_punch = punch
        else:
            if open_punch is None:
                raise PunchError(f"{punch.employee_id}: OUT at {punch.at} has no IN")
            if punch.at <= open_punch.at:
                raise PunchError(f"{punch.employee_id}: OUT at {punch.at} is not after its IN")
            shifts.append(Shift(punch.employee_id, open_punch.at, punch.at))
            open_punch = None

    if open_punch is not None:
        raise PunchError(f"{open_punch.employee_id}: IN at {open_punch.at} has no OUT")
    return shifts
