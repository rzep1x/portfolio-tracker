from dataclasses import FrozenInstanceError, dataclass
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from portfolio_tracker.domain.accounts import Account, AccountInfo, Broker
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    DividendTransaction,
    DividendTransactionType,
    Side,
    Trade,
    Transaction,
)


# Minimal concrete subclass: checks that Account relies only on the Transaction contract
@dataclass(frozen=True, kw_only=True)
class DummyTransaction(Transaction):
    amount: Money

    @property
    def cash_effect(self) -> Money:
        return self.amount

    def with_account_currency(
        self, target: Currency, rate: Decimal
    ) -> DummyTransaction:
        return self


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
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal("190.12"), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal("190.12"), Currency.USD),
        account_realized_pnl=Money(Decimal(0), Currency.USD),
        account_realized_price_pnl=Money(Decimal(0), Currency.USD),
    )
    positions = {"NVDA": p}
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {"NVDA": Money(Decimal(20), Currency.PLN)}
    taxes = {"NVDA": Money(Decimal(3), Currency.PLN)}
    fees = Money(Decimal("12.50"), Currency.PLN)

    acc = Account(info, positions, cash, dividends, taxes, fees)

    assert acc.info == info
    assert acc.positions == {"NVDA": p}
    assert acc.cash_balance == cash
    assert acc.dividends == {"NVDA": Money(Decimal(20), Currency.PLN)}
    assert acc.withholding_taxes == {"NVDA": Money(Decimal(3), Currency.PLN)}
    assert acc.fees == fees


def test_account_create_no_positions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    acc = Account(info, {}, cash, {}, {}, fees)

    assert acc.positions == {}


def test_account_negative_cash_balance():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(-200), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    acc = Account(info, {}, cash, {}, {}, fees)

    assert acc.cash_balance == Money(Decimal(-200), Currency.PLN)


def test_account_info_wrong_type():
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="Account info"):
        Account(1, {}, cash, {}, {}, fees)


def test_account_positions_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal("190.12"), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal("190.12"), Currency.USD),
        account_realized_pnl=Money(Decimal(0), Currency.USD),
        account_realized_price_pnl=Money(Decimal(0), Currency.USD),
    )
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="Positions in account"):
        Account(info, [p], cash, {}, {}, fees)


def test_account_positions_key_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal("190.12"), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal("190.12"), Currency.USD),
        account_realized_pnl=Money(Decimal(0), Currency.USD),
        account_realized_price_pnl=Money(Decimal(0), Currency.USD),
    )
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="in positions dict must be str"):
        Account(info, {1: p}, cash, {}, {}, fees)


def test_account_positions_value_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="in positions dict must be Position"):
        Account(info, {"NVDA": Decimal(1)}, cash, {}, {}, fees)


def test_account_positions_key_does_not_match_ticker():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal("190.12"), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal("190.12"), Currency.USD),
        account_realized_pnl=Money(Decimal(0), Currency.USD),
        account_realized_price_pnl=Money(Decimal(0), Currency.USD),
    )
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {"AAPL": p}, cash, {}, {}, fees)


def test_account_positions_key_not_normalized():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal("190.12"), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal("190.12"), Currency.USD),
        account_realized_pnl=Money(Decimal(0), Currency.USD),
        account_realized_price_pnl=Money(Decimal(0), Currency.USD),
    )
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {"nvda": p}, cash, {}, {}, fees)


def test_account_cash_balance_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="Cash balance"):
        Account(info, {}, Decimal(1000), {}, {}, fees)


def test_account_cash_balance_different_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.USD)
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {}, cash, {}, {}, fees)


def test_account_fees_missing():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(TypeError, match="fees"):
        Account(info, {}, cash, {}, {})


def test_account_fees_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Decimal(5)

    with pytest.raises(TypeError, match="Fee must be"):
        Account(info, {}, cash, {}, {}, fees)


def test_account_fees_different_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(5), Currency.USD)

    with pytest.raises(ValueError):
        Account(info, {}, cash, {}, {}, fees)


def test_account_fees_negative():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    fees = Money(Decimal(-5), Currency.PLN)

    with pytest.raises(ValueError):
        Account(info, {}, cash, {}, {}, fees)


