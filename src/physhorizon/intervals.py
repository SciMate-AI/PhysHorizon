"""Exact rational intervals; decimal endpoints are outward-rounded views."""

from dataclasses import dataclass
from fractions import Fraction
from math import isqrt

from .errors import ValidationError


def rational(value):
    if type(value) is not str:
        raise ValidationError("inexact_number", "An exact rational/decimal string is required")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValidationError("invalid_rational", f"Invalid rational: {value}") from error


def decimal_endpoint(value, digits, upper=False):
    if type(digits) is not int or not 0 <= digits <= 500:
        raise ValidationError("invalid_precision", "Decimal digits must be 0..500")
    scaled = value * 10**digits
    integer = -((-scaled.numerator) // scaled.denominator) if upper else scaled.numerator // scaled.denominator
    sign = "-" if integer < 0 else ""
    raw = str(abs(integer)).zfill(digits + 1)
    return sign + raw if digits == 0 else sign + raw[:-digits] + "." + raw[-digits:]


@dataclass(frozen=True)
class Interval:
    lower: Fraction
    upper: Fraction

    def __post_init__(self):
        if not isinstance(self.lower, Fraction) or not isinstance(self.upper, Fraction) or self.lower > self.upper:
            raise ValidationError("invalid_interval", "Ordered exact Fraction endpoints are required")

    @classmethod
    def point(cls, value):
        return cls(value, value)

    def scale_nonnegative(self, factor):
        if not isinstance(factor, Fraction) or factor < 0:
            raise ValidationError("invalid_scale", "An exact nonnegative scale is required")
        return Interval(self.lower * factor, self.upper * factor)

    def assess(self, allowed):
        if allowed.lower <= self.lower and self.upper <= allowed.upper:
            return "pass"
        if self.upper < allowed.lower or self.lower > allowed.upper:
            return "fail"
        return "inconclusive"

    def to_dict(self, unit="1", digits=60):
        result = {"lower": decimal_endpoint(self.lower, digits), "upper": decimal_endpoint(self.upper, digits, upper=True),
                  "unit": unit, "exact_rational_endpoints": [str(self.lower), str(self.upper)]}
        if not rational(result["lower"]) <= self.lower <= self.upper <= rational(result["upper"]):
            raise ArithmeticError("Outward decimal enclosure check failed")
        return result


def sqrt_interval(value, digits=60):
    if not isinstance(value, Fraction) or value < 0 or type(digits) is not int or not 1 <= digits <= 500:
        raise ValidationError("invalid_sqrt", "Require a nonnegative Fraction and 1..500 digits")
    scale = 10**digits
    root_floor = isqrt(value.numerator * scale**2 // value.denominator)
    lower = Fraction(root_floor, scale)
    upper = lower if lower**2 == value else Fraction(root_floor + 1, scale)
    if not 0 <= lower <= upper or not lower**2 <= value <= upper**2:
        raise ArithmeticError("Integer-square enclosure check failed")
    return Interval(lower, upper)
