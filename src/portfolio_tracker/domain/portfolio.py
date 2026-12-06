from collections import defaultdict
from dataclasses import dataclass
from typing import Self

from portfolio_tracker.domain.accounts import Account, AccountInfo
from portfolio_tracker.domain.transactions import Transaction


@dataclass(frozen=True)
class Portfolio:
    # TODO: Implement functionality to calculate profit/loss on currency rates.
    accounts: dict[int, Account]  # account_id -> Account

    def __post_init__(self):
        if not isinstance(self.accounts, dict):
            raise TypeError("Accounts must be dict type")

        for account_id, account in self.accounts.items():
            # Types validation:
            if not isinstance(account_id, int):
                raise TypeError("account_id must be int type")
            if not isinstance(account, Account):
                raise TypeError("account must be Account type")

            # ID validation:
            if account_id != account.info.id:
                raise ValueError("ID doesnt match ID from account info")

    @classmethod
    def from_transactions(
        cls, infos: list[AccountInfo], transactions: list[Transaction]
    ) -> Self:
        # Infos validation (Two accounts with same id)
        ids = {info.id for info in infos}
        if len(ids) != len(infos):
            raise ValueError("There are at least two accounts with same id")

        transactions_by_account_id: defaultdict[int, list[Transaction]] = defaultdict(
            list
        )

        for transaction in transactions:
            # Validation transaction type
            if not isinstance(transaction, Transaction):
                raise TypeError("Every transaction must be Transaction type")

            if transaction.account_id not in ids:
                raise ValueError(
                    f"Transaction: {transaction} belongs to unknown account: "
                    f"transaction's account id: {transaction.account_id}"
                )

            transactions_by_account_id[transaction.account_id].append(transaction)

        accounts = {
            info.id: Account.from_transactions(
                info, transactions_by_account_id[info.id]
            )
            for info in infos
        }

        return cls(accounts=accounts)
