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
    r"(?:OPEN|CLOSE) BUY (?:[A-Z]\S* )?"
    r"(?P<quantity>[\d.]+)(?:/[\d.]+)? @ (?P<price>[\d.]+)"
)

_CURRENCY_BY_SUFFIX = {"US": Currency.USD, "DE": Currency.EUR, "PL": Currency.PLN}


@dataclass
class XtbRow:
    type: str
    ticker: str
    time: datetime
    amount: Decimal
    external_id: str
    comment: str


def parse_xtb(file: Path | BinaryIO, account_info: AccountInfo) -> list[Transaction]:
    transactions: list[Transaction] = []
    for row in _read_rows(file):
        transaction = _to_transaction(row, account_info)
        if transaction.cash_effect.amount != row.amount:
            raise ValueError(
                f"Amount sign mismatch in {row.type!r}, id {row.external_id}"
            )
        transactions.append(transaction)
    return transactions


def _read_rows(file: Path | BinaryIO) -> list[XtbRow]:
    wb = load_workbook(file, data_only=True)
    ws = wb["Cash Operations"]
    xtb_rows: list[XtbRow] = []
    for row in ws.iter_rows(min_row=6, max_row=ws.max_row - 1, values_only=True):
        type = str(row[0])
        if type == "Subaccount transfer":
            continue # Moves money inside one account, no effect on it
        ticker = str(row[2])
        time = row[4]
        if not isinstance(time, datetime):
            raise ValueError("Time must be a date")
        time = time.replace(tzinfo=UTC)
        amount = Decimal(str(row[5]))
        external_id = str(row[6])
        comment = str(row[7])
        xtb_rows.append(XtbRow(type, ticker, time, amount, external_id, comment))
    return xtb_rows[::-1]


def _trade(row: XtbRow, account_info: AccountInfo, side: Side) -> Trade:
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
    return CashTransaction(
        type=type,
        date=row.time,
        account_id=account_info.id,
        external_id=row.external_id,
        amount=Money(abs(row.amount), account_info.currency)
    )


def _dividend_transaction(
    row: XtbRow, account_info: AccountInfo, type: DividendTransactionType
) -> DividendTransaction:
    return DividendTransaction(
        type=type,
        date=row.time,
        account_id=account_info.id,
        external_id=row.external_id,
        ticker=row.ticker,
        amount=Money(abs(row.amount), account_info.currency)
    )


def _to_transaction(row: XtbRow, account_info: AccountInfo) -> Transaction:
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
            return _cash_transaction(row, account_info, CashTransactionType.INTEREST_TAX)
        case "Deposit":
            return _cash_transaction(row, account_info, CashTransactionType.DEPOSIT)
        case "Withdrawal":
            return _cash_transaction(row, account_info, CashTransactionType.WITHDRAWAL)
        case _:
            raise ValueError(f"Unsupported XTB operation type: {row.type}")


