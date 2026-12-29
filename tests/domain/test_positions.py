from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
from portfolio_tracker.domain.transactions import Side, Trade


def test_position_create():
    p = Position(
        ticker="NVDA",
        quantity=Decimal("0.4762"),
        cost_basis=Money(Decimal("192.16"), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal("192.16"), Currency.USD),
        account_realized_pnl=Money(Decimal(0), Currency.USD),
        account_realized_price_pnl=Money(Decimal(0), Currency.USD),
    )
    assert p.ticker == "NVDA"
    assert p.quantity == Decimal("0.4762")
    assert p.cost_basis == Money(Decimal("192.16"), Currency.USD)
    assert p.realized_pnl == Money(Decimal(0), Currency.USD)
    assert p.account_cost_basis == Money(Decimal("192.16"), Currency.USD)
    assert p.account_realized_pnl == Money(Decimal(0), Currency.USD)


def test_position_ticker_is_normalized():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="  nvda ",
        quantity=Decimal("0.4762"),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    assert p.ticker == "NVDA"


def test_position_wrong_ticker_type():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(TypeError):
        Position(
            ticker=123,
            quantity=Decimal("0.4762"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_wrong_quantity_type():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(TypeError):
        Position(
            ticker="NVDA",
            quantity=0.4762,
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_negative_quantity():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA",
            quantity=Decimal(-1),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_wrong_cost_basis_type():
    with pytest.raises(TypeError):
        Position(
            ticker="NVDA",
            quantity=Decimal("0.4762"),
            cost_basis=Decimal("192.16"),
            realized_pnl=Money(Decimal(0), Currency.USD),
            account_cost_basis=Money(Decimal("192.16"), Currency.USD),
            account_realized_pnl=Money(Decimal(0), Currency.USD),
            account_realized_price_pnl=Money(Decimal(0), Currency.USD),
        )


def test_position_cost_basis_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA",
            quantity=Decimal("0.4762"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=Money(Decimal("192.16"), Currency.USD),
            account_realized_pnl=Money(Decimal(0), Currency.USD),
            account_realized_price_pnl=Money(Decimal(0), Currency.USD),
        )


def test_position_cost_basis_is_negative():
    m = Money(Decimal("-192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA",
            quantity=Decimal("0.4762"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=Money(Decimal("192.16"), Currency.USD),
            account_realized_pnl=Money(Decimal(0), Currency.USD),
            account_realized_price_pnl=Money(Decimal(0), Currency.USD),
        )


def test_position_is_frozen():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal("0.4762"),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    with pytest.raises(FrozenInstanceError):
        p.quantity = Decimal(1)


def test_position_average_cost():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    assert p.average_cost == Money(Decimal(150), Currency.USD)


def test_position_from_trades_one_trade():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal("0.4762"),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    p = Position.from_trades([t])

    assert p.ticker == "NVDA"
    assert p.quantity == Decimal("0.4762")
    assert p.cost_basis == a


def test_position_from_trades_two_trades():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(200), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    p = Position.from_trades([t1, t2])

    assert p.ticker == "NVDA"
    assert p.quantity == Decimal(2)
    assert p.cost_basis == Money(Decimal(300), Currency.USD)
    assert p.average_cost == Money(Decimal(150), Currency.USD)


def test_position_from_trades_empty_list():
    with pytest.raises(ValueError):
        Position.from_trades([])


def test_position_from_trades_different_tickers():
    a = Money(Decimal(100), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )
    t2 = Trade(
        date=date,
        account_id=acc_id,
        ticker="AAPL",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_from_trades_different_currencies():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(100), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    with pytest.raises(ValueError, match="All trades must be in the same currency"):
        Position.from_trades([t1, t2])


def test_position_empty_ticker():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="",
            quantity=Decimal("0.4762"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_whitespace_ticker():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="   ",
            quantity=Decimal("0.4762"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_realized_pnl_can_be_negative():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(-50), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal("0.4762"),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    assert p.realized_pnl == pnl


def test_position_wrong_realized_pnl_type():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(TypeError):
        Position(
            ticker="NVDA",
            quantity=Decimal("0.4762"),
            cost_basis=m,
            realized_pnl=Decimal(50),
            account_cost_basis=m,
            account_realized_pnl=Money(Decimal(0), Currency.USD),
            account_realized_price_pnl=Money(Decimal(0), Currency.USD),
        )


def test_position_realized_pnl_different_currency():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(50), Currency.PLN)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA",
            quantity=Decimal("0.4762"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=Money(Decimal(0), Currency.USD),
            account_realized_price_pnl=Money(Decimal(0), Currency.USD),
        )


def test_position_from_trades_only_buys_realized_pnl_is_zero():
    a = Money(Decimal(100), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )

    p = Position.from_trades([t])

    assert p.realized_pnl == Money(Decimal(0), Currency.USD)


def test_position_from_trades_sell_with_profit():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(400), Currency.USD)
    a3 = Money(Decimal(300), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    date3 = datetime(2025, 11, 27, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )
    t3 = Trade(
        date=date3,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a3,
        settlement_amount=a3,
    )

    p = Position.from_trades([t1, t2, t3])

    assert p.quantity == Decimal(3)
    assert p.cost_basis == Money(Decimal(450), Currency.USD)
    assert p.average_cost == Money(Decimal(150), Currency.USD)
    assert p.realized_pnl == Money(Decimal(150), Currency.USD)


def test_position_from_trades_sell_with_loss():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(50), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(1)
    assert p.cost_basis == Money(Decimal(100), Currency.USD)
    assert p.realized_pnl == Money(Decimal(-50), Currency.USD)


def test_position_from_trades_sell_with_profit_uses_instrument_amount():
    a1 = Money(Decimal(300), Currency.USD)
    sa1 = Money(Decimal(1200), Currency.PLN)
    a2 = Money(Decimal(400), Currency.USD)
    sa2 = Money(Decimal(1600), Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(0)
    assert p.cost_basis == Money(Decimal(0), Currency.USD)
    assert p.realized_pnl == Money(Decimal(100), Currency.USD)


def test_position_from_trades_sell_with_loss_uses_instrument_amount():
    a1 = Money(Decimal(300), Currency.USD)
    sa1 = Money(Decimal(1200), Currency.PLN)
    a2 = Money(Decimal(100), Currency.USD)
    sa2 = Money(Decimal(400), Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(1)
    assert p.cost_basis == Money(Decimal(150), Currency.USD)
    assert p.realized_pnl == Money(Decimal(-50), Currency.USD)


def test_position_from_trades_sell_more_than_held():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(3),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_from_trades_sell_before_buy():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(200), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_from_trades_unsorted_trades():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(150), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    p = Position.from_trades([t2, t1])

    assert p.quantity == Decimal(1)
    assert p.cost_basis == Money(Decimal(100), Currency.USD)


def test_position_from_trades_repeated_hour_on_time_change():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(120), Currency.USD)
    warsaw = ZoneInfo("Europe/Warsaw")
    # 02:00-03:00 happens twice that night, fold=1 is the second time
    date1 = datetime(2026, 10, 25, 2, 50, tzinfo=warsaw)
    date2 = datetime(2026, 10, 25, 2, 10, tzinfo=warsaw, fold=1)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    p = Position.from_trades([t2, t1])

    assert p.quantity == Decimal(0)
    assert p.realized_pnl == Money(Decimal(20), Currency.USD)


def test_position_from_trades_same_date_buy_then_sell():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(120), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(0)
    assert p.cost_basis == Money(Decimal(0), Currency.USD)
    assert p.realized_pnl == Money(Decimal(20), Currency.USD)


def test_position_from_trades_same_date_sell_then_buy():
    a1 = Money(Decimal(120), Currency.USD)
    a2 = Money(Decimal(100), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_closed_create():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    assert p.quantity == Decimal(0)
    assert p.cost_basis == m


def test_position_quantity_zero_with_positive_cost_basis():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA",
            quantity=Decimal(0),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=Money(Decimal(0), Currency.USD),
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_closed_average_cost_is_none():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    assert p.average_cost is None


def test_position_closed_keeps_realized_pnl():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(100), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    assert p.realized_pnl == pnl


def test_position_from_trades_sell_all():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(0)
    assert p.cost_basis == Money(Decimal(0), Currency.USD)
    assert p.realized_pnl == Money(Decimal(100), Currency.USD)
    assert p.average_cost is None


def test_position_from_trades_sell_all_in_parts():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(50), Currency.USD)
    a3 = Money(Decimal(100), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    date3 = datetime(2025, 11, 27, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(3),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )
    t3 = Trade(
        date=date3,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.SELL,
        instrument_amount=a3,
        settlement_amount=a3,
    )

    p = Position.from_trades([t1, t2, t3])

    assert p.quantity == Decimal(0)
    assert p.cost_basis == Money(Decimal(0), Currency.USD)
    assert p.realized_pnl == Money(Decimal(50), Currency.USD)


def test_position_from_trades_buy_after_closing():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    a3 = Money(Decimal(150), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    date3 = datetime(2025, 11, 27, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=a1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=a2,
    )
    t3 = Trade(
        date=date3,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a3,
        settlement_amount=a3,
    )

    p = Position.from_trades([t1, t2, t3])

    assert p.quantity == Decimal(1)
    assert p.cost_basis == Money(Decimal(150), Currency.USD)
    assert p.average_cost == Money(Decimal(150), Currency.USD)
    assert p.realized_pnl == Money(Decimal(100), Currency.USD)


def test_position_quantity_nan():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA",
            quantity=Decimal("NaN"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_quantity_infinite():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA",
            quantity=Decimal("Infinity"),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=m,
            account_realized_pnl=pnl,
            account_realized_price_pnl=pnl,
        )


def test_position_unrealized_pnl_profit():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(200), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(100), Currency.USD)


def test_position_unrealized_pnl_loss():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(100), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(-100), Currency.USD)


def test_position_unrealized_pnl_price_equal_to_average_cost():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(150), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)


def test_position_unrealized_pnl_price_zero():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(0), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(-300), Currency.USD)


def test_position_unrealized_pnl_fractional_quantity():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal("0.5"),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(400), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal("7.84"), Currency.USD)


def test_position_closed_unrealized_pnl_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(200), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)


def test_position_unrealized_pnl_wrong_price_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )

    with pytest.raises(TypeError):
        p.unrealized_pnl(Decimal(200))


def test_position_unrealized_pnl_negative_price():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(-200), Currency.USD)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_unrealized_pnl_different_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=m,
        account_realized_pnl=pnl,
        account_realized_price_pnl=pnl,
    )
    price = Money(Decimal(200), Currency.PLN)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_create_account_currency_different_than_instrument():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(-50), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )

    assert p.cost_basis == m
    assert p.realized_pnl == pnl
    assert p.account_cost_basis == am
    assert p.account_realized_pnl == apnl


