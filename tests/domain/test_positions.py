from dataclasses import FrozenInstanceError
from datetime import datetime
from decimal import Decimal

import pytest

from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
from portfolio_tracker.domain.transactions import Side, Trade


def test_position_create():
    p = Position("NVDA", Decimal("0.4762"), Money(Decimal("192.16"), Currency.USD))
    assert p.ticker == "NVDA"
    assert p.quantity == Decimal("0.4762")
    assert p.cost_basis == Money(Decimal("192.16"), Currency.USD)


def test_position_ticker_is_normalized():
    m = Money(Decimal("192.16"), Currency.USD)
    p = Position("  nvda ", Decimal("0.4762"), m)

    assert p.ticker == "NVDA"


def test_position_wrong_ticker_type():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(TypeError):
        Position(123, Decimal("0.4762"), m)


def test_position_wrong_quantity_type():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(TypeError):
        Position("NVDA", 0.4762, m)


def test_position_negative_quantity():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal(-1), m)


def test_position_wrong_cost_basis_type():
    with pytest.raises(TypeError):
        Position("NVDA", Decimal("0.4762"), Decimal("192.16"))


def test_position_cost_basis_is_zero():
    m = Money(Decimal(0), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("0.4762"), m)


def test_position_cost_basis_is_negative():
    m = Money(Decimal("-192.16"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("0.4762"), m)


def test_position_is_frozen():
    m = Money(Decimal("192.16"), Currency.USD)
    p = Position("NVDA", Decimal("0.4762"), m)

    with pytest.raises(FrozenInstanceError):
        p.quantity = Decimal(1)


def test_position_average_cost():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)

    assert p.average_cost == Money(Decimal(150), Currency.USD)


def test_position_from_trades_one_trade():
    a = Money(Decimal("190.12"), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = Trade(date, acc_id, "NVDA", Decimal("0.4762"), Side.BUY, a, a)

    p = Position.from_trades([t])

    assert p.ticker == "NVDA"
    assert p.quantity == Decimal("0.4762")
    assert p.cost_basis == a


def test_position_from_trades_two_trades():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(200), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(1), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(1), Side.BUY, a2, a2)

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
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t1 = Trade(date, acc_id, "NVDA", Decimal(1), Side.BUY, a, a)
    t2 = Trade(date, acc_id, "AAPL", Decimal(1), Side.BUY, a, a)

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_from_trades_different_currencies():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(100), Currency.PLN)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t1 = Trade(date, acc_id, "NVDA", Decimal(1), Side.BUY, a1, a1)
    t2 = Trade(date, acc_id, "NVDA", Decimal(1), Side.BUY, a2, a2)

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_empty_ticker():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(ValueError):
        Position("", Decimal("0.4762"), m)


def test_position_whitespace_ticker():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(ValueError):
        Position("   ", Decimal("0.4762"), m)


def test_position_realized_pnl_default_is_zero():
    m = Money(Decimal("192.16"), Currency.USD)
    p = Position("NVDA", Decimal("0.4762"), m)

    assert p.realized_pnl == Money(Decimal(0), Currency.USD)


def test_position_realized_pnl_can_be_negative():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(-50), Currency.USD)
    p = Position("NVDA", Decimal("0.4762"), m, pnl)

    assert p.realized_pnl == pnl


def test_position_wrong_realized_pnl_type():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(TypeError):
        Position("NVDA", Decimal("0.4762"), m, Decimal(50))


def test_position_realized_pnl_different_currency():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal(50), Currency.PLN)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("0.4762"), m, pnl)


def test_position_from_trades_only_buys_realized_pnl_is_zero():
    a = Money(Decimal(100), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t = Trade(date, acc_id, "NVDA", Decimal(1), Side.BUY, a, a)

    p = Position.from_trades([t])

    assert p.realized_pnl == Money(Decimal(0), Currency.USD)


def test_position_from_trades_sell_with_profit():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(400), Currency.USD)
    a3 = Money(Decimal(300), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    date3 = datetime(2025, 11, 27, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(2), Side.BUY, a2, a2)
    t3 = Trade(date3, acc_id, "NVDA", Decimal(1), Side.SELL, a3, a3)

    p = Position.from_trades([t1, t2, t3])

    assert p.quantity == Decimal(3)
    assert p.cost_basis == Money(Decimal(450), Currency.USD)
    assert p.average_cost == Money(Decimal(150), Currency.USD)
    assert p.realized_pnl == Money(Decimal(150), Currency.USD)


def test_position_from_trades_sell_with_loss():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(50), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(1), Side.SELL, a2, a2)

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(1)
    assert p.cost_basis == Money(Decimal(100), Currency.USD)
    assert p.realized_pnl == Money(Decimal(-50), Currency.USD)


