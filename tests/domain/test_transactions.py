from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    DividendTransaction,
    DividendTransactionType,
    Side,
    Trade,
    Transaction,
)


# Minimal concrete subclass:
# Transaction is abstract, base validation is tested through it
class DummyTransaction(Transaction):
    @property
    def cash_effect(self) -> Money:
        return Money(Decimal(1), Currency.PLN)

    def with_account_currency(
        self, target: Currency, rate: Decimal
    ) -> DummyTransaction:
        return self


def test_transaction_create():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = DummyTransaction(date=date, account_id=acc_id)

    assert t.date == date
    assert t.account_id == 1


def test_transaction_create_invalid_date():
    acc_id = 1
    with pytest.raises(TypeError):
        DummyTransaction(date="2025-13-24", account_id=acc_id)


def test_transaction_create_date_without_time_zone():
    date = datetime(2025, 11, 25, 12, 0)

    with pytest.raises(ValueError, match="time zone"):
        DummyTransaction(date=date, account_id=1)


def test_transaction_create_date_is_converted_to_utc():
    date = datetime(2025, 11, 25, 13, 0, tzinfo=timezone(timedelta(hours=1)))
    t = DummyTransaction(date=date, account_id=1)

    assert t.date.tzinfo is UTC
    assert t.date.hour == 12
    assert t.date == date


def test_transaction_account_id_wrong_type():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id="1")

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=1.0)

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=None)


def test_transaction_account_id_is_true():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = True

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_account_id_is_false():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = False

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_account_id_is_zero():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 0

    with pytest.raises(ValueError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_account_id_is_negative():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = -1

    with pytest.raises(ValueError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_is_frozen():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = DummyTransaction(date=date, account_id=acc_id)

    with pytest.raises(FrozenInstanceError):
        t.account_id = 2


def test_transaction_is_abstract():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1

    with pytest.raises(TypeError):
        Transaction(date=date, account_id=acc_id)


def test_transaction_subclass_without_cash_effect_is_abstract():
    class NoCashEffectTransaction(Transaction):
        def with_account_currency(self, target, rate):
            return self

    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1

    with pytest.raises(TypeError):
        NoCashEffectTransaction(date=date, account_id=acc_id)


def test_transaction_subclass_without_with_account_currency_is_abstract():
    class NoConversionTransaction(Transaction):
        @property
        def cash_effect(self) -> Money:
            return Money(Decimal(1), Currency.PLN)

    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1

    with pytest.raises(TypeError):
        NoConversionTransaction(date=date, account_id=acc_id)


def test_transaction_external_id_default_none():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    t = DummyTransaction(date=date, account_id=1)

    assert t.external_id is None


def test_transaction_external_id_whitespace_is_stripped():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    t = DummyTransaction(date=date, account_id=1, external_id=" \t123456\n")

    assert t.external_id == "123456"


def test_transaction_external_id_case_is_preserved():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    t = DummyTransaction(date=date, account_id=1, external_id="aBc123")

    assert t.external_id == "aBc123"


def test_transaction_external_id_wrong_type():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)

    with pytest.raises(TypeError, match=r"(?i)external.?id"):
        DummyTransaction(date=date, account_id=1, external_id=123456)


def test_transaction_external_id_empty():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)

    with pytest.raises(ValueError, match=r"(?i)external.?id"):
        DummyTransaction(date=date, account_id=1, external_id="")


def test_transaction_external_id_whitespace():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)

    with pytest.raises(ValueError, match=r"(?i)external.?id"):
        DummyTransaction(date=date, account_id=1, external_id="   ")


# Trade tests


def test_trade_create():
    a = Money(Decimal("380.24"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(2)
    s = Side.BUY
    sa = Money(Decimal("1520.96"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )

    assert t.date == date
    assert t.instrument_amount == a
    assert t.account_id == 1
    assert t.ticker == "NVDA"
    assert t.quantity == q
    assert t.side == Side.BUY
    assert t.settlement_amount == Money(Decimal("1520.96"), Currency.PLN)
    assert t.price_per_share == Money(Decimal("190.12"), Currency.USD)


def test_trade_settlement_amount_same_currency_as_amount():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(1)
    s = Side.BUY
    sa = Money(Decimal("190.12"), Currency.USD)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )

    assert t.settlement_amount == a


def test_trade_instrument_amount_wrong_type():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=Decimal("190.12"),
            settlement_amount=sa,
        )

    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=190.12,
            settlement_amount=sa,
        )

    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=None,
            settlement_amount=sa,
        )


def test_trade_instrument_amount_is_negative():
    a = Money(Decimal("-190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_instrument_amount_is_zero():
    a = Money(Decimal(0), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_settlement_amount_wrong_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY

    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=Decimal("760.48"),
        )

    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=760.48,
        )

    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=None,
        )


def test_trade_settlement_amount_is_negative():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("-760.48"), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_settlement_amount_is_zero():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal(0), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_settlement_amount_is_frozen():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )

    with pytest.raises(FrozenInstanceError):
        t.settlement_amount = Money(Decimal(800), Currency.PLN)


