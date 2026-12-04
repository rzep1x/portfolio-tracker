from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from portfolio_tracker.portfolio.money import Currency, Money
from portfolio_tracker.portfolio.positions import Position
from portfolio_tracker.portfolio.transactions import (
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

    @classmethod
    def from_transactions(
        cls, info: AccountInfo, transactions: list[Transaction]
    ) -> Account:
        # Validation: check if every transaction have correct account_id
        if any(transaction.account_id != info.id for transaction in transactions):
            raise ValueError("Transaction does not belong to this account")

        # Validation: Check if every transaction have correct currency
        for transaction in transactions:
            if isinstance(transaction, Trade):
                if info.currency != transaction.settlement_amount.currency:
                    raise ValueError(
                        f"Trade: {transaction.quantity} {transaction.ticker} on {transaction.date} "
                        f"have different settlement amount currency ({transaction.settlement_amount.currency}) "
                        f"than account currency {info.currency}"
                        f""
                    )
            elif isinstance(transaction, CashTransaction):
                if not info.currency == transaction.amount.currency:
                    raise ValueError(
                        f"Cash transaction: {transaction.amount} {transaction.type} on {transaction.date} "
                        f"have different amount currency ({transaction.amount.currency}) "
                        f"than account currency {info.currency}"
                    )
            else:
                raise TypeError("Unsupported transaction type")

        # Group transaction by ticker and create cash balance
        trades_by_ticker = defaultdict(list)
        cash_balance = Money(Decimal(0), info.currency)
        for transaction in transactions:
            if isinstance(transaction, Trade):
                trades_by_ticker[transaction.ticker].append(transaction)
                # Cash balance update for trade
                if transaction.side == Side.BUY:
                    cash_balance -= transaction.settlement_amount
                elif transaction.side == Side.SELL:
                    cash_balance += transaction.settlement_amount
                else:
                    raise ValueError(f"Unsupported side in trade: {transaction.side}")

            elif isinstance(transaction, CashTransaction):
                if transaction.type == CashDirection.DEPOSIT:
                    cash_balance += transaction.amount
                elif transaction.type == CashDirection.WITHDRAW:
                    cash_balance -= transaction.amount
                else:
                    raise ValueError(
                        f"Unsupported Cash Direction in cash transaction: {transaction.type}"
                    )

        positions = {
            ticker: Position.from_trades(group)
            for ticker, group in trades_by_ticker.items()
        }

        return cls(info, positions, cash_balance)

    def __post_init__(self):
        # Info validation:
        if not isinstance(self.info, AccountInfo):
            raise TypeError("Info about account must be AccountInfo type")

        # Positions validation:
        if not isinstance(self.positions, dict):
            raise TypeError("Positions in account must be dict type")

        if any(not isinstance(ticker, str) for ticker in self.positions):
            raise TypeError("Every key (ticker) in positions dict must be str type")

        if any(
            not isinstance(position, Position) for position in self.positions.values()
        ):
            raise TypeError(
                "Every value (position) in positions dict must be Position type"
            )

        if any(
            ticker != position.ticker for ticker, position in self.positions.items()
        ):
            raise ValueError("Every key (ticker) must match value (position) ticker")

        # Cash balance validation:
        if not isinstance(self.cash_balance, Money):
            raise TypeError("Cash balance in the account must be Money type")

        if self.cash_balance.currency != self.info.currency:
            raise ValueError("Cash balance currency must match currency given in info")

        if not self.cash_balance.amount.is_finite():
            raise ValueError("Cash balance amount must be finite number")
