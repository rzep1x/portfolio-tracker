"""Parser of XTB "Cash Operations" exports (XLSX) into domain transactions."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import BinaryIO

from openpyxl import load_workbook

from portfolio_tracker.domain.accounts import AccountInfo
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    DividendTransaction,
    DividendTransactionType,
    Side,
    Trade,
    Transaction,
)

_TRADE_COMMENT = re.compile(
    r"(?:OPEN|CLOSE) BUY (?:\S*[A-Z]\S* )?"
    r"(?P<quantity>[\d.]+)(?:/[\d.]+)? @ (?P<price>[\d.]+)"
)

_CURRENCY_BY_SUFFIX = {"US": Currency.USD, "DE": Currency.EUR, "PL": Currency.PLN}

_HEADER = (
    "Type",
    "Instrument",
    "Ticker",
    "Category",
    "Time",
    "Amount",
    "ID",
    "Comment",
)


@dataclass
class XtbRow:
    """One row of the Cash Operations sheet.

    Attributes:
        type: XTB operation type, e.g. "Stock purchase".
        ticker: XTB symbol with exchange suffix, e.g. "AAPL.US".
        time: Time of the operation, in UTC.
        amount: Signed amount in the account currency.
        external_id: XTB id of the operation.
        comment: Free text. For trades it holds the quantity and the price.
    """

    type: str
    ticker: str
    time: datetime
    amount: Decimal
    external_id: str
    comment: str


def parse_xtb(file: Path | BinaryIO, account_info: AccountInfo) -> list[Transaction]:
    """Read the transactions of one account from an XTB Excel export.

    Args:
        file: Path to the XLSX file, or an open binary stream.
        account_info: Account the file belongs to. Its currency is used for every
            amount and is not checked against the file.

    Returns:
        Transactions in chronological order. Subaccount transfers are skipped.

    Raises:
        KeyError: If the file has no "Cash Operations" sheet.
        ValueError: If the sheet layout is unexpected, the time of a row is not a
            date, a row has an unsupported operation type, trade comment or ticker
            suffix, its amount has an unexpected sign, or a transaction cannot be
            built from it.
    """
    transactions: list[Transaction] = []
    for row in _read_rows(file):
        transaction = _to_transaction(row, account_info)
        if transaction.cash_effect.amount != row.amount:
            raise ValueError(
                f"Amount sign mismatch in {row.type!r}, id {row.external_id}"
            )
        transactions.append(transaction)
    return transactions


def _text(value: object) -> str:
    """Return a cell as text, with an empty cell as an empty string."""
    return "" if value is None else str(value)


def _read_rows(file: Path | BinaryIO) -> list[XtbRow]:
    """Read the data rows of the Cash Operations sheet, oldest first.

    Row 5 holds the column names and the last row is the total. Both are checked,
    so that a changed layout raises instead of losing an operation. The export lists
    the newest operation first. Subaccount transfers are skipped.

    Raises:
        KeyError: If the file has no "Cash Operations" sheet.
        ValueError: If the column names or the total row are not where expected, or
            the time of a row is not a date.
    """
    wb = load_workbook(file, data_only=True)
    ws = wb["Cash Operations"]
    xtb_rows: list[XtbRow] = []
    rows = list(ws.iter_rows(min_row=5, values_only=True))
    if len(rows) < 2 or rows[0][:8] != _HEADER or rows[-1][0] != "Total":
        raise ValueError("Unexpected layout of the Cash Operations sheet")
    for row in rows[1:-1]:
        type = _text(row[0])
        if type == "Subaccount transfer":
            continue  # Moves money inside one account, no effect on it
        ticker = _text(row[2])
        time = row[4]
        if not isinstance(time, datetime):
            raise ValueError("Time must be a date")
        time = time.replace(tzinfo=UTC)
        amount = Decimal(str(row[5]))
        external_id = _text(row[6])
        comment = _text(row[7])
        xtb_rows.append(XtbRow(type, ticker, time, amount, external_id, comment))
    return xtb_rows[::-1]


def _trade(row: XtbRow, account_info: AccountInfo, side: Side) -> Trade:
    """Build a trade from a purchase or sale row.

    The quantity comes from the comment and the instrument currency from the ticker
    suffix. If that currency is the account currency, the row amount is also the
    instrument amount. Otherwise the instrument amount is price times quantity.

    Raises:
        ValueError: If the comment does not match the expected pattern or the ticker
            suffix is unknown.
    """
    comment_match = _TRADE_COMMENT.fullmatch(row.comment)

    if comment_match is None:
        raise ValueError(f"Unsupported trade comment: {row.comment!r}")

    currency_suffix = row.ticker.rsplit(".", 1)[-1]
    if currency_suffix not in _CURRENCY_BY_SUFFIX:
        raise ValueError(f"Unknown currency for ticker {row.ticker!r}")
    instrument_currency = _CURRENCY_BY_SUFFIX[currency_suffix]

    quantity = Decimal(comment_match["quantity"])
    settlement_amount = Money(abs(row.amount), account_info.currency)
    if instrument_currency == account_info.currency:
        instrument_amount = settlement_amount
    else:
        price = Decimal(comment_match["price"])
        instrument_amount = Money(price * quantity, instrument_currency)

    return Trade(
        side=side,
        ticker=row.ticker,
        quantity=quantity,
        instrument_amount=instrument_amount,
        settlement_amount=settlement_amount,
        date=row.time,
        account_id=account_info.id,
        external_id=row.external_id,
    )


def _cash_transaction(
    row: XtbRow, account_info: AccountInfo, type: CashTransactionType
) -> CashTransaction:
    """Build a cash transaction. The direction comes from `type`, not the sign."""
    return CashTransaction(
        type=type,
        date=row.time,
        account_id=account_info.id,
        external_id=row.external_id,
        amount=Money(abs(row.amount), account_info.currency),
    )


def _dividend_transaction(
    row: XtbRow, account_info: AccountInfo, type: DividendTransactionType
) -> DividendTransaction:
    """Build a dividend payout or withholding tax. The direction comes from `type`."""
    return DividendTransaction(
        type=type,
        date=row.time,
        account_id=account_info.id,
        external_id=row.external_id,
        ticker=row.ticker,
        amount=Money(abs(row.amount), account_info.currency),
    )


def _to_transaction(row: XtbRow, account_info: AccountInfo) -> Transaction:
    """Map a row to a domain transaction by its XTB operation type.

    Raises:
        ValueError: If the type is not supported.
    """
    match row.type:
        case "Stock purchase" | "Stocks/ETF purchase":
            return _trade(row, account_info, Side.BUY)
        case "Stock sell" | "Stocks/ETF sale":
            return _trade(row, account_info, Side.SELL)
        case "Dividend":
            return _dividend_transaction(
                row, account_info, DividendTransactionType.PAYOUT
            )
        case "Withholding tax":
            return _dividend_transaction(
                row, account_info, DividendTransactionType.WITHHOLDING_TAX
            )
        case "Transfer" | "IKE deposit" | "IKZE deposit":
            type = (
                CashTransactionType.TRANSFER_IN
                if row.amount > 0
                else CashTransactionType.TRANSFER_OUT
            )
            return _cash_transaction(row, account_info, type)
        case "Free funds interest":
            return _cash_transaction(row, account_info, CashTransactionType.INTEREST)
        case "Free funds interest tax":
            return _cash_transaction(
                row, account_info, CashTransactionType.INTEREST_TAX
            )
        case "Deposit":
            return _cash_transaction(row, account_info, CashTransactionType.DEPOSIT)
        case "Withdrawal":
            return _cash_transaction(row, account_info, CashTransactionType.WITHDRAWAL)
        case _:
            raise ValueError(f"Unsupported XTB operation type: {row.type}")
