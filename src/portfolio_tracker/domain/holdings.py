"""Holding of one instrument, combined from positions on many accounts."""

from dataclasses import dataclass
from decimal import Decimal

from portfolio_tracker.domain.money import Currency, Money, sum_by_currency
from portfolio_tracker.domain.positions import Position


@dataclass(frozen=True)
class Holding:
    """Positions in one instrument viewed together across accounts.

    Amounts in the instrument currency are summed to one Money. Amounts in the
    account currency are kept separately for each currency, because accounts can
    have different ones.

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

    @property
    def account_cost_basis_by_currency(self) -> dict[Currency, Money]:
        """Cost of the held shares, separately for each account currency."""
        return sum_by_currency(p.account_cost_basis for p in self.positions)

    @property
    def account_realized_pnl_by_currency(self) -> dict[Currency, Money]:
        """Profit or loss from sales, separately for each account currency.

        Includes closed positions.
        """
        return sum_by_currency(p.account_realized_pnl for p in self.positions)