def test_position_wrong_account_cost_basis_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    apnl = Money(Decimal(0), Currency.PLN)
    with pytest.raises(TypeError, match="Account cost basis"):
        Position(
            ticker="NVDA",
            quantity=Decimal(2),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=Decimal(1200),
            account_realized_pnl=apnl,
            account_realized_price_pnl=apnl,
        )


def test_position_account_cost_basis_is_negative():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(-1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    with pytest.raises(ValueError, match="Account cost basis"):
        Position(
            ticker="NVDA",
            quantity=Decimal(2),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=am,
            account_realized_pnl=apnl,
            account_realized_price_pnl=apnl,
        )


def test_position_account_cost_basis_is_zero():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(0), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    with pytest.raises(ValueError, match="both be zero"):
        Position(
            ticker="NVDA",
            quantity=Decimal(2),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=am,
            account_realized_pnl=apnl,
            account_realized_price_pnl=apnl,
        )


def test_position_quantity_zero_with_positive_account_cost_basis():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    with pytest.raises(ValueError, match="both be zero"):
        Position(
            ticker="NVDA",
            quantity=Decimal(0),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=am,
            account_realized_pnl=apnl,
            account_realized_price_pnl=apnl,
        )


def test_position_wrong_account_realized_pnl_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    with pytest.raises(TypeError, match="Account realized PnL"):
        Position(
            ticker="NVDA",
            quantity=Decimal(2),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=am,
            account_realized_pnl=Decimal(50),
            account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
        )


def test_position_account_realized_pnl_different_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError, match="Account realized PnL"):
        Position(
            ticker="NVDA",
            quantity=Decimal(2),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=am,
            account_realized_pnl=apnl,
            account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
        )


