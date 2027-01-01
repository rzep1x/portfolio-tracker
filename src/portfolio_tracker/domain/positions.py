"""Position in one instrument, computed from its trades."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Self

from portfolio_tracker.domain.money import Money
from portfolio_tracker.domain.transactions import Side, Trade


@dataclass(frozen=True, kw_only=True)
class Position:
    """Shares of one instrument on one account, costed by the average cost method.

    Cost and realized PnL are kept in two currencies: the instrument currency
    and the account currency. The account amounts use the rates of the trades,
    so they include the effect of exchange rate changes. In a portfolio built by
    `portfolio_in_base_currency` they are also converted to the base currency at
    the rate from the trade date.

    A closed position has zero quantity and zero cost basis in both currencies,
    but keeps its realized PnL.

    Attributes:
        ticker: Instrument symbol, stored stripped and uppercased.
        quantity: Number of shares held, zero or positive.
        cost_basis: Total purchase cost of the held shares in instrument currency.
        realized_pnl: Profit or loss from sales, in the currency of `cost_basis`.
        account_cost_basis: Total purchase cost of the held shares in account
            currency.
        account_realized_pnl: Profit or loss from sales, in the currency of
            `account_cost_basis`.
        account_realized_price_pnl: Part of `account_realized_pnl` that comes from
            the price change, in the currency of `account_cost_basis`. The profit
            or loss of each sale is converted at the rate of that sale.

    Raises:
        TypeError: If any field has the wrong type.
        ValueError: If `ticker` is empty, `quantity` is negative or not finite,
            a cost basis is negative, `quantity` and both cost bases are not
            all zero or all positive, or a realized PnL is in a different
            currency than its cost basis.
    """

    ticker: str
    quantity: Decimal
    cost_basis: Money
    realized_pnl: Money
    account_cost_basis: Money
    account_realized_pnl: Money
    account_realized_price_pnl: Money

    def __post_init__(self) -> None:
        # Ticker validation
        if not isinstance(self.ticker, str):
            raise TypeError("Ticker must be str type")

        object.__setattr__(self, "ticker", self.ticker.strip().upper())

        if not self.ticker:
            raise ValueError("Ticker cannot be empty")

        # Quantity validation
        if not isinstance(self.quantity, Decimal):
            raise TypeError("Quantity of shares must be Decimal type")
        if not self.quantity.is_finite() or self.quantity < 0:
            raise ValueError("Quantity of shares must be a non-negative finite number")

        # Cost basis validation
        if not isinstance(self.cost_basis, Money):
            raise TypeError("Cost basis must be Money type")
        if self.cost_basis.amount < 0:
            raise ValueError("Cost basis amount must be a non-negative number")

        # Realized PnL validation
        if not isinstance(self.realized_pnl, Money):
            raise TypeError("Realized PnL must be Money type")

        if self.realized_pnl.currency != self.cost_basis.currency:
            raise ValueError("Realized PnL must be in the same currency as cost basis")

        # Account cost basis validation
        if not isinstance(self.account_cost_basis, Money):
            raise TypeError("Account cost basis must be Money type")
        if self.account_cost_basis.amount < 0:
            raise ValueError("Account cost basis amount must be a non-negative number")

        # Account realized PnL validation
        if not isinstance(self.account_realized_pnl, Money):
            raise TypeError("Account realized PnL must be Money type")

        if self.account_realized_pnl.currency != self.account_cost_basis.currency:
            raise ValueError(
                "Account realized PnL "
                "must be in the same currency as account cost basis"
            )

        # Account realized price PnL validation
        if not isinstance(self.account_realized_price_pnl, Money):
            raise TypeError("Account realized price PnL must be Money type")
        if self.account_realized_price_pnl.currency != self.account_cost_basis.currency:
            raise ValueError(
                "Account realized price PnL must have same currency "
                "as account cost basis"
            )

        # Closed position validation: quantity and cost basis amount
        # must be both zero or positive
        closed = self.quantity == 0
        if closed != (self.cost_basis.amount == 0) or closed != (
            self.account_cost_basis.amount == 0
        ):
            raise ValueError(
                "Quantity and both cost basis must both be zero or both positive"
            )

    @classmethod
    def from_trades(cls, trades: list[Trade]) -> Self:
        """Build a position by replaying trades of one instrument.

        `cost_basis` and `realized_pnl` come from `instrument_amount`, so they
        are in the instrument currency. `account_cost_basis` and
        `account_realized_pnl` come from `settlement_amount`, so they are in the
        account currency. `account_realized_price_pnl` is the profit or loss of
        each sale in the instrument currency, converted at the rate of that sale
        (`settlement_amount` / `instrument_amount`).

        Args:
            trades: Non-empty list of trades with one ticker, one instrument
                currency and one settlement currency. They do not have to be
                sorted by date, but trades with identical `date` keep this order.

        Returns:
            The position left after all trades.

        Raises:
            ValueError: If `trades` is empty, tickers, instrument currencies or
                settlement currencies differ, or a sale exceeds the shares held
                at that point.
        """
        # Validation
        if not trades:
            raise ValueError("Trades cannot be empty")

        tickers = {trade.ticker for trade in trades}
        if len(tickers) != 1:
            raise ValueError("All trades must have the same ticker")

        currencies = {trade.instrument_amount.currency for trade in trades}
        if len(currencies) != 1:
            raise ValueError("All trades must be in the same currency")

        account_currencies = {trade.settlement_amount.currency for trade in trades}
        if len(account_currencies) != 1:
            raise ValueError("All trades must have same settlement amount currency")

        # Sort by date only. Stable sort: same-date trades keep the user's order.
        # No BUY-before-SELL tie-break on purpose: a same-day SELL before BUY can be
        # real, and reordering it would silently falsify the history.
        # So the given order is trusted. If it is wrong (e.g. dates without time),
        # this fails only when a SELL exceeds the shares held; otherwise realized
        # PnL and cost basis are computed from that order without any error.
        trades = sorted(trades, key=lambda t: t.date)

        # Starting values
        quantity = Decimal(0)
        ticker = trades[0].ticker

        instrument_currency = trades[0].instrument_amount.currency
        cost_basis = Money(Decimal(0), instrument_currency)
        realized_pnl = Money(Decimal(0), instrument_currency)

        account_currency = trades[0].settlement_amount.currency
        account_cost_basis = Money(Decimal(0), account_currency)
        account_realized_pnl = Money(Decimal(0), account_currency)

        account_realized_price_pnl = Money(Decimal(0), account_currency)

        # Position builder
        for trade in trades:
            if trade.side == Side.BUY:
                quantity += trade.quantity
                cost_basis += trade.instrument_amount
                account_cost_basis += trade.settlement_amount
            elif trade.side == Side.SELL:
                if trade.quantity > quantity:
                    raise ValueError(
                        f"Cannot sell {trade.quantity} {ticker} on {trade.date}: "
                        f"only {quantity} held"
                    )
                if trade.quantity == quantity:
                    # Selling everything:
                    # take the whole cost to avoid rounding leftovers
                    sold_cost = cost_basis
                    account_sold_cost = account_cost_basis
                else:
                    sold_cost = cost_basis * trade.quantity / quantity
                    account_sold_cost = account_cost_basis * trade.quantity / quantity

                sale_pnl = trade.instrument_amount - sold_cost
                realized_pnl += sale_pnl
                cost_basis -= sold_cost

                account_realized_pnl += trade.settlement_amount - account_sold_cost
                account_cost_basis -= account_sold_cost

                sale_rate = (
                    trade.settlement_amount.amount / trade.instrument_amount.amount
                )

                # Not currency_conversion: amounts converted to a base currency
                # can share one currency and still differ, so the rate is not
                # always 1.
                account_realized_price_pnl += Money(
                    sale_pnl.amount * sale_rate, account_currency
                )

                quantity -= trade.quantity

            else:
                raise ValueError(f"Unsupported trade side: {trade.side}")

        return cls(
            ticker=ticker,
            quantity=quantity,
            cost_basis=cost_basis,
            realized_pnl=realized_pnl,
            account_cost_basis=account_cost_basis,
            account_realized_pnl=account_realized_pnl,
            account_realized_price_pnl=account_realized_price_pnl,
        )

    @property
    def average_cost(self) -> Money | None:
        """Average cost of one share in instrument currency, not rounded.

        None for a closed position.
        """
        if self.quantity == Decimal(0):
            return None
        return self.cost_basis / self.quantity

    @property
    def account_average_cost(self) -> Money | None:
        """Average cost of one share in account currency, not rounded.

        None for a closed position.
        """
        if self.quantity == Decimal(0):
            return None
        return self.account_cost_basis / self.quantity

    def market_value(self, current_price: Money) -> Money:
        """Calculate the value of the held shares at this price.

        Args:
            current_price: Current price of one share, non-negative, in the
                currency of `cost_basis`.

        Returns:
            Price times quantity, in the currency of `cost_basis`. Not rounded.
            Zero for a closed position.

        Raises:
            TypeError: If `current_price` is not Money.
            ValueError: If `current_price` is negative or in a different
                currency than `cost_basis`.
        """
        if not isinstance(current_price, Money):
            raise TypeError("Current price must be Money type")
        if current_price.amount < 0:
            raise ValueError("Current price must be a non-negative number")
        if current_price.currency != self.cost_basis.currency:
            raise ValueError("Current price must be in the same currency as cost basis")

        return current_price * self.quantity

    def unrealized_pnl(self, current_price: Money) -> Money:
        """Calculate the profit or loss if the shares were sold at this price.

        Args:
            current_price: Current price of one share, non-negative, in the
                currency of `cost_basis`.

        Returns:
            Market value minus cost basis, in the currency of `cost_basis`.
            Negative means a loss.

        Raises:
            TypeError: If `current_price` is not Money.
            ValueError: If `current_price` is negative or in a different
                currency than `cost_basis`.
        """
        return self.market_value(current_price) - self.cost_basis

    def account_unrealized_price_pnl(
        self, current_price: Money, current_rate: Decimal
    ) -> Money:
        """Calculate the price part of the unrealized PnL in account currency.

        The profit or loss from the price change is converted at `current_rate`,
        so the effect of the rate change on that profit is included here, not in
        `account_unrealized_currency_pnl`.

        Args:
            current_price: Current price of one share, non-negative, in the
                currency of `cost_basis`.
            current_rate: How many units of the account currency one unit of the
                instrument currency is worth now. Must be 1 when both
                currencies are the same.

        Returns:
            `unrealized_pnl` converted at `current_rate`. Not rounded. Negative
            means a loss.

        Raises:
            TypeError: If `current_price` is not Money or `current_rate` is not
                Decimal.
            ValueError: If `current_price` is negative or in a different
                currency than `cost_basis`, or `current_rate` is not positive and
                finite, or is not 1 when both currencies are the same.
        """
        return self.unrealized_pnl(current_price).currency_conversion(
            self.account_cost_basis.currency, current_rate
        )

    def account_unrealized_currency_pnl(
        self, current_price: Money, current_rate: Decimal
    ) -> Money:
        """Calculate the exchange rate part of the unrealized PnL in account currency.

        This is how much the value of `cost_basis` in account currency changed
        since the purchases. Together with `account_unrealized_price_pnl` it adds
        up to `account_unrealized_pnl`.

        Args:
            current_price: Current price of one share, non-negative, in the
                currency of `cost_basis`.
            current_rate: How many units of the account currency one unit of the
                instrument currency is worth now. Must be 1 when both
                currencies are the same.

        Returns:
            `account_unrealized_pnl` minus `account_unrealized_price_pnl`. Does not
            depend on `current_price`, apart from Decimal rounding. Not rounded.
            Negative means a loss.

        Raises:
            TypeError: If `current_price` is not Money or `current_rate` is not
                Decimal.
            ValueError: If `current_price` is negative or in a different
                currency than `cost_basis`, or `current_rate` is not positive and
                finite, or is not 1 when both currencies are the same.
        """
        return self.account_unrealized_pnl(
            current_price, current_rate
        ) - self.account_unrealized_price_pnl(current_price, current_rate)

    def account_unrealized_pnl(
        self, current_price: Money, current_rate: Decimal
    ) -> Money:
        """Calculate the unrealized profit or loss in account currency.

        Includes the effect of exchange rate changes since the purchases.

        Args:
            current_price: Current price of one share, non-negative, in the
                currency of `cost_basis`.
            current_rate: How many units of the account currency one unit of the
                instrument currency is worth now. Must be 1 when both
                currencies are the same.

        Returns:
            Market value converted at `current_rate` minus `account_cost_basis`.
            Not rounded. Negative means a loss.

        Raises:
            TypeError: If `current_price` is not Money or `current_rate` is not
                Decimal.
            ValueError: If `current_price` is negative or in a different
                currency than `cost_basis`, or `current_rate` is not positive and
                finite, or is not 1 when both currencies are the same.
        """
        value = self.market_value(current_price).currency_conversion(
            self.account_cost_basis.currency, current_rate
        )
        return value - self.account_cost_basis

    @property
    def account_realized_currency_pnl(self) -> Money:
        """Exchange rate part of `account_realized_pnl`, in account currency.

        Negative means a loss.
        """
        return self.account_realized_pnl - self.account_realized_price_pnl
