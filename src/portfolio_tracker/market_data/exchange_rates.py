"""NBP exchange rates, fetched through the Frankfurter API."""

import json
from datetime import date
from decimal import Decimal

import requests

from portfolio_tracker.domain.money import Currency


def fetch_rates(
    source: Currency, target: Currency, start: date, end: date
) -> dict[date, Decimal]:
    """Fetch NBP exchange rates for a range of dates.

    NBP publishes no rates on weekends and holidays. If there is no rate for
    `start`, the result begins with the latest earlier one, so its date can be
    before `start`. To get the rate for a single day, pass the same date as
    `start` and `end` and read the only value, not the key of that day.

    A date in the near future is not an error: it silently gives the latest
    published rate. The API looks back at most 14 days, so later dates give an
    empty result.

    Args:
        source: Currency to convert from.
        target: Currency to convert to.
        start: First day of the range.
        end: Last day of the range, inclusive.

    Returns:
        Publication dates mapped to rates: how many units of `target` one unit
        of `source` is worth. Empty if no rates are available.

    Raises:
        ValueError: If `start` is after `end`.
        requests.RequestException: If the request fails or the API returns an
            error status.
    """
    if start > end:
        raise ValueError("Start date must not be after end date")

    response = requests.get(
        "https://api.frankfurter.dev/v2/rates",
        params={
            "base": source,
            "quotes": target,
            "providers": "nbp",
            "from": start.isoformat(),
            "to": end.isoformat(),
        },
        timeout=10,
    )

    response.raise_for_status()

    return _parse_rates(body=response.text)


def _parse_rates(body: str) -> dict[date, Decimal]:
    """Map dates to rates from a JSON response, keeping rates as exact Decimals."""
    data = json.loads(body, parse_float=Decimal, parse_int=Decimal)
    return {date.fromisoformat(rate["date"]): rate["rate"] for rate in data}