def test_position_from_trades_buys_account_cost_basis():
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    a2 = Money(Decimal(200), Currency.USD)
    sa2 = Money(Decimal(700), Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.cost_basis == Money(Decimal(300), Currency.USD)
    assert p.account_cost_basis == Money(Decimal(1100), Currency.PLN)
    assert p.account_average_cost == Money(Decimal(550), Currency.PLN)
    assert p.account_realized_pnl == Money(Decimal(0), Currency.PLN)


def test_position_from_trades_sell_part_account_realized_pnl():
    a1 = Money(Decimal(400), Currency.USD)
    sa1 = Money(Decimal(1600), Currency.PLN)
    a2 = Money(Decimal(150), Currency.USD)
    sa2 = Money(Decimal(525), Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(4),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_cost_basis == Money(Decimal(1200), Currency.PLN)
    assert p.account_realized_pnl == Money(Decimal(125), Currency.PLN)


def test_position_from_trades_profit_in_instrument_but_loss_in_account_currency():
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(420), Currency.PLN)
    a2 = Money(Decimal(110), Currency.USD)
    sa2 = Money(Decimal(396), Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.realized_pnl == Money(Decimal(10), Currency.USD)
    assert p.account_realized_pnl == Money(Decimal(-24), Currency.PLN)


def test_position_from_trades_sell_all_in_parts_account_cost_basis_is_zero():
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    a2 = Money(Decimal(50), Currency.USD)
    sa2 = Money(Decimal(200), Currency.PLN)
    a3 = Money(Decimal(100), Currency.USD)
    sa3 = Money(Decimal(400), Currency.PLN)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    date3 = datetime(2025, 11, 27, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(3),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )
    t3 = Trade(
        date=date3,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.SELL,
        instrument_amount=a3,
        settlement_amount=sa3,
    )

    p = Position.from_trades([t1, t2, t3])

    assert p.account_cost_basis == Money(Decimal(0), Currency.PLN)
    assert p.account_realized_pnl == Money(Decimal(200), Currency.PLN)
    assert p.account_average_cost is None


def test_position_from_trades_account_cost_is_not_rounded():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    a2 = Money(Decimal(50), Currency.USD)
    sa2 = Money(Decimal(200), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(3),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    sold_cost = Decimal(400) / 3
    assert p.account_cost_basis == Money(400 - sold_cost, Currency.PLN)
    assert p.account_realized_pnl == Money(200 - sold_cost, Currency.PLN)


def test_position_from_trades_different_settlement_currencies():
    a = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    sa2 = Money(Decimal(90), Currency.EUR)
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=sa2,
    )

    with pytest.raises(ValueError, match="settlement"):
        Position.from_trades([t1, t2])


def test_position_account_average_cost():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )

    assert p.account_average_cost == Money(Decimal(600), Currency.PLN)


def test_position_closed_account_average_cost_is_none():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(0), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )

    assert p.account_average_cost is None


