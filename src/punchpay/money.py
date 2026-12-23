"""Money helpers. All amounts are Decimal; floats never touch pay."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def cents(amount: Decimal | int | str) -> Decimal:
    """Round to the cent, half up."""
    if isinstance(amount, float):
        raise TypeError("floats are not accepted for money; pass Decimal, int or str")
    return Decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)
