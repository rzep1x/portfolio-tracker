import functools
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import overload


class Currency(StrEnum):
    PLN = "PLN"
    USD = "USD"
    EUR = "EUR"


@functools.total_ordering
@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: Currency

    def __post_init__(self):
        if not isinstance(self.amount, Decimal):
            raise TypeError("Amount of money must be Decimal type")
        if not isinstance(self.currency, Currency):
            raise TypeError("Currency must be Currency type")
        if not self.amount.is_finite():
            raise ValueError("Amount of money must be a finite number")

    def currency_conversion(self, target: Currency, rate_to_target: Decimal):
        if not isinstance(target, Currency):
            raise TypeError("Target of currency conversion must be Currency type")
        if not isinstance(rate_to_target, Decimal):
            raise TypeError("Rate to target must be Decimal type")

        if target == self.currency and rate_to_target != Decimal(1):
            raise ValueError(
                "Cannot convert to same currency with different rate than 1"
            )

        if not rate_to_target.is_finite() or rate_to_target <= 0:
            raise ValueError("Rate to target must be positive, finite number")

        target_amount = self.amount * rate_to_target
        return Money(target_amount, target)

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

    def __mul__(self, other: int | Decimal) -> Money:
        if not isinstance(other, (int, Decimal)):
            return NotImplemented
        return Money(self.amount * other, self.currency)

    def __rmul__(self, other: int | Decimal):
        return self.__mul__(other)

    @overload
    def __truediv__(self, other: Money) -> Decimal: ...

    @overload
    def __truediv__(self, other: int | Decimal) -> Money: ...

    def __truediv__(self, other: Money | int | Decimal) -> Money | Decimal:
        if not isinstance(other, (Money, int, Decimal)):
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

    def __neg__(self) -> Money:
        return Money(-self.amount, self.currency)