def test_position_market_value():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)

    assert p.market_value(price) == Money(Decimal(400), Currency.USD)


def test_position_market_value_fractional_quantity():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal("0.5"),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(301), Currency.USD)

    assert p.market_value(price) == Money(Decimal("150.5"), Currency.USD)


def test_position_market_value_price_zero():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(0), Currency.USD)

    assert p.market_value(price) == Money(Decimal(0), Currency.USD)


def test_position_closed_market_value_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(0), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)

    assert p.market_value(price) == Money(Decimal(0), Currency.USD)


def test_position_market_value_wrong_price_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )

    with pytest.raises(TypeError):
        p.market_value(Decimal(200))


def test_position_market_value_negative_price():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(-200), Currency.USD)

    with pytest.raises(ValueError):
        p.market_value(price)


def test_position_market_value_different_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.PLN)

    with pytest.raises(ValueError):
        p.market_value(price)


def test_position_account_unrealized_pnl_profit():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(4)

    assert p.account_unrealized_pnl(price, rate) == Money(Decimal(400), Currency.PLN)


def test_position_account_unrealized_pnl_loss():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(100), Currency.USD)
    rate = Decimal(4)

    assert p.account_unrealized_pnl(price, rate) == Money(Decimal(-400), Currency.PLN)


def test_position_account_unrealized_pnl_only_rate_changed():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.5")

    assert p.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)
    assert p.account_unrealized_pnl(price, rate) == Money(Decimal(-150), Currency.PLN)


