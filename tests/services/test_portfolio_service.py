from datetime import UTC, date, datetime
from decimal import Decimal
from io import BytesIO
from unittest.mock import Mock, call, create_autospec

import pytest
import requests
from openpyxl import Workbook

from portfolio_tracker.domain.accounts import Account, AccountInfo, Broker
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.portfolio import Portfolio
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
)
from portfolio_tracker.market_data.exchange_rates import fetch_rates
from portfolio_tracker.services import portfolio_service
from portfolio_tracker.services.portfolio_service import (
    convert_to_base_currency,
    current_rates,
    historical_rates,
    load_portfolio,
    load_transactions,
    total_cash,
)

# No test here touches the network: fetch_rates is always replaced.


def _export(*rows):
    """In-memory XTB export with the given (type, time, amount, id) cash rows."""
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Cash Operations"
    for _ in range(4):
        worksheet.append(["Report header"])
    worksheet.append(
        ["Type", "Instrument", "Ticker", "Category", "Time", "Amount", "ID", "Comment"]
        + ["Product", "Position ID"]
    )
    for type_, time, amount, external_id in rows:
        worksheet.append(
            [type_, None, None, None, time, amount, external_id, "Some comment"]
        )
    worksheet.append(["Total", None, None, None, None, 999.99])
    file = BytesIO()
    workbook.save(file)
    file.seek(0)
    return file


# current_rates tests


def test_current_rates_maps_each_currency_to_its_rate(monkeypatch):
    fetch = Mock(
        side_effect=[
            {date(2025, 1, 2): Decimal("4.27")},
            {date(2025, 1, 2): Decimal("4.12")},
        ]
    )
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    rates = current_rates([Currency.EUR, Currency.USD], Currency.PLN)

    assert rates == {Currency.EUR: Decimal("4.27"), Currency.USD: Decimal("4.12")}


def test_current_rates_asks_for_today_from_currency_to_base(monkeypatch):
    today = date(2025, 1, 2)
    fetch = Mock(return_value={today: Decimal("4.27")})
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)
    monkeypatch.setattr(portfolio_service, "date", Mock(today=Mock(return_value=today)))

    current_rates([Currency.EUR], Currency.PLN)

    # The other direction would give a wrong total without any error
    assert fetch.call_args_list == [
        call(source=Currency.EUR, target=Currency.PLN, start=today, end=today)
    ]


def test_current_rates_without_currencies_sends_no_request(monkeypatch):
    fetch = Mock()
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    assert current_rates([], Currency.PLN) == {}
    fetch.assert_not_called()


def test_current_rates_no_rate_available_raises(monkeypatch):
    monkeypatch.setattr(portfolio_service, "fetch_rates", Mock(return_value={}))

    with pytest.raises(ValueError):
        current_rates([Currency.EUR], Currency.PLN)


# historical_rates tests


def test_historical_rates_maps_each_currency_to_its_rates(monkeypatch):
    eur_rates = {
        date(2025, 1, 2): Decimal("4.27"),
        date(2025, 1, 3): Decimal("4.28"),
    }
    usd_rates = {
        date(2025, 1, 2): Decimal("4.12"),
        date(2025, 1, 3): Decimal("4.15"),
    }
    fetch = Mock(side_effect=[eur_rates, usd_rates])
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    rates = historical_rates(
        [Currency.EUR, Currency.USD], Currency.PLN, date(2025, 1, 2)
    )

    assert rates == {Currency.EUR: eur_rates, Currency.USD: usd_rates}


def test_historical_rates_asks_from_start_to_today_from_currency_to_base(monkeypatch):
    start = date(2024, 5, 6)
    today = date(2025, 1, 2)
    # autospec: arguments are compared the same way, positional or by name
    fetch = create_autospec(fetch_rates, return_value={today: Decimal("4.27")})
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)
    monkeypatch.setattr(portfolio_service, "date", Mock(today=Mock(return_value=today)))

    historical_rates([Currency.EUR], Currency.PLN, start)

    # The other direction would give wrong amounts without any error
    fetch.assert_called_once_with(
        source=Currency.EUR, target=Currency.PLN, start=start, end=today
    )


