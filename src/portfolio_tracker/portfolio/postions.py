from dataclasses import dataclass
from decimal import Decimal

from portfolio_tracker.portfolio.money import Money, Currency
from portfolio_tracker.portfolio.transactions import Trade, Side, Transaction


class Portfolio:
    pass


@dataclass(frozen=True)
class Position:
    ticker: str
    quantity: Decimal  # Quantity of shares
    cost_basis: Money

    def __post_init__(self):
        if not isinstance(self.ticker, str):
            raise TypeError("Ticker must be str type")

        object.__setattr__(self, "ticker", self.ticker.strip().upper())

        if not isinstance(self.quantity, Decimal):
            raise TypeError("Quantity of shares must be Decimal type")
        if self.quantity < 0:
            raise ValueError("Quantity of shares cannot be negative")

        if not isinstance(self.cost_basis, Money):
            raise TypeError("Cost basis must be Money type")
        if self.cost_basis.amount <= 0:
            raise ValueError("Cost basis amount must be positive")
    
    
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
        sorted(trades, key=lambda t: t.date)

        # Starting values
        quantity = Decimal(0)
        currency = trades[0].amount.currency
        cost_basis = Money(Decimal(0), currency)
        ticker = trades[0].ticker

        # Pass

        for trade in trades:
            quantity += trade.quantity
            cost_basis += trade.amount

        return cls(ticker, quantity, cost_basis)

    @property
    def average_cost(self):
        return self.cost_basis / self.quantity
