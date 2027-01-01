from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from portfolio_tracker.domain.holdings import Holding
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position


def test_holding_create():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )

    h = Holding([p])

    assert h.positions == [p]
    assert h.ticker == "NVDA"


def test_holding_is_frozen():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])

    with pytest.raises(FrozenInstanceError):
        h.positions = []


def test_holding_empty_positions():
    with pytest.raises(ValueError, match="at least one"):
        Holding([])


def test_holding_different_tickers():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="AAPL",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )

    with pytest.raises(ValueError, match="ticker"):
        Holding([p1, p2])


def test_holding_different_instrument_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.EUR),
        realized_pnl=Money(Decimal(0), Currency.EUR),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )

    with pytest.raises(ValueError, match="currency"):
        Holding([p1, p2])


def test_holding_quantity():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(50), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(180), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(180), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(3),
        cost_basis=Money(Decimal(500), Currency.USD),
        realized_pnl=Money(Decimal(-20), Currency.USD),
        account_cost_basis=Money(Decimal(2100), Currency.PLN),
        account_realized_pnl=Money(Decimal(-90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(-90), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.quantity == Decimal(4)


def test_holding_cost_basis():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(50), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(180), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(180), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(3),
        cost_basis=Money(Decimal(500), Currency.USD),
        realized_pnl=Money(Decimal(-20), Currency.USD),
        account_cost_basis=Money(Decimal(2100), Currency.PLN),
        account_realized_pnl=Money(Decimal(-90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(-90), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.cost_basis == Money(Decimal(600), Currency.USD)


def test_holding_realized_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(50), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(180), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(180), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(3),
        cost_basis=Money(Decimal(500), Currency.USD),
        realized_pnl=Money(Decimal(-20), Currency.USD),
        account_cost_basis=Money(Decimal(2100), Currency.PLN),
        account_realized_pnl=Money(Decimal(-90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(-90), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.realized_pnl == Money(Decimal(30), Currency.USD)


def test_holding_average_cost_is_weighted_by_quantity():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(50), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(180), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(180), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(3),
        cost_basis=Money(Decimal(500), Currency.USD),
        realized_pnl=Money(Decimal(-20), Currency.USD),
        account_cost_basis=Money(Decimal(2100), Currency.PLN),
        account_realized_pnl=Money(Decimal(-90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(-90), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.average_cost == Money(Decimal(150), Currency.USD)


def test_holding_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(50), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(180), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(180), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(9), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(9), Currency.EUR),
    )
    h = Holding([p1, p2])

    assert h.cost_basis == Money(Decimal(200), Currency.USD)
    assert h.realized_pnl == Money(Decimal(60), Currency.USD)


def test_holding_closed_position_keeps_realized_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=Money(Decimal(0), Currency.USD),
        realized_pnl=Money(Decimal(40), Currency.USD),
        account_cost_basis=Money(Decimal(0), Currency.PLN),
        account_realized_pnl=Money(Decimal(160), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(160), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.quantity == Decimal(1)
    assert h.average_cost == Money(Decimal(100), Currency.USD)
    assert h.realized_pnl == Money(Decimal(40), Currency.USD)


def test_holding_all_positions_closed():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=Money(Decimal(0), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(0), Currency.PLN),
        account_realized_pnl=Money(Decimal(40), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=Money(Decimal(0), Currency.USD),
        realized_pnl=Money(Decimal(15), Currency.USD),
        account_cost_basis=Money(Decimal(0), Currency.PLN),
        account_realized_pnl=Money(Decimal(60), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(60), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.quantity == Decimal(0)
    assert h.cost_basis == Money(Decimal(0), Currency.USD)
    assert h.average_cost is None
    assert h.realized_pnl == Money(Decimal(25), Currency.USD)


# Amounts in account currency tests


def test_holding_account_cost_basis():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(20), Currency.USD),
        account_cost_basis=Money(Decimal(1100), Currency.PLN),
        account_realized_pnl=Money(Decimal(90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(70), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.account_cost_basis == Money(Decimal(1500), Currency.PLN)


def test_holding_account_realized_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(20), Currency.USD),
        account_cost_basis=Money(Decimal(1100), Currency.PLN),
        account_realized_pnl=Money(Decimal(90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(70), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.account_realized_pnl == Money(Decimal(120), Currency.PLN)


def test_holding_account_realized_price_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(20), Currency.USD),
        account_cost_basis=Money(Decimal(1100), Currency.PLN),
        account_realized_pnl=Money(Decimal(90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(70), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.account_realized_price_pnl == Money(Decimal(110), Currency.PLN)


def test_holding_account_realized_currency_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(20), Currency.USD),
        account_cost_basis=Money(Decimal(1100), Currency.PLN),
        account_realized_pnl=Money(Decimal(90), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(70), Currency.PLN),
    )
    h = Holding([p1, p2])

    # (30 - 40) + (90 - 70)
    assert h.account_realized_currency_pnl == Money(Decimal(10), Currency.PLN)


def test_holding_account_amounts_include_closed_position():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=Money(Decimal(0), Currency.USD),
        realized_pnl=Money(Decimal(40), Currency.USD),
        account_cost_basis=Money(Decimal(0), Currency.PLN),
        account_realized_pnl=Money(Decimal(130), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(160), Currency.PLN),
    )
    h = Holding([p1, p2])

    assert h.account_cost_basis == Money(Decimal(400), Currency.PLN)
    assert h.account_realized_pnl == Money(Decimal(130), Currency.PLN)
    assert h.account_realized_price_pnl == Money(Decimal(160), Currency.PLN)
    assert h.account_realized_currency_pnl == Money(Decimal(-30), Currency.PLN)


def test_holding_account_cost_basis_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(8), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(9), Currency.EUR),
    )
    h = Holding([p1, p2])

    with pytest.raises(ValueError, match="different currencies"):
        _ = h.account_cost_basis


def test_holding_account_realized_pnl_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(8), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(9), Currency.EUR),
    )
    h = Holding([p1, p2])

    with pytest.raises(ValueError, match="different currencies"):
        _ = h.account_realized_pnl


def test_holding_account_realized_price_pnl_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(8), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(9), Currency.EUR),
    )
    h = Holding([p1, p2])

    with pytest.raises(ValueError, match="different currencies"):
        _ = h.account_realized_price_pnl


def test_holding_account_realized_currency_pnl_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(30), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(40), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(10), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(8), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(9), Currency.EUR),
    )
    h = Holding([p1, p2])

    with pytest.raises(ValueError, match="different currencies"):
        _ = h.account_realized_currency_pnl


def test_holding_account_unrealized_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(1100), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    # 3 * 150 * 3.50 - (400 + 1100)
    assert h.account_unrealized_pnl(price, rate) == Money(Decimal(75), Currency.PLN)


def test_holding_account_unrealized_price_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(1100), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    # (3 * 150 - (100 + 300)) * 3.50
    assert h.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(175), Currency.PLN
    )


