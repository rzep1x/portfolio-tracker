from dataclasses import dataclass
from decimal import Decimal

from money import Money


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

    @property
    def average_cost(self):
        return self.cost_basis / self.quantity