def test_account_dividends_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = [Money(Decimal(5), Currency.PLN)]
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="Dividends in account"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_dividends_key_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {1: Money(Decimal(5), Currency.PLN)}
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="in dividends dict must be str"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_dividends_value_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {"NVDA": Decimal(5)}
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="in dividends dict must be Money"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_dividends_different_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {"NVDA": Money(Decimal(5), Currency.USD)}
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="Dividend currency"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_dividends_negative():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {"NVDA": Money(Decimal(-5), Currency.PLN)}
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in dividends dict cannot be negative"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = [Money(Decimal(5), Currency.PLN)]
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="Withholding tax in account"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_key_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = {1: Money(Decimal(5), Currency.PLN)}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="in withholding_taxes dict must be str"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_value_wrong_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = {"NVDA": Decimal(5)}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(TypeError, match="in withholding_taxes dict must be Money"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_different_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = {"NVDA": Money(Decimal(5), Currency.USD)}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="Withholding tax currency"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_negative():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = {"NVDA": Money(Decimal(-5), Currency.PLN)}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in withholding tax dict cannot be negative"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_dividends_key_not_uppercase():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {"nvda": Money(Decimal(5), Currency.PLN)}
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in dividends dict must be stripped"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_dividends_key_not_stripped():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {" NVDA ": Money(Decimal(5), Currency.PLN)}
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in dividends dict must be stripped"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_dividends_key_empty():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {"": Money(Decimal(5), Currency.PLN)}
    taxes = {}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in dividends dict must be stripped"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_key_not_uppercase():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = {"nvda": Money(Decimal(5), Currency.PLN)}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in withholding_taxes dict must be stripped"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_key_not_stripped():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = {" NVDA ": Money(Decimal(5), Currency.PLN)}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in withholding_taxes dict must be stripped"):
        Account(info, {}, cash, dividends, taxes, fees)


def test_account_withholding_taxes_key_empty():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {}
    taxes = {"": Money(Decimal(5), Currency.PLN)}
    fees = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError, match="in withholding_taxes dict must be stripped"):
        Account(info, {}, cash, dividends, taxes, fees)


# Account.from_transactions tests


def test_account_from_transactions_empty_list():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    acc = Account.from_transactions(info, [])

    assert acc.info == info
    assert acc.positions == {}
    assert acc.cash_balance == Money(Decimal(0), Currency.PLN)


def test_account_from_transactions_deposit():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    acc = Account.from_transactions(info, [ct])

    assert acc.cash_balance == Money(Decimal(1000), Currency.PLN)
    assert acc.positions == {}


def test_account_from_transactions_deposit_and_withdraw():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.PLN)
    ct1 = CashTransaction(
        date=date1, account_id=1, amount=a1, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date2, account_id=1, amount=a2, type=CashTransactionType.WITHDRAWAL
    )

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.cash_balance == Money(Decimal(700), Currency.PLN)


def test_account_from_transactions_transfer_in_and_transfer_out():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(1000), Currency.PLN)
    a2 = Money(Decimal(300), Currency.PLN)
    ct1 = CashTransaction(
        date=date1, account_id=1, amount=a1, type=CashTransactionType.TRANSFER_IN
    )
    ct2 = CashTransaction(
        date=date2, account_id=1, amount=a2, type=CashTransactionType.TRANSFER_OUT
    )

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.cash_balance == Money(Decimal(700), Currency.PLN)


def test_account_from_transactions_buy_reduces_cash_by_settlement_amount():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    deposit = Money(Decimal(1000), Currency.PLN)
    a = Money(Decimal("190.12"), Currency.USD)
    sa = Money(Decimal("760.48"), Currency.PLN)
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
        settlement_amount=sa,
    )

    acc = Account.from_transactions(info, [ct, t])

    assert acc.cash_balance == Money(Decimal("239.52"), Currency.PLN)


