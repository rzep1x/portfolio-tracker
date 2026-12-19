"""Transactions that change an account: trades and cash operations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from portfolio_tracker.domain.money import Money

# TODO:
#  - Handle fees on currency exchanges (fee as a field of Transaction,
#    a new CashTransactionType member, or both)
#  - Handle transfers between different accounts of one user
#  - Validate datetimes so all dates are in the same time zone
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


@dataclass(frozen=True, kw_only=True)
class Transaction(ABC):
    """Base class for every operation that changes an account.

    Attributes:
        date: When the transaction happened.
        account_id: Positive id of the account it belongs to.
        external_id: Id provided from broker

    Raises:
        TypeError: If `date` is not datetime or `account_id` is not int
            (bool is rejected too).
        ValueError: If `account_id` is not positive.
    """

    date: datetime
    account_id: int
    external_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.date, datetime):
            raise TypeError("Date must be datetime type")

        if not isinstance(self.account_id, int):
            raise TypeError("Account id of the transaction must be int type")
        if isinstance(self.account_id, bool):
            raise TypeError("Account id of the transaction cannot be bool type")
        if self.account_id <= 0:
            raise ValueError("Account id of the transaction must be a positive number")
        if not isinstance(self.external_id, (str, None)):
            raise TypeError("Error must be str or None typw")

    @property
    @abstractmethod
    def cash_effect(self) -> Money:
        """Signed change of account cash, in the account currency."""
        ...


@dataclass(frozen=True, kw_only=True)
class Trade(Transaction):
    """Purchase or sale of an instrument.

    Attributes:
        ticker: Instrument symbol, stored stripped and uppercased.
        quantity: Number of shares traded, positive.
        side: Whether the instrument was bought or sold.
        instrument_amount: ``price * quantity``, in the instrument currency.
        settlement_amount: Amount taken from or added to the account,
            in the account currency.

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

        Positive for DEPOSIT and TRANSFER_IN, negative for WITHDRAWAL and TRANSFER_OUT.
        """
        match self.type:
            case CashTransactionType.DEPOSIT | CashTransactionType.TRANSFER_IN:
                return self.amount
            case CashTransactionType.WITHDRAWAL | CashTransactionType.TRANSFER_OUT:
                return -self.amount
            case _:
                raise ValueError(
                    f"Unsupported CashTransactionType: "
                    f"{self.type} in cash_effect method"
                )
