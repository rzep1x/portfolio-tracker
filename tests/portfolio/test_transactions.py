from datetime import datetime
from decimal import Decimal

import pytest

from portfolio_tracker.portfolio.money import Currency, Money
from portfolio_tracker.portfolio.transactions import Transaction


def test_transaction_create():
    m = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(25, 11, 2025, 12, 0)
    t = Transaction(date, m)

    assert t.amount == m
    assert t.date == date


def test_transaction_create_invalid_money():
    date = datetime(25, 11, 2025, 12, 0)
    with pytest.raises(ValueError):
        Transaction(date, Money(15.15, Currency.PLN))
    
    with pytest.raises(TypeError):
        Transaction(date, Money(Decimal("15.15"), "PLN"))