def test_account_from_transactions_buy_creates_position():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal("190.12"), Currency.USD)
    sa = Money(Decimal("760.48"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=sa,
    )

    acc = Account.from_transactions(info, [t])

    assert list(acc.positions) == ["NVDA"]
    assert acc.positions["NVDA"].quantity == Decimal(1)
    # Position is kept in the currency of the stock, not the account
    assert acc.positions["NVDA"].cost_basis == Money(Decimal("190.12"), Currency.USD)


def test_account_from_transactions_position_account_amounts():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(200), Currency.USD)
    sa1 = Money(Decimal(800), Currency.PLN)
    a2 = Money(Decimal(150), Currency.USD)
    sa2 = Money(Decimal(525), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    acc = Account.from_transactions(info, [t1, t2])

    p = acc.positions["NVDA"]
    assert p.cost_basis == Money(Decimal(100), Currency.USD)
    assert p.realized_pnl == Money(Decimal(50), Currency.USD)
    assert p.account_cost_basis == Money(Decimal(400), Currency.PLN)
    assert p.account_realized_pnl == Money(Decimal(125), Currency.PLN)


def test_account_from_transactions_sell_increases_cash():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(150), Currency.USD)
    sa1 = Money(Decimal(800), Currency.PLN)
    sa2 = Money(Decimal(600), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    acc = Account.from_transactions(info, [t1, t2])

    assert acc.cash_balance == Money(Decimal(-200), Currency.PLN)
    assert acc.positions["NVDA"].quantity == Decimal(1)


def test_account_from_transactions_two_tickers():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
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
        account_id=1,
        ticker="AAPL",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    acc = Account.from_transactions(info, [t1, t2])

    assert set(acc.positions) == {"NVDA", "AAPL"}
    assert acc.positions["NVDA"].quantity == Decimal(1)
    assert acc.positions["AAPL"].quantity == Decimal(2)
    assert acc.cash_balance == Money(Decimal(-500), Currency.USD)


def test_account_from_transactions_same_ticker_different_case():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    t1 = Trade(
        date=date1,
        account_id=1,
        ticker="nvda",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )
    t2 = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    acc = Account.from_transactions(info, [t1, t2])

    assert list(acc.positions) == ["NVDA"]
    assert acc.positions["NVDA"].quantity == Decimal(2)


def test_account_from_transactions_unsorted():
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

    acc = Account.from_transactions(info, [t2, t1])

    assert acc.positions["NVDA"].quantity == Decimal(1)
    assert acc.cash_balance == Money(Decimal(-50), Currency.USD)


def test_account_from_transactions_closed_position_is_kept():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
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
        quantity=Decimal(2),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    acc = Account.from_transactions(info, [t1, t2])

    assert acc.positions["NVDA"].quantity == Decimal(0)
    assert acc.positions["NVDA"].realized_pnl == Money(Decimal(100), Currency.USD)
    assert acc.cash_balance == Money(Decimal(100), Currency.USD)


def test_account_from_transactions_trade_from_other_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    t = Trade(
        date=date,
        account_id=2,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    with pytest.raises(ValueError):
        Account.from_transactions(info, [t])


def test_account_from_transactions_cash_transaction_from_other_account():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=2, amount=a, type=CashTransactionType.DEPOSIT
    )

    with pytest.raises(ValueError):
        Account.from_transactions(info, [ct])


def test_account_from_transactions_trade_settlement_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal("190.12"), Currency.USD)
    t = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    with pytest.raises(ValueError):
        Account.from_transactions(info, [t])


def test_account_from_transactions_cash_transaction_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    with pytest.raises(ValueError):
        Account.from_transactions(info, [ct])


def test_account_from_transactions_unsupported_transaction_type():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    t = Money(Decimal(1000), Currency.PLN)

    with pytest.raises(TypeError):
        Account.from_transactions(info, [t])


def test_account_from_transactions_custom_transaction_uses_cash_effect():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.PLN)
    t = DummyTransaction(date=date, account_id=1, amount=a)

    acc = Account.from_transactions(info, [t])

    assert acc.cash_balance == Money(Decimal(1000), Currency.PLN)
    assert acc.positions == {}


def test_account_from_transactions_custom_transaction_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(1000), Currency.USD)
    t = DummyTransaction(date=date, account_id=1, amount=a)

    with pytest.raises(ValueError):
        Account.from_transactions(info, [t])


def test_account_from_transactions_duplicate_external_id():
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
        Account.from_transactions(info, [ct1, ct2])


def test_account_from_transactions_duplicate_external_id_after_strip():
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
        external_id=" 123456 ",
    )

    with pytest.raises(ValueError, match=r"(?i)external.?id"):
        Account.from_transactions(info, [ct1, ct2])


