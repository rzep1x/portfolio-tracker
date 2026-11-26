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


@dataclass
class Trade(Transaction):
    ticker: str
    quantity: Decimal
    side: Side
    price: Money # Price per share

@dataclass
class CashTransaction(Transaction):
    type: CashDirection




