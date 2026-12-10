from dataclasses import FrozenInstanceError
from datetime import datetime
from decimal import Decimal

import pytest

from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    Side,
    Trade,
    Transaction,
)


# Minimal concrete subclass: Transaction is abstract, base validation is tested through it
class DummyTransaction(Transaction):
    @property
    def cash_effect(self) -> Money:
        return Money(Decimal(1), Currency.PLN)


def test_transaction_create():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = DummyTransaction(date=date, account_id=acc_id)

    assert t.date == date
    assert t.account_id == 1


def test_transaction_create_invalid_date():
    acc_id = 1
    with pytest.raises(TypeError):
        DummyTransaction(date="2025-13-24", account_id=acc_id)


def test_transaction_account_id_wrong_type():
    date = datetime(2025, 11, 25, 12, 0)

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id="1")

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=1.0)

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=None)


def test_transaction_account_id_is_true():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = True

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_account_id_is_false():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = False

    with pytest.raises(TypeError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_account_id_is_zero():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 0

    with pytest.raises(ValueError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_account_id_is_negative():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = -1

    with pytest.raises(ValueError):
        DummyTransaction(date=date, account_id=acc_id)


def test_transaction_is_frozen():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = DummyTransaction(date=date, account_id=acc_id)

    with pytest.raises(FrozenInstanceError):
        t.account_id = 2


def test_transaction_is_abstract():
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1

    with pytest.raises(TypeError):
        Transaction(date=date, account_id=acc_id)


def test_transaction_subclass_without_cash_effect_is_abstract():
    class NoCashEffectTransaction(Transaction):
        pass

    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1

    with pytest.raises(TypeError):
        NoCashEffectTransaction(date=date, account_id=acc_id)


# Trade tests


def test_trade_create():
    a = Money(Decimal("380.24"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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


def test_trade_instrument_amount_is_nan():
    a = Money(Decimal("NaN"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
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


def test_trade_instrument_amount_is_infinity():
    a = Money(Decimal("Infinity"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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


def test_trade_settlement_amount_is_nan():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("NaN"), Currency.PLN)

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


def test_trade_settlement_amount_is_infinity():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    ticker = "NVDA"
    q = Decimal("0.4762")
    s = Side.BUY
    sa = Money(Decimal("Infinity"), Currency.PLN)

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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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


# CashTransaction tests


def test_cash_transaction_create():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.amount == a
    assert ct.account_id == 1
    assert ct.type == CashTransactionType.DEPOSIT
    assert ct.date == datetime(2025, 11, 25, 12, 0)


def test_cash_transaction_create_invalid_account_id():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    t = CashTransactionType.DEPOSIT

    with pytest.raises(TypeError):
        CashTransaction(date=date, account_id="1", amount=a, type=t)

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=0, amount=a, type=t)


def test_cash_transaction_invalid_type():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = "DEPOSIT"
    with pytest.raises(TypeError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_create_invalid_money_type():
    a = 190.12
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(TypeError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_amount_is_negative():
    a = Money(Decimal("-190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_amount_is_zero():
    a = Money(Decimal(0), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_amount_is_nan():
    a = Money(Decimal("NaN"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_amount_is_infinity():
    a = Money(Decimal("Infinity"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT

    with pytest.raises(ValueError):
        CashTransaction(date=date, account_id=acc_id, amount=a, type=t)


def test_cash_transaction_is_frozen():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    with pytest.raises(FrozenInstanceError):
        ct.type = CashTransactionType.WITHDRAWAL


def test_cash_transaction_cash_effect_deposit():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_transfer_in():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.TRANSFER_IN
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_withdrawal():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.WITHDRAWAL
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("-190.12"), Currency.PLN)


def test_cash_transaction_cash_effect_transfer_out():
    a = Money(Decimal("190.12"), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.TRANSFER_OUT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)

    assert ct.cash_effect == Money(Decimal("-190.12"), Currency.PLN)


def test_trade_cash_effect_buy():
    a = Money(Decimal("380.24"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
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
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = CashTransactionType.DEPOSIT
    ct = CashTransaction(date=date, account_id=acc_id, amount=a, type=t)
    # bypass frozen + __post_init__ validation to reach the fallback branch
    object.__setattr__(ct, "type", "RANDOM")

    with pytest.raises(ValueError):
        ct.cash_effect  # noqa: B018
