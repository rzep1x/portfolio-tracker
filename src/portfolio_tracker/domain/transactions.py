"""Transactions that change an account: trades, cash operations and dividends."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Self

from portfolio_tracker.domain.money import Currency, Money

# TODO:
#  - Rethink naming of methods and attributes to avoid misunderstandings


class Side(StrEnum):
    """Direction of a trade."""

    BUY = "BUY"
    SELL = "SELL"


class CashTransactionType(StrEnum):
    """Kind of cash movement on an account."""

    WITHDRAWAL = "WITHDRAWAL"
    DEPOSIT = "DEPOSIT"
    TRANSFER_IN = "TRANSFER_IN"
    TRANSFER_OUT = "TRANSFER_OUT"
    FEE = "FEE"
    INTEREST = "INTEREST"
    INTEREST_TAX = "INTEREST_TAX"


@dataclass(frozen=True, kw_only=True)
class Transaction(ABC):
    """Base class for every operation that changes an account.

    Attributes:
        date: When the transaction happened. Must be timezone-aware, stored in UTC.
        account_id: Positive id of the account it belongs to.
        external_id: Id given by the broker, stored stripped. Unique within one
            account. None for transactions entered by hand.

    Raises:
        TypeError: If `date` is not datetime, `account_id` is not int
            (bool is rejected too) or `external_id` is not str or None.
        ValueError: If `date` has no time zone, `account_id` is not positive or
            `external_id` is blank.
    """

    date: datetime
    account_id: int
    external_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.date, datetime):
            raise TypeError("Date must be datetime type")
        # Naive and aware datetimes cannot be compared, so sorting trades would fail
        if self.date.utcoffset() is None:
            raise ValueError("Date of the transaction must have a time zone")
        object.__setattr__(self, "date", self.date.astimezone(UTC))

        if not isinstance(self.account_id, int):
            raise TypeError("Account id of the transaction must be int type")
        if isinstance(self.account_id, bool):
            raise TypeError("Account id of the transaction cannot be bool type")
        if self.account_id <= 0:
            raise ValueError("Account id of the transaction must be a positive number")
        if self.external_id is not None and not isinstance(self.external_id, str):
            raise TypeError("External id must be str or None")

        if isinstance(self.external_id, str):
            object.__setattr__(self, "external_id", self.external_id.strip())
            if not self.external_id:
                raise ValueError("External id of the transaction cannot be empty")

    @property
    @abstractmethod
    def cash_effect(self) -> Money:
        """Signed change of account cash, in the account currency."""
        ...

    @abstractmethod
    def with_account_currency(self, target: Currency, rate: Decimal) -> Self:
        """Return a copy with the account amount converted to `target`.

        Args:
            target: Currency to convert to.
            rate: How many units of `target` one unit of the account currency is
                worth. Must be 1 when both currencies are the same.

        Returns:
            A new transaction. The converted amount is not rounded.

        Raises:
            TypeError: If `target` is not Currency or `rate` is not Decimal.
            ValueError: If `rate` is not positive and finite, or is not 1 for
                same-currency conversion.
        """
        ...


@dataclass(frozen=True, kw_only=True)
class Trade(Transaction):
    """Purchase or sale of an instrument.

    Attributes:
        ticker: Instrument symbol, stored stripped and uppercased.
        quantity: Number of shares traded, positive.
        side: Whether the instrument was bought or sold.
        instrument_amount: ``price * quantity``, in the instrument currency.
        settlement_amount: Amount paid or received for the instrument, in the
            account currency. Excludes fees, which are separate FEE transactions.

    Raises:
        TypeError: If any field has the wrong type.
        ValueError: If `ticker` is empty, or `quantity`, `instrument_amount`
            or `settlement_amount` is not positive.
    """

    ticker: str
    quantity: Decimal
    side: Side
    instrument_amount: Money
    settlement_amount: Money

    def __post_init__(self) -> None:
        super().__post_init__()

        # Ticker validation
        if not isinstance(self.ticker, str):
            raise TypeError("Ticker must be str type")

        object.__setattr__(self, "ticker", self.ticker.strip().upper())

        if not self.ticker:
            raise ValueError("Ticker cannot be empty")

        # Side validation
        if not isinstance(self.side, Side):
            raise TypeError("Side of the trade must be Side type")

        # Quantity validation
        if not isinstance(self.quantity, Decimal):
            raise TypeError("Quantity of the trade must be Decimal type")
        if not self.quantity.is_finite() or self.quantity <= 0:
            raise ValueError("Quantity of the trade must be a positive finite number")

        # Instrument amount validation
        if not isinstance(self.instrument_amount, Money):
            raise TypeError("Instrument amount must be Money type")
        if self.instrument_amount.amount <= 0:
            raise ValueError(
                "Instrument amount of money in the Trade must be a positive number"
            )

        # Settlement_amount validation
        if not isinstance(self.settlement_amount, Money):
            raise TypeError("Settlement amount must be Money type")
        if self.settlement_amount.amount <= 0:
            raise ValueError(
                "Settlement amount of money in the Trade must be a positive number"
            )

    @property
    def price_per_share(self) -> Money:
        """Average price per share, not rounded."""
        return self.instrument_amount / self.quantity

    @property
    def cash_effect(self) -> Money:
        """Settlement amount: positive for SELL, negative for BUY."""
        match self.side:
            case Side.SELL:
                return self.settlement_amount
            case Side.BUY:
                return -self.settlement_amount
            case _:
                raise ValueError(f"Unsupported Side: {self.side} in cash_effect method")

    def with_account_currency(self, target: Currency, rate: Decimal) -> Self:
        """Return a copy with `settlement_amount` converted to `target`.

        `instrument_amount` stays in the instrument currency.
        """
        return replace(
            self,
            settlement_amount=self.settlement_amount.currency_conversion(target, rate),
        )


@dataclass(frozen=True, kw_only=True)
class CashTransaction(Transaction):
    """Cash moved into or out of an account.

    Attributes:
        amount: Positive amount, in the account currency. The sign comes from `type`.
        type: Kind of cash movement.

    Raises:
        TypeError: If `amount` is not Money or `type` is not CashTransactionType.
        ValueError: If `amount` is not positive.
    """

    amount: Money
    type: CashTransactionType

    def __post_init__(self) -> None:
        super().__post_init__()

        # Amount validation
        if not isinstance(self.amount, Money):
            raise TypeError("Amount must be Money type")
        if self.amount.amount <= 0:
            raise ValueError(
                "Amount of money in the CashTransaction must be a positive number"
            )

        if not isinstance(self.type, CashTransactionType):
            raise TypeError("Type must be CashTransactionType type")

    @property
    def cash_effect(self) -> Money:
        """Amount signed by the transaction type.

        Positive for DEPOSIT, TRANSFER_IN and INTEREST,
        negative for WITHDRAWAL, TRANSFER_OUT, FEE and INTEREST_TAX.
        """
        match self.type:
            case (
                CashTransactionType.DEPOSIT
                | CashTransactionType.TRANSFER_IN
                | CashTransactionType.INTEREST
            ):
                return self.amount
            case (
                CashTransactionType.WITHDRAWAL
                | CashTransactionType.TRANSFER_OUT
                | CashTransactionType.FEE
                | CashTransactionType.INTEREST_TAX
            ):
                return -self.amount
            case _:
                raise ValueError(
                    f"Unsupported CashTransactionType: "
                    f"{self.type} in cash_effect method"
                )

    def with_account_currency(self, target: Currency, rate: Decimal) -> Self:
        """Return a copy with `amount` converted to `target`."""
        return replace(self, amount=self.amount.currency_conversion(target, rate))


class DividendTransactionType(StrEnum):
    """Kind of cash movement caused by a dividend."""

    PAYOUT = "PAYOUT"
    WITHHOLDING_TAX = "WITHHOLDING_TAX"


@dataclass(frozen=True, kw_only=True)
class DividendTransaction(Transaction):
    """Dividend paid by an instrument, or tax withheld from it.

    Attributes:
        ticker: Symbol of the paying instrument, stored stripped and uppercased.
        amount: Positive amount, in the account currency. The sign comes from `type`.
            A PAYOUT is the gross amount; record its tax as a separate
            WITHHOLDING_TAX transaction.
        type: Whether this is the payout or the withholding tax.

    Raises:
        TypeError: If `ticker` is not str, `amount` is not Money or `type` is not
            DividendTransactionType.
        ValueError: If `ticker` is empty or `amount` is not positive.
    """

    ticker: str
    amount: Money
    type: DividendTransactionType

    def __post_init__(self) -> None:
        super().__post_init__()

        if not isinstance(self.ticker, str):
            raise TypeError("Ticker in DividendTransaction must be str")

        object.__setattr__(self, "ticker", self.ticker.strip().upper())

        if not self.ticker:
            raise ValueError("Ticker cannot be empty")

        # Amount validation
        if not isinstance(self.amount, Money):
            raise TypeError("Amount must be Money type")
        if self.amount.amount <= 0:
            raise ValueError(
                "Amount of money in the DividendTransaction must be a positive number"
            )

        # Type validation
        if not isinstance(self.type, DividendTransactionType):
            raise TypeError("Type must be DividendTransactionType type")

    @property
    def cash_effect(self) -> Money:
        """Amount signed by the transaction type.

        Positive for PAYOUT, negative for WITHHOLDING_TAX.
        """
        match self.type:
            case DividendTransactionType.PAYOUT:
                return self.amount
            case DividendTransactionType.WITHHOLDING_TAX:
                return -self.amount
            case _:
                raise ValueError(
                    f"Unsupported DividendTransactionType: "
                    f"{self.type} in cash_effect method"
                )

    def with_account_currency(self, target: Currency, rate: Decimal) -> Self:
        """Return a copy with `amount` converted to `target`."""
        return replace(self, amount=self.amount.currency_conversion(target, rate))