def test_holding_account_unrealized_currency_pnl():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(1100), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    # (100 + 300) * 3.50 - (400 + 1100)
    assert h.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(-100), Currency.PLN
    )


def test_holding_account_unrealized_pnl_closed_position_adds_nothing():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=Money(Decimal(0), Currency.USD),
        realized_pnl=Money(Decimal(40), Currency.USD),
        account_cost_basis=Money(Decimal(0), Currency.PLN),
        account_realized_pnl=Money(Decimal(130), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(160), Currency.PLN),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    # 150 * 3.50 - 400, realized PnL of the closed position is not included
    assert h.account_unrealized_pnl(price, rate) == Money(Decimal(125), Currency.PLN)
    assert h.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(175), Currency.PLN
    )
    assert h.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(-50), Currency.PLN
    )


def test_holding_account_unrealized_pnl_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(0), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(0), Currency.EUR),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    with pytest.raises(ValueError, match="different currencies"):
        h.account_unrealized_pnl(price, rate)


def test_holding_account_unrealized_price_pnl_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(0), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(0), Currency.EUR),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    with pytest.raises(ValueError, match="different currencies"):
        h.account_unrealized_price_pnl(price, rate)


def test_holding_account_unrealized_currency_pnl_different_account_currencies():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(90), Currency.EUR),
        account_realized_pnl=Money(Decimal(0), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(0), Currency.EUR),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    with pytest.raises(ValueError, match="different currencies"):
        h.account_unrealized_currency_pnl(price, rate)


