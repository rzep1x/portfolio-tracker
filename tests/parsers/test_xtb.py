from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import Workbook, load_workbook

from portfolio_tracker.domain.accounts import Account, AccountInfo, Broker
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    DividendTransaction,
    DividendTransactionType,
    Side,
    Trade,
)
from portfolio_tracker.parsers.xtb import (
    XtbRow,
    _cash_transaction,
    _dividend_transaction,
    _read_rows,
    _to_transaction,
    _trade,
    parse_xtb,
)

# Rejection tests first run a valid input, then change exactly one thing in it.
# The error message is not specified, so that is what proves the cause of the failure.


def _export(*rows, sheet="Cash Operations"):
    """In-memory XLSX export: five header rows, the given rows and the total.

    A row is (type, ticker, time, amount, id, comment). The columns the parser does
    not read are filled in here.
    """
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet
    for _ in range(4):
        worksheet.append(["Report header"])
    worksheet.append(
        ["Type", "Instrument", "Ticker", "Category", "Time", "Amount", "ID", "Comment"]
        + ["Product", "Position ID"]
    )
    for type_, ticker, time, amount, external_id, comment in rows:
        worksheet.append(
            [type_, "Some name", ticker, "Some category", time, amount, external_id]
            + [comment, "Some product", "9001"]
        )
    worksheet.append(["Total", None, None, None, None, 999.99])
    file = BytesIO()
    workbook.save(file)
    file.seek(0)
    return file


# _read_rows tests


def test_read_rows_maps_every_column():
    file = _export(
        [
            "Stock purchase",
            "AAA.US",
            datetime(2026, 3, 4, 10, 15, 30),
            -123.45,
            "1001",
            "OPEN BUY 3 @ 10.5",
        ]
    )

    rows = _read_rows(file)

    assert len(rows) == 1
    assert rows[0].type == "Stock purchase"
    assert rows[0].ticker == "AAA.US"
    assert rows[0].time == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert rows[0].amount == Decimal("-123.45")
    assert rows[0].external_id == "1001"
    assert rows[0].comment == "OPEN BUY 3 @ 10.5"


def test_read_rows_returns_xtb_row_objects():
    file = _export(
        ["Deposit", None, datetime(2026, 3, 4, 10, 15), 500, "1001", "Deposit comment"]
    )

    rows = _read_rows(file)

    assert len(rows) == 1
    assert isinstance(rows[0], XtbRow)


def test_read_rows_from_path(tmp_path):
    path = tmp_path / "export.xlsx"
    path.write_bytes(
        _export(
            [
                "Deposit",
                None,
                datetime(2026, 3, 4, 10, 15),
                512.25,
                "1001",
                "Deposit comment",
            ]
        ).getvalue()
    )

    rows = _read_rows(path)

    assert len(rows) == 1
    assert rows[0].external_id == "1001"
    assert rows[0].amount == Decimal("512.25")


def test_read_rows_time_is_aware_utc():
    file = _export(
        ["Deposit", None, datetime(2026, 7, 4, 23, 45), 500, "1001", "Deposit comment"]
    )

    rows = _read_rows(file)

    # Clock time is unchanged: the cell already means UTC, also in summer
    assert rows[0].time == datetime(2026, 7, 4, 23, 45, tzinfo=UTC)
    assert rows[0].time.utcoffset() == timedelta(0)


def test_read_rows_float_amount_is_exact_decimal():
    file = _export(
        [
            "Free funds interest",
            None,
            datetime(2026, 3, 4, 10, 15),
            0.1,
            "1001",
            "Interest comment",
        ]
    )

    rows = _read_rows(file)

    assert isinstance(rows[0].amount, Decimal)
    assert rows[0].amount == Decimal("0.1")


def test_read_rows_int_amount_is_decimal():
    file = _export(
        [
            "Withdrawal",
            None,
            datetime(2026, 3, 4, 10, 15),
            -75,
            "1001",
            "Withdrawal comment",
        ]
    )

    rows = _read_rows(file)

    assert isinstance(rows[0].amount, Decimal)
    assert rows[0].amount == Decimal("-75")


def test_read_rows_oldest_first():
    file = _export(
        ["Deposit", None, datetime(2026, 3, 6, 9, 0), 300, "1003", "Newest"],
        ["Deposit", None, datetime(2026, 3, 5, 9, 0), 200, "1002", "Middle"],
        ["Deposit", None, datetime(2026, 3, 4, 9, 0), 100, "1001", "Oldest"],
    )

    rows = _read_rows(file)

    assert [row.external_id for row in rows] == ["1001", "1002", "1003"]


