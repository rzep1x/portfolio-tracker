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
    BUY = "BUY"
    SELL = "SELL"


class CashTransactionType(StrEnum):
    WITHDRAWAL = "WITHDRAWAL"
    DEPOSIT = "DEPOSIT"
    TRANSFER_IN = "TRANSFER_IN"
    TRANSFER_OUT = "TRANSFER_OUT"


@dataclass(frozen=True, kw_only=True)
class Transaction(ABC):
    date: datetime
    account_id: int

    def __post_init__(self):
        if not isinstance(self.date, datetime):
            raise TypeError("Date must be datetime type")

        if not isinstance(self.account_id, int):
            raise TypeError("Account id of the transaction must be int type")
        if isinstance(self.account_id, bool):
            raise TypeError("Account id of the transaction cannot be bool type")
        if self.account_id <= 0:
            raise ValueError("Account id of the transaction must be a positive number")

    @property
    @abstractmethod
    def cash_effect(self) -> Money:
        """Signed change of account cash, in account currency."""
        ...


@dataclass(frozen=True, kw_only=True)
class Trade(Transaction):
    ticker: str
    quantity: Decimal
    side: Side
    instrument_amount: Money  # price x quantity, in instrument currency
    settlement_amount: (
        Money  # amount taken from / added to the account, in account currency
    )

    def __post_init__(self):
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
        if (
            not self.instrument_amount.amount.is_finite()
            or self.instrument_amount.amount <= 0
        ):
            raise ValueError(
                "Instrument amount of money in the Trade must be a positive finite number"
            )

        # Settlement_amount validation
        if not isinstance(self.settlement_amount, Money):
            raise TypeError("Settlement amount must be Money type")
        if (
            not self.settlement_amount.amount.is_finite()
            or self.settlement_amount.amount <= 0
        ):
            raise ValueError(
                "Settlement amount of money in the Trade must be a positive finite number"
            )

    @property
    def price_per_share(self) -> Money:
        """Average price per share (instrument_amount / quantity).

        Not rounded: keeps full Decimal precision.
        !!!Round only for display!!!.
        """
        return self.instrument_amount / self.quantity

    @property
    def cash_effect(self) -> Money:
        match self.side:
            case Side.SELL:
                return self.settlement_amount
            case Side.BUY:
                return -self.settlement_amount
            case _:
                raise ValueError(f"Unsupported Side: {self.side} in cash_effect method")


@dataclass(frozen=True, kw_only=True)
class CashTransaction(Transaction):
    amount: Money  # Amount of money in account currency
    type: CashTransactionType

    def __post_init__(self):
        super().__post_init__()

        # Amount validation
        if not isinstance(self.amount, Money):
            raise TypeError("Amount must be Money type")
        if not self.amount.amount.is_finite() or self.amount.amount <= 0:
            raise ValueError(
                "Amount of money in the CashTransaction must be a positive finite number"
            )

        if not isinstance(self.type, CashTransactionType):
            raise TypeError("Type must be CashTransactionType type")

    @property
    def cash_effect(self) -> Money:
        match self.type:
            case CashTransactionType.DEPOSIT | CashTransactionType.TRANSFER_IN:
                return self.amount
            case CashTransactionType.WITHDRAWAL | CashTransactionType.TRANSFER_OUT:
                return -self.amount
            case _:
                raise ValueError(
                    f"Unsupported CashTransactionType: {self.type} in cash_effect method"
                )
