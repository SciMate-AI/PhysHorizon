"""Exact polynomial algebra and conservative interval evaluation (ascending coefficients)."""

from fractions import Fraction

from .errors import ValidationError
from .intervals import Interval, rational


def polynomial(values):
    if type(values) is not list or not values or len(values) > 9:
        raise ValidationError("invalid_polynomial", "Use one to nine exact coefficients, constant first")
    result = tuple(rational(value) for value in values)
    while len(result) > 1 and not result[-1]:
        result = result[:-1]
    return result


def add(a, b):
    return tuple((a[i] if i < len(a) else Fraction(0)) + (b[i] if i < len(b) else Fraction(0))
                 for i in range(max(len(a), len(b))))


def scale(a, k):
    return tuple(value * k for value in a)


def mul(a, b):
    result = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            result[i + j] += x * y
    return tuple(result)


def compose(a, b):
    result = (Fraction(0),)
    for value in reversed(a):
        result = add(mul(result, b), (value,))
    return result


def derivative(a):
    return tuple(i * a[i] for i in range(1, len(a))) or (Fraction(0),)


def evaluate(a, x):
    result = Fraction(0)
    for value in reversed(a):
        result = result * x + value
    return result


def interval_add(a, b):
    return Interval(a.lower + b.lower, a.upper + b.upper)


def interval_mul(a, b):
    values = (a.lower * b.lower, a.lower * b.upper, a.upper * b.lower, a.upper * b.upper)
    return Interval(min(values), max(values))


def enclosure(a, domain):
    result = Interval.point(Fraction(0))
    for value in reversed(a):
        result = interval_add(interval_mul(result, domain), Interval.point(value))
    return result


def magnitude(interval):
    return max(abs(interval.lower), abs(interval.upper))


def lipschitz(a, radius):
    """A polynomial divided-difference bound on [-radius,radius]."""
    return sum((abs(value) * i * radius ** (i - 1) for i, value in enumerate(a) if i), Fraction(0))
