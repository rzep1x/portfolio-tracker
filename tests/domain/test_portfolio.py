from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from portfolio_tracker.domain.accounts import Account, AccountInfo, Broker
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.portfolio import Portfolio
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    DividendTransaction,
    DividendTransactionType,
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
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    deposit = Money(Decimal(1000), Currency.USD)
    a = Money(Decimal(200), Currency.USD)
    ct = CashTransaction(
        date=date1, account_id=1, amount=deposit, type=CashTransactionType.DEPOSIT
    )
    t = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    portfolio = Portfolio.from_transactions([info], [ct, t])

    assert portfolio.accounts[1].cash_balance == Money(Decimal(800), Currency.USD)
    assert portfolio.accounts[1].positions["NVDA"].quantity == Decimal(1)


def test_portfolio_from_transactions_matches_account_from_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(150), Currency.USD)
    t1 = Trade(
        date=date1,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    portfolio = Portfolio.from_transactions([info], [t1, t2])

    assert portfolio.accounts[1] == Account.from_transactions(info, [t1, t2])


def test_portfolio_from_transactions_two_accounts():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    t = Trade(
        date=date,
        account_id=2,
        ticker="AAPL",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct, t])

    assert set(portfolio.accounts) == {1, 2}
    assert portfolio.accounts[1].cash_balance == Money(Decimal(1000), Currency.PLN)
    assert portfolio.accounts[1].positions == {}
    assert portfolio.accounts[2].cash_balance == Money(Decimal(-300), Currency.USD)
    assert portfolio.accounts[2].positions["AAPL"].quantity == Decimal(2)


def test_portfolio_from_transactions_interleaved_transactions():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    t1 = Trade(
        date=date1,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )
    t2 = Trade(
        date=date1,
        account_id=2,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )
    t3 = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [t1, t2, t3])

    assert portfolio.accounts[1].positions["NVDA"].quantity == Decimal(2)
    assert portfolio.accounts[2].positions["NVDA"].quantity == Decimal(1)


def test_portfolio_from_transactions_duplicate_account_id():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(1, "Other", Broker.XTB, Currency.PLN)

    with pytest.raises(ValueError):
        Portfolio.from_transactions([info1, info2], [])


def test_portfolio_from_transactions_info_wrong_type():
    with pytest.raises(TypeError):
        Portfolio.from_transactions(["x"], [])


def test_portfolio_from_transactions_info_is_none():
    with pytest.raises(TypeError):
        Portfolio.from_transactions([None], [])


def test_portfolio_from_transactions_info_is_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    acc = Account.from_transactions(info, [])

    with pytest.raises(TypeError):
        Portfolio.from_transactions([acc], [])


def test_portfolio_from_transactions_one_info_wrong_type_among_valid():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    with pytest.raises(TypeError):
        Portfolio.from_transactions([info, "x"], [])


def test_portfolio_from_transactions_transaction_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    with pytest.raises(TypeError):
        Portfolio.from_transactions([info], ["x"])


def test_portfolio_from_transactions_transaction_is_none():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    with pytest.raises(TypeError):
        Portfolio.from_transactions([info], [None])


def test_portfolio_from_transactions_one_transaction_wrong_type_among_valid():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    with pytest.raises(TypeError):
        Portfolio.from_transactions([info], [ct, "x"])


def test_portfolio_from_transactions_transaction_for_unknown_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=2, amount=a, type=CashTransactionType.DEPOSIT
    )

    with pytest.raises(ValueError):
        Portfolio.from_transactions([info], [ct])


def test_portfolio_from_transactions_transaction_in_wrong_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    with pytest.raises(ValueError):
        Portfolio.from_transactions([info], [ct])


def test_portfolio_from_transactions_same_external_id_on_two_accounts():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.PLN)
    ct1 = CashTransaction(
        date=date,
        account_id=1,
        amount=a1,
        type=CashTransactionType.DEPOSIT,
        external_id="123456",
    )
    ct2 = CashTransaction(
        date=date,
        account_id=2,
        amount=a2,
        type=CashTransactionType.DEPOSIT,
        external_id="123456",
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct1, ct2])

    assert portfolio.accounts[1].cash_balance == Money(Decimal(1000), Currency.PLN)
    assert portfolio.accounts[2].cash_balance == Money(Decimal(300), Currency.PLN)


