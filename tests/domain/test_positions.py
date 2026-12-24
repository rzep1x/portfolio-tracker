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
    )
    assert p.ticker == "NVDA"
    assert p.quantity == Decimal("0.4762")
    assert p.cost_basis == Money(Decimal("192.16"), Currency.USD)
    assert p.realized_pnl == Money(Decimal(0), Currency.USD)


def test_position_ticker_is_normalized():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="  nvda ", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl
    )

    assert p.ticker == "NVDA"


def test_position_wrong_ticker_type():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(TypeError):
        Position(ticker=123, quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl)


def test_position_wrong_quantity_type():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(TypeError):
        Position(ticker="NVDA", quantity=0.4762, cost_basis=m, realized_pnl=pnl)


def test_position_negative_quantity():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(ticker="NVDA", quantity=Decimal(-1), cost_basis=m, realized_pnl=pnl)


def test_position_wrong_cost_basis_type():
    with pytest.raises(TypeError):
        Position(
            ticker="NVDA",
            quantity=Decimal("0.4762"),
            cost_basis=Decimal("192.16"),
            realized_pnl=Money(Decimal(0), Currency.USD),
        )


def test_position_cost_basis_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl
        )


def test_position_cost_basis_is_negative():
    m = Money(Decimal("-192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl
        )


def test_position_is_frozen():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(
        ticker="NVDA", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl
    )

    with pytest.raises(FrozenInstanceError):
        p.quantity = Decimal(1)


def test_position_average_cost():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)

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

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_empty_ticker():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(ticker="", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl)


def test_position_whitespace_ticker():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="   ", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl
        )


def test_position_realized_pnl_can_be_negative():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(-50), Currency.USD)
    p = Position(
        ticker="NVDA", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl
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
        )


def test_position_realized_pnl_different_currency():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(50), Currency.PLN)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA", quantity=Decimal("0.4762"), cost_basis=m, realized_pnl=pnl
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
    p = Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m, realized_pnl=pnl)

    assert p.quantity == Decimal(0)
    assert p.cost_basis == m


def test_position_quantity_zero_with_positive_cost_basis():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m, realized_pnl=pnl)


def test_position_closed_average_cost_is_none():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m, realized_pnl=pnl)

    assert p.average_cost is None


def test_position_closed_keeps_realized_pnl():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(100), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m, realized_pnl=pnl)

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
        Position(ticker="NVDA", quantity=Decimal("NaN"), cost_basis=m, realized_pnl=pnl)


def test_position_quantity_infinite():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position(
            ticker="NVDA", quantity=Decimal("Infinity"), cost_basis=m, realized_pnl=pnl
        )


def test_position_unrealized_pnl_profit():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(200), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(100), Currency.USD)


def test_position_unrealized_pnl_loss():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(100), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(-100), Currency.USD)


def test_position_unrealized_pnl_price_equal_to_average_cost():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(150), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)


def test_position_unrealized_pnl_price_zero():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(0), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(-300), Currency.USD)


def test_position_unrealized_pnl_fractional_quantity():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal("0.5"), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(400), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal("7.84"), Currency.USD)


def test_position_closed_unrealized_pnl_is_zero():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(200), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)


def test_position_unrealized_pnl_wrong_price_type():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)

    with pytest.raises(TypeError):
        p.unrealized_pnl(Decimal(200))


def test_position_unrealized_pnl_negative_price():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(-200), Currency.USD)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_unrealized_pnl_different_currency():
    m = Money(Decimal(300), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m, realized_pnl=pnl)
    price = Money(Decimal(200), Currency.PLN)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_add_sums_quantity_and_cost_basis():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(200), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p1 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m1, realized_pnl=pnl)
    p2 = Position(ticker="NVDA", quantity=Decimal(2), cost_basis=m2, realized_pnl=pnl)

    p = p1 + p2

    assert p.ticker == "NVDA"
    assert p.quantity == Decimal(3)
    assert p.cost_basis == Money(Decimal(300), Currency.USD)
    assert p.average_cost == Money(Decimal(100), Currency.USD)


def test_position_add_sums_realized_pnl():
    m = Money(Decimal(100), Currency.USD)
    pnl1 = Money(Decimal(50), Currency.USD)
    pnl2 = Money(Decimal(-20), Currency.USD)
    p1 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m, realized_pnl=pnl1)
    p2 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m, realized_pnl=pnl2)

    p = p1 + p2

    assert p.realized_pnl == Money(Decimal(30), Currency.USD)


def test_position_add_closed_position():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(0), Currency.USD)
    pnl1 = Money(Decimal(0), Currency.USD)
    pnl2 = Money(Decimal(40), Currency.USD)
    p1 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m1, realized_pnl=pnl1)
    p2 = Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m2, realized_pnl=pnl2)

    p = p1 + p2

    assert p.quantity == Decimal(1)
    assert p.cost_basis == m1
    assert p.realized_pnl == pnl2


def test_position_add_two_closed_positions():
    m = Money(Decimal(0), Currency.USD)
    pnl1 = Money(Decimal(10), Currency.USD)
    pnl2 = Money(Decimal(15), Currency.USD)
    p1 = Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m, realized_pnl=pnl1)
    p2 = Position(ticker="NVDA", quantity=Decimal(0), cost_basis=m, realized_pnl=pnl2)

    p = p1 + p2

    assert p.quantity == Decimal(0)
    assert p.average_cost is None
    assert p.realized_pnl == Money(Decimal(25), Currency.USD)


def test_position_add_normalized_tickers():
    m = Money(Decimal(100), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p1 = Position(ticker=" nvda", quantity=Decimal(1), cost_basis=m, realized_pnl=pnl)
    p2 = Position(ticker="NVDA ", quantity=Decimal(1), cost_basis=m, realized_pnl=pnl)

    p = p1 + p2

    assert p.ticker == "NVDA"
    assert p.quantity == Decimal(2)


def test_position_add_different_tickers():
    m = Money(Decimal(100), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p1 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m, realized_pnl=pnl)
    p2 = Position(ticker="AAPL", quantity=Decimal(1), cost_basis=m, realized_pnl=pnl)

    with pytest.raises(ValueError):
        p1 + p2


def test_position_add_different_currencies():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(100), Currency.PLN)
    pnl1 = Money(Decimal(0), Currency.USD)
    pnl2 = Money(Decimal(0), Currency.PLN)
    p1 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m1, realized_pnl=pnl1)
    p2 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m2, realized_pnl=pnl2)

    with pytest.raises(ValueError):
        p1 + p2


def test_position_add_different_currencies_error_names_ticker():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(100), Currency.PLN)
    pnl1 = Money(Decimal(0), Currency.USD)
    pnl2 = Money(Decimal(0), Currency.PLN)
    p1 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m1, realized_pnl=pnl1)
    p2 = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m2, realized_pnl=pnl2)

    with pytest.raises(ValueError, match="NVDA"):
        p1 + p2


def test_position_add_wrong_type():
    m = Money(Decimal(100), Currency.USD)
    pnl = Money(Decimal(0), Currency.USD)
    p = Position(ticker="NVDA", quantity=Decimal(1), cost_basis=m, realized_pnl=pnl)

    with pytest.raises(TypeError):
        p + 1
