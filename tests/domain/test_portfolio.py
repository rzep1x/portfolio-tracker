from dataclasses import FrozenInstanceError
from datetime import datetime
from decimal import Decimal

import pytest

from portfolio_tracker.domain.accounts import Account, AccountInfo, Broker
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.portfolio import Portfolio
from portfolio_tracker.domain.transactions import (
    CashDirection,
    CashTransaction,
    Side,
    Trade,
)

# Portfolio __post_init__ tests


def test_portfolio_create():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    acc = Account.from_transactions(info, [])

    portfolio = Portfolio({1: acc})

    assert portfolio.accounts == {1: acc}


def test_portfolio_create_no_accounts():
    portfolio = Portfolio({})

    assert portfolio.accounts == {}


def test_portfolio_accounts_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    acc = Account.from_transactions(info, [])

    with pytest.raises(TypeError):
        Portfolio([acc])


def test_portfolio_accounts_key_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    acc = Account.from_transactions(info, [])

    with pytest.raises(TypeError):
        Portfolio({"1": acc})


def test_portfolio_accounts_value_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    with pytest.raises(TypeError):
        Portfolio({1: info})


def test_portfolio_accounts_key_does_not_match_account_id():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    acc = Account.from_transactions(info, [])

    with pytest.raises(ValueError):
        Portfolio({2: acc})


def test_portfolio_is_frozen():
    portfolio = Portfolio({})

    with pytest.raises(FrozenInstanceError):
        portfolio.accounts = {}


# Portfolio.from_transactions tests


def test_portfolio_from_transactions_empty():
    portfolio = Portfolio.from_transactions([], [])

    assert portfolio.accounts == {}


def test_portfolio_from_transactions_account_without_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    portfolio = Portfolio.from_transactions([info], [])

    assert list(portfolio.accounts) == [1]
    assert portfolio.accounts[1].info == info
    assert portfolio.accounts[1].positions == {}
    assert portfolio.accounts[1].cash_balance == Money(Decimal(0), Currency.PLN)


def test_portfolio_from_transactions_one_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    deposit = Money(Decimal(1000), Currency.USD)
    a = Money(Decimal(200), Currency.USD)
    ct = CashTransaction(date1, deposit, 1, CashDirection.DEPOSIT)
    t = Trade(date2, a, 1, "NVDA", Decimal(1), Side.BUY, a)

    portfolio = Portfolio.from_transactions([info], [ct, t])

    assert portfolio.accounts[1].cash_balance == Money(Decimal(800), Currency.USD)
    assert portfolio.accounts[1].positions["NVDA"].quantity == Decimal(1)


def test_portfolio_from_transactions_matches_account_from_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(150), Currency.USD)
    t1 = Trade(date1, a1, 1, "NVDA", Decimal(2), Side.BUY, a1)
    t2 = Trade(date2, a2, 1, "NVDA", Decimal(1), Side.SELL, a2)

    portfolio = Portfolio.from_transactions([info], [t1, t2])

    assert portfolio.accounts[1] == Account.from_transactions(info, [t1, t2])


def test_portfolio_from_transactions_two_accounts():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.USD)
    ct = CashTransaction(date, a1, 1, CashDirection.DEPOSIT)
    t = Trade(date, a2, 2, "AAPL", Decimal(2), Side.BUY, a2)

    portfolio = Portfolio.from_transactions([info1, info2], [ct, t])

    assert set(portfolio.accounts) == {1, 2}
    assert portfolio.accounts[1].cash_balance == Money(Decimal(1000), Currency.PLN)
    assert portfolio.accounts[1].positions == {}
    assert portfolio.accounts[2].cash_balance == Money(Decimal(-300), Currency.USD)
    assert portfolio.accounts[2].positions["AAPL"].quantity == Decimal(2)


def test_portfolio_from_transactions_interleaved_transactions():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a = Money(Decimal(100), Currency.USD)
    t1 = Trade(date1, a, 1, "NVDA", Decimal(1), Side.BUY, a)
    t2 = Trade(date1, a, 2, "NVDA", Decimal(1), Side.BUY, a)
    t3 = Trade(date2, a, 1, "NVDA", Decimal(1), Side.BUY, a)

    portfolio = Portfolio.from_transactions([info1, info2], [t1, t2, t3])

    assert portfolio.accounts[1].positions["NVDA"].quantity == Decimal(2)
    assert portfolio.accounts[2].positions["NVDA"].quantity == Decimal(1)


def test_portfolio_from_transactions_duplicate_account_id():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(1, "Other", Broker.XTB, Currency.PLN)

    with pytest.raises(ValueError):
        Portfolio.from_transactions([info1, info2], [])


def test_portfolio_from_transactions_transaction_for_unknown_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(date, a, 2, CashDirection.DEPOSIT)

    with pytest.raises(ValueError):
        Portfolio.from_transactions([info], [ct])


def test_portfolio_from_transactions_transaction_in_wrong_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(1000), Currency.USD)
    ct = CashTransaction(date, a, 1, CashDirection.DEPOSIT)

    with pytest.raises(ValueError):
        Portfolio.from_transactions([info], [ct])