def test_portfolio_from_transactions_duplicate_external_id_in_one_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.PLN)
    ct1 = CashTransaction(
        date=date1,
        account_id=1,
        amount=a1,
        type=CashTransactionType.DEPOSIT,
        external_id="123456",
    )
    ct2 = CashTransaction(
        date=date2,
        account_id=1,
        amount=a2,
        type=CashTransactionType.DEPOSIT,
        external_id="123456",
    )

    with pytest.raises(ValueError, match=r"(?i)external.?id"):
        Portfolio.from_transactions([info], [ct1, ct2])


# Portfolio.positions tests


def test_portfolio_positions_empty():
    portfolio = Portfolio({})

    assert portfolio.positions == {}


def test_portfolio_positions_account_without_positions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    portfolio = Portfolio.from_transactions([info], [])

    assert portfolio.positions == {}


def test_portfolio_positions_one_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(200), Currency.USD)
    t = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    portfolio = Portfolio.from_transactions([info], [t])

    assert portfolio.positions == {"NVDA": portfolio.accounts[1].positions["NVDA"]}


def test_portfolio_positions_two_accounts_different_tickers():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    t1 = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date,
        account_id=2,
        ticker="AAPL",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [t1, t2])

    assert set(portfolio.positions) == {"NVDA", "AAPL"}
    assert portfolio.positions["NVDA"].quantity == Decimal(2)
    assert portfolio.positions["AAPL"].quantity == Decimal(1)


def test_portfolio_positions_two_accounts_same_ticker():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(400), Currency.USD)
    a3 = Money(Decimal(150), Currency.USD)
    t1 = Trade(
        date=date1,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a3,
        settlement_amount=a3,
    )
    t3 = Trade(
        date=date1,
        account_id=2,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [t1, t2, t3])

    p = portfolio.positions["NVDA"]
    assert list(portfolio.positions) == ["NVDA"]
    assert p.quantity == Decimal(3)
    assert p.cost_basis == Money(Decimal(500), Currency.USD)
    assert p.realized_pnl == Money(Decimal(50), Currency.USD)


def test_portfolio_positions_same_ticker_different_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(400), Currency.PLN)
    t1 = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date,
        account_id=2,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )
    portfolio = Portfolio.from_transactions([info1, info2], [t1, t2])

    with pytest.raises(ValueError, match="NVDA"):
        _ = portfolio.positions


def test_portfolio_positions_does_not_change_account_positions():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    t1 = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )
    t2 = Trade(
        date=date,
        account_id=2,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )
    portfolio = Portfolio.from_transactions([info1, info2], [t1, t2])

    positions = portfolio.positions

    assert positions["NVDA"].quantity == Decimal(2)
    assert portfolio.accounts[1].positions["NVDA"].quantity == Decimal(1)
    assert portfolio.accounts[2].positions["NVDA"].quantity == Decimal(1)


# Portfolio.cash_balances tests


def test_portfolio_cash_balances_empty():
    portfolio = Portfolio({})

    assert portfolio.cash_balances == {}


def test_portfolio_cash_balances_account_without_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    portfolio = Portfolio.from_transactions([info], [])

    assert portfolio.cash_balances == {Currency.PLN: Money(Decimal(0), Currency.PLN)}


def test_portfolio_cash_balances_one_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    assert portfolio.cash_balances == {Currency.PLN: a}


def test_portfolio_cash_balances_two_accounts_same_currency():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(500), Currency.PLN)
    ct1 = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date, account_id=2, amount=a2, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct1, ct2])

    assert portfolio.cash_balances == {Currency.PLN: Money(Decimal(1500), Currency.PLN)}


def test_portfolio_cash_balances_two_accounts_different_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.USD)
    ct1 = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date, account_id=2, amount=a2, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct1, ct2])

    assert portfolio.cash_balances == {Currency.PLN: a1, Currency.USD: a2}


def test_portfolio_cash_balances_negative_balance():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    t = Trade(
        date=date,
        account_id=2,
        ticker="AAPL",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct, t])

    assert portfolio.cash_balances == {Currency.USD: Money(Decimal(700), Currency.USD)}


# Portfolio.total_cash tests


def test_portfolio_total_cash_empty():
    portfolio = Portfolio({})

    assert portfolio.total_cash(Currency.PLN, {}) == Money(Decimal(0), Currency.PLN)


def test_portfolio_total_cash_only_base_currency_empty_rates():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(500), Currency.PLN)
    ct1 = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date, account_id=2, amount=a2, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct1, ct2])

    assert portfolio.total_cash(Currency.PLN, {}) == Money(Decimal(1500), Currency.PLN)


