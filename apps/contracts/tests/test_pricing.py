from datetime import date
from decimal import Decimal

import pytest

from apps.contracts.pricing import billable_months, total_contract_value


@pytest.mark.parametrize(
    "start,end,expected",
    [
        (date(2026, 1, 1), date(2026, 1, 1), 1),  # single day -> rounds up to 1
        (date(2026, 1, 1), date(2026, 1, 31), 1),  # exactly one calendar month
        (date(2026, 1, 15), date(2026, 2, 14), 1),  # exactly one month, mid-month
        (date(2026, 1, 15), date(2026, 2, 15), 2),  # one month + 1 day
        (date(2026, 1, 1), date(2026, 2, 10), 2),  # partial second month
        (date(2026, 1, 1), date(2026, 12, 31), 12),  # exactly one year
        (date(2026, 1, 1), date(2027, 1, 1), 13),  # one year + 1 day
        (date(2026, 12, 1), date(2027, 5, 15), 6),  # spans a year boundary
        (date(2028, 2, 1), date(2028, 2, 29), 1),  # leap-year February
        (date(2026, 1, 31), date(2026, 2, 27), 1),  # short month, under a month
    ],
)
def test_billable_months_rounds_partial_months_up(start, end, expected):
    assert billable_months(start, end) == expected


def test_billable_months_rejects_inverted_dates():
    with pytest.raises(ValueError):
        billable_months(date(2026, 2, 1), date(2026, 1, 1))


@pytest.mark.parametrize(
    "rent,start,end,expected",
    [
        (Decimal("1500.00"), date(2026, 1, 1), date(2026, 12, 31), Decimal("18000.00")),
        (Decimal("1500.00"), date(2026, 1, 1), date(2026, 2, 10), Decimal("3000.00")),
        (Decimal("999.99"), date(2026, 3, 1), date(2026, 5, 31), Decimal("2999.97")),
    ],
)
def test_total_contract_value(rent, start, end, expected):
    assert total_contract_value(rent, start, end) == expected