def test_position_account_unrealized_pnl_same_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(300), Currency.USD)
    apnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(1)

    assert p.account_unrealized_pnl(price, rate) == Money(Decimal(100), Currency.USD)


def test_position_closed_account_unrealized_pnl_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(0), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(4)

    assert p.account_unrealized_pnl(price, rate) == Money(Decimal(0), Currency.PLN)


def test_position_account_unrealized_pnl_same_currency_rate_not_one():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(300), Currency.USD)
    apnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(4)

    with pytest.raises(ValueError):
        p.account_unrealized_pnl(price, rate)


def test_position_account_unrealized_pnl_wrong_rate_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = 4.0

    with pytest.raises(TypeError):
        p.account_unrealized_pnl(price, rate)


def test_position_account_unrealized_pnl_rate_zero():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(0)

    with pytest.raises(ValueError):
        p.account_unrealized_pnl(price, rate)


def test_position_account_unrealized_pnl_wrong_price_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    rate = Decimal(4)

    with pytest.raises(TypeError):
        p.account_unrealized_pnl(Decimal(200), rate)


def test_position_account_unrealized_pnl_different_price_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.PLN)
    rate = Decimal(4)

    with pytest.raises(ValueError):
        p.account_unrealized_pnl(price, rate)


def test_position_account_unrealized_price_pnl_profit():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal("3.5")

    assert p.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(350), Currency.PLN
    )


def test_position_account_unrealized_price_pnl_loss():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(100), Currency.USD)
    rate = Decimal("3.5")

    assert p.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(-350), Currency.PLN
    )


def test_position_account_unrealized_price_pnl_only_rate_changed():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.5")

    assert p.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(0), Currency.PLN
    )


def test_position_account_unrealized_price_pnl_same_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(300), Currency.USD)
    apnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(1)

    assert p.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(100), Currency.USD
    )


def test_position_closed_account_unrealized_price_pnl_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(0), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(4)

    assert p.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(0), Currency.PLN
    )


def test_position_account_unrealized_price_pnl_wrong_price_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    rate = Decimal(4)

    with pytest.raises(TypeError):
        p.account_unrealized_price_pnl(Decimal(200), rate)


def test_position_account_unrealized_price_pnl_different_price_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.PLN)
    rate = Decimal(4)

    with pytest.raises(ValueError):
        p.account_unrealized_price_pnl(price, rate)


def test_position_account_unrealized_price_pnl_wrong_rate_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = 4.0

    with pytest.raises(TypeError):
        p.account_unrealized_price_pnl(price, rate)


def test_position_account_unrealized_price_pnl_rate_zero():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(0)

    with pytest.raises(ValueError):
        p.account_unrealized_price_pnl(price, rate)


def test_position_account_unrealized_currency_pnl_profit():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal("4.5")

    assert p.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(150), Currency.PLN
    )


def test_position_account_unrealized_currency_pnl_loss():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal("3.5")

    assert p.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(-150), Currency.PLN
    )


def test_position_account_unrealized_currency_pnl_only_price_changed():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(4)

    assert p.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(0), Currency.PLN
    )


def test_position_account_unrealized_currency_pnl_does_not_depend_on_price():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal("3.5")

    other_price = Money(Decimal(50), Currency.USD)

    assert p.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(-150), Currency.PLN
    )
    assert p.account_unrealized_currency_pnl(other_price, rate) == Money(
        Decimal(-150), Currency.PLN
    )


