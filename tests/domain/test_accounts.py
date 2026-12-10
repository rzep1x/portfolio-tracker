from dataclasses import FrozenInstanceError, dataclass
from datetime import datetime
from decimal import Decimal

import pytest

from portfolio_tracker.domain.accounts import Account, AccountInfo, Broker
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    Side,
    Trade,
    Transaction,
)


# Minimal concrete subclass: checks that Account relies only on the Transaction contract
@dataclass(frozen=True)
class DummyTransaction(Transaction):
    amount: Money

    @property
    def cash_effect(self) -> Money:
        return self.amount


# AccountInfo tests


def test_account_info_create():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    assert info.id == 1
    assert info.name == "Main"
    assert info.broker == Broker.XTB
    assert info.currency == Currency.PLN


def test_account_info_id_wrong_type():
    with pytest.raises(TypeError):
        AccountInfo("1", "Main", Broker.XTB, Currency.PLN)


def test_account_info_id_is_bool():
    with pytest.raises(TypeError):
        AccountInfo(True, "Main", Broker.XTB, Currency.PLN)


def test_account_info_id_is_zero():
    with pytest.raises(ValueError):
        AccountInfo(0, "Main", Broker.XTB, Currency.PLN)


def test_account_info_id_is_negative():
    with pytest.raises(ValueError):
        AccountInfo(-1, "Main", Broker.XTB, Currency.PLN)


def test_account_info_name_wrong_type():
    with pytest.raises(TypeError):
        AccountInfo(1, 123, Broker.XTB, Currency.PLN)


def test_account_info_name_empty():
    with pytest.raises(ValueError):
        AccountInfo(1, "", Broker.XTB, Currency.PLN)


def test_account_info_name_whitespace():
    with pytest.raises(ValueError):
        AccountInfo(1, "   ", Broker.XTB, Currency.PLN)


def test_account_info_broker_wrong_type():
    with pytest.raises(TypeError):
        AccountInfo(1, "Main", "XTB", Currency.PLN)


def test_account_info_currency_wrong_type():
    with pytest.raises(TypeError):
        AccountInfo(1, "Main", Broker.XTB, "PLN")


def test_account_info_is_frozen():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    with pytest.raises(FrozenInstanceError):
        info.name = "Other"


# Account __post_init__ tests


def test_account_create():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position("NVDA", Decimal(1), Money(Decimal("190.12"), Currency.USD))
    positions = {"NVDA": p}
    cash = Money(Decimal(1000), Currency.PLN)

    acc = Account(info, positions, cash)

    assert acc.info == info
    assert acc.positions == {"NVDA": p}
    assert acc.cash_balance == cash


def test_account_create_no_positions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)

    acc = Account(info, {}, cash)

    assert acc.positions == {}


def test_account_negative_cash_balance():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(-200), Currency.PLN)

    acc = Account(info, {}, cash)

    assert acc.cash_balance == Money(Decimal(-200), Currency.PLN)


def test_account_info_wrong_type():
    cash = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(TypeError):
        Account(1, {}, cash)


def test_account_positions_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position("NVDA", Decimal(1), Money(Decimal("190.12"), Currency.USD))
    cash = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(TypeError):
        Account(info, [p], cash)


def test_account_positions_key_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position("NVDA", Decimal(1), Money(Decimal("190.12"), Currency.USD))
    cash = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(TypeError):
        Account(info, {1: p}, cash)


def test_account_positions_value_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(TypeError):
        Account(info, {"NVDA": Decimal(1)}, cash)


def test_account_positions_key_does_not_match_ticker():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position("NVDA", Decimal(1), Money(Decimal("190.12"), Currency.USD))
    cash = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {"AAPL": p}, cash)


def test_account_positions_key_not_normalized():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position("NVDA", Decimal(1), Money(Decimal("190.12"), Currency.USD))
    cash = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {"nvda": p}, cash)


def test_account_cash_balance_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    with pytest.raises(TypeError):
        Account(info, {}, Decimal(1000))


def test_account_cash_balance_different_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.USD)

    with pytest.raises(ValueError):
        Account(info, {}, cash)


def test_account_cash_balance_nan():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal("NaN"), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {}, cash)


def test_account_cash_balance_infinity():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal("Infinity"), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {}, cash)


# Account.from_transactions tests


def test_account_from_transactions_empty_list():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    acc = Account.from_transactions(info, [])

    assert acc.info == info
    assert acc.positions == {}
    assert acc.cash_balance == Money(Decimal(0), Currency.PLN)


def test_account_from_transactions_deposit():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(date, 1, a, CashTransactionType.DEPOSIT)

    acc = Account.from_transactions(info, [ct])

    assert acc.cash_balance == Money(Decimal(1000), Currency.PLN)
    assert acc.positions == {}


def test_account_from_transactions_deposit_and_withdraw():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.PLN)
    ct1 = CashTransaction(date1, 1, a1, CashTransactionType.DEPOSIT)
    ct2 = CashTransaction(date2, 1, a2, CashTransactionType.WITHDRAWAL)

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.cash_balance == Money(Decimal(700), Currency.PLN)


def test_account_from_transactions_transfer_in_and_transfer_out():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.PLN)
    ct1 = CashTransaction(date1, 1, a1, CashTransactionType.TRANSFER_IN)
    ct2 = CashTransaction(date2, 1, a2, CashTransactionType.TRANSFER_OUT)

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.cash_balance == Money(Decimal(700), Currency.PLN)


