"""Position in one instrument, computed from its trades."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Self

from portfolio_tracker.domain.money import Money
from portfolio_tracker.domain.transactions import Side, Trade

# TODO: Implement fee and think how to handle it in Transaction/Position class


@dataclass(frozen=True, kw_only=True)
class Position:
    """Holding of one instrument, costed by the average cost method.

    A closed position has zero quantity and zero cost basis, but keeps its
    realized PnL.

    Attributes:
        ticker: Instrument symbol, stored stripped and uppercased.
        quantity: Number of shares held, zero or positive.
        cost_basis: Total purchase cost of the held shares.
        realized_pnl: Profit or loss from sales, in the currency of `cost_basis`.
            Passing None sets it to zero.

    Raises:
        TypeError: If any field has the wrong type.
        ValueError: If `ticker` is empty, `quantity` is negative or not finite,
            `cost_basis` is negative, only one of `quantity` and `cost_basis`
            is zero, or `realized_pnl` is in a different currency than
            `cost_basis`.
    """

    ticker: str
    quantity: Decimal
    cost_basis: Money
    realized_pnl: Money | None = None

    def __post_init__(self):
        # Ticker validation
        if not isinstance(self.ticker, str):
            raise TypeError("Ticker must be str type")

        object.__setattr__(self, "ticker", self.ticker.strip().upper())

        if not self.ticker:
            raise ValueError("Ticker cannot be empty")

        # Quantity validation
        if not isinstance(self.quantity, Decimal):
            raise TypeError("Quantity of shares must be Decimal type")
        if not self.quantity.is_finite() or self.quantity < 0:
            raise ValueError("Quantity of shares must be a non-negative finite number")

        # Cost basis validation
        if not isinstance(self.cost_basis, Money):
            raise TypeError("Cost basis must be Money type")
        if self.cost_basis.amount < 0:
            raise ValueError("Cost basis amount must be a non-negative number")

        # Closed position validation: quantity and cost basis amount
        # must be both zero or positive
        if (self.quantity == 0) != (self.cost_basis.amount == 0):
            raise ValueError(
                "Quantity and cost basis must both be zero or both positive"
            )

        # Realized PnL validation
        if self.realized_pnl is None:
            object.__setattr__(
                self, "realized_pnl", Money(Decimal(0), self.cost_basis.currency)
            )

        if not isinstance(self.realized_pnl, Money):
            raise TypeError("Realized PnL must be Money type")

        if self.realized_pnl.currency != self.cost_basis.currency:
            raise ValueError("Realized PnL must be in the same currency as cost basis")

    @classmethod
    def from_trades(cls, trades: list[Trade]) -> Self:
        """Build a position by replaying trades of one instrument.

        Cost basis and realized PnL come from `instrument_amount`, so they are
        in the instrument currency.

        Args:
            trades: Non-empty list of trades with one ticker and one
                instrument currency. They do not have to be sorted by date, but
                trades with identical `date` keep this order.

        Returns:
            The position left after all trades.

        Raises:
            ValueError: If `trades` is empty, tickers or instrument currencies
                differ, or a sale exceeds the shares held at that point.
        """
        # Validation
        if not trades:
            raise ValueError("Trades cannot be empty")

        tickers = {trade.ticker for trade in trades}
        if len(tickers) != 1:
            raise ValueError("All trades must have the same ticker")

        currencies = {trade.instrument_amount.currency for trade in trades}
        if len(currencies) != 1:
            raise ValueError("All trades must be in the same currency")

        # Sort by date only. Stable sort: same-date trades keep the user's order.
        # No BUY-before-SELL tie-break on purpose: a same-day SELL before BUY can be
        # real, and reordering it would silently falsify the history.
        # So the given order is trusted. If it is wrong (e.g. dates without time),
        # this fails only when a SELL exceeds the shares held; otherwise realized
        # PnL and cost basis are computed from that order without any error.
        trades = sorted(trades, key=lambda t: t.date)

        # Starting values
        quantity = Decimal(0)
        currency = trades[0].instrument_amount.currency
        cost_basis = Money(Decimal(0), currency)
        ticker = trades[0].ticker
        realized_pnl = Money(Decimal(0), currency)

        # Position builder
        for trade in trades:
            if trade.side == Side.BUY:
                quantity += trade.quantity
                cost_basis += trade.instrument_amount
            elif trade.side == Side.SELL:
                if trade.quantity > quantity:
                    raise ValueError(
                        f"Cannot sell {trade.quantity} {ticker} on {trade.date}: "
                        f"only {quantity} held"
                    )
                if trade.quantity == quantity:
                    # Selling everything:
                    # take the whole cost to avoid rounding leftovers
                    sold_cost = cost_basis
                else:
                    sold_cost = Money(
                        cost_basis.amount * trade.quantity / quantity, currency
                    )

                realized_pnl += trade.instrument_amount - sold_cost
                cost_basis -= sold_cost
                quantity -= trade.quantity

            else:
                raise ValueError(f"Unsupported trade side: {trade.side}")

        return cls(
            ticker=ticker,
            quantity=quantity,
            cost_basis=cost_basis,
            realized_pnl=realized_pnl,
        )

    @property
    def average_cost(self) -> Money | None:
        """Average cost of one share, not rounded. None for a closed position."""
        if self.quantity == Decimal(0):
            return None
        # False positive in PyCharm: the Money.__truediv__ overload returns Money here
        # noinspection bad-return
        return self.cost_basis / self.quantity

    def unrealized_pnl(self, actual_price: Money) -> Money:
        """Calculate the profit or loss if the shares were sold at this price.

        Args:
            actual_price: Current price of one share, non-negative, in the
                currency of `cost_basis`.

        Returns:
            Market value minus cost basis. Negative means a loss.

        Raises:
            TypeError: If `actual_price` is not Money.
            ValueError: If `actual_price` is negative or in a different
                currency than `cost_basis`.
        """
        if not isinstance(actual_price, Money):
            raise TypeError("Actual price must be Money type")
        if actual_price.amount < 0:
            raise ValueError("Actual price must be a non-negative number")
        if actual_price.currency != self.cost_basis.currency:
            raise ValueError("Actual price must be in the same currency as cost basis")

        return actual_price * self.quantity - self.cost_basis

    def __add__(self, other: Position) -> Position:
        """Merge two positions. Raises ValueError if tickers or currencies differ."""
        if not isinstance(other, Position):
            return NotImplemented

        if self.ticker != other.ticker:
            raise ValueError("Cannot sum two positions with different tickers")

        if self.cost_basis.currency != other.cost_basis.currency:
            raise ValueError(
                f"Cannot sum {self.ticker} positions in "
                f"{self.cost_basis.currency} and {other.cost_basis.currency}"
            )

        total_quantity = self.quantity + other.quantity
        total_cost_basis = self.cost_basis + other.cost_basis
        total_realized_pnl = self.realized_pnl + other.realized_pnl

        return Position(
            ticker=self.ticker,
            quantity=total_quantity,
            cost_basis=total_cost_basis,
            realized_pnl=total_realized_pnl,
        )
