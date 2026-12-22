from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from punchpay.hours import WeekHours
from punchpay.kernel import Employee, compute_payslip, contribution_amount, gross_pay
from punchpay.money import cents
from punchpay.rules import Contribution, load_rules

RULES = load_rules(Path(__file__).parent.parent / "data" / "demo_rules.json")
WORKER = Employee("E1", "Sample Worker", Decimal("24.50"))


def week(regular: str, overtime: str = "0", employee_id: str = "E1") -> WeekHours:
    return WeekHours(employee_id, date(2026, 3, 1), Decimal(regular), Decimal(overtime))


def test_cents_rounds_half_up():
    assert cents("1.005") == Decimal("1.01")
    assert cents("1.004") == Decimal("1.00")


def test_cents_refuses_floats():
    with pytest.raises(TypeError):
        cents(1.005)


def test_rules_load_as_decimals():
    assert RULES.overtime_multiplier == Decimal("1.5")
    assert all(isinstance(c.rate, Decimal) for c in RULES.contributions)


def test_gross_pays_overtime_at_time_and_a_half():
    # 40 x 24.50 = 980.00 and 4.5 x 24.50 x 1.5 = 165.375, rounded to 165.38
    assert gross_pay(WORKER, [week("40", "4.5")], RULES) == Decimal("1145.38")


def test_payslip_net_is_gross_minus_deductions():
    slip = compute_payslip(WORKER, [week("40")], RULES)
    assert slip.gross == Decimal("980.00")
    assert slip.deductions == {
        "DEMO_PENSION": Decimal("49.00"),
        "DEMO_INSURANCE": Decimal("9.80"),
    }
    assert slip.net == Decimal("921.20")


def test_contribution_stops_at_the_annual_maximum():
    pension = Contribution("P", Decimal("0.05"), Decimal("4000.00"))
    assert contribution_amount(pension, Decimal("980.00"), Decimal("3990.00")) == Decimal("10.00")
    assert contribution_amount(pension, Decimal("980.00"), Decimal("4000.00")) == Decimal("0.00")


def test_year_to_date_is_applied_per_contribution():
    slip = compute_payslip(WORKER, [week("40")], RULES, {"DEMO_PENSION": Decimal("3990.00")})
    assert slip.deductions["DEMO_PENSION"] == Decimal("10.00")
    assert slip.deductions["DEMO_INSURANCE"] == Decimal("9.80")


def test_payslip_refuses_another_employees_weeks():
    with pytest.raises(ValueError, match="E2"):
        compute_payslip(WORKER, [week("40", employee_id="E2")], RULES)