def test_position_from_trades_sell_more_than_held():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(3), Side.SELL, a2, a2)

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_from_trades_sell_before_buy():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(200), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(1), Side.SELL, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(2), Side.BUY, a2, a2)

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_from_trades_unsorted_trades():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(150), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(1), Side.SELL, a2, a2)

    p = Position.from_trades([t2, t1])

    assert p.quantity == Decimal(1)
    assert p.cost_basis == Money(Decimal(100), Currency.USD)


def test_position_from_trades_same_date_buy_then_sell():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(120), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t1 = Trade(date, acc_id, "NVDA", Decimal(1), Side.BUY, a1, a1)
    t2 = Trade(date, acc_id, "NVDA", Decimal(1), Side.SELL, a2, a2)

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(0)
    assert p.cost_basis == Money(Decimal(0), Currency.USD)
    assert p.realized_pnl == Money(Decimal(20), Currency.USD)


def test_position_from_trades_same_date_sell_then_buy():
    a1 = Money(Decimal(120), Currency.USD)
    a2 = Money(Decimal(100), Currency.USD)
    date = datetime(2025, 11, 25, 12, 0)
    acc_id = 1
    t1 = Trade(date, acc_id, "NVDA", Decimal(1), Side.SELL, a1, a1)
    t2 = Trade(date, acc_id, "NVDA", Decimal(1), Side.BUY, a2, a2)

    with pytest.raises(ValueError):
        Position.from_trades([t1, t2])


def test_position_closed_create():
    m = Money(Decimal(0), Currency.USD)
    p = Position("NVDA", Decimal(0), m)

    assert p.quantity == Decimal(0)
    assert p.cost_basis == m


def test_position_quantity_zero_with_positive_cost_basis():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal(0), m)


def test_position_closed_average_cost_is_none():
    m = Money(Decimal(0), Currency.USD)
    p = Position("NVDA", Decimal(0), m)

    assert p.average_cost is None


def test_position_closed_keeps_realized_pnl():
    m = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(100), Currency.USD)
    p = Position("NVDA", Decimal(0), m, pnl)

    assert p.realized_pnl == pnl


def test_position_from_trades_sell_all():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(2), Side.SELL, a2, a2)

    p = Position.from_trades([t1, t2])

    assert p.quantity == Decimal(0)
    assert p.cost_basis == Money(Decimal(0), Currency.USD)
    assert p.realized_pnl == Money(Decimal(100), Currency.USD)
    assert p.average_cost is None


def test_position_from_trades_sell_all_in_parts():
    a1 = Money(Decimal(100), Currency.USD)
    a2 = Money(Decimal(50), Currency.USD)
    a3 = Money(Decimal(100), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    date3 = datetime(2025, 11, 27, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(3), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(1), Side.SELL, a2, a2)
    t3 = Trade(date3, acc_id, "NVDA", Decimal(2), Side.SELL, a3, a3)

    p = Position.from_trades([t1, t2, t3])

    assert p.quantity == Decimal(0)
    assert p.cost_basis == Money(Decimal(0), Currency.USD)
    assert p.realized_pnl == Money(Decimal(50), Currency.USD)


def test_position_from_trades_buy_after_closing():
    a1 = Money(Decimal(200), Currency.USD)
    a2 = Money(Decimal(300), Currency.USD)
    a3 = Money(Decimal(150), Currency.USD)
    date1 = datetime(2025, 11, 25, 12, 0)
    date2 = datetime(2025, 11, 26, 12, 0)
    date3 = datetime(2025, 11, 27, 12, 0)
    acc_id = 1
    t1 = Trade(date1, acc_id, "NVDA", Decimal(2), Side.BUY, a1, a1)
    t2 = Trade(date2, acc_id, "NVDA", Decimal(2), Side.SELL, a2, a2)
    t3 = Trade(date3, acc_id, "NVDA", Decimal(1), Side.BUY, a3, a3)

    p = Position.from_trades([t1, t2, t3])

    assert p.quantity == Decimal(1)
    assert p.cost_basis == Money(Decimal(150), Currency.USD)
    assert p.average_cost == Money(Decimal(150), Currency.USD)
    assert p.realized_pnl == Money(Decimal(100), Currency.USD)


def test_position_quantity_nan():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("NaN"), m)


def test_position_quantity_infinite():
    m = Money(Decimal("192.16"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("Infinity"), m)


def test_position_cost_basis_nan():
    m = Money(Decimal("NaN"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("0.4762"), m)


def test_position_cost_basis_infinite():
    m = Money(Decimal("Infinity"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("0.4762"), m)


def test_position_realized_pnl_nan():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal("NaN"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("0.4762"), m, pnl)


def test_position_realized_pnl_infinite():
    m = Money(Decimal("192.16"), Currency.USD)
    pnl = Money(Decimal("-Infinity"), Currency.USD)
    with pytest.raises(ValueError):
        Position("NVDA", Decimal("0.4762"), m, pnl)


def test_position_unrealized_pnl_profit():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal(200), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(100), Currency.USD)


def test_position_unrealized_pnl_loss():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal(100), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(-100), Currency.USD)


def test_position_unrealized_pnl_price_equal_to_average_cost():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal(150), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)