def test_position_account_unrealized_currency_pnl_same_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(300), Currency.USD)
    apnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(1)

    assert p.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(0), Currency.USD
    )


def test_position_closed_account_unrealized_currency_pnl_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(0), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(4)

    assert p.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(0), Currency.PLN
    )


def test_position_account_unrealized_currency_pnl_wrong_price_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    rate = Decimal(4)

    with pytest.raises(TypeError):
        p.account_unrealized_currency_pnl(Decimal(200), rate)


def test_position_account_unrealized_currency_pnl_different_price_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.PLN)
    rate = Decimal(4)

    with pytest.raises(ValueError):
        p.account_unrealized_currency_pnl(price, rate)


def test_position_account_unrealized_currency_pnl_wrong_rate_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = 4.0

    with pytest.raises(TypeError):
        p.account_unrealized_currency_pnl(price, rate)


def test_position_account_unrealized_currency_pnl_rate_zero():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal(0)

    with pytest.raises(ValueError):
        p.account_unrealized_currency_pnl(price, rate)


def test_position_account_unrealized_price_and_currency_pnl_sum_to_total():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(0), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=apnl,
    )
    price = Money(Decimal(200), Currency.USD)
    rate = Decimal("3.5")

    assert p.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(350), Currency.PLN
    )
    assert p.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(-150), Currency.PLN
    )
    assert p.account_unrealized_pnl(price, rate) == Money(Decimal(200), Currency.PLN)


def test_position_account_realized_currency_pnl():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(50), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(125), Currency.PLN)
    price_pnl = Money(Decimal(175), Currency.PLN)
    p = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=m,
        realized_pnl=pnl,
        account_cost_basis=am,
        account_realized_pnl=apnl,
        account_realized_price_pnl=price_pnl,
    )

    assert p.account_realized_price_pnl == price_pnl
    assert p.account_realized_currency_pnl == Money(Decimal(-50), Currency.PLN)


def test_position_wrong_account_realized_price_pnl_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(50), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(125), Currency.PLN)
    with pytest.raises(TypeError, match="Account realized price PnL"):
        Position(
            ticker="NVDA",
            quantity=Decimal(2),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=am,
            account_realized_pnl=apnl,
            account_realized_price_pnl=Decimal(175),
        )


def test_position_account_realized_price_pnl_different_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(50), Currency.USD)
    am = Money(Decimal(1200), Currency.PLN)
    apnl = Money(Decimal(125), Currency.PLN)
    price_pnl = Money(Decimal(175), Currency.USD)
    with pytest.raises(ValueError, match="Account realized price PnL"):
        Position(
            ticker="NVDA",
            quantity=Decimal(2),
            cost_basis=m,
            realized_pnl=pnl,
            account_cost_basis=am,
            account_realized_pnl=apnl,
            account_realized_price_pnl=price_pnl,
        )


def test_position_from_trades_only_buys_realized_price_and_currency_pnl_are_zero():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )

    p = Position.from_trades([t1])

    assert p.account_realized_pnl == Money(Decimal(0), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(0), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(0), Currency.PLN)


def test_position_from_trades_sell_only_price_changed():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    a2 = Money(Decimal(150), Currency.USD)
    sa2 = Money(Decimal(600), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal(200), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(200), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(0), Currency.PLN)


def test_position_from_trades_sell_only_rate_changed():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    a2 = Money(Decimal(100), Currency.USD)
    sa2 = Money(Decimal(350), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal(-50), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(0), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(-50), Currency.PLN)


def test_position_from_trades_sell_price_profit_and_currency_loss():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(420), Currency.PLN)
    a2 = Money(Decimal(110), Currency.USD)
    sa2 = Money(Decimal(396), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal(-24), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(36), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(-60), Currency.PLN)


def test_position_from_trades_sell_price_loss_and_currency_profit():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(350), Currency.PLN)
    a2 = Money(Decimal(90), Currency.USD)
    sa2 = Money(Decimal(405), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal(55), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(-45), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(100), Currency.PLN)