def test_trade_create_invalid_account_id():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id="1",
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=0,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_create_empty_ticker():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = ""
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)
    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_create_wrong_side_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = "BUY"
    sa = Money(Decimal("760.48"), Currency.PLN)
    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_quantity_wrong_type():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = 0.4762
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)
    with pytest.raises(TypeError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_create_negative_quantity():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("-0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_create_quantity_zero():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(0)
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_create_quantity_nan():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("NaN")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_create_quantity_infinity():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("Infinity")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)

    with pytest.raises(ValueError):
        Trade(
            date=date,
            account_id=acc_id,
            ticker=ticker,
            quantity=q,
            side=s,
            instrument_amount=a,
            settlement_amount=sa,
        )


def test_trade_ticker_is_upper():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "nvda"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )

    assert t.ticker == "NVDA"


def test_trade_is_frozen():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("760.48"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )

    with pytest.raises(FrozenInstanceError):
        t.ticker = "AAPL"


def test_trade_external_id():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    sa = Money(Decimal("760.48"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=sa,
        external_id=" 123456 ",
    )

    assert t.external_id == "123456"


# CashTransaction tests


def test_cash_transaction_create():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.amount == a
    assert ct.account_id == 1
    assert ct.type == CashTransactionType.DEPOSIT
    assert ct.date == datetime(2025, 11, 25, 12, 0, tzinfo=UTC)


def test_cash_transaction_create_invalid_account_id():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    t = CashTransactionType.DEPOSIT

    with pytest.raises(TypeError):
        CashTransaction(date=date, account_id="1", amount=a, type=t)

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=0, amount=a, type=t)


