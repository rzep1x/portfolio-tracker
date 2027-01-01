"""Portfolio with account amounts converted to one base currency."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from portfolio_tracker.domain.accounts import AccountInfo
from portfolio_tracker.domain.money import Currency
from portfolio_tracker.domain.portfolio import Portfolio
from portfolio_tracker.domain.transactions import Transaction

_NBP_TIME_ZONE = ZoneInfo("Europe/Warsaw")


def _rate_on(rates: dict[date, Decimal], day: date) -> Decimal:
    """Return the latest rate published on or before `day`.

    The age of the rate is not limited, so a gap in `rates` gives an old rate
    without any error.

    Raises:
        ValueError: If there is no rate on or before `day`.
    """
    earlier = [d for d in rates if d <= day]
    if not earlier:
        raise ValueError(f"No exchange rate on or before {day}")
    return rates[max(earlier)]


def _convert(
    transaction: Transaction,
    base_currency: Currency,
    rates: dict[Currency, dict[date, Decimal]],
) -> Transaction:
    """Convert the account amount of a transaction at the rate from its date.

    The date is taken in Polish time, because NBP dates its rates that way.
    A transaction already in `base_currency` is returned unchanged.

    Raises:
        KeyError: If `rates` has no entry for the currency of the transaction.
        ValueError: If that currency has no rate on or before the date.
    """
    currency = transaction.cash_effect.currency
    if currency == base_currency:
        return transaction

    day = transaction.date.astimezone(_NBP_TIME_ZONE).date()
    rate = _rate_on(rates[currency], day)
    return transaction.with_account_currency(base_currency, rate)


def portfolio_in_base_currency(
    infos: list[AccountInfo],
    transactions: list[Transaction],
    base_currency: Currency,
    rates: dict[Currency, dict[date, Decimal]],
) -> Portfolio:
    """Build a portfolio with all account amounts in one currency.

    Each transaction is converted at the rate from its own date, not at the
    current one, so cost basis and realized PnL include the effect of exchange
    rate changes. Instrument amounts stay in the instrument currency.

    Cash is also a sum at historical rates, not its current value. For the
    current value, use `Portfolio.total_cash` on the original portfolio.
    Conversion hides currency mismatches, so check the original data first.

    Args:
        infos: One entry per account, in its original currency.
        transactions: Transactions of all accounts, in their original currencies.
            They do not have to be sorted by date, but trades with identical
            `date` keep this order. They must already be accepted by
            `Portfolio.from_transactions` with the same `infos`: a transaction
            in a different currency than its account is converted here without
            any error.
        base_currency: Currency to convert account amounts to.
        rates: For each currency, publication dates mapped to rates: how many
            units of `base_currency` one unit of that currency is worth.
            A day without a rate uses the latest earlier one, so the rates
            should start on or before the first transaction and have no gaps
            other than weekends and holidays. Transactions already in
            `base_currency` need no rates.

    Returns:
        A portfolio with one account for every entry in `infos`, each with
        `base_currency` as its currency. Amounts are not rounded.

    Raises:
        TypeError: If a rate is not Decimal.
        KeyError: If `rates` has no entry for the currency of a transaction.
        ValueError: If a currency has no rate on or before the date of its
            transaction, a rate is not positive and finite, account ids repeat,
            a transaction belongs to an unknown account, or an account cannot be
            built from its transactions (e.g. selling more than held).
    """
    base_infos = [replace(info, currency=base_currency) for info in infos]
    base_transactions = [
        _convert(transaction, base_currency, rates) for transaction in transactions
    ]
    return Portfolio.from_transactions(base_infos, base_transactions)