def test_account_from_transactions_duplicate_external_id_trade_and_cash():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    deposit = Money(Decimal(1000), Currency.USD)
    a = Money(Decimal(200), Currency.USD)
    ct = CashTransaction(
        date=date1,
        account_id=1,
        amount=deposit,
        type=CashTransactionType.DEPOSIT,
        external_id="123456",
    )
    t = Trade(
        date=date2,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
        external_id="123456",
    )

    with pytest.raises(ValueError, match=r"(?i)external.?id"):
        Account.from_transactions(info, [ct, t])


def test_account_from_transactions_external_id_different_case():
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
        external_id="abc123",
    )
    ct2 = CashTransaction(
        date=date2,
        account_id=1,
        amount=a2,
        type=CashTransactionType.DEPOSIT,
        external_id="ABC123",
    )

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.cash_balance == Money(Decimal(1300), Currency.PLN)


def test_account_from_transactions_identical_without_external_id():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(200), Currency.USD)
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
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    acc = Account.from_transactions(info, [t1, t2])

    assert acc.positions["NVDA"].quantity == Decimal(2)
    assert acc.cash_balance == Money(Decimal(-400), Currency.USD)


def test_account_from_transactions_identical_with_different_external_ids():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(200), Currency.USD)
    t1 = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
        external_id="123456",
    )
    t2 = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
        external_id="123457",
    )

    acc = Account.from_transactions(info, [t1, t2])

    assert acc.positions["NVDA"].quantity == Decimal(2)
    assert acc.cash_balance == Money(Decimal(-400), Currency.USD)


def test_account_from_transactions_fees_empty_list():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)

    acc = Account.from_transactions(info, [])

    assert acc.fees == Money(Decimal(0), Currency.USD)


def test_account_from_transactions_fees_zero_without_fee_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    deposit = Money(Decimal(1000), Currency.PLN)
    transfer = Money(Decimal(500), Currency.PLN)
    a = Money(Decimal("190.12"), Currency.USD)
    sa = Money(Decimal("760.48"), Currency.PLN)
    ct1 = CashTransaction(
        date=date, account_id=1, amount=deposit, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date, account_id=1, amount=transfer, type=CashTransactionType.TRANSFER_IN
    )
    t = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=sa,
    )

    acc = Account.from_transactions(info, [ct1, ct2, t])

    assert acc.fees == Money(Decimal(0), Currency.PLN)


def test_account_from_transactions_one_fee():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    deposit = Money(Decimal(1000), Currency.PLN)
    fee = Money(Decimal("12.50"), Currency.PLN)
    ct1 = CashTransaction(
        date=date1, account_id=1, amount=deposit, type=CashTransactionType.DEPOSIT
    )
    ct2 = CashTransaction(
        date=date2, account_id=1, amount=fee, type=CashTransactionType.FEE
    )

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.fees == Money(Decimal("12.50"), Currency.PLN)
    assert acc.cash_balance == Money(Decimal("987.50"), Currency.PLN)
    assert acc.positions == {}


def test_account_from_transactions_several_fees_are_summed():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a1 = Money(Decimal("12.50"), Currency.PLN)
    a2 = Money(Decimal("0.75"), Currency.PLN)
    ct1 = CashTransaction(
        date=date1, account_id=1, amount=a1, type=CashTransactionType.FEE
    )
    ct2 = CashTransaction(
        date=date2, account_id=1, amount=a2, type=CashTransactionType.FEE
    )

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.fees == Money(Decimal("13.25"), Currency.PLN)
    assert acc.cash_balance == Money(Decimal("-13.25"), Currency.PLN)


def test_account_from_transactions_withdrawal_not_counted_as_fee():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    withdrawal = Money(Decimal(300), Currency.PLN)
    fee = Money(Decimal(5), Currency.PLN)
    ct1 = CashTransaction(
        date=date1,
        account_id=1,
        amount=withdrawal,
        type=CashTransactionType.WITHDRAWAL,
    )
    ct2 = CashTransaction(
        date=date2, account_id=1, amount=fee, type=CashTransactionType.FEE
    )

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.fees == Money(Decimal(5), Currency.PLN)
    assert acc.cash_balance == Money(Decimal(-305), Currency.PLN)


