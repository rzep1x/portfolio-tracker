"""Brokerage accounts and their state built from transactions."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Self

from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    Trade,
    Transaction,
)


class Broker(StrEnum):
    """Brokers whose accounts are supported."""

    XTB = "XTB"


@dataclass(frozen=True)
class AccountInfo:
    """Static data of a brokerage account.

    Attributes:
        id: Positive id of the account.
        name: Account name, not blank.
        broker: Broker that holds the account.
        currency: Currency of the account's cash and settlement amounts.

    Raises:
        TypeError: If any field has the wrong type (bool is rejected for `id`).
        ValueError: If `id` is not positive or `name` is blank.
    """

    id: int
    name: str
    broker: Broker
    currency: Currency

    def __post_init__(self) -> None:
        # ID validation
        if not isinstance(self.id, int):
            raise TypeError("ID of the account must be int type")
        if isinstance(self.id, bool):
            raise TypeError("ID of the account cannot be bool type")
        if self.id <= 0:
            raise ValueError("ID of the account must be positive")

        # Name validation
        if not isinstance(self.name, str):
            raise TypeError("Name of the account must be str type")
        if not self.name.strip():
            raise ValueError("Name of the account cannot be empty")

        # Broker validation
        if not isinstance(self.broker, Broker):
            raise TypeError("Broker must be Broker type")

        # Currency validation
        if not isinstance(self.currency, Currency):
            raise TypeError("Currency of the account must be Currency type")


@dataclass(frozen=True)
class Account:
    """State of one account: its positions, cash and fees.

    Attributes:
        info: Static data of the account.
        positions: Positions keyed by ticker, each in its instrument currency.
        cash_balance: Cash in the account currency. May be negative.
        fees: Sum of FEE transactions in the account currency, zero or positive.
            Already deducted from `cash_balance`.

    Raises:
        TypeError: If `info`, `positions`, `cash_balance`, `fees` or an entry of
            `positions` has the wrong type.
        ValueError: If `cash_balance` or `fees` is not in the account currency,
            `fees` is negative, or a key of `positions` differs from the ticker
            of its position.
    """

    info: AccountInfo
    positions: dict[str, Position]
    cash_balance: Money
    fees: Money

    def __post_init__(self) -> None:
        # Info validation
        if not isinstance(self.info, AccountInfo):
            raise TypeError("Account info in account must be AccountInfo type")

        # Positions proper instance validation
        if not isinstance(self.positions, dict):
            raise TypeError("Positions in account must be dict type")

        # Cash balance validation
        if not isinstance(self.cash_balance, Money):
            raise TypeError("Cash balance in account must be Money type")
        if self.cash_balance.currency != self.info.currency:
            raise ValueError(
                "Currency of cash balance must be same as currency in info"
            )

        for ticker, position in self.positions.items():
            if not isinstance(ticker, str):
                raise TypeError("Every key (ticker) in positions dict must be str type")
            if not isinstance(position, Position):
                raise TypeError(
                    "Every value (position) in positions dict must be Position type"
                )
            if ticker != position.ticker:
                raise ValueError(
                    "Every key (ticker) must match value (position) ticker"
                )

        if not isinstance(self.fees, Money):
            raise TypeError("Fee must be Money type")
        if self.fees.currency != self.info.currency:
            raise ValueError("Fee currency must be same currency as account")
        if self.fees.amount < 0:
            raise ValueError("Fee amount cannot be negative")

    @classmethod
    def from_transactions(
        cls, info: AccountInfo, transactions: list[Transaction]
    ) -> Self:
        """Build an account by replaying its transactions.

        Cash and fees start at zero. Nothing stops cash from becoming negative.

        Args:
            info: Static data of the account.
            transactions: Transactions of this account. They do not have to be
                sorted by date, but trades with identical `date` keep this order.

        Returns:
            The account with its positions (closed ones included), cash and fees.

        Raises:
            TypeError: If `info` or a transaction has the wrong type.
            ValueError: If a transaction belongs to another account, its cash
                effect is not in the account currency, two transactions have the
                same `external_id`, or a position cannot be built from its trades
                (e.g. selling more than held).
        """
        trades_by_ticker: defaultdict[str, list[Trade]] = defaultdict(list)

        if not isinstance(info, AccountInfo):
            raise TypeError("Account info in account must be AccountInfo type")

        cash_balance = Money(Decimal(0), info.currency)
        fees = Money(Decimal(0), info.currency)

        found_external_ids = set()
        for transaction in transactions:
            # 1. Type first, so wrong objects get TypeError:
            if not isinstance(transaction, Transaction):
                raise TypeError("Unsupported transaction")

            # 2. Account validation
            if transaction.account_id != info.id:
                raise ValueError("Transaction does not belong to this account")

            # 3. Currency validation
            if transaction.cash_effect.currency != info.currency:
                raise ValueError(
                    f"{transaction} currency differs from "
                    f"account currency {info.currency}"
                )

            # 4. Validation if there are duplicates in external ids
            if transaction.external_id is not None:
                if transaction.external_id in found_external_ids:
                    raise ValueError(
                        f"Duplicate external id: {transaction.external_id}"
                    )
                found_external_ids.add(transaction.external_id)

            match transaction:
                case Trade():
                    trades_by_ticker[transaction.ticker].append(transaction)
                case CashTransaction(type=CashTransactionType.FEE):
                    fees += transaction.amount
            cash_balance += transaction.cash_effect

        positions = {
            ticker: Position.from_trades(trades)
            for ticker, trades in trades_by_ticker.items()
        }

        return cls(info, positions, cash_balance, fees)