# market_value and unrealized_pnl tests


def test_holding_market_value():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(270), Currency.EUR),
        account_realized_pnl=Money(Decimal(0), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(0), Currency.EUR),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)

    # 3 * 150, different account currencies do not matter
    assert h.market_value(price) == Money(Decimal(450), Currency.USD)


def test_holding_unrealized_pnl_profit():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(270), Currency.EUR),
        account_realized_pnl=Money(Decimal(0), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(0), Currency.EUR),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(150), Currency.USD)

    # 3 * 150 - (100 + 300)
    assert h.unrealized_pnl(price) == Money(Decimal(50), Currency.USD)


def test_holding_unrealized_pnl_loss():
    p1 = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    p2 = Position(
        ticker="NVDA",
        quantity=Decimal(2),
        cost_basis=Money(Decimal(300), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(270), Currency.EUR),
        account_realized_pnl=Money(Decimal(0), Currency.EUR),
        account_realized_price_pnl=Money(Decimal(0), Currency.EUR),
    )
    h = Holding([p1, p2])
    price = Money(Decimal(100), Currency.USD)

    # 3 * 100 - (100 + 300)
    assert h.unrealized_pnl(price) == Money(Decimal(-100), Currency.USD)


def test_holding_market_value_and_unrealized_pnl_price_zero():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])
    price = Money(Decimal(0), Currency.USD)

    assert h.market_value(price) == Money(Decimal(0), Currency.USD)
    assert h.unrealized_pnl(price) == Money(Decimal(-100), Currency.USD)


def test_holding_closed_market_value_and_unrealized_pnl_are_zero():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(0),
        cost_basis=Money(Decimal(0), Currency.USD),
        realized_pnl=Money(Decimal(40), Currency.USD),
        account_cost_basis=Money(Decimal(0), Currency.PLN),
        account_realized_pnl=Money(Decimal(160), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(160), Currency.PLN),
    )
    h = Holding([p])
    price = Money(Decimal(150), Currency.USD)

    assert h.market_value(price) == Money(Decimal(0), Currency.USD)
    assert h.unrealized_pnl(price) == Money(Decimal(0), Currency.USD)


def test_holding_market_value_wrong_price_type():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])

    with pytest.raises(TypeError, match="Money"):
        h.market_value(Decimal(150))


def test_holding_market_value_negative_price():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])
    price = Money(Decimal(-1), Currency.USD)

    with pytest.raises(ValueError, match="non-negative"):
        h.market_value(price)


def test_holding_market_value_different_price_currency():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])
    price = Money(Decimal(150), Currency.PLN)

    with pytest.raises(ValueError, match="same currency"):
        h.market_value(price)


def test_holding_unrealized_pnl_wrong_price_type():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])

    with pytest.raises(TypeError, match="Money"):
        h.unrealized_pnl(Decimal(150))


def test_holding_unrealized_pnl_negative_price():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])
    price = Money(Decimal(-1), Currency.USD)

    with pytest.raises(ValueError, match="non-negative"):
        h.unrealized_pnl(price)


def test_holding_unrealized_pnl_different_price_currency():
    p = Position(
        ticker="NVDA",
        quantity=Decimal(1),
        cost_basis=Money(Decimal(100), Currency.USD),
        realized_pnl=Money(Decimal(0), Currency.USD),
        account_cost_basis=Money(Decimal(400), Currency.PLN),
        account_realized_pnl=Money(Decimal(0), Currency.PLN),
        account_realized_price_pnl=Money(Decimal(0), Currency.PLN),
    )
    h = Holding([p])
    price = Money(Decimal(150), Currency.PLN)

    with pytest.raises(ValueError, match="same currency"):
        h.unrealized_pnl(price)
