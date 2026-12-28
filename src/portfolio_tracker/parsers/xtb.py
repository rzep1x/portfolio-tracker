from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from openpyxl import load_workbook

from portfolio_tracker.domain.accounts import AccountInfo
from portfolio_tracker.domain.money import Money
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    DividendTransaction,
    DividendTransactionType,
    Transaction,
)


@dataclass
class XtbRow:
    type: str
    ticker: str
    time: datetime
    amount: Decimal
    external_id: str
    comment: str


def parse_xtb(file: str, account_info: AccountInfo) -> list[Transaction]:
    rows = _read_rows(file)



def _read_rows(file) -> list[XtbRow]:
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

def _to_transaction(row: XtbRow, account_info: AccountInfo) -> Transaction:
    match row.type:
        case "Stock purchase" | "Stocks/ETF purchase":
            pass # Trade buy
        case "Stock sell" | "Stocks/ETF sale":
            pass # Trade sell
        case "Dividend":
            return DividendTransaction(
                type=DividendTransactionType.PAYOUT,
                date=row.time,
                account_id=account_info.id,
                external_id=row.external_id,
                ticker=row.ticker,
                amount=Money(row.amount, account_info.currency)
            )
        case "Withholding tax":
            return DividendTransaction(
                type=DividendTransactionType.WITHHOLDING_TAX,
                date=row.time,
                account_id=account_info.id,
                external_id=row.external_id,
                ticker=row.ticker,
                amount=Money(abs(row.amount), account_info.currency)
            )
        case "Transfer" | "IKE deposit" | "IKZE deposit":
            type = (
                CashTransactionType.TRANSFER_IN
                if row.amount > 0
                else CashTransactionType.TRANSFER_OUT
            )
            return CashTransaction(
                type=type,
                date=row.time,
                account_id=account_info.id,
                external_id=row.external_id,
                amount=Money(abs(row.amount), account_info.currency)
            )
        case "Free funds interest":
            return CashTransaction(
                type=CashTransactionType.INTEREST,
                date=row.time,
                account_id=account_info.id,
                external_id=row.external_id,
                amount=Money(row.amount, account_info.currency)
            )
        case "Free funds interest tax":
            return CashTransaction(
                type=CashTransactionType.INTEREST_TAX,
                date=row.time,
                account_id=account_info.id,
                external_id=row.external_id,
                amount=Money(abs(row.amount), account_info.currency)
            )
        case "Deposit":
            return CashTransaction(
                type=CashTransactionType.DEPOSIT,
                date=row.time,
                account_id=account_info.id,
                external_id=row.external_id,
                amount=Money(row.amount, account_info.currency)
            )
        case "Withdrawal":
            return CashTransaction(
                type=CashTransactionType.WITHDRAWAL,
                date=row.time,
                account_id=account_info.id,
                external_id=row.external_id,
                amount=Money(abs(row.amount), account_info.currency)
            )
        case _:
            raise ValueError(f"Unsupported XTB operation type: {row.type}")