def test_cash_transaction_invalid_type():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = "DEPOSIT"
    with pytest.raises(TypeError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_create_invalid_money_type():
    a = 190.12
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(TypeError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_amount_is_negative():
    a = Money(Decimal("-190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_amount_is_zero():
    a = Money(Decimal(0), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_is_frozen():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.DEPOSIT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    with pytest.raises(FrozenInstanceError):
        ct.type = CashTransactionType.WITHDRAWAL


def test_cash_transaction_external_id():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    t = CashTransactionType.DEPOSIT
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=t, external_id=" 123456 "
    )

    assert ct.external_id == "123456"


def test_cash_transaction_cash_effect_deposit():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.DEPOSIT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_transfer_in():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.TRANSFER_IN
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_withdrawal():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.WITHDRAWAL
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("-190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_transfer_out():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.TRANSFER_OUT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("-190.12"), Currency.PLN)


def test_cash_transaction_type_fee_value():
    assert CashTransactionType.FEE.value == "FEE"


def test_cash_transaction_cash_effect_fee():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.FEE
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("-190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_interest():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.INTEREST
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_interest_tax():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.INTEREST_TAX
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("-190.12"), Currency.PLN)


def test_trade_cash_effect_buy():
    a = Money(Decimal("380.24"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(2)
    s = Side.BUY
    sa = Money(Decimal("1520.96"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )

    assert t.cash_effect == Money(Decimal("-1520.96"), Currency.PLN)


def test_trade_cash_effect_sell():
    a = Money(Decimal("380.24"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(2)
    s = Side.SELL
    sa = Money(Decimal("1520.96"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )

    assert t.cash_effect == Money(Decimal("1520.96"), Currency.PLN)


def test_trade_cash_effect_unsupported_side():
    a = Money(Decimal("380.24"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal(2)
    s = Side.BUY
    sa = Money(Decimal("1520.96"), Currency.PLN)
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker=ticker,
        quantity=q,
        side=s,
        instrument_amount=a,
        settlement_amount=sa,
    )
    # bypass frozen + __post_init__ validation to reach the fallback branch
    object.__setattr__(t, "side", "RANDOM")

    with pytest.raises(ValueError):
        t.cash_effect  # noqa: B018


def test_cash_transaction_cash_effect_unsupported_type():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = CashTransactionType.DEPOSIT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)
    # bypass frozen + __post_init__ validation to reach the fallback branch
    object.__setattr__(ct, "type", "RANDOM")

    with pytest.raises(ValueError):
        ct.cash_effect  # noqa: B018


# DividendTransaction tests


def test_dividend_transaction_create():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT
    dt = DividendTransaction(
        date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
    )

    assert dt.date == date
    assert dt.account_id == 1
    assert dt.ticker == "NVDA"
    assert dt.amount == a
    assert dt.type == DividendTransactionType.PAYOUT


def test_dividend_transaction_ticker_is_upper():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "nvda"
    t = DividendTransactionType.PAYOUT
    dt = DividendTransaction(
        date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
    )

    assert dt.ticker == "NVDA"


def test_dividend_transaction_ticker_whitespace_is_stripped():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = " \tNVDA\n"
    t = DividendTransactionType.PAYOUT
    dt = DividendTransaction(
        date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
    )

    assert dt.ticker == "NVDA"


def test_dividend_transaction_ticker_wrong_type():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = 123
    t = DividendTransactionType.PAYOUT

    with pytest.raises(TypeError, match="Ticker"):
        DividendTransaction(
            date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
        )


def test_dividend_transaction_ticker_empty():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = ""
    t = DividendTransactionType.PAYOUT

    with pytest.raises(ValueError, match="Ticker"):
        DividendTransaction(
            date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
        )


def test_dividend_transaction_ticker_whitespace():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "   "
    t = DividendTransactionType.PAYOUT

    with pytest.raises(ValueError, match="Ticker"):
        DividendTransaction(
            date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
        )


def test_dividend_transaction_amount_wrong_type():
    a = Decimal("12.50")
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT

    with pytest.raises(TypeError, match="Amount"):
        DividendTransaction(
            date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
        )


def test_dividend_transaction_amount_is_negative():
    a = Money(Decimal("-12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT

    with pytest.raises(ValueError, match="Amount"):
        DividendTransaction(
            date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
        )


def test_dividend_transaction_amount_is_zero():
    a = Money(Decimal(0), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT

    with pytest.raises(ValueError, match="Amount"):
        DividendTransaction(
            date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
        )


def test_dividend_transaction_invalid_type():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = "PAYOUT"

    with pytest.raises(TypeError, match="DividendTransactionType"):
        DividendTransaction(
            date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
        )


def test_dividend_transaction_create_invalid_account_id():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT

    with pytest.raises(TypeError, match="Account id"):
        DividendTransaction(date=date, account_id="1", ticker=ticker, amount=a, type=t)

    with pytest.raises(ValueError, match="Account id"):
        DividendTransaction(date=date, account_id=0, ticker=ticker, amount=a, type=t)


def test_dividend_transaction_external_id():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT
    dt = DividendTransaction(
        date=date,
        account_id=1,
        ticker=ticker,
        amount=a,
        type=t,
        external_id=" 123456 ",
    )

    assert dt.external_id == "123456"


def test_dividend_transaction_is_frozen():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT
    dt = DividendTransaction(
        date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
    )

    with pytest.raises(FrozenInstanceError):
        dt.type = DividendTransactionType.WITHHOLDING_TAX


def test_dividend_transaction_cash_effect_payout():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT
    dt = DividendTransaction(
        date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
    )

    assert dt.cash_effect == Money(Decimal("12.50"), Currency.PLN)


def test_dividend_transaction_cash_effect_withholding_tax():
    a = Money(Decimal("1.88"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.WITHHOLDING_TAX
    dt = DividendTransaction(
        date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
    )

    assert dt.cash_effect == Money(Decimal("-1.88"), Currency.PLN)


def test_dividend_transaction_cash_effect_unsupported_type():
    a = Money(Decimal("12.50"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    ticker = "NVDA"
    t = DividendTransactionType.PAYOUT
    dt = DividendTransaction(
        date=date, account_id=acc_id, ticker=ticker, amount=a, type=t
    )
    # bypass frozen + __post_init__ validation to reach the fallback branch
    object.__setattr__(dt, "type", "RANDOM")

    with pytest.raises(ValueError):
        dt.cash_effect  # noqa: B018


# with_account_currency tests


def test_trade_with_account_currency():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    t = Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=Money(Decimal(200), Currency.USD),
        settlement_amount=Money(Decimal(180), Currency.EUR),
        external_id="123",
    )

    converted = t.with_account_currency(Currency.PLN, Decimal("4.25"))

    # Only the settlement amount changes
    assert converted == Trade(
        date=date,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=Money(Decimal(200), Currency.USD),
        settlement_amount=Money(Decimal(765), Currency.PLN),
        external_id="123",
    )


def test_trade_with_account_currency_original_unchanged():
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

    t.with_account_currency(Currency.PLN, Decimal(4))

    assert t.settlement_amount == a


def test_cash_transaction_with_account_currency():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    ct = CashTransaction(
        date=date,
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.WITHDRAWAL,
        external_id="123",
    )

    converted = ct.with_account_currency(Currency.PLN, Decimal("3.50"))

    assert converted == CashTransaction(
        date=date,
        account_id=1,
        amount=Money(Decimal(350), Currency.PLN),
        type=CashTransactionType.WITHDRAWAL,
        external_id="123",
    )


def test_dividend_transaction_with_account_currency():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    dt = DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(10), Currency.USD),
        type=DividendTransactionType.WITHHOLDING_TAX,
        external_id="123",
    )

    converted = dt.with_account_currency(Currency.PLN, Decimal("3.50"))

    assert converted == DividendTransaction(
        date=date,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(35), Currency.PLN),
        type=DividendTransactionType.WITHHOLDING_TAX,
        external_id="123",
    )


def test_transaction_with_account_currency_same_currency_rate_not_one():
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.PLN)
    ct = CashTransaction(
        date=date, account_id=1, amount=a, type=CashTransactionType.DEPOSIT
    )

    with pytest.raises(ValueError):
        ct.with_account_currency(Currency.PLN, Decimal(4))
