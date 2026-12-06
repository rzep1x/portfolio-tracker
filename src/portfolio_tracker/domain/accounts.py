from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Self

from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
from portfolio_tracker.domain.transactions import (
    CashDirection,
    CashTransaction,
    Side,
    Trade,
    Transaction,
)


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
    info: AccountInfo
    positions: dict[str, Position]
    cash_balance: Money

    def __post_init__(self):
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
        if not self.cash_balance.amount.is_finite():
            raise ValueError("Cash balance amount in the account must be finite number")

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

    @classmethod
    def from_transactions(
        cls, info: AccountInfo, transactions: list[Transaction]
    ) -> Self:

        trades_by_ticker: defaultdict[str, list[Trade]] = defaultdict(list)
        if not isinstance(info, AccountInfo):
            raise TypeError("Account info in account must be AccountInfo type")
        cash_balance = Money(Decimal(0), info.currency)

        for transaction in transactions:
            # 1. Type first, so wrong objects get TypeError:
            if not isinstance(transaction, (Trade, CashTransaction)):
                raise TypeError("Unsupported transaction type")

            # 2. Account
            if transaction.account_id != info.id:
                raise ValueError("Transaction does not belong to this account")

            # 3. Currency, cash balance and grouping
            if isinstance(transaction, Trade):
                if transaction.settlement_amount.currency != info.currency:
                    raise ValueError(
                        f"Trade: {transaction.quantity} {transaction.ticker} on {transaction.date} "
                        f"have different settlement amount currency ({transaction.settlement_amount.currency}) "
                        f"than account currency {info.currency}"
                    )
                trades_by_ticker[transaction.ticker].append(transaction)
                if transaction.side == Side.BUY:
                    cash_balance -= transaction.settlement_amount
                elif transaction.side == Side.SELL:
                    cash_balance += transaction.settlement_amount
                else:  # Room for more Side
                    raise ValueError("Unsupported Side for Trade transaction")

            else:  # CashTransaction
                if transaction.amount.currency != info.currency:
                    raise ValueError(
                        f"Cash transaction: {transaction.amount} {transaction.type} on {transaction.date} "
                        f"have different amount currency ({transaction.amount.currency}) "
                        f"than account currency {info.currency}"
                    )

                if transaction.type == CashDirection.DEPOSIT:
                    cash_balance += transaction.amount
                elif transaction.type == CashDirection.WITHDRAW:
                    cash_balance -= transaction.amount
                else:
                    raise ValueError("Unsupported CashDirection in Cash transaction")

        positions = {
            ticker: Position.from_trades(trades)
            for ticker, trades in trades_by_ticker.items()
        }
        return cls(info, positions, cash_balance)
