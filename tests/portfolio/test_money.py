from decimal import Decimal

import pytest

from portfolio_tracker.portfolio.money import Currency, Money


def test_money_create_typical():
    m = Money(Decimal("15.15"), Currency.PLN)
    assert m.amount == Decimal("15.15")
    assert m.currency == Currency.PLN


def test_money_create_amount_negative():
    m = Money(Decimal("-15.15"), Currency.PLN)
    assert m.amount == Decimal("-15.15")
    assert m.currency == Currency.PLN


def test_money_create_amount_not_decimal():
    with pytest.raises(TypeError):
        Money(15.15, Currency.PLN)


def test_money_create_currency_is_not_type_currency():
    with pytest.raises(TypeError):
        Money(Decimal("15.15"), "USD")


def test_add_money():
    m1 = Money(Decimal("20.15"), Currency.PLN)
    m2 = Money(Decimal("10.20"), Currency.PLN)
    assert m1.amount == Decimal("20.15")
    assert m1.currency == Currency.PLN
    assert m2.amount == Decimal("10.20")
    assert m2.currency == Currency.PLN

    m3 = m1 + m2
    assert m3.amount == Decimal("30.35")
    assert m3.currency == Currency.PLN


def test_add_money_different_currencies():
    m1 = Money(Decimal("20.15"), Currency.USD)
    m2 = Money(Decimal("10.20"), Currency.PLN)
    assert m1.amount == Decimal("20.15")
    assert m1.currency == Currency.USD
    assert m2.amount == Decimal("10.20")
    assert m2.currency == Currency.PLN

    with pytest.raises(ValueError):
        m1 + m2


def test_sub_money():
    m1 = Money(Decimal("20.15"), Currency.PLN)
    m2 = Money(Decimal("10.20"), Currency.PLN)
    assert m1.amount == Decimal("20.15")
    assert m1.currency == Currency.PLN
    assert m2.amount == Decimal("10.20")
    assert m2.currency == Currency.PLN

    m3 = m2 - m1
    m4 = m1 - m2
    assert m3.amount == Decimal("-9.95")
    assert m3.currency == Currency.PLN
    assert m4.currency == Currency.PLN
    assert m4.amount == Decimal("9.95")


def test_sub_money_different_currencies():
    m1 = Money(Decimal("20.15"), Currency.USD)
    m2 = Money(Decimal("10.20"), Currency.PLN)
    assert m1.amount == Decimal("20.15")
    assert m1.currency == Currency.USD
    assert m2.amount == Decimal("10.20")
    assert m2.currency == Currency.PLN

    with pytest.raises(ValueError):
        m2 - m1

    with pytest.raises(ValueError):
        m1 - m2


def test_mul_money_with_int():
    m1 = Money(Decimal("20.15"), Currency.USD)
    assert m1.amount == Decimal("20.15")
    assert m1.currency == Currency.USD

    m2 = m1 * 3
    assert m2.currency == Currency.USD
    assert m2.amount == Decimal("60.45")


def test_rmul_money_with_int():
    m1 = Money(Decimal("20.15"), Currency.USD)
    assert m1.amount == Decimal("20.15")
    assert m1.currency == Currency.USD

    m2 = 3 * m1
    assert m2.currency == Currency.USD
    assert m2.amount == Decimal("60.45")


def test_mul_money_with_decimal():
    m1 = Money(Decimal("20.15"), Currency.USD)

    m2 = m1 * Decimal("0.5")
    assert m2.currency == Currency.USD
    assert m2.amount == Decimal("10.075")


def test_rmul_money_with_decimal():
    m1 = Money(Decimal("20.15"), Currency.USD)

    m2 = Decimal("0.5") * m1
    assert m2.currency == Currency.USD
    assert m2.amount == Decimal("10.075")


def test_mul_money_with_float():
    m1 = Money(Decimal("20.15"), Currency.USD)

    with pytest.raises(TypeError):
        m1 * 0.5


def test_mul_money_with_money():
    m1 = Money(Decimal("20.15"), Currency.PLN)
    m2 = Money(Decimal("10.20"), Currency.PLN)

    with pytest.raises(TypeError):
        m1 * m2


def test_truediv_money_with_money():
    m1 = Money(Decimal("25.50"), Currency.PLN)
    m2 = Money(Decimal("10.20"), Currency.PLN)
    assert m1 / m2 == Decimal("2.5")


def test_truediv_with_money_different_currencies():
    m2 = Money(Decimal("10.20"), Currency.PLN)
    m1 = Money(Decimal("20.15"), Currency.USD)

    with pytest.raises(ValueError):
        m1 / m2

    with pytest.raises(ValueError):
        m2 / m1


def test_truediv_with_int():
    m1 = Money(Decimal("10.50"), Currency.PLN)
    assert m1 / 2 == Money(Decimal("5.25"), Currency.PLN)


def test_truediv_int_by_money():
    with pytest.raises(TypeError):
        3 / (Money(Decimal("10.50"), Currency.PLN))


def test_truediv_invalid_other_type():
    with pytest.raises(TypeError):
        (Money(Decimal("10.50"), Currency.PLN) / (15.15))


def test_lt_money_same_currency():
    m2 = Money(Decimal("10.20"), Currency.PLN)
    m1 = Money(Decimal("20.15"), Currency.PLN)
    assert m1 > m2


def test_lt_money_equal_same_currency():
    m2 = Money(Decimal("20.15"), Currency.PLN)
    m1 = Money(Decimal("20.15"), Currency.PLN)
    assert m2 == m1
    assert m2 >= m1
    assert m2 <= m1
