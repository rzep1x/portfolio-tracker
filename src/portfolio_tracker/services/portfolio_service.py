"""Loading a portfolio, valuing its cash and converting it to a base currency."""

from collections.abc import Iterable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import BinaryIO

from portfolio_tracker.domain.accounts import AccountInfo
from portfolio_tracker.domain.base_currency import portfolio_in_base_currency
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.portfolio import Portfolio
from portfolio_tracker.domain.transactions import Transaction
from portfolio_tracker.market_data.exchange_rates import fetch_rates
from portfolio_tracker.parsers.xtb import parse_xtb


def current_rates(
    currencies: Iterable[Currency], base_currency: Currency
) -> dict[Currency, Decimal]:
    """Fetch the latest NBP exchange rates to one currency.

    Sends one request per currency.

    Args:
        currencies: Currencies to convert from.
        base_currency: Currency to convert to.

    Returns:
        For each currency, the number of units of `base_currency` per 1 unit of
        that currency, as expected by `Portfolio.total_cash`.

    Raises:
        ValueError: If no rate is available for a currency.
        requests.RequestException: If a request fails or the API returns an
            error status.
    """
    rates = {}
    for currency in currencies:
        [rate] = fetch_rates(
            source=currency,
            target=base_currency,
            start=date.today(),
            end=date.today(),
        ).values()
        rates[currency] = rate
    return rates


def load_portfolio(data: Iterable[tuple[AccountInfo, Path | BinaryIO]]) -> Portfolio:
    """Build a portfolio from XTB Excel exports.

    The transactions are not kept. To get them too, use `load_transactions`.

    Args:
        data: One pair per account: the account and its export, given as a path to
            the XLSX file or an open binary stream. An account cannot be split
            across several files.

    Returns:
        A portfolio with one account for every pair in `data`.

    Raises:
        OSError: If a file cannot be opened.
        KeyError: If a file has no "Cash Operations" sheet.
        ValueError: If the sheet layout or a row is not supported, account ids
            repeat, or an account cannot be built from its transactions (e.g.
            selling more than held).
        zipfile.BadZipFile: If a file is not a valid XLSX file.
        openpyxl.utils.exceptions.InvalidFileException: If a path has an
            unsupported extension, e.g. `.csv`.
        decimal.InvalidOperation: If an amount is empty or not a number.
    """
    infos, transactions = load_transactions(data)
    return Portfolio.from_transactions(infos, transactions)


def total_cash(portfolio: Portfolio, base_currency: Currency) -> Money:
    """Sum cash across all accounts at the latest NBP exchange rates.

    Args:
        portfolio: Portfolio whose cash is summed.
        base_currency: Currency of the result.

    Returns:
        Sum of all cash balances in `base_currency`. Not rounded.

    Raises:
        ValueError: If no rate is available for a currency.
        requests.RequestException: If a request fails or the API returns an
            error status.
    """
    rates = current_rates(portfolio.cash_balances, base_currency)
    return portfolio.total_cash(base_currency, rates)


def load_transactions(
    data: Iterable[tuple[AccountInfo, Path | BinaryIO]],
) -> tuple[list[AccountInfo], list[Transaction]]:
    """Read accounts and their transactions from XTB Excel exports.

    Use it instead of `load_portfolio` when the transactions themselves are needed,
    e.g. for `convert_to_base_currency`. They are not checked against each other
    here: repeated account ids or selling more than held raise an error only in
    `Portfolio.from_transactions`.

    Args:
        data: One pair per account: the account and its export, given as a path to
            the XLSX file or an open binary stream.

    Returns:
        The accounts in the order of `data`, and the transactions of all accounts
        in one list, file by file.

    Raises:
        OSError: If a file cannot be opened.
        KeyError: If a file has no "Cash Operations" sheet.
        ValueError: If the sheet layout or a row is not supported.
        zipfile.BadZipFile: If a file is not a valid XLSX file.
        openpyxl.utils.exceptions.InvalidFileException: If a path has an
            unsupported extension, e.g. `.csv`.
        decimal.InvalidOperation: If an amount is empty or not a number.
    """
    transactions = []
    infos = []
    for account_info, file in data:
        transactions.extend(parse_xtb(file, account_info))
        infos.append(account_info)
    return infos, transactions


def historical_rates(
    currencies: Iterable[Currency], base_currency: Currency, start: date
) -> dict[Currency, dict[date, Decimal]]:
    """Fetch NBP exchange rates to one currency, from `start` until today.

    Sends one request per currency.

    Args:
        currencies: Currencies to convert from.
        base_currency: Currency to convert to.
        start: First day that needs a rate, e.g. the Polish date of the first
            transaction. If NBP published no rate on that day, the latest earlier
            one is included.

    Returns:
        For each currency, publication dates mapped to rates: how many units of
        `base_currency` one unit of that currency is worth, as expected by
        `portfolio_in_base_currency`. Weekends and holidays have no entry. A
        currency without any available rates gets an empty dict, not an error.

    Raises:
        ValueError: If `start` is in the future.
        requests.RequestException: If a request fails or the API returns an
            error status.
    """
    return {
        currency: fetch_rates(currency, base_currency, start, date.today())
        for currency in currencies
    }


def convert_to_base_currency(
    infos: list[AccountInfo], transactions: list[Transaction], base_currency: Currency
) -> Portfolio:
    """Build a portfolio in one currency at the NBP rates from transaction dates.

    Fetches the rates from the first transaction until today, one request per
    account currency, and passes them to `portfolio_in_base_currency`. Cash in
    the result is a sum at historical rates. For its current value, use
    `total_cash` on the original portfolio.

    Args:
        infos: One entry per account, in its original currency.
        transactions: Transactions of all accounts, in their original currencies,
            e.g. from `load_transactions`. They must already be accepted by
            `Portfolio.from_transactions` with the same `infos`: a transaction
            in a different currency than its account may be converted here
            without any error.
        base_currency: Currency to convert account amounts to.

    Returns:
        A portfolio with one account for every entry in `infos`, each with
        `base_currency` as its currency. Amounts are not rounded.

    Raises:
        KeyError: If a transaction is in a currency other than `base_currency`
            that no account has.
        ValueError: If no rate is available for a transaction, or the portfolio
            cannot be built (e.g. repeated account ids or selling more than held).
        requests.RequestException: If a request fails or the API returns an
            error status.
    """
    start = min((t.date.date() for t in transactions), default=date.today())
    currencies = {info.currency for info in infos}
    rates = historical_rates(currencies, base_currency, start)
    return portfolio_in_base_currency(infos, transactions, base_currency, rates)