def test_read_rows_same_time_lower_row_is_older():
    file = _export(
        [
            "Deposit",
            None,
            datetime(2026, 3, 4, 9, 0),
            200,
            "1002",
            "Listed first, so newer",
        ],
        [
            "Deposit",
            None,
            datetime(2026, 3, 4, 9, 0),
            100,
            "1001",
            "Listed second, so older",
        ],
    )

    rows = _read_rows(file)

    assert [row.external_id for row in rows] == ["1001", "1002"]


def test_read_rows_skips_subaccount_transfer():
    file = _export(
        ["Deposit", None, datetime(2026, 3, 6, 9, 0), 300, "1003", "Deposit comment"],
        [
            "Subaccount transfer",
            None,
            datetime(2026, 3, 5, 9, 0),
            -250,
            "1002",
            "Internal move",
        ],
        ["Deposit", None, datetime(2026, 3, 4, 9, 0), 100, "1001", "Deposit comment"],
    )

    rows = _read_rows(file)

    assert [row.external_id for row in rows] == ["1001", "1003"]


def test_read_rows_without_operations():
    file = _export()

    assert _read_rows(file) == []


def test_read_rows_cash_operation_with_empty_ticker():
    file = _export(
        ["Deposit", None, datetime(2026, 3, 4, 10, 15), 500, "1001", "Deposit comment"]
    )

    rows = _read_rows(file)

    assert len(rows) == 1
    assert rows[0].type == "Deposit"
    assert rows[0].ticker == ""
    assert rows[0].amount == Decimal("500")


def test_read_rows_empty_type():
    file = _export(
        [None, None, datetime(2026, 3, 4, 10, 15), 500, "1001", "Deposit comment"]
    )

    rows = _read_rows(file)

    assert len(rows) == 1
    assert rows[0].type == ""


def test_read_rows_empty_external_id():
    file = _export(
        ["Deposit", None, datetime(2026, 3, 4, 10, 15), 500, None, "Deposit comment"]
    )

    rows = _read_rows(file)

    assert len(rows) == 1
    assert rows[0].external_id == ""


def test_read_rows_empty_comment():
    file = _export(["Deposit", None, datetime(2026, 3, 4, 10, 15), 500, "1001", None])

    rows = _read_rows(file)

    assert len(rows) == 1
    assert rows[0].comment == ""


def test_read_rows_numeric_external_id_is_text():
    file = _export(
        ["Deposit", None, datetime(2026, 3, 4, 10, 15), 500, 1001, "Deposit comment"]
    )

    rows = _read_rows(file)

    assert len(rows) == 1
    assert rows[0].external_id == "1001"


def test_read_rows_uses_cash_operations_sheet():
    workbook = load_workbook(
        _export(
            [
                "Deposit",
                None,
                datetime(2026, 3, 4, 10, 15),
                500,
                "1001",
                "Deposit comment",
            ]
        )
    )
    other_sheet = workbook.create_sheet("Closed Positions", 0)
    other_sheet.append(["Not a cash operation"])
    workbook.active = 0
    file = BytesIO()
    workbook.save(file)
    file.seek(0)

    rows = _read_rows(file)

    assert [row.external_id for row in rows] == ["1001"]


def test_read_rows_missing_sheet():
    row = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 10, 15),
        500,
        "1001",
        "Deposit comment",
    ]
    valid_file = _export(row)
    broken_file = _export(row, sheet="Closed Positions")

    assert len(_read_rows(valid_file)) == 1
    with pytest.raises(KeyError):
        _read_rows(broken_file)


def test_read_rows_without_total_row():
    row = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 10, 15),
        500,
        "1001",
        "Deposit comment",
    ]
    workbook = load_workbook(_export(row))
    workbook.active.delete_rows(7)
    broken_file = BytesIO()
    workbook.save(broken_file)
    broken_file.seek(0)

    assert len(_read_rows(_export(row))) == 1
    with pytest.raises(ValueError, match="Unexpected layout"):
        _read_rows(broken_file)


def test_read_rows_header_one_row_shorter():
    row = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 10, 15),
        500,
        "1001",
        "Deposit comment",
    ]
    workbook = load_workbook(_export(row))
    workbook.active.delete_rows(1)
    broken_file = BytesIO()
    workbook.save(broken_file)
    broken_file.seek(0)

    assert len(_read_rows(_export(row))) == 1
    with pytest.raises(ValueError, match="Unexpected layout"):
        _read_rows(broken_file)


def test_read_rows_header_one_row_longer():
    row = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 10, 15),
        500,
        "1001",
        "Deposit comment",
    ]
    workbook = load_workbook(_export(row))
    workbook.active.insert_rows(1)
    broken_file = BytesIO()
    workbook.save(broken_file)
    broken_file.seek(0)

    assert len(_read_rows(_export(row))) == 1
    with pytest.raises(ValueError, match="Unexpected layout"):
        _read_rows(broken_file)


