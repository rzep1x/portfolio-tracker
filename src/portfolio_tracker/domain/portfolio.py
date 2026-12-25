"""Portfolio of accounts and the totals computed across them."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Self

from portfolio_tracker.domain.accounts import Account, AccountInfo
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.positions import Position
from portfolio_tracker.domain.transactions import Transaction


@dataclass(frozen=True)
class Portfolio:
    """Accounts viewed together as one portfolio.

    Attributes:
        accounts: Accounts keyed by account id.

    Raises:
        TypeError: If `accounts` is not a dict, a key is not an int (bool is
            rejected too) or a value is not an Account.
        ValueError: If a key differs from the id of its account.
    """

    # TODO: Implement functionality to calculate profit/loss on currency rates.
    accounts: dict[int, Account]

    def __post_init__(self) -> None:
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
        """Build a portfolio by replaying transactions on their accounts.

        Args:
            infos: One entry per account. An account without transactions gets
                no positions, zero cash and zero fees.
            transactions: Transactions of all accounts. They do not have to be
                sorted by date, but trades with identical `date` keep this order.

        Returns:
            A portfolio with one account for every entry in `infos`.

        Raises:
            TypeError: If an element of `infos` or `transactions` has the wrong
                type.
            ValueError: If account ids repeat, a transaction belongs to an
                unknown account, or an account cannot be built from its
                transactions (e.g. a currency mismatch or selling more than
                held).
        """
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
        """Positions summed across all accounts, keyed by ticker.

        Closed positions (quantity 0) are included.

        Raises:
            ValueError: If the same ticker has different currencies in
                different accounts.
        """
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

    @staticmethod
    def _sum_by_currency(amounts: Iterable[Money]) -> dict[Currency, Money]:
        """Sum amounts separately for each currency."""
        result: dict[Currency, Money] = {}
        for amount in amounts:
            if amount.currency not in result:
                result[amount.currency] = amount
            else:
                result[amount.currency] += amount
        return result

    @staticmethod
    def _convert_and_sum(
        amounts: dict[Currency, Money],
        base_currency: Currency,
        rates: dict[Currency, Decimal]
    ) -> Money:
        """Convert amounts per currency to `base_currency` and sum them.

        Zero amounts and amounts already in `base_currency` need no rate.

        Raises:
            TypeError: If `base_currency` or `rates` has the wrong type.
            ValueError: If a currency with a non-zero amount has no rate.
        """
        if not isinstance(base_currency, Currency):
            raise TypeError("Base currency of portfolio must be Currency type")
        if not isinstance(rates, dict):
            raise TypeError("Rates must be dict type")

        total = Money(Decimal(0), base_currency)
        for currency, amount in amounts.items():
            if currency == base_currency:
                total += amount
            else:
                if amount.amount == Decimal(0):
                    continue

                if currency not in rates:
                    raise ValueError(
                        f"Rate of {currency} to {base_currency} "
                        f"is not provided in rates dict"
                    )

                rate = rates[currency]
                converted = amount.currency_conversion(base_currency, rate)
                total += converted
        return total

    @property
    def cash_balances(self) -> dict[Currency, Money]:
        """Cash summed across all accounts, separately for each currency."""
        return self._sum_by_currency(
            account.cash_balance for account in self.accounts.values()
        )

    def total_cash(
        self, base_currency: Currency, rates: dict[Currency, Decimal]
    ) -> Money:
        """Sum cash across all accounts, converted to one currency.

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
            TypeError: If `base_currency` or `rates` has the wrong type.
            ValueError: If a currency with a non-zero balance has no rate.
        """
        return self._convert_and_sum(
            amounts=self.cash_balances,
            base_currency=base_currency,
            rates=rates
        )

    @property
    def dividends_by_currency(self) -> dict[Currency, Money]:
        """Dividends summed across all accounts, separately for each currency."""
        return self._sum_by_currency(
            account.total_dividends for account in self.accounts.values()
        )

    @property
    def total_dividends(
        self, base_currency: Currency, rates: dict[Currency, Decimal]
    ) -> Money:
        """Sum gross dividends across all accounts, converted to one currency.

        Args:
            base_currency: Currency of the result.
            rates: Exchange rates to `base_currency`, as in `total_cash`.

        Returns:
            Sum of all dividends in `base_currency`, withholding tax not
            subtracted. Not rounded.

        Raises:
            TypeError: If `base_currency` or `rates` has the wrong type.
            ValueError: If a currency with non-zero dividends has no rate.
        """
        return self._convert_and_sum(
            amounts=self.dividends_by_currency,
            base_currency=base_currency,
            rates=rates
        )


    @property
    def withholding_taxes_by_currency(self) -> dict[Currency, Money]:
        """Withholding tax summed across all accounts, separately for each currency."""
        return self._sum_by_currency(
            acc.total_withholding_tax for acc in self.accounts.values()
        )

    @property
    def total_withholding_tax(
        self, base_currency: Currency, rates: dict[Currency, Decimal]
    ) -> Money:
        """Sum withholding tax across all accounts, converted to one currency.

        Args:
            base_currency: Currency of the result.
            rates: Exchange rates to `base_currency`, as in `total_cash`.

        Returns:
            Sum of all withholding tax in `base_currency`, as a positive amount.
            Not rounded.

        Raises:
            TypeError: If `base_currency` or `rates` has the wrong type.
            ValueError: If a currency with non-zero tax has no rate.
        """
        return self._convert_and_sum(
            amounts=self.withholding_taxes_by_currency,
            base_currency=base_currency,
            rates=rates
        )
