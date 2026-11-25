from datetime import datetime
from decimal import Decimal

import pytest

from src.portfolio_tracker.portfolio.money import Currency, Money
from src.portfolio_tracker.portfolio.transactions import Transaction


def test_transaction_create():
    d = datetime(2025, 11, 25, 12, 0, 0)
    amount = Money(Decimal(14.50), Currency.PLN)
    t = Transaction(d, amount)
    assert t.date == datetime(2025, 11, 25, 12, 0, 0)
    assert amount == Money(Decimal(14.50), Currency.PLN)


def test_transaction_create_negative_amount():
    with pytest.raises(ValueError):
        Transaction(-500, Currency.PLN)