def test_read_rows_swapped_columns():
    row = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 10, 15),
        500,
        "1001",
        "Deposit comment",
    ]
    workbook = load_workbook(_export(row))
    workbook.active["F5"] = "ID"
    workbook.active["G5"] = "Amount"
    broken_file = BytesIO()
    workbook.save(broken_file)
    broken_file.seek(0)

    assert len(_read_rows(_export(row))) == 1
    with pytest.raises(ValueError, match="Unexpected layout"):
        _read_rows(broken_file)


def test_read_rows_empty_sheet():
    workbook = Workbook()
    workbook.active.title = "Cash Operations"
    file = BytesIO()
    workbook.save(file)
    file.seek(0)

    with pytest.raises(ValueError, match="Unexpected layout"):
        _read_rows(file)


def test_read_rows_time_is_text():
    first = [
        "Deposit",
        None,
        datetime(2026, 3, 5, 10, 15),
        500,
        "1002",
        "Deposit comment",
    ]
    second = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 10, 15),
        400,
        "1001",
        "Deposit comment",
    ]
    broken = first.copy()
    broken[2] = "2026-03-05 10:15:00"
    valid_file = _export(first, second)
    broken_file = _export(broken, second)

    assert len(_read_rows(valid_file)) == 2
    with pytest.raises(ValueError):
        _read_rows(broken_file)


def test_read_rows_time_is_empty():
    first = [
        "Deposit",
        None,
        datetime(2026, 3, 5, 10, 15),
        500,
        "1002",
        "Deposit comment",
    ]
    second = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 10, 15),
        400,
        "1001",
        "Deposit comment",
    ]
    broken = first.copy()
    broken[2] = None
    valid_file = _export(first, second)
    broken_file = _export(broken, second)

    assert len(_read_rows(valid_file)) == 2
    with pytest.raises(ValueError):
        _read_rows(broken_file)


# _trade tests


def test_trade_buy_sets_common_fields():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-123.45"),
        external_id="1001",
        comment="OPEN BUY 3 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert isinstance(trade, Trade)
    assert trade.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert trade.account_id == 7
    assert trade.external_id == "1001"
    assert trade.ticker == "AAA.US"
    assert trade.side == Side.BUY