def test_account_from_transactions_transfer_out_not_counted_as_fee():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    transfer = Money(Decimal(300), Currency.PLN)
    fee = Money(Decimal(5), Currency.PLN)
    ct1 = CashTransaction(
        date=date1,
        account_id=1,
        amount=transfer,
        type=CashTransactionType.TRANSFER_OUT,
    )
    ct2 = CashTransaction(
        date=date2, account_id=1, amount=fee, type=CashTransactionType.FEE
    )

    acc = Account.from_transactions(info, [ct1, ct2])

    assert acc.fees == Money(Decimal(5), Currency.PLN)
    assert acc.cash_balance == Money(Decimal(-305), Currency.PLN)


def test_account_from_transactions_fee_with_trade():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a = Money(Decimal("190.12"), Currency.USD)
    sa = Money(Decimal("760.48"), Currency.PLN)
    fee = Money(Decimal(5), Currency.PLN)
    t = Trade(
        date=date1,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=sa,
    )
    ct = CashTransaction(
        date=date2, account_id=1, amount=fee, type=CashTransactionType.FEE
    )

    acc = Account.from_transactions(info, [t, ct])

    assert acc.fees == Money(Decimal(5), Currency.PLN)
    assert acc.cash_balance == Money(Decimal("-765.48"), Currency.PLN)
    assert acc.positions["NVDA"].quantity == Decimal(1)
    assert acc.positions["NVDA"].cost_basis == Money(Decimal("190.12"), Currency.USD)
    assert acc.positions["NVDA"].realized_pnl == Money(Decimal(0), Currency.USD)


def test_account_from_transactions_fee_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(5), Currency.USD)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.FEE
    )

    with pytest.raises(ValueError, match="differs from account currency"):
        Account.from_transactions(info, [ct])


def test_account_from_transactions_fee_duplicate_external_id():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    a = Money(Decimal(5), Currency.PLN)
    ct1 = CashTransaction(
        date=date1,
        account_id=1,
        amount=a,
        type=CashTransactionType.FEE,
        external_id="123456",
    )
    ct2 = CashTransaction(
        date=date2,
        account_id=1,
        amount=a,
        type=CashTransactionType.FEE,
        external_id="123456",
    )

    with pytest.raises(ValueError, match=r"(?i)external.?id"):
        Account.from_transactions(info, [ct1, ct2])


def test_account_from_transactions_info_wrong_type():
    with pytest.raises(TypeError, match="Account info"):
        Account.from_transactions(1, [])


def test_account_from_transactions_dividends_empty_list():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    acc = Account.from_transactions(info, [])

    assert acc.dividends == {}
    assert acc.withholding_taxes == {}


def test_account_from_transactions_dividend_payout():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("20"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )

    acc = Account.from_transactions(info, [d1])

    assert acc.dividends == {"NVDA": Money(Decimal("20"), Currency.PLN)}
    assert acc.withholding_taxes == {}
    assert acc.cash_balance == Money(Decimal("20"), Currency.PLN)
    assert acc.fees == Money(Decimal("0"), Currency.PLN)
    assert acc.positions == {}