def test_portfolio_total_cash_one_foreign_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(10), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    result = portfolio.total_cash(Currency.PLN, {Currency.USD: Decimal("4.00")})
    assert result == Money(Decimal(40), Currency.PLN)


def test_portfolio_total_cash_mixed_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    info3 = AccountInfo(3, "EU", Broker.XTB, Currency.EUR)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(100), Currency.PLN)
    a2 = Money(Decimal(10), Currency.USD)
    a3 = Money(Decimal(20), Currency.EUR)
    ct1 = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date, account_id=2, amount=a2, type=CashTransactionType.DEPOSIT
    )
    ct3 = CashTransaction(
        date=date, account_id=3, amount=a3, type=CashTransactionType.DEPOSIT
    )
    rates = {Currency.USD: Decimal(4), Currency.EUR: Decimal("4.5")}

    portfolio = Portfolio.from_transactions([info1, info2, info3], [ct1, ct2, ct3])

    result = portfolio.total_cash(Currency.PLN, rates)
    assert result == Money(Decimal(230), Currency.PLN)


def test_portfolio_total_cash_result_in_base_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(40), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    result = portfolio.total_cash(Currency.USD, {Currency.PLN: Decimal("0.25")})
    assert result == Money(Decimal(10), Currency.USD)
    assert result.currency == Currency.USD


def test_portfolio_total_cash_several_accounts_same_foreign_currency():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(10), Currency.USD)
    a2 = Money(Decimal(5), Currency.USD)
    ct1 = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date, account_id=2, amount=a2, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct1, ct2])

    result = portfolio.total_cash(Currency.PLN, {Currency.USD: Decimal(4)})
    assert result == Money(Decimal(60), Currency.PLN)


def test_portfolio_total_cash_negative_balance():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(100), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    t = Trade(
        date=date,
        account_id=2,
        ticker="AAPL",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct, t])

    result = portfolio.total_cash(Currency.PLN, {Currency.USD: Decimal(4)})
    assert result == Money(Decimal(600), Currency.PLN)


def test_portfolio_total_cash_negative_total():
    info = AccountInfo(1, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    t = Trade(
        date=date,
        account_id=1,
        ticker="AAPL",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    portfolio = Portfolio.from_transactions([info], [t])

    result = portfolio.total_cash(Currency.PLN, {Currency.USD: Decimal(4)})
    assert result == Money(Decimal(-400), Currency.PLN)


def test_portfolio_total_cash_rate_for_base_currency_ignored():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    result = portfolio.total_cash(Currency.PLN, {Currency.PLN: Decimal(2)})
    assert result == Money(Decimal(100), Currency.PLN)


def test_portfolio_total_cash_rate_for_unused_currency_ignored():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    result = portfolio.total_cash(Currency.PLN, {Currency.EUR: Decimal("4.5")})
    assert result == Money(Decimal(100), Currency.PLN)


def test_portfolio_total_cash_base_currency_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    portfolio = Portfolio.from_transactions([info], [])

    with pytest.raises(TypeError):
        portfolio.total_cash("PLN", {})


def test_portfolio_total_cash_rates_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    portfolio = Portfolio.from_transactions([info], [])

    with pytest.raises(TypeError):
        portfolio.total_cash(Currency.PLN, [])


def test_portfolio_total_cash_empty_foreign_account_needs_no_rate():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(10), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info1, info2], [ct])

    assert portfolio.total_cash(Currency.PLN, {}) == Money(Decimal(10), Currency.PLN)