def test_trade_buy_whole_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.side == Side.BUY
    assert trade.quantity == Decimal("2")
    assert trade.instrument_amount == Money(Decimal("21.0"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_sell_whole_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("87.65"),
        external_id="1001",
        comment="CLOSE BUY 2 @ 10.5",
    )

    trade = _trade(row, account_info, Side.SELL)

    assert trade.side == Side.SELL
    assert trade.quantity == Decimal("2")
    assert trade.instrument_amount == Money(Decimal("21.0"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_buy_fractional_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 0.5 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.side == Side.BUY
    assert trade.quantity == Decimal("0.5")
    assert trade.instrument_amount == Money(Decimal("5.25"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_sell_fractional_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("87.65"),
        external_id="1001",
        comment="CLOSE BUY 0.5 @ 10.5",
    )

    trade = _trade(row, account_info, Side.SELL)

    assert trade.side == Side.SELL
    assert trade.quantity == Decimal("0.5")
    assert trade.instrument_amount == Money(Decimal("5.25"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_buy_partial_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 3/10 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.side == Side.BUY
    assert trade.quantity == Decimal("3")
    assert trade.instrument_amount == Money(Decimal("31.5"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_sell_partial_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("87.65"),
        external_id="1001",
        comment="CLOSE BUY 3/10 @ 10.5",
    )

    trade = _trade(row, account_info, Side.SELL)

    assert trade.side == Side.SELL
    assert trade.quantity == Decimal("3")
    assert trade.instrument_amount == Money(Decimal("31.5"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_buy_partial_fractional_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 0.4/1.5 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.side == Side.BUY
    assert trade.quantity == Decimal("0.4")
    assert trade.instrument_amount == Money(Decimal("4.2"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_sell_partial_fractional_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("87.65"),
        external_id="1001",
        comment="CLOSE BUY 0.4/1.5 @ 10.5",
    )

    trade = _trade(row, account_info, Side.SELL)

    assert trade.side == Side.SELL
    assert trade.quantity == Decimal("0.4")
    assert trade.instrument_amount == Money(Decimal("4.2"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_buy_ticker_in_comment():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY AAA.US 1.5 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.side == Side.BUY
    assert trade.quantity == Decimal("1.5")
    assert trade.instrument_amount == Money(Decimal("15.75"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_sell_ticker_in_comment():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("87.65"),
        external_id="1001",
        comment="CLOSE BUY AAA.US 1.5 @ 10.5",
    )

    trade = _trade(row, account_info, Side.SELL)

    assert trade.side == Side.SELL
    assert trade.quantity == Decimal("1.5")
    assert trade.instrument_amount == Money(Decimal("15.75"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("87.65"), Currency.PLN)


def test_trade_ticker_in_comment_starts_with_digit():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="11B.PL",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-1000"),
        external_id="1001",
        comment="OPEN BUY 11B.PL 2 @ 500",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.ticker == "11B.PL"
    assert trade.quantity == Decimal("2")


def test_trade_instrument_amount_is_exact():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    # In float arithmetic 1.1 * 1.1 is 1.2100000000000002
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-4.9"),
        external_id="1001",
        comment="OPEN BUY 1.1 @ 1.1",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.quantity == Decimal("1.1")
    assert trade.instrument_amount == Money(Decimal("1.21"), Currency.USD)


def test_trade_fractional_quantity_is_not_rounded():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-5.22"),
        external_id="1001",
        comment="OPEN BUY 0.1234 @ 10.57",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.quantity == Decimal("0.1234")
    assert trade.instrument_amount == Money(Decimal("1.304338"), Currency.USD)


def test_trade_us_ticker_is_usd():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.EUR)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-19.3"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.instrument_amount == Money(Decimal("21"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("19.3"), Currency.EUR)


def test_trade_de_ticker_is_eur():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stocks/ETF purchase",
        ticker="BBB.DE",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-91.7"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.instrument_amount == Money(Decimal("21"), Currency.EUR)
    assert trade.settlement_amount == Money(Decimal("91.7"), Currency.PLN)


def test_trade_pl_ticker_is_pln():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.USD)
    row = XtbRow(
        type="Stocks/ETF purchase",
        ticker="CCC.PL",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-5.8"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.instrument_amount == Money(Decimal("21"), Currency.PLN)
    assert trade.settlement_amount == Money(Decimal("5.8"), Currency.USD)


def test_trade_buy_same_currency_uses_row_amount():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    # price * quantity is 21, the broker rounded the amount
    row = XtbRow(
        type="Stock purchase",
        ticker="CCC.PL",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-21.03"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )

    trade = _trade(row, account_info, Side.BUY)

    assert trade.quantity == Decimal("2")
    assert trade.instrument_amount == Money(Decimal("21.03"), Currency.PLN)
    assert trade.settlement_amount == Money(Decimal("21.03"), Currency.PLN)


def test_trade_sell_same_currency_uses_row_amount():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.USD)
    # price * quantity is 31.5, the broker rounded the amount
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("31.47"),
        external_id="1001",
        comment="CLOSE BUY 3/10 @ 10.5",
    )

    trade = _trade(row, account_info, Side.SELL)

    assert trade.quantity == Decimal("3")
    assert trade.instrument_amount == Money(Decimal("31.47"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("31.47"), Currency.USD)


def test_trade_unsupported_ticker_suffix():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, ticker="AAA.UK")

    assert _trade(row, account_info, Side.BUY).ticker == "AAA.US"
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_ticker_without_suffix():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, ticker="AAA")

    assert _trade(row, account_info, Side.BUY).ticker == "AAA.US"
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_ticker_suffix_only_starts_like_supported():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, ticker="AAA.USX")

    assert _trade(row, account_info, Side.BUY).ticker == "AAA.US"
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_empty():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_unrelated():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="Some other text")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_open_sell():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="OPEN SELL 2 @ 10.5")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_without_price():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="OPEN BUY 2")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_without_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="OPEN BUY @ 10.5")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_quantity_is_text():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="OPEN BUY two @ 10.5")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_negative_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="OPEN BUY -2 @ 10.5")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_three_part_quantity():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="OPEN BUY 2/3/4 @ 10.5")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_text_after():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="OPEN BUY 2 @ 10.5 extra")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_text_before():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-87.65"),
        external_id="1001",
        comment="OPEN BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="extra OPEN BUY 2 @ 10.5")

    assert _trade(row, account_info, Side.BUY).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.BUY)


def test_trade_comment_close_sell():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("87.65"),
        external_id="1001",
        comment="CLOSE BUY 2 @ 10.5",
    )
    broken_row = replace(row, comment="CLOSE SELL 2 @ 10.5")

    assert _trade(row, account_info, Side.SELL).quantity == Decimal("2")
    with pytest.raises(ValueError):
        _trade(broken_row, account_info, Side.SELL)


# _cash_transaction tests


def test_cash_transaction_positive_amount():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Deposit",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("512.25"),
        external_id="1001",
        comment="Deposit comment",
    )

    transaction = _cash_transaction(row, account_info, CashTransactionType.DEPOSIT)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.DEPOSIT
    assert transaction.amount == Money(Decimal("512.25"), Currency.PLN)


def test_cash_transaction_negative_amount_is_stored_positive():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Withdrawal",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-75.5"),
        external_id="1001",
        comment="Withdrawal comment",
    )

    transaction = _cash_transaction(row, account_info, CashTransactionType.WITHDRAWAL)

    assert transaction.type == CashTransactionType.WITHDRAWAL
    assert transaction.amount == Money(Decimal("75.5"), Currency.PLN)
    assert transaction.cash_effect == Money(Decimal("-75.5"), Currency.PLN)