def test_position_from_trades_sell_part_realized_price_and_currency_pnl():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(400), Currency.USD)
    sa1 = Money(Decimal(1600), Currency.PLN)
    a2 = Money(Decimal(150), Currency.USD)
    sa2 = Money(Decimal(525), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(4),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal(125), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(175), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(-50), Currency.PLN)


def test_position_from_trades_two_sells_use_rate_of_each_sale():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    date3 = datetime(2025, 11, 27, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(200), Currency.USD)
    sa1 = Money(Decimal(800), Currency.PLN)
    a2 = Money(Decimal(150), Currency.USD)
    sa2 = Money(Decimal(600), Currency.PLN)
    a3 = Money(Decimal(120), Currency.USD)
    sa3 = Money(Decimal(360), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(2),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )
    t3 = Trade(
        date=date3,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a3,
        settlement_amount=sa3,
    )

    p = Position.from_trades([t1, t2, t3])

    assert p.account_realized_pnl == Money(Decimal(160), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(260), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(-100), Currency.PLN)


def test_position_from_trades_sell_after_buys_with_different_rates():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    date3 = datetime(2025, 11, 27, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    a2 = Money(Decimal(200), Currency.USD)
    sa2 = Money(Decimal(700), Currency.PLN)
    a3 = Money(Decimal(200), Currency.USD)
    sa3 = Money(Decimal(800), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a2,
        settlement_amount=sa2,
    )
    t3 = Trade(
        date=date3,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a3,
        settlement_amount=sa3,
    )

    p = Position.from_trades([t1, t2, t3])

    assert p.account_realized_pnl == Money(Decimal(250), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(200), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(50), Currency.PLN)


def test_position_from_trades_sell_same_currency_realized_currency_pnl_is_zero():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(120), Currency.USD)
    sa2 = Money(Decimal(120), Currency.USD)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal(20), Currency.USD)
    assert p.account_realized_price_pnl == Money(Decimal(20), Currency.USD)
    assert p.account_realized_currency_pnl == Money(Decimal(0), Currency.USD)


def test_position_from_trades_sell_same_currency_different_amounts():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(98), Currency.USD)
    a2 = Money(Decimal(120), Currency.USD)
    sa2 = Money(Decimal(114), Currency.USD)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal(16), Currency.USD)
    assert p.account_realized_price_pnl == Money(Decimal(19), Currency.USD)
    assert p.account_realized_currency_pnl == Money(Decimal(-3), Currency.USD)


def test_position_from_trades_realized_price_pnl_is_not_rounded():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal("405.37"), Currency.PLN)
    a2 = Money(Decimal(125), Currency.USD)
    sa2 = Money(Decimal("456.17"), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )

    p = Position.from_trades([t1, t2])

    assert p.account_realized_pnl == Money(Decimal("50.80"), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal("91.234"), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal("-40.434"), Currency.PLN)


def test_position_from_trades_buy_after_closing_keeps_realized_price_pnl():
    date1 = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    date2 = datetime(2025, 11, 26, 12, 0, tzinfo=UTC)
    date3 = datetime(2025, 11, 27, 12, 0, tzinfo=UTC)
    acc_id = 1
    a1 = Money(Decimal(100), Currency.USD)
    sa1 = Money(Decimal(400), Currency.PLN)
    a2 = Money(Decimal(150), Currency.USD)
    sa2 = Money(Decimal(525), Currency.PLN)
    a3 = Money(Decimal(200), Currency.USD)
    sa3 = Money(Decimal(700), Currency.PLN)
    t1 = Trade(
        date=date1,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a1,
        settlement_amount=sa1,
    )
    t2 = Trade(
        date=date2,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=a2,
        settlement_amount=sa2,
    )
    t3 = Trade(
        date=date3,
        account_id=acc_id,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a3,
        settlement_amount=sa3,
    )

    p = Position.from_trades([t1, t2, t3])

    assert p.account_realized_pnl == Money(Decimal(125), Currency.PLN)
    assert p.account_realized_price_pnl == Money(Decimal(175), Currency.PLN)
    assert p.account_realized_currency_pnl == Money(Decimal(-50), Currency.PLN)