def test_account_from_transactions_withholding_tax():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d1 = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("3"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    acc = Account.from_transactions(info, [d1])

    assert acc.withholding_taxes == {"NVDA": Money(Decimal("3"), Currency.PLN)}
    assert acc.dividends == {}
    assert acc.cash_balance == Money(Decimal("-3"), Currency.PLN)
    assert acc.fees == Money(Decimal("0"), Currency.PLN)


def test_account_from_transactions_dividend_and_tax_are_kept_separately():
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

    acc = Account.from_transactions(info, [d1, d2])

    assert acc.dividends == {"NVDA": Money(Decimal("20"), Currency.PLN)}
    assert acc.withholding_taxes == {"NVDA": Money(Decimal("3"), Currency.PLN)}
    assert acc.cash_balance == Money(Decimal("17"), Currency.PLN)


def test_account_from_transactions_several_dividends_are_summed():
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
        ticker="nvda",
        amount=Money(Decimal("0.75"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )

    acc = Account.from_transactions(info, [d1, d2])

    assert acc.dividends == {"NVDA": Money(Decimal("20.75"), Currency.PLN)}
    assert acc.cash_balance == Money(Decimal("20.75"), Currency.PLN)


def test_account_from_transactions_several_withholding_taxes_are_summed():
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
        ticker="NVDA",
        amount=Money(Decimal("0.75"), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )

    acc = Account.from_transactions(info, [d1, d2])

    assert acc.withholding_taxes == {"NVDA": Money(Decimal("3.75"), Currency.PLN)}
    assert acc.cash_balance == Money(Decimal("-3.75"), Currency.PLN)


def test_account_from_transactions_dividends_two_tickers():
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
        ticker="AAPL",
        amount=Money(Decimal("7"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )

    acc = Account.from_transactions(info, [d1, d2])

    assert acc.dividends == {
        "NVDA": Money(Decimal("20"), Currency.PLN),
        "AAPL": Money(Decimal("7"), Currency.PLN),
    }


def test_account_from_transactions_dividend_with_trade():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal("190.12"), Currency.USD)
    sa = Money(Decimal("760.48"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=sa,
    )
    d = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("20"), Currency.PLN),
        type=DividendTransactionType.PAYOUT,
    )

    acc = Account.from_transactions(info, [t, d])

    assert acc.dividends == {"NVDA": Money(Decimal(20), Currency.PLN)}
    assert acc.cash_balance == Money(Decimal("-740.48"), Currency.PLN)
    assert acc.positions["NVDA"].cost_basis == Money(Decimal("190.12"), Currency.USD)
    assert acc.positions["NVDA"].realized_pnl == Money(Decimal(0), Currency.USD)


def test_account_from_transactions_dividend_in_other_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    d = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal("5"), Currency.USD),
        type=DividendTransactionType.PAYOUT,
    )

    with pytest.raises(ValueError, match="differs from account currency"):
        Account.from_transactions(info, [d])


def test_account_is_frozen():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    acc = Account.from_transactions(info, [])

    with pytest.raises(FrozenInstanceError):
        acc.cash_balance = Money(Decimal(100), Currency.PLN)


# Account dividend totals tests


def test_account_total_dividends_empty():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    acc = Account.from_transactions(info, [])

    assert acc.total_dividends == Money(Decimal(0), Currency.USD)


def test_account_total_dividends_several_tickers():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {
        "NVDA": Money(Decimal(20), Currency.PLN),
        "AAPL": Money(Decimal("7.50"), Currency.PLN),
    }
    fees = Money(Decimal(0), Currency.PLN)

    acc = Account(info, {}, cash, dividends, {}, fees)

    assert acc.total_dividends == Money(Decimal("27.50"), Currency.PLN)


def test_account_total_withholding_tax_empty():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    acc = Account.from_transactions(info, [])

    assert acc.total_withholding_tax == Money(Decimal(0), Currency.USD)


def test_account_total_withholding_tax_several_tickers():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    taxes = {
        "NVDA": Money(Decimal(3), Currency.PLN),
        "AAPL": Money(Decimal("1.13"), Currency.PLN),
    }
    fees = Money(Decimal(0), Currency.PLN)

    acc = Account(info, {}, cash, {}, taxes, fees)

    assert acc.total_withholding_tax == Money(Decimal("4.13"), Currency.PLN)


def test_account_net_dividends_empty():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    acc = Account.from_transactions(info, [])

    assert acc.net_dividends == Money(Decimal(0), Currency.USD)


def test_account_net_dividends_is_dividends_minus_tax():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    dividends = {
        "NVDA": Money(Decimal(20), Currency.PLN),
        "AAPL": Money(Decimal("7.50"), Currency.PLN),
    }
    taxes = {"NVDA": Money(Decimal(3), Currency.PLN)}
    fees = Money(Decimal(5), Currency.PLN)

    acc = Account(info, {}, cash, dividends, taxes, fees)

    assert acc.net_dividends == Money(Decimal("24.50"), Currency.PLN)


def test_account_net_dividends_negative_with_tax_only():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal(1000), Currency.PLN)
    taxes = {"NVDA": Money(Decimal(3), Currency.PLN)}
    fees = Money(Decimal(0), Currency.PLN)

    acc = Account(info, {}, cash, {}, taxes, fees)

    assert acc.net_dividends == Money(Decimal(-3), Currency.PLN)