def test_cash_transaction_uses_account_currency():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.EUR)
    row = XtbRow(
        type="Free funds interest",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("0.37"),
        external_id="1001",
        comment="Interest comment",
    )

    transaction = _cash_transaction(row, account_info, CashTransactionType.INTEREST)

    assert transaction.type == CashTransactionType.INTEREST
    assert transaction.amount == Money(Decimal("0.37"), Currency.EUR)


# _dividend_transaction tests


def test_dividend_transaction_payout():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Dividend",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("4.44"),
        external_id="1001",
        comment="Dividend comment",
    )

    transaction = _dividend_transaction(
        row, account_info, DividendTransactionType.PAYOUT
    )

    assert isinstance(transaction, DividendTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.ticker == "AAA.US"
    assert transaction.type == DividendTransactionType.PAYOUT
    # Account currency, although the instrument is in USD
    assert transaction.amount == Money(Decimal("4.44"), Currency.PLN)


def test_dividend_transaction_withholding_tax_is_stored_positive():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.EUR)
    row = XtbRow(
        type="Withholding tax",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-0.67"),
        external_id="1001",
        comment="Tax comment",
    )

    transaction = _dividend_transaction(
        row, account_info, DividendTransactionType.WITHHOLDING_TAX
    )

    assert transaction.ticker == "AAA.US"
    assert transaction.type == DividendTransactionType.WITHHOLDING_TAX
    assert transaction.amount == Money(Decimal("0.67"), Currency.EUR)
    assert transaction.cash_effect == Money(Decimal("-0.67"), Currency.EUR)


# _to_transaction tests


def test_to_transaction_stock_purchase():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-91.7"),
        external_id="1001",
        comment="OPEN BUY 2/5 @ 10.5",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, Trade)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.side == Side.BUY
    assert transaction.ticker == "AAA.US"
    assert transaction.quantity == Decimal("2")
    assert transaction.instrument_amount == Money(Decimal("21"), Currency.USD)
    assert transaction.settlement_amount == Money(Decimal("91.7"), Currency.PLN)


def test_to_transaction_stocks_etf_purchase():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stocks/ETF purchase",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-91.7"),
        external_id="1001",
        comment="OPEN BUY 2/5 @ 10.5",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, Trade)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.side == Side.BUY
    assert transaction.ticker == "AAA.US"
    assert transaction.quantity == Decimal("2")
    assert transaction.instrument_amount == Money(Decimal("21"), Currency.USD)
    assert transaction.settlement_amount == Money(Decimal("91.7"), Currency.PLN)


def test_to_transaction_stock_sell():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stock sell",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("91.7"),
        external_id="1001",
        comment="CLOSE BUY 2/5 @ 10.5",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, Trade)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.side == Side.SELL
    assert transaction.ticker == "AAA.US"
    assert transaction.quantity == Decimal("2")
    assert transaction.instrument_amount == Money(Decimal("21"), Currency.USD)
    assert transaction.settlement_amount == Money(Decimal("91.7"), Currency.PLN)


def test_to_transaction_stocks_etf_sale():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Stocks/ETF sale",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("91.7"),
        external_id="1001",
        comment="CLOSE BUY 2/5 @ 10.5",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, Trade)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.side == Side.SELL
    assert transaction.ticker == "AAA.US"
    assert transaction.quantity == Decimal("2")
    assert transaction.instrument_amount == Money(Decimal("21"), Currency.USD)
    assert transaction.settlement_amount == Money(Decimal("91.7"), Currency.PLN)


def test_to_transaction_dividend():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Dividend",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("4.44"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, DividendTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == DividendTransactionType.PAYOUT
    assert transaction.ticker == "AAA.US"
    assert transaction.amount == Money(Decimal("4.44"), Currency.PLN)


def test_to_transaction_withholding_tax():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Withholding tax",
        ticker="AAA.US",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-0.67"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, DividendTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == DividendTransactionType.WITHHOLDING_TAX
    assert transaction.ticker == "AAA.US"
    assert transaction.amount == Money(Decimal("0.67"), Currency.PLN)


def test_to_transaction_transfer_in():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Transfer",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("200.2"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.TRANSFER_IN
    assert transaction.amount == Money(Decimal("200.2"), Currency.PLN)


def test_to_transaction_transfer_out():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Transfer",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-200.2"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.TRANSFER_OUT
    assert transaction.amount == Money(Decimal("200.2"), Currency.PLN)


