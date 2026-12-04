from dataclasses import dataclass
from enum import StrEnum

from portfolio_tracker.portfolio.money import Currency, Money
from portfolio_tracker.portfolio.positions import Position
from portfolio_tracker.portfolio.transactions import Transaction


class Broker(StrEnum):
    XTB = "XTB"




@dataclass(frozen=True)
class AccountInfo:
    id: int
    name: str
    broker: Broker
    currency: Currency

    def __post_init__(self):
        # ID validation
        if not isinstance(self.id, int):
            raise TypeError("ID of the account must be int type")

        # Name validation
        if not isinstance(self.name, str):
            raise TypeError("Name of the account must be str type")
        if not self.name.strip():
            raise ValueError("Nmae of the account cannot be empty")

        # Broker validation
        if not isinstance(self.broker, Broker):
            raise TypeError("Broker must be Broker type")

        # Currency validation
        if not isinstance(self.currency, Currency):
            raise TypeError("Currency of the account must be Currency type")

@dataclass(frozen=True)
class Account:
    info: AccountInfo
    positions: list[Position]
    cash_balance: Money


