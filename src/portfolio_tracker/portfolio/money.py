from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class Currency(StrEnum):
    PLN = "PLN"
    USD = "USD"
    EUR = "EUR"


@dataclass
class Money:
    amount: Decimal
    currency: Currency

    def __post_init__(self):
        if self.amount < 0:
            raise ValueError("Amount of money cannot be negative")
        if not isinstance(self.amount, Decimal):
            raise TypeError("Amount of money must be Decimal type")
        if not isinstance(self.currency, Currency):
            raise TypeError("Currency must be Currency type")

    def _require_same_currency(self, other: Money):
        if self.currency != other.currency:
            raise ValueError("Cannot operate on two different currencies")

    def __add__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(self.amount + other.amount, self.currency)


    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(self.amount - other.amount, self.currency)