def test_position_unrealized_pnl_price_zero():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal(0), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(-300), Currency.USD)


def test_position_unrealized_pnl_fractional_quantity():
    m = Money(Decimal("192.16"), Currency.USD)
    p = Position("NVDA", Decimal("0.5"), m)
    price = Money(Decimal(400), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal("7.84"), Currency.USD)


def test_position_closed_unrealized_pnl_is_zero():
    m = Money(Decimal(0), Currency.USD)
    p = Position("NVDA", Decimal(0), m)
    price = Money(Decimal(200), Currency.USD)

    assert p.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)


def test_position_unrealized_pnl_wrong_price_type():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)

    with pytest.raises(TypeError):
        p.unrealized_pnl(Decimal(200))


def test_position_unrealized_pnl_negative_price():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal(-200), Currency.USD)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_unrealized_pnl_nan_price():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal("NaN"), Currency.USD)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_unrealized_pnl_infinite_price():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal("Infinity"), Currency.USD)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_unrealized_pnl_different_currency():
    m = Money(Decimal(300), Currency.USD)
    p = Position("NVDA", Decimal(2), m)
    price = Money(Decimal(200), Currency.PLN)

    with pytest.raises(ValueError):
        p.unrealized_pnl(price)


def test_position_add_sums_quantity_and_cost_basis():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(200), Currency.USD)
    p1 = Position("NVDA", Decimal(1), m1)
    p2 = Position("NVDA", Decimal(2), m2)

    p = p1 + p2

    assert p.ticker == "NVDA"
    assert p.quantity == Decimal(3)
    assert p.cost_basis == Money(Decimal(300), Currency.USD)
    assert p.average_cost == Money(Decimal(100), Currency.USD)


def test_position_add_sums_realized_pnl():
    m = Money(Decimal(100), Currency.USD)
    pnl1 = Money(Decimal(50), Currency.USD)
    pnl2 = Money(Decimal(-20), Currency.USD)
    p1 = Position("NVDA", Decimal(1), m, pnl1)
    p2 = Position("NVDA", Decimal(1), m, pnl2)

    p = p1 + p2

    assert p.realized_pnl == Money(Decimal(30), Currency.USD)


def test_position_add_closed_position():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(0), Currency.USD)
    pnl = Money(Decimal(40), Currency.USD)
    p1 = Position("NVDA", Decimal(1), m1)
    p2 = Position("NVDA", Decimal(0), m2, pnl)

    p = p1 + p2

    assert p.quantity == Decimal(1)
    assert p.cost_basis == m1
    assert p.realized_pnl == pnl


def test_position_add_two_closed_positions():
    m = Money(Decimal(0), Currency.USD)
    pnl1 = Money(Decimal(10), Currency.USD)
    pnl2 = Money(Decimal(15), Currency.USD)
    p1 = Position("NVDA", Decimal(0), m, pnl1)
    p2 = Position("NVDA", Decimal(0), m, pnl2)

    p = p1 + p2

    assert p.quantity == Decimal(0)
    assert p.average_cost is None
    assert p.realized_pnl == Money(Decimal(25), Currency.USD)


def test_position_add_normalized_tickers():
    m = Money(Decimal(100), Currency.USD)
    p1 = Position(" nvda", Decimal(1), m)
    p2 = Position("NVDA ", Decimal(1), m)

    p = p1 + p2

    assert p.ticker == "NVDA"
    assert p.quantity == Decimal(2)


def test_position_add_different_tickers():
    m = Money(Decimal(100), Currency.USD)
    p1 = Position("NVDA", Decimal(1), m)
    p2 = Position("AAPL", Decimal(1), m)

    with pytest.raises(ValueError):
        p1 + p2


def test_position_add_different_currencies():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(100), Currency.PLN)
    p1 = Position("NVDA", Decimal(1), m1)
    p2 = Position("NVDA", Decimal(1), m2)

    with pytest.raises(ValueError):
        p1 + p2


def test_position_add_different_currencies_error_names_ticker():
    m1 = Money(Decimal(100), Currency.USD)
    m2 = Money(Decimal(100), Currency.PLN)
    p1 = Position("NVDA", Decimal(1), m1)
    p2 = Position("NVDA", Decimal(1), m2)

    with pytest.raises(ValueError, match="NVDA"):
        p1 + p2


def test_position_add_wrong_type():
    m = Money(Decimal(100), Currency.USD)
    p = Position("NVDA", Decimal(1), m)

    with pytest.raises(TypeError):
        p + 1