def test_historical_rates_without_currencies_sends_no_request(monkeypatch):
    fetch = Mock()
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    assert historical_rates([], Currency.PLN, date(2025, 1, 2)) == {}
    fetch.assert_not_called()


def test_historical_rates_no_rates_available_gives_empty_dict(monkeypatch):
    monkeypatch.setattr(portfolio_service, "fetch_rates", Mock(return_value={}))

    rates = historical_rates([Currency.EUR], Currency.PLN, date(2025, 1, 2))

    assert rates == {Currency.EUR: {}}


def test_historical_rates_failed_request_raises(monkeypatch):
    fetch = Mock(side_effect=requests.ConnectionError)
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    with pytest.raises(requests.ConnectionError):
        historical_rates([Currency.EUR], Currency.PLN, date(2025, 1, 2))


# load_portfolio tests


def test_load_portfolio_keeps_accounts_separate():
    pln_info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    eur_info = AccountInfo(2, "Euro", Broker.XTB, Currency.EUR)
    pln_file = _export(["Deposit", datetime(2026, 3, 4, 10, 15), 500, "1001"])
    eur_file = _export(["Deposit", datetime(2026, 3, 5, 10, 15), 200, "2001"])

    portfolio = load_portfolio([(pln_info, pln_file), (eur_info, eur_file)])

    assert set(portfolio.accounts) == {1, 2}
    assert portfolio.accounts[1].info == pln_info
    assert portfolio.accounts[1].cash_balance == Money(Decimal("500"), Currency.PLN)
    assert portfolio.accounts[2].info == eur_info
    assert portfolio.accounts[2].cash_balance == Money(Decimal("200"), Currency.EUR)


def test_load_portfolio_from_path(tmp_path):
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    path = tmp_path / "export.xlsx"
    path.write_bytes(
        _export(["Deposit", datetime(2026, 3, 4, 10, 15), 500, "1001"]).getvalue()
    )

    portfolio = load_portfolio([(info, path)])

    assert portfolio.accounts[1].cash_balance == Money(Decimal("500"), Currency.PLN)


def test_load_portfolio_keeps_account_without_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    portfolio = load_portfolio([(info, _export())])

    assert portfolio.accounts[1].cash_balance == Money(Decimal("0"), Currency.PLN)


def test_load_portfolio_without_data_is_empty():
    assert load_portfolio([]) == Portfolio({})


def test_load_portfolio_two_files_for_one_account_raises():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    first = _export(["Deposit", datetime(2025, 3, 4, 10, 15), 500, "1001"])
    second = _export(["Deposit", datetime(2026, 3, 4, 10, 15), 200, "1002"])

    with pytest.raises(ValueError, match="same id"):
        load_portfolio([(info, first), (info, second)])


# load_transactions tests


def test_load_transactions_returns_infos_and_transactions_of_all_accounts():
    pln_info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    eur_info = AccountInfo(2, "Euro", Broker.XTB, Currency.EUR)
    pln_file = _export(["Deposit", datetime(2026, 3, 4, 10, 15), 500, "1001"])
    eur_file = _export(["Deposit", datetime(2026, 3, 5, 10, 15), 200, "2001"])

    infos, transactions = load_transactions(
        [(pln_info, pln_file), (eur_info, eur_file)]
    )

    assert infos == [pln_info, eur_info]
    assert len(transactions) == 2
    assert transactions[0].account_id == 1
    assert transactions[0].external_id == "1001"
    assert transactions[0].type == CashTransactionType.DEPOSIT
    assert transactions[0].amount == Money(Decimal("500"), Currency.PLN)
    assert transactions[1].account_id == 2
    assert transactions[1].external_id == "2001"
    assert transactions[1].type == CashTransactionType.DEPOSIT
    assert transactions[1].amount == Money(Decimal("200"), Currency.EUR)


