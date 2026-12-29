"""Money value object and supported currencies."""

import functools
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import overload


class Currency(StrEnum):
    """ISO 4217 codes of the currencies the tracker supports."""

    PLN = "PLN"
    USD = "USD"
    EUR = "EUR"


@functools.total_ordering
@dataclass(frozen=True)
class Money:
    """Immutable amount of money in a single currency.

    Arithmetic and ordering comparisons are allowed only between amounts in the same
    currency. To work across currencies, call `currency_conversion` first.

    Attributes:
        amount: Exact, finite amount. Must be a Decimal.
        currency: Currency of the amount.

    Raises:
        TypeError: If `amount` is not Decimal or `currency` is not Currency.
        ValueError: If `amount` is NaN or infinite.
    """

    amount: Decimal
    currency: Currency

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError("Amount of money must be Decimal type")
        if not isinstance(self.currency, Currency):
            raise TypeError("Currency must be Currency type")
        if not self.amount.is_finite():
            raise ValueError("Amount of money must be a finite number")

    def currency_conversion(self, target: Currency, rate_to_target: Decimal) -> Money:
        """Convert this amount to another currency.

        Args:
            target: Currency to convert to.
            rate_to_target: How many units of `target` one unit of
                `self.currency` is worth. Must be 1 when `target` equals
                `self.currency`.

        Returns:
            A new Money in `target`. The amount is not rounded.

        Raises:
            TypeError: If `target` is not Currency or `rate_to_target` is not
                Decimal.
            ValueError: If `rate_to_target` is not positive and finite, or is
                not 1 for same-currency conversion.
        """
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

    def _require_same_currency(self, other: Money) -> None:
        """Raise ValueError if `other` is in a different currency."""
        if self.currency != other.currency:
            raise ValueError("Cannot operate on two different currencies")

    def __add__(self, other: Money) -> Money:
        """Return the sum. Raises ValueError if the currencies differ."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        """Return the difference. Raises ValueError if the currencies differ."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, other: int | Decimal) -> Money:
        """Scale the amount by a number, for example ``price * quantity``."""
        if not isinstance(other, (int, Decimal)):
            return NotImplemented
        return Money(self.amount * other, self.currency)

    def __rmul__(self, other: int | Decimal) -> Money:
        return self.__mul__(other)

    @overload
    def __truediv__(self, other: Money) -> Decimal: ...

    @overload
    def __truediv__(self, other: int | Decimal) -> Money: ...

    def __truediv__(self, other: Money | int | Decimal) -> Money | Decimal:
        """Divide by a number to get Money, or by Money to get a plain ratio.

        Raises:
            ValueError: If dividing by Money in a different currency.
            decimal.DivisionByZero: If the divisor is zero and the amount is not.
            decimal.InvalidOperation: If the amount and the divisor are both zero.
        """
        if not isinstance(other, (Money, int, Decimal)):
            return NotImplemented

        if isinstance(other, (int, Decimal)):
            return Money(self.amount / other, self.currency)

        self._require_same_currency(other)
        return Decimal(self.amount / other.amount)

    def __lt__(self, other: Money) -> bool:
        """Compare amounts. Raises ValueError if the currencies differ."""
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return self.amount < other.amount

    def __neg__(self) -> Money:
        """Return the same amount with the opposite sign."""
        return Money(-self.amount, self.currency)


def sum_by_currency(amounts: Iterable[Money]) -> dict[Currency, Money]:
    """Sum amounts separately for each currency."""
    result: dict[Currency, Money] = {}
    for amount in amounts:
        if amount.currency not in result:
            result[amount.currency] = amount
        else:
            result[amount.currency] += amount
    return result
