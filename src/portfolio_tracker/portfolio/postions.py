from dataclasses import dataclass
from decimal import Decimal

from portfolio_tracker.portfolio.money import Money
from portfolio_tracker.portfolio.transactions import Side, Trade


class Portfolio:
    pass


@dataclass(frozen=True)
class Position:
    ticker: str
    quantity: Decimal  # Quantity of shares
    cost_basis: Money
    realized_pnl: Money | None = None

    def __post_init__(self):

        # Ticker validation:
        if not isinstance(self.ticker, str):
            raise TypeError("Ticker must be str type")

        object.__setattr__(self, "ticker", self.ticker.strip().upper())

        if not self.ticker:
            raise ValueError("Ticker cannot be empty")

        # Quantity Validation
        if not isinstance(self.quantity, Decimal):
            raise TypeError("Quantity of shares must be Decimal type")
        if self.quantity < 0:
            raise ValueError("Quantity of shares cannot be negative")

        # Cost basis validation
        if not isinstance(self.cost_basis, Money):
            raise TypeError("Cost basis must be Money type")
        if self.cost_basis.amount < 0:
            raise ValueError("Cost basis cannot be negative")

        # Closed position validation: quantity and cost basis amount must be both zero ot positive
        if (self.quantity == 0) != (self.cost_basis.amount == 0):
            raise ValueError("Quantity and cost basis must both be zero or both positive")

        # Realized PnL validation
        if self.realized_pnl is None:
            object.__setattr__(self, "realized_pnl", Money(Decimal(0), self.cost_basis.currency))

        if not isinstance(self.realized_pnl, Money):
            raise TypeError("Realized PnL must be Money type")

        if self.realized_pnl.currency != self.cost_basis.currency:
            raise ValueError("Realized Pnl must be in the same currency as cost basis")


    @classmethod
    def from_trades(cls, trades: list[Trade]):

        # Validation
        if not trades:
            raise ValueError("Trades cannot be empty")

        tickers = {trade.ticker for trade in trades}
        if len(tickers) != 1:
            raise ValueError("In trades must be only one ticker")

        currencies = {trade.amount.currency for trade in trades}
        if len(currencies) != 1:
            raise ValueError("Currencies in trades must be same")

        # Sorting
        trades = sorted(trades, key=lambda t: t.date)

        # Starting values
        quantity = Decimal(0)
        currency = trades[0].amount.currency
        cost_basis = Money(Decimal(0), currency)
        ticker = trades[0].ticker
        realized_pnl = Money(Decimal(0), currency)

        # Position builder
        for trade in trades:
            if trade.side == Side.BUY:
                quantity += trade.quantity
                cost_basis += trade.amount
            else:
                if trade.quantity > quantity:
                    raise ValueError("Cannot sell more shares than held")
                if trade.quantity == quantity:
                    # Selling everything:
                    sold_cost = cost_basis
                else:
                    sold_cost = Money(cost_basis.amount * trade.quantity / quantity, currency)

                realized_pnl += trade.amount - sold_cost
                cost_basis -= sold_cost
                quantity -= trade.quantity

        return cls(ticker, quantity, cost_basis, realized_pnl)

    @property
    def average_cost(self):
        if self.quantity == Decimal(0):
            return None
        return self.cost_basis / self.quantity

    @property
    def unrealized_pnl(self, actual_price: Money):
        if not isinstance(actual_price, Money):
            raise TypeError("Actual price must be Money type")
        if actual_price.amount <= 0 or not actual_price.amount.is_finite():
            raise ValueError("Actual price must be positive")
        if actual_price.currency != self.cost_basis.currency:
            raise ValueError("Actual price and cost basis must be in same currency")

        return Money(actual_price.amount * self.quantity, actual_price.currency) - self.cost_basis


