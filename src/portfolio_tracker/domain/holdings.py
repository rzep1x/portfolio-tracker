"""Holding of one instrument, combined from positions on many accounts."""

from dataclasses import dataclass
from decimal import Decimal

from portfolio_tracker.domain.money import Money
from portfolio_tracker.domain.positions import Position


@dataclass(frozen=True)
class Holding:
    """Positions in one instrument viewed together across accounts.

    Amounts are in the instrument currency, except those with the `account_`
    prefix. These are in the account currency and can be read only if all
    positions share it, as in a portfolio built by `portfolio_in_base_currency`.

    Attributes:
        positions: Non-empty list of positions with one ticker and one
            instrument currency. Closed positions are allowed.

    Raises:
        ValueError: If `positions` is empty, or tickers or instrument currencies
            differ.
    """

    positions: list[Position]

    def __post_init__(self) -> None:
        if not self.positions:
            raise ValueError("Holding must have at least one position")

        tickers = {p.ticker for p in self.positions}
        if len(tickers) != 1:
            raise ValueError("All positions must have the same ticker")

        currencies = {p.cost_basis.currency for p in self.positions}
        if len(currencies) != 1:
            raise ValueError(
                f"All {self.ticker} positions must have the same cost basis currency"
            )

    @property
    def ticker(self) -> str:
        """Instrument symbol shared by all positions."""
        return self.positions[0].ticker

    @property
    def quantity(self) -> Decimal:
        """Shares held across all accounts."""
        return sum((p.quantity for p in self.positions), start=Decimal(0))

    @property
    def cost_basis(self) -> Money:
        """Cost of the held shares, in instrument currency."""
        return sum(
            (p.cost_basis for p in self.positions),
            start=Money(Decimal(0), self.positions[0].cost_basis.currency),
        )

    @property
    def realized_pnl(self) -> Money:
        """Profit or loss from sales, in instrument currency.

        Includes closed positions.
        """
        return sum(
            (p.realized_pnl for p in self.positions),
            start=Money(Decimal(0), self.positions[0].realized_pnl.currency),
        )

    @property
    def average_cost(self) -> Money | None:
        """Average cost of one share in instrument currency, not rounded.

        None if no shares are held.
        """
        if self.quantity == Decimal(0):
            return None
        return self.cost_basis / self.quantity

    def market_value(self, current_price: Money) -> Money:
        """Calculate the value of the shares held across all accounts.

        Args:
            current_price: Current price of one share, non-negative, in the
                instrument currency.

        Returns:
            Price times quantity, in the instrument currency. Not rounded.
            Zero if no shares are held.

        Raises:
            TypeError: If `current_price` is not Money.
            ValueError: If `current_price` is negative or not in the instrument
                currency.
        """
        return sum(
            (p.market_value(current_price) for p in self.positions),
            start=Money(Decimal(0), self.positions[0].cost_basis.currency),
        )

    def unrealized_pnl(self, current_price: Money) -> Money:
        """Calculate the profit or loss if all held shares were sold at this price.

        Args:
            current_price: Current price of one share, non-negative, in the
                instrument currency.

        Returns:
            Market value minus cost basis, in the instrument currency. Not
            rounded. Negative means a loss. Zero if no shares are held.

        Raises:
            TypeError: If `current_price` is not Money.
            ValueError: If `current_price` is negative or not in the instrument
                currency.
        """
        return self.market_value(current_price) - self.cost_basis

    @property
    def account_cost_basis(self) -> Money:
        """Cost of the held shares, in account currency.

        Raises:
            ValueError: If the positions have different account currencies.
        """
        return sum(
            (p.account_cost_basis for p in self.positions),
            start=Money(Decimal(0), self.positions[0].account_cost_basis.currency),
        )

    @property
    def account_realized_pnl(self) -> Money:
        """Profit or loss from sales, in account currency.

        Includes closed positions.

        Raises:
            ValueError: If the positions have different account currencies.
        """
        return sum(
            (p.account_realized_pnl for p in self.positions),
            start=Money(Decimal(0), self.positions[0].account_realized_pnl.currency),
        )

    @property
    def account_realized_price_pnl(self) -> Money:
        """Price part of `account_realized_pnl`, in account currency.

        Includes closed positions.

        Raises:
            ValueError: If the positions have different account currencies.
        """
        return sum(
            (p.account_realized_price_pnl for p in self.positions),
            start=Money(
                Decimal(0), self.positions[0].account_realized_price_pnl.currency
            ),
        )

    @property
    def account_realized_currency_pnl(self) -> Money:
        """Exchange rate part of `account_realized_pnl`, in account currency.

        Includes closed positions. Negative means a loss.

        Raises:
            ValueError: If the positions have different account currencies.
        """
        return sum(
            (p.account_realized_currency_pnl for p in self.positions),
            start=Money(
                Decimal(0), self.positions[0].account_realized_currency_pnl.currency
            ),
        )

    def account_unrealized_pnl(
        self, current_price: Money, current_rate: Decimal
    ) -> Money:
        """Calculate the unrealized profit or loss in account currency.

        Includes the effect of exchange rate changes since the purchases.
        In a portfolio built by `portfolio_in_base_currency` the account currency
        is the base currency, so `current_rate` is the rate of the instrument
        currency to it, not the rate of the original account currency.

        Args:
            current_price: Current price of one share, non-negative, in the
                instrument currency.
            current_rate: How many units of the account currency one unit of the
                instrument currency is worth now. Must be 1 when both
                currencies are the same.

        Returns:
            Sum over all positions. Not rounded. Negative means a loss.

        Raises:
            TypeError: If `current_price` is not Money or `current_rate` is not
                Decimal.
            ValueError: If the positions have different account currencies,
                `current_price` is negative or not in the instrument currency,
                or `current_rate` is not positive and finite, or is not 1 when
                both currencies are the same.
        """
        return sum(
            (
                p.account_unrealized_pnl(current_price, current_rate)
                for p in self.positions
            ),
            start=Money(Decimal(0), self.positions[0].account_cost_basis.currency),
        )

    def account_unrealized_price_pnl(
        self, current_price: Money, current_rate: Decimal
    ) -> Money:
        """Calculate the price part of `account_unrealized_pnl`.

        The profit or loss from the price change is converted at `current_rate`.

        Args:
            current_price: Current price of one share, non-negative, in the
                instrument currency.
            current_rate: How many units of the account currency one unit of the
                instrument currency is worth now. Must be 1 when both
                currencies are the same.

        Returns:
            Sum over all positions. Not rounded. Negative means a loss.

        Raises:
            TypeError: If `current_price` is not Money or `current_rate` is not
                Decimal.
            ValueError: If the positions have different account currencies,
                `current_price` is negative or not in the instrument currency,
                or `current_rate` is not positive and finite, or is not 1 when
                both currencies are the same.
        """
        return sum(
            (
                p.account_unrealized_price_pnl(current_price, current_rate)
                for p in self.positions
            ),
            start=Money(Decimal(0), self.positions[0].account_cost_basis.currency),
        )

    def account_unrealized_currency_pnl(
        self, current_price: Money, current_rate: Decimal
    ) -> Money:
        """Calculate the exchange rate part of `account_unrealized_pnl`.

        Together with `account_unrealized_price_pnl` it adds up to
        `account_unrealized_pnl`.

        Args:
            current_price: Current price of one share, non-negative, in the
                instrument currency.
            current_rate: How many units of the account currency one unit of the
                instrument currency is worth now. Must be 1 when both
                currencies are the same.

        Returns:
            Sum over all positions. Not rounded. Negative means a loss.

        Raises:
            TypeError: If `current_price` is not Money or `current_rate` is not
                Decimal.
            ValueError: If the positions have different account currencies,
                `current_price` is negative or not in the instrument currency,
                or `current_rate` is not positive and finite, or is not 1 when
                both currencies are the same.
        """
        return sum(
            (
                p.account_unrealized_currency_pnl(current_price, current_rate)
                for p in self.positions
            ),
            start=Money(Decimal(0), self.positions[0].account_cost_basis.currency),
        )
