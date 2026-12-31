from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest
import requests

from portfolio_tracker.domain.money import Currency
from portfolio_tracker.market_data.exchange_rates import _parse_rates, fetch_rates

# No test here touches the network: requests.get is always replaced.


# _parse_rates tests


def test_parse_rates_maps_dates_to_rates():
    body = (
        '[{"date":"2025-01-02","base":"USD","quote":"PLN","rate":4.1219},'
        '{"date":"2025-01-03","base":"USD","quote":"PLN","rate":4.1512}]'
    )

    rates = _parse_rates(body)

    assert rates == {
        date(2025, 1, 2): Decimal("4.1219"),
        date(2025, 1, 3): Decimal("4.1512"),
    }


def test_parse_rates_whole_number_rate_is_decimal():
    body = '[{"date":"2025-01-02","base":"USD","quote":"PLN","rate":4}]'

    rates = _parse_rates(body)

    assert rates == {date(2025, 1, 2): Decimal("4")}
    assert isinstance(rates[date(2025, 1, 2)], Decimal)


def test_parse_rates_empty_response():
    assert _parse_rates("[]") == {}


# fetch_rates tests


def test_fetch_rates_returns_parsed_rates(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = (
        b'[{"date":"2025-01-02","base":"USD","quote":"PLN","rate":4.1219}]'
    )
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    rates = fetch_rates(Currency.USD, Currency.PLN, date(2025, 1, 2), date(2025, 1, 2))

    assert rates == {date(2025, 1, 2): Decimal("4.1219")}


def test_fetch_rates_sends_correct_request(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = b"[]"
    get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", get)

    fetch_rates(Currency.EUR, Currency.USD, date(2025, 1, 2), date(2025, 1, 10))

    get.assert_called_once_with(
        "https://api.frankfurter.dev/v2/rates",
        params={
            "base": "EUR",
            "quotes": "USD",
            "providers": "nbp",
            "from": "2025-01-02",
            "to": "2025-01-10",
        },
        timeout=10,
    )


def test_fetch_rates_keeps_rate_published_before_start(monkeypatch):
    saturday = date(2025, 1, 4)
    friday = date(2025, 1, 3)
    response = requests.Response()
    response.status_code = 200
    response._content = (
        b'[{"date":"2025-01-03","base":"USD","quote":"PLN","rate":4.1512}]'
    )
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    rates = fetch_rates(Currency.USD, Currency.PLN, saturday, saturday)

    assert rates == {friday: Decimal("4.1512")}


def test_fetch_rates_start_after_end_raises_without_request(monkeypatch):
    get = Mock()
    monkeypatch.setattr(requests, "get", get)

    with pytest.raises(ValueError):
        fetch_rates(Currency.USD, Currency.PLN, date(2025, 1, 3), date(2025, 1, 2))

    get.assert_not_called()


def test_fetch_rates_error_status_raises(monkeypatch):
    response = requests.Response()
    response.status_code = 500
    response._content = b"[]"
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    with pytest.raises(requests.HTTPError):
        fetch_rates(Currency.USD, Currency.PLN, date(2025, 1, 2), date(2025, 1, 3))


def test_fetch_rates_unprocessable_request_raises(monkeypatch):
    response = requests.Response()
    response.status_code = 422
    response._content = b"[]"
    monkeypatch.setattr(requests, "get", Mock(return_value=response))

    with pytest.raises(requests.HTTPError):
        fetch_rates(Currency.USD, Currency.PLN, date(2025, 1, 2), date(2025, 1, 3))