def test_portfolio_total_cash_foreign_balance_back_to_zero_needs_no_rate():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )
    t = Trade(
        date=date,
        account_id=1,
        ticker="AAPL",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    portfolio = Portfolio.from_transactions([info], [ct, t])

    assert portfolio.total_cash(Currency.PLN, {}) == Money(Decimal(0), Currency.PLN)


def test_portfolio_total_cash_missing_rate():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(10), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    with pytest.raises(ValueError):
        portfolio.total_cash(Currency.PLN, {})


def test_portfolio_total_cash_missing_rate_negative_balance():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    t = Trade(
        date=date,
        account_id=1,
        ticker="AAPL",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    portfolio = Portfolio.from_transactions([info], [t])

    with pytest.raises(ValueError):
        portfolio.total_cash(Currency.PLN, {})


def test_portfolio_total_cash_rate_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(10), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    with pytest.raises(TypeError):
        portfolio.total_cash(Currency.PLN, {Currency.USD: 4.0})


def test_portfolio_total_cash_rate_zero():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(10), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    with pytest.raises(ValueError):
        portfolio.total_cash(Currency.PLN, {Currency.USD: Decimal(0)})


def test_portfolio_total_cash_rate_negative():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(10), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    with pytest.raises(ValueError):
        portfolio.total_cash(Currency.PLN, {Currency.USD: Decimal(-4)})


def test_portfolio_total_cash_rate_infinite():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(10), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    with pytest.raises(ValueError):
        portfolio.total_cash(Currency.PLN, {Currency.USD: Decimal("Infinity")})


# Portfolio.dividends_by_currency tests


def test_portfolio_dividends_by_currency_empty():
    portfolio = Portfolio({})

    assert portfolio.dividends_by_currency == {}


def test_portfolio_dividends_by_currency_account_without_dividends():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    assert portfolio.dividends_by_currency == {
        Currency.PLN: Money(Decimal(0), Currency.PLN)
    }


def test_portfolio_dividends_by_currency_one_account_two_tickers():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(20), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="AAPL",
        amount=Money(Decimal("7.50"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )

    portfolio = Portfolio.from_transactions([info], [d1, d2])

    assert portfolio.dividends_by_currency == {
        Currency.PLN: Money(Decimal("27.50"), Currency.PLN)
    }


def test_portfolio_dividends_by_currency_two_accounts_same_currency():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(20), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=2,
        ticker="NVDA",
        amount=Money(Decimal(5), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [d1, d2])

    assert portfolio.dividends_by_currency == {
        Currency.PLN: Money(Decimal(25), Currency.PLN)
    }


def test_portfolio_dividends_by_currency_two_accounts_different_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="CDR",
        amount=Money(Decimal(20), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=2,
        ticker="NVDA",
        amount=Money(Decimal(5), Currency.USD),
        type=DividendTransactionType.PAYOUT,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [d1, d2])

    assert portfolio.dividends_by_currency == {
        Currency.PLN: Money(Decimal(20), Currency.PLN),
        Currency.USD: Money(Decimal(5), Currency.USD),
    }


def test_portfolio_dividends_by_currency_withholding_tax_not_subtracted():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(20), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(3), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info], [d1, d2])

    assert portfolio.dividends_by_currency == {
        Currency.PLN: Money(Decimal(20), Currency.PLN)
    }


# Portfolio.withholding_taxes_by_currency tests


def test_portfolio_withholding_taxes_by_currency_empty():
    portfolio = Portfolio({})

    assert portfolio.withholding_taxes_by_currency == {}


def test_portfolio_withholding_taxes_by_currency_account_without_tax():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    portfolio = Portfolio.from_transactions([info], [])

    assert portfolio.withholding_taxes_by_currency == {
        Currency.PLN: Money(Decimal("0"), Currency.PLN)
    }


def test_portfolio_withholding_taxes_by_currency_one_account_two_tickers():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("3"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="AAPL",
        amount=Money(Decimal("1.13"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info], [d1, d2])

    assert portfolio.withholding_taxes_by_currency == {
        Currency.PLN: Money(Decimal("4.13"), Currency.PLN)
    }


def test_portfolio_withholding_taxes_by_currency_two_accounts_same_currency():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="CDR",
        amount=Money(Decimal("3"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=2,
        ticker="NVDA",
        amount=Money(Decimal("5"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [d1, d2])

    assert portfolio.withholding_taxes_by_currency == {
        Currency.PLN: Money(Decimal("8"), Currency.PLN),
    }


def test_portfolio_withholding_taxes_by_currency_two_accounts_different_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="CDR",
        amount=Money(Decimal("3"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=2,
        ticker="NVDA",
        amount=Money(Decimal("5"), Currency.USD),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [d1, d2])

    assert portfolio.withholding_taxes_by_currency == {
        Currency.PLN: Money(Decimal("3"), Currency.PLN),
        Currency.USD: Money(Decimal("5"), Currency.USD),
    }


def test_portfolio_withholding_taxes_by_currency_payout_not_counted():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("20"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("3"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info], [d1, d2])

    assert portfolio.withholding_taxes_by_currency == {
        Currency.PLN: Money(Decimal("3"), Currency.PLN)
    }


# Portfolio.total_dividends tests


def test_portfolio_total_dividends_empty():
    portfolio = Portfolio({})

    total = portfolio.total_dividends(Currency.PLN, {})

    assert total == Money(Decimal("0"), Currency.PLN)


def test_portfolio_total_dividends_only_base_currency_empty_rates():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("20"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )

    portfolio = Portfolio.from_transactions([info], [d])

    total = portfolio.total_dividends(Currency.PLN, {})

    assert total == Money(Decimal("20"), Currency.PLN)


def test_portfolio_total_dividends_mixed_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="CDR",
        amount=Money(Decimal("10"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=2,
        ticker="NVDA",
        amount=Money(Decimal("5"), Currency.USD),
        type=DividendTransactionType.PAYOUT,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [d1, d2])

    total = portfolio.total_dividends(Currency.PLN, {Currency.USD: Decimal(4)})

    assert total == Money(Decimal("30"), Currency.PLN)


def test_portfolio_total_dividends_with_payout_and_tax():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("20"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("3"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info], [d1, d2])

    total = portfolio.total_dividends(Currency.PLN, {})

    assert total == Money(Decimal("20"), Currency.PLN)


def test_portfolio_total_dividends_zero_foreign_amount_needs_no_rate():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    ct = CashTransaction(
        date=date,
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    total = portfolio.total_dividends(Currency.PLN, {})

    assert total == Money(Decimal("0"), Currency.PLN)


def test_portfolio_total_dividends_missing_rate():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("5"), Currency.USD),
        type=DividendTransactionType.PAYOUT,
    )

    portfolio = Portfolio.from_transactions([info], [d])

    with pytest.raises(ValueError, match="Rate of"):
        portfolio.total_dividends(Currency.PLN, {})


def test_portfolio_total_dividends_base_currency_wrong_type():
    portfolio = Portfolio({})

    with pytest.raises(TypeError, match="Base currency of portfolio"):
        portfolio.total_dividends("PLN", {})


def test_portfolio_total_dividends_rates_wrong_type():
    portfolio = Portfolio({})

    with pytest.raises(TypeError, match="Rates must be dict"):
        portfolio.total_dividends(Currency.PLN, [])


# Portfolio.total_withholding_tax tests


def test_portfolio_total_withholding_tax_empty():
    portfolio = Portfolio({})

    total = portfolio.total_withholding_tax(Currency.PLN, {})

    assert total == Money(Decimal("0"), Currency.PLN)


def test_portfolio_total_withholding_tax_only_base_currency_empty_rates():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("20"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info], [d])

    total = portfolio.total_withholding_tax(Currency.PLN, {})

    assert total == Money(Decimal("20"), Currency.PLN)


def test_portfolio_total_withholding_tax_mixed_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "IKE", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="CDR",
        amount=Money(Decimal("10"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=2,
        ticker="NVDA",
        amount=Money(Decimal("5"), Currency.USD),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info1, info2], [d1, d2])

    total = portfolio.total_withholding_tax(Currency.PLN, {Currency.USD: Decimal(4)})

    assert total == Money(Decimal("30"), Currency.PLN)


def test_portfolio_total_withholding_tax_with_payout_and_tax():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("20"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )
    d2 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("3"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info], [d1, d2])

    total = portfolio.total_withholding_tax(Currency.PLN, {})

    assert total == Money(Decimal("3"), Currency.PLN)


def test_portfolio_total_withholding_tax_zero_foreign_amount_needs_no_rate():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    ct = CashTransaction(
        date=date,
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )

    portfolio = Portfolio.from_transactions([info], [ct])

    total = portfolio.total_withholding_tax(Currency.PLN, {})

    assert total == Money(Decimal("0"), Currency.PLN)


def test_portfolio_total_withholding_tax_missing_rate():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("5"), Currency.USD),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    portfolio = Portfolio.from_transactions([info], [d])

    with pytest.raises(ValueError, match="Rate of"):
        portfolio.total_withholding_tax(Currency.PLN, {})


def test_portfolio_total_withholding_tax_base_currency_wrong_type():
    portfolio = Portfolio({})

    with pytest.raises(TypeError, match="Base currency of portfolio"):
        portfolio.total_withholding_tax("PLN", {})


def test_portfolio_total_withholding_tax_rates_wrong_type():
    portfolio = Portfolio({})

    with pytest.raises(TypeError, match="Rates must be dict"):
        portfolio.total_withholding_tax(Currency.PLN, [])
