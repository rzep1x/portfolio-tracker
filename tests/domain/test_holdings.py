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