def test_to_transaction_ike_deposit_in():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="IKE deposit",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("200.2"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.TRANSFER_IN
    assert transaction.amount == Money(Decimal("200.2"), Currency.PLN)


def test_to_transaction_ike_deposit_out():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="IKE deposit",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-200.2"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.TRANSFER_OUT
    assert transaction.amount == Money(Decimal("200.2"), Currency.PLN)


def test_to_transaction_ikze_deposit_in():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="IKZE deposit",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("200.2"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.TRANSFER_IN
    assert transaction.amount == Money(Decimal("200.2"), Currency.PLN)


def test_to_transaction_ikze_deposit_out():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="IKZE deposit",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-200.2"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.TRANSFER_OUT
    assert transaction.amount == Money(Decimal("200.2"), Currency.PLN)


def test_to_transaction_free_funds_interest():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Free funds interest",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("0.37"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.INTEREST
    assert transaction.amount == Money(Decimal("0.37"), Currency.PLN)


def test_to_transaction_free_funds_interest_tax():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Free funds interest tax",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-0.07"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.INTEREST_TAX
    assert transaction.amount == Money(Decimal("0.07"), Currency.PLN)


def test_to_transaction_deposit():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Deposit",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("512.25"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.DEPOSIT
    assert transaction.amount == Money(Decimal("512.25"), Currency.PLN)


def test_to_transaction_withdrawal():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Withdrawal",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("-75.5"),
        external_id="1001",
        comment="Some comment",
    )

    transaction = _to_transaction(row, account_info)

    assert isinstance(transaction, CashTransaction)
    assert transaction.date == datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC)
    assert transaction.account_id == 7
    assert transaction.external_id == "1001"
    assert transaction.type == CashTransactionType.WITHDRAWAL
    assert transaction.amount == Money(Decimal("75.5"), Currency.PLN)


def test_to_transaction_unknown_type():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = XtbRow(
        type="Deposit",
        ticker="",
        time=datetime(2026, 3, 4, 10, 15, 30, tzinfo=UTC),
        amount=Decimal("512.25"),
        external_id="1001",
        comment="Deposit comment",
    )
    broken_row = replace(row, type="Unknown operation")

    assert isinstance(_to_transaction(row, account_info), CashTransaction)
    with pytest.raises(ValueError):
        _to_transaction(broken_row, account_info)


# parse_xtb tests


