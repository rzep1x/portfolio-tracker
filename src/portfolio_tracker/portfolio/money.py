import functools
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from types import NotImplementedType


class Currency(StrEnum):
    PLN = "PLN"
    USD = "USD"
    EUR = "EUR"

@functools.total_ordering
@dataclass
class Money:
    amount: Decimal
    currency: Currency

    def __post_init__(self):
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


    def __mul__(self, other: int) -> Money:
        if not isinstance(other, int):
            return NotImplemented
        return Money(self.amount * other, self.currency)


    def __rmul__(self, other: int):
        return self.__mul__(other)

    def __truediv__(self, other: Money | int | Decimal) -> NotImplementedType | Money | Decimal | None:
        if not isinstance(other, Money) and not isinstance(other, int) and not isinstance(other, Decimal):
            return NotImplemented

        if isinstance(other, (int, Decimal)):
            return Money(self.amount / other, self.currency)

        self._require_same_currency(other)
        return Decimal(self.amount / other.amount)

    def __lt__(self, other: Money) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return self.amount < other.amount




