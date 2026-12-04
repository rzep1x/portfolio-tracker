from dataclasses import FrozenInstanceError
from datetime import datetime
from decimal import Decimal

import pytest

from portfolio_tracker.portfolio.money import Currency, Money
from portfolio_tracker.portfolio.transactions import (
    CashDirection,
    CashTransaction,
    Side,
    Trade,
    Transaction,
)


def test_transaction_create():
    m = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = Transaction(date, m, acc_id)

    assert t.amount == m
    assert t.date == date
    assert t.account_id == 1


def test_transaction_create_invalid_money():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    with pytest.raises(TypeError):
        Transaction(date, 15.15, acc_id)

    with pytest.raises(TypeError):
        Transaction(date, Decimal("15.15"), acc_id)


def test_transaction_amount_is_negative():
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal("-15.15"), Currency.PLN)
    acc_id = 1

    with pytest.raises(ValueError):
        Transaction(date, a, acc_id)


def test_transaction_amount_is_zero():
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(0), Currency.PLN)
    acc_id = 1

    with pytest.raises(ValueError):
        Transaction(date, a, acc_id)


def test_transaction_amount_is_nan():
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal("NaN"), Currency.PLN)
    acc_id = 1

    with pytest.raises(ValueError):
        Transaction(date, a, acc_id)


def test_transaction_amount_is_infinity():
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal("Infinity"), Currency.PLN)
    acc_id = 1

    with pytest.raises(ValueError):
        Transaction(date, a, acc_id)


def test_transaction_create_invalid_date():
    acc_id = 1
    with pytest.raises(TypeError):
        Transaction("2025-13-24", Money(Decimal("15.15"), Currency.PLN), acc_id)


def test_transaction_account_id_wrong_type():
    a = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)

    with pytest.raises(TypeError):
        Transaction(date, a, "1")

    with pytest.raises(TypeError):
        Transaction(date, a, 1.0)

    with pytest.raises(TypeError):
        Transaction(date, a, None)


def test_transaction_account_id_is_true():
    a = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = True

    with pytest.raises(TypeError):
        Transaction(date, a, acc_id)


def test_transaction_account_id_is_false():
    a = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = False

    with pytest.raises(TypeError):
        Transaction(date, a, acc_id)


def test_transaction_account_id_is_zero():
    a = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 0

    with pytest.raises(ValueError):
        Transaction(date, a, acc_id)


def test_transaction_account_id_is_negative():
    a = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = -1

    with pytest.raises(ValueError):
        Transaction(date, a, acc_id)


def test_transaction_is_frozen():
    a = Money(Decimal("15.15"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = Transaction(date, a, acc_id)

    with pytest.raises(FrozenInstanceError):
        t.amount = Money(Decimal(20), Currency.PLN)

    with pytest.raises(FrozenInstanceError):
        t.account_id = 2


# Trade tests


def test_trade_create():
    a = Money(Decimal("380.24"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(2)
    s = Side.BUY
    t = Trade(date, a, acc_id, ticker, q, s)

    assert t.date == date
    assert t.amount == a
    assert t.account_id == 1
    assert t.ticker == "NVDA"
    assert t.quantity == q
    assert t.side == Side.BUY
    assert t.price_per_share == Money(Decimal("190.12"), Currency.USD)


def test_trade_create_invalid_account_id():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY

    with pytest.raises(TypeError):
        Trade(date, a, "1", ticker, q, s)

    with pytest.raises(ValueError):
        Trade(date, a, 0, ticker, q, s)


def test_trade_create_empty_ticker():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = ""
    q = Decimal("0.4762")
    s = Side.BUY
    with pytest.raises(ValueError):
        Trade(date, a, acc_id, ticker, q, s)


def test_trade_create_wrong_side_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = "BUY"
    with pytest.raises(TypeError):
        Trade(date, a, acc_id, ticker, q, s)


def test_trade_quantity_wrong_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = 0.4762
    s = Side.BUY
    with pytest.raises(TypeError):
        Trade(date, a, acc_id, ticker, q, s)


def test_trade_create_negative_quantity():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("-0.4762")
    s = Side.BUY

    with pytest.raises(ValueError):
        Trade(date, a, acc_id, ticker, q, s)


def test_trade_create_quantity_zero():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(0)
    s = Side.BUY

    with pytest.raises(ValueError):
        Trade(date, a, acc_id, ticker, q, s)


def test_trade_create_quantity_nan():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("NaN")
    s = Side.BUY

    with pytest.raises(ValueError):
        Trade(date, a, acc_id, ticker, q, s)


def test_trade_create_quantity_infinity():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("Infinity")
    s = Side.BUY

    with pytest.raises(ValueError):
        Trade(date, a, acc_id, ticker, q, s)


def test_trade_ticker_is_upper():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "nvda"
    q = Decimal("0.4762")
    s = Side.BUY
    t = Trade(date, a, acc_id, ticker, q, s)

    assert t.ticker == "NVDA"


def test_trade_is_frozen():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    t = Trade(date, a, acc_id, ticker, q, s)

    with pytest.raises(FrozenInstanceError):
        t.ticker = "AAPL"


# CashTransaction tests


def test_cash_transaction_create():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashDirection.DEPOSIT

    ct = CashTransaction(date, a, acc_id, t)

    assert ct.amount == a
    assert ct.account_id == 1
    assert ct.type == CashDirection.DEPOSIT
    assert ct.date == datetime(2025, 11, 25, 12, 0)


def test_cash_transaction_create_invalid_account_id():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    t = CashDirection.DEPOSIT

    with pytest.raises(TypeError):
        CashTransaction(date, a, "1", t)

    with pytest.raises(ValueError):
        CashTransaction(date, a, 0, t)


def test_cash_transaction_invalid_type():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = "DEPOSIT"
    with pytest.raises(TypeError):
        CashTransaction(date, a, acc_id, t)


def test_cash_transaction_create_invalid_money_type():
    a = 190.12
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashDirection.DEPOSIT

    with pytest.raises(TypeError):
        CashTransaction(date, a, acc_id, t)


def test_cash_transaction_is_frozen():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashDirection.DEPOSIT
    ct = CashTransaction(date, a, acc_id, t)

    with pytest.raises(FrozenInstanceError):
        ct.type = CashDirection.WITHDRAW
