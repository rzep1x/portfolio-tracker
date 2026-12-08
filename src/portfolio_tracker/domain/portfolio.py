from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Self

from portfolio_tracker.domain.accounts import Account, AccountInfo
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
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
            if not isinstance(account_id, int) or isinstance(account_id, bool):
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
        # Infos validation
        if not all(isinstance(info, AccountInfo) for info in infos):
            raise TypeError("Every info must be AccountInfo type")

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

    @property
    def positions(self) -> dict[str, Position]:
        positions = {}
        # TODO(#5): assumes a ticker identifies one listing (e.g. VWCE.DE),
        #  so it has one currency across all accounts. Replace with Instrument.
        for account in self.accounts.values():
            for position in account.positions.values():
                if position.ticker not in positions:
                    positions[position.ticker] = position
                else:
                    positions[position.ticker] += position
        return positions

    @property
    def cash_balances(self) -> dict[Currency, Money]:
        cash_balances = {}
        for account in self.accounts.values():
            if account.cash_balance.currency not in cash_balances:
                cash_balances[account.cash_balance.currency] = account.cash_balance
            else:
                cash_balances[account.cash_balance.currency] += account.cash_balance

        return cash_balances

    def total_cash(
        self, base_currency: Currency, rates: dict[Currency, Decimal]
    ) -> Money:
        """Total cash across all accounts, converted to one currency.

        Args:
            base_currency: Currency of the result.
            rates: Exchange rates to `base_currency`. For each currency,
                the number of units of `base_currency` per 1 unit of that
                currency, e.g. ``{Currency.EUR: Decimal("4.27")}`` when
                `base_currency` is PLN (100 EUR -> 427 PLN).
                All rates must be quoted against `base_currency`: rates
                prepared for a different base currency give a wrong result
                without any error.
                Cash already in `base_currency` needs no rate. Rates for
                currencies without cash are ignored.

        Returns:
            Sum of all cash balances in `base_currency`. Not rounded.

        Raises:
            TypeError: If `base_currency` or `rates` has a wrong type.
            ValueError: If a currency with a non-zero balance has no rate.
        """
        if not isinstance(base_currency, Currency):
            raise TypeError("Base currency of portfolio must be Currency type")
        if not isinstance(rates, dict):
            raise TypeError("Rates must be dict type")

        total = Money(Decimal(0), base_currency)
        for currency, cash_balance in self.cash_balances.items():
            if currency == base_currency:
                total += cash_balance
            else:
                if cash_balance.amount == Decimal(0):
                    continue

                if currency not in rates:
                    raise ValueError(
                        f"Rate of {currency} to {base_currency} "
                        f"is not provided in rates dict"
                    )

                rate = rates[currency]
                converted = cash_balance.currency_conversion(base_currency, rate)
                total += converted
        return total
