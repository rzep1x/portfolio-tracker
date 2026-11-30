from datetime import datetime
from decimal import Decimal

import pytest

from portfolio_tracker.portfolio.money import Currency, Money
from portfolio_tracker.portfolio.transactions import Side, Trade, Transaction


def test_transaction_create():
    m = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    t = Transaction(date, m)

    assert t.amount == m
    assert t.date == date


def test_transaction_create_invalid_money():
    date = datetime(2025, 11, 25, 12, 0)
    with pytest.raises(TypeError):
        Transaction(date, Money(15.15, Currency.PLN))
    
    with pytest.raises(TypeError):
        Transaction(date, Money(Decimal("15.15"), "PLN"))


def test_transaction_create_invalid_date():
    with pytest.raises(TypeError):
        Transaction("2025-13-24", Money(Decimal("15.15"), Currency.PLN))


def test_trade_create():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    price = Money(Decimal("190.12"), Currency.USD)
    t = Trade(date, a, ticker, q, s, price)

    assert t.date == date
    assert t.amount == a
    assert t.ticker == "NVDA"
    assert t.quantity == q
    assert t.side == Side.BUY
    assert t.price == price


def test_trade_create_empty_ticker():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    ticker = ""
    q = Decimal("0.4762")
    s = Side.BUY
    price = Money(Decimal("190.12"), Currency.USD)
    with pytest.raises(ValueError):
        Trade(date, a, ticker, q, s, price)


def test_trade_create_wrong_side_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = "BUY"
    price = Money(Decimal("190.12"), Currency.USD)
    with pytest.raises(TypeError):
        Trade(date, a, ticker, q, s, price)


def test_trade_quantity_wrong_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    ticker = "NVDA"
    q = 0.4762
    s = Side.BUY
    price = Money(Decimal("190.12"), Currency.USD)
    with pytest.raises(TypeError):
        Trade(date, a, ticker, q, s, price)


def test_trade_price_wrong_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    price = 193.56
    with pytest.raises(TypeError):
        Trade(date, a, ticker, q, s, price)


def test_trade_ticker_is_upper():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    ticker = "nvda"
    q = Decimal("0.4762")
    s = Side.BUY
    price = Money(Decimal("190.12"), Currency.USD)
    t = Trade(date, a, ticker, q, s, price)

    assert t.ticker == "NVDA"

