"""A cumulative counter supplies evidence, never an approval or a stock movement."""
from decimal import Decimal, InvalidOperation

RESOLUTION = Decimal("0.01")
MAX_HOURS = Decimal("999999999.99")


def counter(value):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or not 0 <= number <= MAX_HOURS or number != number.quantize(RESOLUTION):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid cumulative meter hours") from None
    return number


def measured_hours(baseline, latest):
    """No estimate if either reading is absent or the evidence is inconsistent."""
    if baseline is None or latest is None:
        return None
    start, end = counter(baseline), counter(latest)
    return float(end - start) if end >= start else None