def test_parse_xtb_from_path(tmp_path):
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    path = tmp_path / "export.xlsx"
    path.write_bytes(
        _export(
            [
                "Stock purchase",
                "AAA.US",
                datetime(2026, 3, 5, 10, 15),
                -91.7,
                "1002",
                "OPEN BUY 2/5 @ 10.5",
            ],
            [
                "Deposit",
                None,
                datetime(2026, 3, 4, 10, 15),
                512.25,
                "1001",
                "Deposit comment",
            ],
        ).getvalue()
    )

    transactions = parse_xtb(path, account_info)

    assert len(transactions) == 2
    deposit, trade = transactions
    assert isinstance(deposit, CashTransaction)
    assert deposit.type == CashTransactionType.DEPOSIT
    assert deposit.date == datetime(2026, 3, 4, 10, 15, tzinfo=UTC)
    assert deposit.account_id == 7
    assert deposit.external_id == "1001"
    assert deposit.amount == Money(Decimal("512.25"), Currency.PLN)
    assert isinstance(trade, Trade)
    assert trade.side == Side.BUY
    assert trade.date == datetime(2026, 3, 5, 10, 15, tzinfo=UTC)
    assert trade.account_id == 7
    assert trade.external_id == "1002"
    assert trade.ticker == "AAA.US"
    assert trade.quantity == Decimal("2")
    assert trade.instrument_amount == Money(Decimal("21"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("91.7"), Currency.PLN)


def test_parse_xtb_from_binary_stream():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    file = _export(
        [
            "Stock purchase",
            "AAA.US",
            datetime(2026, 3, 5, 10, 15),
            -91.7,
            "1002",
            "OPEN BUY 2/5 @ 10.5",
        ],
        [
            "Deposit",
            None,
            datetime(2026, 3, 4, 10, 15),
            512.25,
            "1001",
            "Deposit comment",
        ],
    )

    transactions = parse_xtb(file, account_info)

    assert len(transactions) == 2
    deposit, trade = transactions
    assert isinstance(deposit, CashTransaction)
    assert deposit.type == CashTransactionType.DEPOSIT
    assert deposit.date == datetime(2026, 3, 4, 10, 15, tzinfo=UTC)
    assert deposit.account_id == 7
    assert deposit.external_id == "1001"
    assert deposit.amount == Money(Decimal("512.25"), Currency.PLN)
    assert isinstance(trade, Trade)
    assert trade.side == Side.BUY
    assert trade.date == datetime(2026, 3, 5, 10, 15, tzinfo=UTC)
    assert trade.account_id == 7
    assert trade.external_id == "1002"
    assert trade.ticker == "AAA.US"
    assert trade.quantity == Decimal("2")
    assert trade.instrument_amount == Money(Decimal("21"), Currency.USD)
    assert trade.settlement_amount == Money(Decimal("91.7"), Currency.PLN)


def test_parse_xtb_result_builds_account():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    rows = [
        [
            "Withdrawal",
            None,
            datetime(2026, 3, 16, 9, 0),
            -75,
            "1013",
            "Withdrawal comment",
        ],
        [
            "Stock sell",
            "AAA.US",
            datetime(2026, 3, 15, 9, 0),
            50.01,
            "1012",
            "CLOSE BUY 1/3 @ 12.5",
        ],
        ["IKE deposit", None, datetime(2026, 3, 14, 9, 0), 20, "1011", "IKE comment"],
        [
            "Transfer",
            None,
            datetime(2026, 3, 13, 9, 0),
            -50.05,
            "1010",
            "Transfer comment",
        ],
        [
            "Transfer",
            None,
            datetime(2026, 3, 12, 9, 0),
            200.2,
            "1009",
            "Transfer comment",
        ],
        [
            "Subaccount transfer",
            None,
            datetime(2026, 3, 11, 9, 0),
            -300,
            "1008",
            "Internal move",
        ],
        [
            "Free funds interest tax",
            None,
            datetime(2026, 3, 10, 9, 0),
            -0.02,
            "1007",
            "Tax comment",
        ],
        [
            "Free funds interest",
            None,
            datetime(2026, 3, 9, 9, 0),
            0.1,
            "1006",
            "Interest comment",
        ],
        [
            "Withholding tax",
            "AAA.US",
            datetime(2026, 3, 8, 9, 0),
            -0.66,
            "1005",
            "Tax comment",
        ],
        [
            "Dividend",
            "AAA.US",
            datetime(2026, 3, 7, 9, 0),
            4.4,
            "1004",
            "Dividend comment",
        ],
        [
            "Stocks/ETF purchase",
            "CCC.PL",
            datetime(2026, 3, 6, 9, 0),
            -100.25,
            "1003",
            "OPEN BUY 2/5 @ 50",
        ],
        [
            "Stock purchase",
            "AAA.US",
            datetime(2026, 3, 5, 9, 0),
            -121.21,
            "1002",
            "OPEN BUY 3 @ 10.1",
        ],
        [
            "Deposit",
            None,
            datetime(2026, 3, 4, 9, 0),
            1000.5,
            "1001",
            "Deposit comment",
        ],
    ]
    file = _export(*rows)
    file_for_rows = _export(*rows)

    transactions = parse_xtb(file, account_info)
    account = Account.from_transactions(account_info, transactions)
    rows = _read_rows(file_for_rows)

    assert len(transactions) == 12
    assert account.cash_balance == Money(Decimal("928.02"), Currency.PLN)
    assert sum(row.amount for row in rows) == Decimal("928.02")
    assert account.positions["AAA.US"].quantity == Decimal("2")
    assert account.positions["CCC.PL"].quantity == Decimal("2")
    assert account.dividends == {"AAA.US": Money(Decimal("4.4"), Currency.PLN)}
    assert account.withholding_taxes == {"AAA.US": Money(Decimal("0.66"), Currency.PLN)}


def test_parse_xtb_buy_and_sell_at_same_time_builds_account():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    file = _export(
        [
            "Stock sell",
            "CCC.PL",
            datetime(2026, 3, 4, 9, 0),
            22.5,
            "1002",
            "CLOSE BUY 2 @ 11.25",
        ],
        [
            "Stock purchase",
            "CCC.PL",
            datetime(2026, 3, 4, 9, 0),
            -21,
            "1001",
            "OPEN BUY 2 @ 10.5",
        ],
    )

    transactions = parse_xtb(file, account_info)
    # Raises if the sale comes before the purchase
    account = Account.from_transactions(account_info, transactions)

    assert [t.external_id for t in transactions] == ["1001", "1002"]
    assert account.positions["CCC.PL"].quantity == Decimal("0")
    assert account.cash_balance == Money(Decimal("1.5"), Currency.PLN)


def test_parse_xtb_skips_subaccount_transfer():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    file = _export(
        [
            "Subaccount transfer",
            None,
            datetime(2026, 3, 5, 9, 0),
            -250,
            "1002",
            "Internal move",
        ],
        ["Deposit", None, datetime(2026, 3, 4, 9, 0), 100, "1001", "Deposit comment"],
    )

    transactions = parse_xtb(file, account_info)

    assert [t.external_id for t in transactions] == ["1001"]


def test_parse_xtb_without_operations():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    file = _export()

    assert parse_xtb(file, account_info) == []


def test_parse_xtb_cash_operation_with_empty_ticker():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    file = _export(
        [
            "Free funds interest",
            None,
            datetime(2026, 3, 4, 9, 0),
            0.37,
            "1001",
            "Interest comment",
        ]
    )

    transactions = parse_xtb(file, account_info)

    assert len(transactions) == 1
    assert isinstance(transactions[0], CashTransaction)
    assert transactions[0].amount == Money(Decimal("0.37"), Currency.PLN)


def test_parse_xtb_cash_operation_with_empty_comment():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    file = _export(["Deposit", None, datetime(2026, 3, 4, 9, 0), 100, "1001", None])

    transactions = parse_xtb(file, account_info)

    assert len(transactions) == 1
    assert isinstance(transactions[0], CashTransaction)
    assert transactions[0].amount == Money(Decimal("100"), Currency.PLN)


def test_parse_xtb_dividend_with_empty_ticker():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Dividend",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        4.4,
        "1001",
        "Dividend comment",
    ]
    broken = row.copy()
    broken[1] = None
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_withholding_tax_with_empty_ticker():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Withholding tax",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        -0.66,
        "1001",
        "Tax comment",
    ]
    broken = row.copy()
    broken[1] = None
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_trade_with_empty_ticker():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Stock purchase",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        -91.7,
        "1001",
        "OPEN BUY 2 @ 10.5",
    ]
    broken = row.copy()
    broken[1] = None
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_trade_with_empty_comment():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Stock purchase",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        -91.7,
        "1001",
        "OPEN BUY 2 @ 10.5",
    ]
    broken = row.copy()
    broken[5] = None
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_empty_external_id():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 9, 0),
        100,
        "1001",
        "Deposit comment",
    ]
    broken = row.copy()
    broken[4] = None
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_empty_type():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Deposit",
        None,
        datetime(2026, 3, 4, 9, 0),
        100,
        "1001",
        "Deposit comment",
    ]
    broken = row.copy()
    broken[0] = None
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_missing_sheet():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = ["Deposit", None, datetime(2026, 3, 4, 9, 0), 100, "1001", "Deposit comment"]
    valid_file = _export(row)
    broken_file = _export(row, sheet="Closed Positions")

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(KeyError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_unknown_type():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = ["Deposit", None, datetime(2026, 3, 4, 9, 0), 100, "1001", "Deposit comment"]
    broken = row.copy()
    broken[0] = "Unknown operation"
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_positive_stock_purchase():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Stock purchase",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        -91.7,
        "1001",
        "OPEN BUY 2 @ 10.5",
    ]
    broken = row.copy()
    broken[3] = 91.7
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_positive_stocks_etf_purchase():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Stocks/ETF purchase",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        -91.7,
        "1001",
        "OPEN BUY 2 @ 10.5",
    ]
    broken = row.copy()
    broken[3] = 91.7
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_negative_stock_sell():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Stock sell",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        91.7,
        "1001",
        "CLOSE BUY 2 @ 10.5",
    ]
    broken = row.copy()
    broken[3] = -91.7
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_negative_stocks_etf_sale():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Stocks/ETF sale",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        91.7,
        "1001",
        "CLOSE BUY 2 @ 10.5",
    ]
    broken = row.copy()
    broken[3] = -91.7
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_negative_dividend():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Dividend",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        4.4,
        "1001",
        "Dividend comment",
    ]
    broken = row.copy()
    broken[3] = -4.4
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_positive_withholding_tax():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Withholding tax",
        "AAA.US",
        datetime(2026, 3, 4, 9, 0),
        -0.66,
        "1001",
        "Tax comment",
    ]
    broken = row.copy()
    broken[3] = 0.66
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_negative_interest():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Free funds interest",
        None,
        datetime(2026, 3, 4, 9, 0),
        0.37,
        "1001",
        "Interest comment",
    ]
    broken = row.copy()
    broken[3] = -0.37
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_positive_interest_tax():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Free funds interest tax",
        None,
        datetime(2026, 3, 4, 9, 0),
        -0.07,
        "1001",
        "Tax comment",
    ]
    broken = row.copy()
    broken[3] = 0.07
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_negative_deposit():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = ["Deposit", None, datetime(2026, 3, 4, 9, 0), 100, "1001", "Deposit comment"]
    broken = row.copy()
    broken[3] = -100
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)


def test_parse_xtb_positive_withdrawal():
    account_info = AccountInfo(7, "Main", Broker.XTB, Currency.PLN)
    row = [
        "Withdrawal",
        None,
        datetime(2026, 3, 4, 9, 0),
        -75,
        "1001",
        "Withdrawal comment",
    ]
    broken = row.copy()
    broken[3] = 75
    valid_file = _export(row)
    broken_file = _export(broken)

    assert len(parse_xtb(valid_file, account_info)) == 1
    with pytest.raises(ValueError):
        parse_xtb(broken_file, account_info)
