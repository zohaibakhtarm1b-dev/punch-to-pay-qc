"""Pay rules, loaded from a versioned JSON file instead of being hard-coded.

The rule file shipped in data/ holds DEMO values only. Statutory rates and
formulas are not in this repository yet.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True)
class Contribution:
    """A flat-rate employee deduction with an annual maximum."""

    code: str
    rate: Decimal
    annual_max: Decimal


@dataclass(frozen=True)
class RuleSet:
    name: str
    year: int
    weekly_overtime_threshold: Decimal
    overtime_multiplier: Decimal
    contributions: tuple[Contribution, ...]


def load_rules(path: str | Path) -> RuleSet:
    # parse_float=Decimal keeps rates exact; a float here would leak into pay.
    raw = json.loads(Path(path).read_text(encoding="utf-8"), parse_float=Decimal)
    return RuleSet(
        name=raw["name"],
        year=int(raw["year"]),
        weekly_overtime_threshold=Decimal(raw["weekly_overtime_threshold"]),
        overtime_multiplier=Decimal(raw["overtime_multiplier"]),
        contributions=tuple(
            Contribution(c["code"], Decimal(c["rate"]), Decimal(c["annual_max"]))
            for c in raw["contributions"]
        ),
    )
