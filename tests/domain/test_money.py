from decimal import Decimal

import pytest

from portfolio_tracker.domain.money import Currency, Money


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


def test_money_create_amount_nan():
    with pytest.raises(ValueError):
        Money(Decimal("NaN"), Currency.PLN)


def test_money_create_amount_infinity():
    with pytest.raises(ValueError):
        Money(Decimal("Infinity"), Currency.PLN)


def test_money_create_amount_negative_infinity():
    with pytest.raises(ValueError):
        Money(Decimal("-Infinity"), Currency.PLN)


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


def test_currency_conversion_typical():
    m = Money(Decimal("10.00"), Currency.USD)
    result = m.currency_conversion(Currency.PLN, Decimal("4.00"))
    assert result.amount == Decimal("40.00")
    assert result.currency == Currency.PLN


def test_currency_conversion_returns_new_object():
    m = Money(Decimal("10.00"), Currency.USD)
    result = m.currency_conversion(Currency.PLN, Decimal("4.00"))
    assert result is not m
    assert m.amount == Decimal("10.00")
    assert m.currency == Currency.USD


def test_currency_conversion_target_not_currency():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(TypeError):
        m.currency_conversion("PLN", Decimal("4.00"))


def test_currency_conversion_rate_float():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(TypeError):
        m.currency_conversion(Currency.PLN, 4.0)


def test_currency_conversion_rate_int():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(TypeError):
        m.currency_conversion(Currency.PLN, 4)


def test_currency_conversion_same_currency_rate_one():
    m = Money(Decimal("10.15"), Currency.PLN)
    assert m.currency_conversion(Currency.PLN, Decimal(1)) == m


def test_currency_conversion_same_currency_rate_one_with_trailing_zeros():
    m = Money(Decimal("10.15"), Currency.PLN)
    assert m.currency_conversion(Currency.PLN, Decimal("1.00")) == m


def test_currency_conversion_same_currency_rate_not_one():
    m = Money(Decimal("10.15"), Currency.PLN)
    with pytest.raises(ValueError):
        m.currency_conversion(Currency.PLN, Decimal("4.00"))


def test_currency_conversion_rate_zero():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(ValueError):
        m.currency_conversion(Currency.PLN, Decimal(0))


def test_currency_conversion_rate_negative():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(ValueError):
        m.currency_conversion(Currency.PLN, Decimal("-4.00"))


def test_currency_conversion_negative_amount():
    m = Money(Decimal("-10.00"), Currency.USD)
    result = m.currency_conversion(Currency.PLN, Decimal("4.00"))
    assert result.amount == Decimal("-40.00")
    assert result.currency == Currency.PLN


def test_currency_conversion_keeps_full_precision():
    m = Money(Decimal("10.15"), Currency.USD)
    result = m.currency_conversion(Currency.PLN, Decimal("3.9876"))
    assert result.amount == Decimal("40.474140")
    assert result.currency == Currency.PLN


def test_currency_conversion_rate_infinite():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(ValueError):
        m.currency_conversion(Currency.PLN, Decimal("Infinity"))


def test_currency_conversion_rate_negative_infinite():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(ValueError):
        m.currency_conversion(Currency.PLN, Decimal("-Infinity"))


def test_currency_conversion_rate_nan():
    m = Money(Decimal("10.00"), Currency.USD)
    with pytest.raises(ValueError):
        m.currency_conversion(Currency.PLN, Decimal("NaN"))


def test_neg_positive_amount():
    m = Money(Decimal("10.00"), Currency.USD)
    result = -m
    assert result.amount == Decimal("-10.00")
    assert result.currency == Currency.USD


def test_neg_negative_amount():
    m = Money(Decimal("-10.00"), Currency.PLN)
    result = -m
    assert result.amount == Decimal("10.00")
    assert result.currency == Currency.PLN


def test_neg_does_not_mutate_original():
    m = Money(Decimal("10.00"), Currency.USD)
    -m  # noqa: B018
    assert m.amount == Decimal("10.00")
