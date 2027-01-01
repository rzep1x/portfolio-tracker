from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from portfolio_tracker.domain.accounts import AccountInfo, Broker
from portfolio_tracker.domain.base_currency import portfolio_in_base_currency
from portfolio_tracker.domain.money import Currency, Money
from portfolio_tracker.domain.transactions import (
    CashTransaction,
    CashTransactionType,
    DividendTransaction,
    DividendTransactionType,
    Side,
    Trade,
)


def test_portfolio_in_base_currency_empty():
    portfolio = portfolio_in_base_currency([], [], Currency.PLN, {})

    assert portfolio.accounts == {}


def test_portfolio_in_base_currency_account_without_transactions():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)

    portfolio = portfolio_in_base_currency([info], [], Currency.PLN, {})

    acc = portfolio.accounts[1]
    assert acc.info == AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    assert acc.cash_balance == Money(Decimal(0), Currency.PLN)


def test_portfolio_in_base_currency_original_info_unchanged():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)

    portfolio_in_base_currency([info], [], Currency.PLN, {})

    assert info.currency == Currency.USD


def test_portfolio_in_base_currency_account_already_in_base_needs_no_rates():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    a = Money(Decimal(1000), Currency.PLN)
    ct = CashTransaction(
        date=datetime(2025, 11, 25, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=a,
        type=CashTransactionType.DEPOSIT,
    )

    portfolio = portfolio_in_base_currency([info], [ct], Currency.PLN, {})

    assert portfolio.accounts[1].cash_balance == a


def test_portfolio_in_base_currency_each_transaction_uses_rate_of_its_date():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    a = Money(Decimal(100), Currency.USD)
    ct1 = CashTransaction(
        date=datetime(2025, 11, 24, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=a,
        type=CashTransactionType.DEPOSIT,
    )
    ct2 = CashTransaction(
        date=datetime(2025, 11, 25, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=a,
        type=CashTransactionType.DEPOSIT,
    )
    rates = {
        Currency.USD: {
            date(2025, 11, 24): Decimal("4.00"),
            date(2025, 11, 25): Decimal("3.50"),
        }
    }

    portfolio = portfolio_in_base_currency([info], [ct1, ct2], Currency.PLN, rates)

    # 100 * 4.00 + 100 * 3.50
    assert portfolio.accounts[1].cash_balance == Money(Decimal(750), Currency.PLN)


def test_portfolio_in_base_currency_weekend_uses_latest_earlier_rate():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    # Saturday
    ct = CashTransaction(
        date=datetime(2025, 11, 22, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )
    # Not sorted on purpose
    rates = {
        Currency.USD: {
            date(2025, 11, 24): Decimal("3.50"),
            date(2025, 11, 21): Decimal("4.00"),
            date(2025, 11, 20): Decimal("3.00"),
        }
    }

    portfolio = portfolio_in_base_currency([info], [ct], Currency.PLN, rates)

    assert portfolio.accounts[1].cash_balance == Money(Decimal(400), Currency.PLN)


def test_portfolio_in_base_currency_day_is_taken_in_polish_time():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    # 23:30 UTC is already 00:30 on 25 November in Poland
    ct = CashTransaction(
        date=datetime(2025, 11, 24, 23, 30, tzinfo=UTC),
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )
    rates = {
        Currency.USD: {
            date(2025, 11, 24): Decimal("4.00"),
            date(2025, 11, 25): Decimal("3.50"),
        }
    }

    portfolio = portfolio_in_base_currency([info], [ct], Currency.PLN, rates)

    assert portfolio.accounts[1].cash_balance == Money(Decimal(350), Currency.PLN)


def test_portfolio_in_base_currency_day_is_taken_in_polish_summer_time():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    # Summer time is UTC+2: 22:30 UTC is already 00:30 on 25 June in Poland
    ct = CashTransaction(
        date=datetime(2025, 6, 24, 22, 30, tzinfo=UTC),
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )
    rates = {
        Currency.USD: {
            date(2025, 6, 24): Decimal("4.00"),
            date(2025, 6, 25): Decimal("3.50"),
        }
    }

    portfolio = portfolio_in_base_currency([info], [ct], Currency.PLN, rates)

    assert portfolio.accounts[1].cash_balance == Money(Decimal(350), Currency.PLN)


def test_portfolio_in_base_currency_no_rate_on_or_before_date():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    ct = CashTransaction(
        date=datetime(2025, 11, 24, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )
    rates = {Currency.USD: {date(2025, 11, 25): Decimal("3.50")}}

    with pytest.raises(ValueError, match="2025-11-24"):
        portfolio_in_base_currency([info], [ct], Currency.PLN, rates)


def test_portfolio_in_base_currency_no_rates_for_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    ct = CashTransaction(
        date=datetime(2025, 11, 24, 12, 0, tzinfo=UTC),
        account_id=1,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )

    with pytest.raises(KeyError):
        portfolio_in_base_currency([info], [ct], Currency.PLN, {})


def test_portfolio_in_base_currency_position_splits_price_and_currency_pnl():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    buy_amount = Money(Decimal(100), Currency.USD)
    sell_amount = Money(Decimal(150), Currency.USD)
    buy = Trade(
        date=datetime(2025, 11, 24, 12, 0, tzinfo=UTC),
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=buy_amount,
        settlement_amount=buy_amount,
    )
    sell = Trade(
        date=datetime(2025, 11, 25, 12, 0, tzinfo=UTC),
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=sell_amount,
        settlement_amount=sell_amount,
    )
    rates = {
        Currency.USD: {
            date(2025, 11, 24): Decimal("4.00"),
            date(2025, 11, 25): Decimal("3.50"),
        }
    }

    portfolio = portfolio_in_base_currency([info], [buy, sell], Currency.PLN, rates)

    position = portfolio.accounts[1].positions["NVDA"]
    assert position.realized_pnl == Money(Decimal(50), Currency.USD)
    # 150 * 3.50 - 100 * 4.00
    assert position.account_realized_pnl == Money(Decimal(125), Currency.PLN)
    # 50 * 3.50, so the currency part is 125 - 175 = -50
    assert position.account_realized_price_pnl == Money(Decimal(175), Currency.PLN)


def test_portfolio_in_base_currency_instrument_in_base_currency():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.EUR)
    buy = Trade(
        date=datetime(2025, 11, 24, 12, 0, tzinfo=UTC),
        account_id=1,
        ticker="CDR",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=Money(Decimal(400), Currency.PLN),
        settlement_amount=Money(Decimal(100), Currency.EUR),
    )
    sell = Trade(
        date=datetime(2025, 11, 25, 12, 0, tzinfo=UTC),
        account_id=1,
        ticker="CDR",
        quantity=Decimal(1),
        side=Side.SELL,
        instrument_amount=Money(Decimal(500), Currency.PLN),
        settlement_amount=Money(Decimal(125), Currency.EUR),
    )
    # Different from the 4.00 used by the broker
    rates = {Currency.EUR: {date(2025, 11, 24): Decimal("4.20")}}

    portfolio = portfolio_in_base_currency([info], [buy, sell], Currency.PLN, rates)

    position = portfolio.accounts[1].positions["CDR"]
    assert position.realized_pnl == Money(Decimal(100), Currency.PLN)
    # 125 * 4.20 - 100 * 4.20
    assert position.account_realized_pnl == Money(Decimal(105), Currency.PLN)


def test_portfolio_in_base_currency_accounts_in_different_currencies():
    info1 = AccountInfo(1, "Main", Broker.XTB, Currency.PLN)
    info2 = AccountInfo(2, "Dollars", Broker.XTB, Currency.USD)
    info3 = AccountInfo(3, "Euros", Broker.XTB, Currency.EUR)
    day = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    ct1 = CashTransaction(
        date=day,
        account_id=1,
        amount=Money(Decimal(100), Currency.PLN),
        type=CashTransactionType.DEPOSIT,
    )
    ct2 = CashTransaction(
        date=day,
        account_id=2,
        amount=Money(Decimal(100), Currency.USD),
        type=CashTransactionType.DEPOSIT,
    )
    ct3 = CashTransaction(
        date=day,
        account_id=3,
        amount=Money(Decimal(100), Currency.EUR),
        type=CashTransactionType.DEPOSIT,
    )
    rates = {
        Currency.USD: {date(2025, 11, 25): Decimal("3.50")},
        Currency.EUR: {date(2025, 11, 25): Decimal("4.20")},
    }

    portfolio = portfolio_in_base_currency(
        [info1, info2, info3], [ct1, ct2, ct3], Currency.PLN, rates
    )

    # 100 + 350 + 420
    assert portfolio.cash_balances == {Currency.PLN: Money(Decimal(870), Currency.PLN)}


def test_portfolio_in_base_currency_dividend_tax_and_fee():
    info = AccountInfo(1, "Main", Broker.XTB, Currency.USD)
    day = datetime(2025, 11, 25, 12, 0, tzinfo=UTC)
    payout = DividendTransaction(
        date=day,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(20), Currency.USD),
        type=DividendTransactionType.PAYOUT,
    )
    tax = DividendTransaction(
        date=day,
        account_id=1,
        ticker="NVDA",
        amount=Money(Decimal(4), Currency.USD),
        type=DividendTransactionType.WITHHOLDING_TAX,
    )
    fee = CashTransaction(
        date=day,
        account_id=1,
        amount=Money(Decimal(2), Currency.USD),
        type=CashTransactionType.FEE,
    )
    rates = {Currency.USD: {date(2025, 11, 25): Decimal("3.50")}}

    portfolio = portfolio_in_base_currency(
        [info], [payout, tax, fee], Currency.PLN, rates
    )

    acc = portfolio.accounts[1]
    assert acc.dividends == {"NVDA": Money(Decimal(70), Currency.PLN)}
    assert acc.withholding_taxes == {"NVDA": Money(Decimal(14), Currency.PLN)}
    assert acc.fees == Money(Decimal(7), Currency.PLN)
    # 70 - 14 - 7
    assert acc.cash_balance == Money(Decimal(49), Currency.PLN)


def test_portfolio_in_base_currency_holding_across_account_currencies():
    info1 = AccountInfo(1, "Dollars", Broker.XTB, Currency.USD)
    info2 = AccountInfo(2, "Euros", Broker.XTB, Currency.EUR)
    day = datetime(2025, 11, 24, 12, 0, tzinfo=UTC)
    a = Money(Decimal(100), Currency.USD)
    t1 = Trade(
        date=day,
        account_id=1,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=a,
    )
    t2 = Trade(
        date=day,
        account_id=2,
        ticker="NVDA",
        quantity=Decimal(1),
        side=Side.BUY,
        instrument_amount=a,
        settlement_amount=Money(Decimal(90), Currency.EUR),
    )
    rates = {
        Currency.USD: {date(2025, 11, 24): Decimal("4.00")},
        Currency.EUR: {date(2025, 11, 24): Decimal("4.20")},
    }
    price = Money(Decimal(150), Currency.USD)
    rate = Decimal("3.50")

    portfolio = portfolio_in_base_currency(
        [info1, info2], [t1, t2], Currency.PLN, rates
    )

    h = portfolio.holdings["NVDA"]
    # 100 * 4.00 + 90 * 4.20
    assert h.account_cost_basis == Money(Decimal(778), Currency.PLN)
    # 2 * 150 * 3.50 - 778
    assert h.account_unrealized_pnl(price, rate) == Money(Decimal(272), Currency.PLN)
    # (300 - 200) * 3.50
    assert h.account_unrealized_price_pnl(price, rate) == Money(
        Decimal(350), Currency.PLN
    )
    # 200 * 3.50 - 778
    assert h.account_unrealized_currency_pnl(price, rate) == Money(
        Decimal(-78), Currency.PLN
    )