def test_load_transactions_keeps_account_without_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)

    infos, transactions = load_transactions([(info, _export())])

    assert infos == [info]
    assert transactions == []


def test_load_transactions_without_data_is_empty():
    assert load_transactions([]) == ([], [])


def test_load_transactions_build_the_same_portfolio_as_load_portfolio():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    file = _export(["Deposit", datetime(2026, 3, 4, 10, 15), 500, "1001"])

    infos, transactions = load_transactions([(info, file)])

    assert Portfolio.from_transactions(infos, transactions) == load_portfolio(
        [(info, file)]
    )


# total_cash tests


def test_total_cash_converts_and_sums_accounts(monkeypatch):
    pln_info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    eur_info = AccountInfo(2, "Euro", Broker.XTB, Currency.EUR)
    pln_cash = Money(Decimal("500"), Currency.PLN)
    eur_cash = Money(Decimal("100"), Currency.EUR)
    pln_fees = Money(Decimal("0"), Currency.PLN)
    eur_fees = Money(Decimal("0"), Currency.EUR)
    portfolio = Portfolio(
        {
            1: Account(pln_info, {}, pln_cash, {}, {}, pln_fees),
            2: Account(eur_info, {}, eur_cash, {}, {}, eur_fees),
        }
    )
    fetch = Mock(
        side_effect=[
            {date(2025, 1, 2): Decimal("1")},
            {date(2025, 1, 2): Decimal("4.27")},
        ]
    )
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    result = total_cash(portfolio, Currency.PLN)

    # 500 PLN + 100 EUR * 4.27
    assert result == Money(Decimal("927"), Currency.PLN)


def test_total_cash_in_base_currency_other_than_pln(monkeypatch):
    today = date(2025, 1, 2)
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    cash = Money(Decimal("400"), Currency.PLN)
    fees = Money(Decimal("0"), Currency.PLN)
    portfolio = Portfolio({1: Account(info, {}, cash, {}, {}, fees)})
    fetch = Mock(return_value={today: Decimal("0.2345")})
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)
    monkeypatch.setattr(portfolio_service, "date", Mock(today=Mock(return_value=today)))

    result = total_cash(portfolio, Currency.EUR)

    # 400 PLN * 0.2345
    assert result == Money(Decimal("93.8"), Currency.EUR)
    # The mock gives the same rate for any pair, so check which one was requested
    assert fetch.call_args_list == [
        call(source=Currency.PLN, target=Currency.EUR, start=today, end=today)
    ]


def test_total_cash_of_empty_portfolio_is_zero(monkeypatch):
    monkeypatch.setattr(portfolio_service, "fetch_rates", Mock())

    result = total_cash(Portfolio({}), Currency.PLN)

    assert result == Money(Decimal("0"), Currency.PLN)


def test_total_cash_failed_request_raises(monkeypatch):
    info = AccountInfo(1, "Euro", Broker.XTB, Currency.EUR)
    cash = Money(Decimal("100"), Currency.EUR)
    fees = Money(Decimal("0"), Currency.EUR)
    portfolio = Portfolio({1: Account(info, {}, cash, {}, {}, fees)})
    fetch = Mock(side_effect=requests.ConnectionError)
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    with pytest.raises(requests.ConnectionError):
        total_cash(portfolio, Currency.PLN)


# convert_to_base_currency tests


