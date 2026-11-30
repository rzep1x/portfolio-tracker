from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum, auto

from portfolio_tracker.portfolio.money import Money


class Side(Enum):
    BUY = auto()
    SELL = auto()


class CashDirection(Enum):
    WITHDRAW = auto()
    DEPOSIT = auto()

@dataclass
class Transaction:
    date: datetime
    amount: Money # Full price amount

    def __post_init__(self):
        if not isinstance(self.date, datetime):
            raise TypeError("Date must datetime type")
        if not isinstance(self.amount, Money):
            raise TypeError("Amount must be Money type")
        if self.amount.amount <= 0:
            raise ValueError("Amount of money in the Transaction must be positive")


@dataclass
class Trade(Transaction):
    date: datetime
    amount: Money
    ticker: str
    quantity: Decimal
    side: Side
    price_per_share: Money # Price per share

    def __post_init__(self):
        super().__post_init__()
        if not self.ticker:
            raise ValueError("Ticker cannot be empty")
        if not isinstance(self.side, Side):
            raise TypeError("Side of the trade must be Side type")
        if not isinstance(self.quantity, Decimal):
            raise TypeError("Quantity of the trade must be Decimal type")
        if self.quantity <= 0:
            raise ValueError("Quantity of the trade must be positive")
        if not isinstance(self.price_per_share, Money):
            raise TypeError("Money must be Money type")
        if self.price_per_share.amount <= 0:
            raise ValueError("Price per share must be positive")

        self.ticker = self.ticker.upper()

@dataclass
class CashTransaction(Transaction):
    date: datetime
    amount: Money
    type: CashDirection

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.type, CashDirection):
            raise TypeError("Type must be CashDirection type")