def test_account_from_transactions_buy_reduces_cash_by_settlement_amount():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    deposit = Money(Decimal(1000), Currency.PLN)
    a = Money(Decimal("190.12"), Currency.USD)
    sa = Money(Decimal("760.48"), Currency.PLN)
    ct = CashTransaction(date1, 1, deposit, CashTransactionType.DEPOSIT)
    t = Trade(date2, 1, "NVDA", Decimal(1), Side.BUY, a, sa)

    acc = Account.from_transactions(info, [ct, t])

    assert acc.cash_balance == Money(Decimal("239.52"), Currency.PLN)


def test_account_from_transactions_buy_creates_position():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal("190.12"), Currency.USD)
    sa = Money(Decimal("760.48"), Currency.PLN)
    t = Trade(date, 1, "NVDA", Decimal(1), Side.BUY, a, sa)

    acc = Account.from_transactions(info, [t])

    assert list(acc.positions) == ["NVDA"]
    assert acc.positions["NVDA"].quantity == Decimal(1)
    # Position is kept in the currency of the stock, not the account
    assert acc.positions["NVDA"].cost_basis == Money(Decimal("190.12"), Currency.USD)


def test_account_from_transactions_sell_increases_cash():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(150), Currency.USD)
    sa1 = Money(Decimal(800), Currency.PLN)
    sa2 = Money(Decimal(600), Currency.PLN)
    t1 = Trade(date1, 1, "NVDA", Decimal(2), Side.BUY, a1, sa1)
    t2 = Trade(date2, 1, "NVDA", Decimal(1), Side.SELL, a2, sa2)

    acc = Account.from_transactions(info, [t1, t2])

    assert acc.cash_balance == Money(Decimal(-200), Currency.PLN)
    assert acc.positions["NVDA"].quantity == Decimal(1)


def test_account_from_transactions_two_tickers():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    t1 = Trade(date, 1, "NVDA", Decimal(1), Side.BUY, a1, a1)
    t2 = Trade(date, 1, "AAPL", Decimal(2), Side.BUY, a2, a2)

    acc = Account.from_transactions(info, [t1, t2])

    assert set(acc.positions) == {"NVDA", "AAPL"}
    assert acc.positions["NVDA"].quantity == Decimal(1)
    assert acc.positions["AAPL"].quantity == Decimal(2)
    assert acc.cash_balance == Money(Decimal(-500), Currency.USD)


def test_account_from_transactions_same_ticker_different_case():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a = Money(Decimal(100), Currency.USD)
    t1 = Trade(date1, 1, "nvda", Decimal(1), Side.BUY, a, a)
    t2 = Trade(date2, 1, "NVDA", Decimal(1), Side.BUY, a, a)

    acc = Account.from_transactions(info, [t1, t2])

    assert list(acc.positions) == ["NVDA"]
    assert acc.positions["NVDA"].quantity == Decimal(2)


def test_account_from_transactions_unsorted():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(150), Currency.USD)
    t1 = Trade(date1, 1, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, 1, "NVDA", Decimal(1), Side.SELL, a2, a2)

    acc = Account.from_transactions(info, [t2, t1])

    assert acc.positions["NVDA"].quantity == Decimal(1)
    assert acc.cash_balance == Money(Decimal(-50), Currency.USD)


def test_account_from_transactions_closed_position_is_kept():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    t1 = Trade(date1, 1, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, 1, "NVDA", Decimal(2), Side.SELL, a2, a2)

    acc = Account.from_transactions(info, [t1, t2])

    assert acc.positions["NVDA"].quantity == Decimal(0)
    assert acc.positions["NVDA"].realized_pnl == Money(Decimal(100), Currency.USD)
    assert acc.cash_balance == Money(Decimal(100), Currency.USD)


def test_account_from_transactions_trade_from_other_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(100), Currency.USD)
    t = Trade(date, 2, "NVDA", Decimal(1), Side.BUY, a, a)

    with pytest.raises(ValueError):
        Account.from_transactions(info, [t])


def test_account_from_transactions_cash_transaction_from_other_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(date, 2, a, CashTransactionType.DEPOSIT)

    with pytest.raises(ValueError):
        Account.from_transactions(info, [ct])


def test_account_from_transactions_trade_settlement_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal("190.12"), Currency.USD)
    t = Trade(date, 1, "NVDA", Decimal(1), Side.BUY, a, a)

    with pytest.raises(ValueError):
        Account.from_transactions(info, [t])


def test_account_from_transactions_cash_transaction_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(1000), Currency.USD)
    ct = CashTransaction(date, 1, a, CashTransactionType.DEPOSIT)

    with pytest.raises(ValueError):
        Account.from_transactions(info, [ct])


def test_account_from_transactions_unsupported_transaction_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    t = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(TypeError):
        Account.from_transactions(info, [t])


def test_account_from_transactions_custom_transaction_uses_cash_effect():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(1000), Currency.PLN)
    t = DummyTransaction(date, 1, a)

    acc = Account.from_transactions(info, [t])

    assert acc.cash_balance == Money(Decimal(1000), Currency.PLN)
    assert acc.positions == {}


def test_account_from_transactions_custom_transaction_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    a = Money(Decimal(1000), Currency.USD)
    t = DummyTransaction(date, 1, a)

    with pytest.raises(ValueError):
        Account.from_transactions(info, [t])


def test_account_is_frozen():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    acc = Account.from_transactions(info, [])

    with pytest.raises(FrozenInstanceError):
        acc.cash_balance = Money(Decimal(100), Currency.PLN)