def test_convert_to_base_currency_uses_rates_from_transaction_dates(monkeypatch):
    pln_info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    usd_info = AccountInfo(2, "Dollars", Broker.XTB, Currency.USD)
    eur_info = AccountInfo(3, "Euro", Broker.XTB, Currency.EUR)
    pln_file = _export(["Deposit", datetime(2025, 11, 24, 10, 15), 500, "1001"])
    usd_file = _export(
        ["Deposit", datetime(2025, 11, 24, 10, 15), 100, "2001"],
        ["Deposit", datetime(2025, 11, 25, 10, 15), 100, "2002"],
    )
    eur_file = _export(["Deposit", datetime(2025, 11, 25, 10, 15), 100, "3001"])
    infos, transactions = load_transactions(
        [(pln_info, pln_file), (usd_info, usd_file), (eur_info, eur_file)]
    )
    rates = {
        Currency.PLN: {date(2025, 11, 24): Decimal("1")},
        Currency.USD: {
            date(2025, 11, 24): Decimal("4.00"),
            date(2025, 11, 25): Decimal("3.50"),
        },
        Currency.EUR: {
            date(2025, 11, 24): Decimal("4.30"),
            date(2025, 11, 25): Decimal("4.20"),
        },
    }
    monkeypatch.setattr(
        portfolio_service,
        "fetch_rates",
        lambda source, target, start, end: rates[source],
    )

    portfolio = convert_to_base_currency(infos, transactions, Currency.PLN)

    assert portfolio.accounts[1].cash_balance == Money(Decimal("500"), Currency.PLN)
    # 100 * 4.00 + 100 * 3.50
    assert portfolio.accounts[2].cash_balance == Money(Decimal("750"), Currency.PLN)
    # 100 * 4.20
    assert portfolio.accounts[3].cash_balance == Money(Decimal("420"), Currency.PLN)


def test_convert_to_base_currency_asks_for_rates_since_first_transaction(monkeypatch):
    today = date(2025, 12, 1)
    info = AccountInfo(1, "Dollars", Broker.XTB, Currency.USD)
    a = Money(Decimal("100"), Currency.USD)
    later = CashTransaction(
        date=datetime(2025, 11, 25, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=a,
        type=CashTransactionType.DEPOSIT,
    )
    first = CashTransaction(
        date=datetime(2025, 11, 20, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=a,
        type=CashTransactionType.DEPOSIT,
    )
    fetch = create_autospec(
        fetch_rates, return_value={date(2025, 11, 20): Decimal("4.00")}
    )
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)
    monkeypatch.setattr(portfolio_service, "date", Mock(today=Mock(return_value=today)))

    # Not sorted on purpose
    convert_to_base_currency([info], [later, first], Currency.PLN)

    fetch.assert_called_once_with(
        source=Currency.USD,
        target=Currency.PLN,
        start=date(2025, 11, 20),
        end=today,
    )


def test_convert_to_base_currency_same_currency_accounts_one_request(monkeypatch):
    info1 = AccountInfo(1, "Dollars", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "More dollars", Broker.XTB, Currency.USD)
    fetch = Mock(return_value={})
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    convert_to_base_currency([info1, info2], [], Currency.PLN)

    fetch.assert_called_once()


def test_convert_to_base_currency_account_without_transactions(monkeypatch):
    info = AccountInfo(1, "Dollars", Broker.XTB, Currency.USD)
    monkeypatch.setattr(portfolio_service, "fetch_rates", Mock(return_value={}))

    portfolio = convert_to_base_currency([info], [], Currency.PLN)

    assert portfolio.accounts[1].cash_balance == Money(Decimal("0"), Currency.PLN)


def test_convert_to_base_currency_without_accounts_is_empty(monkeypatch):
    fetch = Mock()
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    assert convert_to_base_currency([], [], Currency.PLN) == Portfolio({})
    fetch.assert_not_called()


def test_convert_to_base_currency_no_rates_available_raises(monkeypatch):
    info = AccountInfo(1, "Dollars", Broker.XTB, Currency.USD)
    ct = CashTransaction(
        date=datetime(2025, 11, 25, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=Money(Decimal("100"), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )
    monkeypatch.setattr(portfolio_service, "fetch_rates", Mock(return_value={}))

    with pytest.raises(ValueError, match="2025-11-25"):
        convert_to_base_currency([info], [ct], Currency.PLN)


def test_convert_to_base_currency_failed_request_raises(monkeypatch):
    info = AccountInfo(1, "Dollars", Broker.XTB, Currency.USD)
    fetch = Mock(side_effect=requests.ConnectionError)
    monkeypatch.setattr(portfolio_service, "fetch_rates", fetch)

    with pytest.raises(requests.ConnectionError):
        convert_to_base_currency([info], [], Currency.PLN)
