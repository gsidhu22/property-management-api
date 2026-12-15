"""Pure pricing rules for contracts (no database access)."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from dateutil.relativedelta import relativedelta

CENTS = Decimal("0.01")


def billable_months(start_date: date, end_date: date) -> int:
    """Number of months billed for a contract, rounding any partial month up.

    ``end_date`` is inclusive (the tenant's last day), so a contract running
    2026-01-01 -> 2026-12-31 is exactly 12 months, and 2026-01-15 -> 2026-02-14
    is exactly 1 month. Any leftover days count as a full month:

    * 2026-01-01 -> 2026-01-01  -> 1 month
    * 2026-01-01 -> 2026-02-10  -> 2 months
    """
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date.")
    delta = relativedelta(end_date + timedelta(days=1), start_date)
    months = delta.years * 12 + delta.months
    if delta.days:
        months += 1
    return months


def total_contract_value(monthly_rent: Decimal, start_date: date, end_date: date) -> Decimal:
    """Total value = monthly rent x billable months, rounded to cents."""
    months = billable_months(start_date, end_date)
    return (Decimal(monthly_rent) * months).quantize(CENTS, rounding=ROUND_HALF_UP)
