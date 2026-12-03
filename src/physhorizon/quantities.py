"""Small scalar SI dialect; richer unit systems are explicit future dialects."""

from dataclasses import dataclass
from fractions import Fraction
import re

from .canonical import require_fields, require_text
from .errors import MissingParameter, ValidationError
from .intervals import Interval, rational

# SI dimensions (length, time, mass, current, temperature, amount, luminous intensity).
# Product/quotient units are explicit; no implicit scale or affine conversions.
BASE_UNITS = ("m", "s", "kg", "A", "K", "mol", "cd")
UNITS = {name: tuple(int(i == j) for i in range(7)) for j, name in enumerate(BASE_UNITS)}
UNITS.update({"1": (0,) * 7, "N": (1, -2, 1, 0, 0, 0, 0), "J": (2, -2, 1, 0, 0, 0, 0),
              "W": (2, -3, 1, 0, 0, 0, 0), "Pa": (-1, -2, 1, 0, 0, 0, 0),
              "Hz": (0, -1, 0, 0, 0, 0, 0), "C": (0, 1, 0, 1, 0, 0, 0),
              "V": (2, -3, 1, -1, 0, 0, 0), "T": (0, -2, 1, -1, 0, 0, 0)})


def unit_dimension(unit):
    if type(unit) is not str or not unit:
        raise ValidationError("unsupported_unit", "A nonempty SI unit expression is required")
    result, direction = [Fraction(0)] * 7, 1
    tokens = re.split(r"([*/])", unit)
    for index, token in enumerate(tokens):
        if index % 2:
            direction = 1 if token == "*" else -1
            continue
        match = re.fullmatch(r"([A-Za-z]+|1)(?:\^(-?[0-9]+))?", token)
        if match is None or match[1] not in UNITS:
            raise ValidationError("unsupported_unit", f"Unsupported SI unit expression: {unit}")
        exponent = int(match[2] or "1")
        if abs(exponent) > 64:
            raise ValidationError("unsupported_unit", "Unit exponent exceeds the supported range")
        for i, power in enumerate(UNITS[match[1]]):
            result[i] += direction * exponent * power
    return tuple(result)


def dimension_unit(dimension):
    if len(dimension) != 7 or any(Fraction(value).denominator != 1 for value in dimension):
        raise ValidationError("unsupported_unit", "SI expression requires seven integral exponents")
    return "*".join(name + ("" if value == 1 else "^" + str(int(value)))
                    for name, value in zip(BASE_UNITS, dimension) if value) or "1"


@dataclass(frozen=True)
class QuantityValue:
    kind: str
    unit: str = ""
    value: object = None
    semantics: str = ""

    @classmethod
    def from_dict(cls, value):
        if type(value) is not dict or "kind" not in value:
            raise ValidationError("invalid_quantity", "Expected a tagged quantity")
        kind = value["kind"]
        if kind == "Unknown":
            require_fields(value, ("kind",))
            return cls(kind)
        if kind == "Exact":
            require_fields(value, ("kind", "value", "unit", "epistemic_role"))
            unit_dimension(value["unit"])
            require_text(value["epistemic_role"], "$.epistemic_role")
            return cls(kind, value["unit"], rational(value["value"]))
        if kind == "Interval":
            require_fields(value, ("kind", "lower", "upper", "unit", "semantics", "epistemic_role"))
            unit_dimension(value["unit"])
            require_text(value["epistemic_role"], "$.epistemic_role")
            if value["semantics"] not in ("validated_enclosure", "reported_range"):
                raise ValidationError("unsupported_interval_semantics", "Statistical intervals require a separate dialect")
            return cls(kind, value["unit"], Interval(rational(value["lower"]), rational(value["upper"])), value["semantics"])
        raise ValidationError("unsupported_quantity", f"Quantity tag is not implemented: {kind}")

    def require_exact(self, name, expected_unit):
        if self.kind == "Unknown":
            raise MissingParameter(name)
        if self.unit != expected_unit:
            raise ValidationError("unit_mismatch", f"{name} requires {expected_unit}, received {self.unit}", name)
        if self.kind != "Exact":
            raise MissingParameter(name)
        return self.value


@dataclass(frozen=True)
class ScalarType:
    dimension: tuple
    quantity_kind: str
    frame: str
    value_space: str = "linear"

    @classmethod
    def from_dict(cls, value):
        require_fields(value, ("unit", "quantity_kind", "frame", "value_space"))
        if value["value_space"] != "linear":
            raise ValidationError("unsupported_value_space", "This scalar ODE dialect supports linear values")
        return cls(unit_dimension(value["unit"]), require_text(value["quantity_kind"], "$.quantity_kind"),
                   require_text(value["frame"], "$.frame"))


def infer(expression, variables):
    """Check the dimensions, frames and additive kinds of the scalar AST.

    General multiplication/operator quantity-kind semantics belong to a theory
    dialect. Here a derived kind remains unspecified and is checked by law matching.
    """
    if type(expression) is not dict:
        raise ValidationError("invalid_expression", "An expression must be an object")
    if "var" in expression:
        require_fields(expression, ("var",))
        name = require_text(expression["var"], "$.var")
        if name not in variables:
            raise ValidationError("unbound_variable", f"Unbound variable: {name}")
        return variables[name]
    if "rational" in expression:
        require_fields(expression, ("rational",))
        rational(expression["rational"])
        return ScalarType(unit_dimension("1"), "scalar", "scalar")
    require_fields(expression, ("op", "args"))
    op, args = expression["op"], expression["args"]
    arities = {"add": 2, "mul": 2, "div": 2, "pow": 2, "eq": 2, "neg": 1, "d_dt": 1}
    if type(op) is not str or op not in arities:
        raise ValidationError("unsupported_operator", f"Unsupported scalar operator: {op}")
    if type(args) is not list or len(args) != arities[op]:
        raise ValidationError("operator_arity", f"{op} requires {arities[op]} arguments")
    types = [infer(arg, variables) for arg in args]
    if any(item is None for item in types):
        raise ValidationError("expression_type", "An equation cannot be used as a scalar")
    left = types[0]
    if op == "neg":
        return left
    if op == "d_dt":
        return ScalarType(tuple(a - b for a, b in zip(left.dimension, unit_dimension("s"))), "derived", left.frame)
    right = types[1]
    if op in ("add", "eq"):
        if left.dimension != right.dimension:
            raise ValidationError("dimension_mismatch", f"Dimension mismatch in {op}")
        if left.frame != right.frame:
            raise ValidationError("frame_mismatch", f"Frame mismatch in {op}")
        if op == "add" and left.quantity_kind != right.quantity_kind and "derived" not in (left.quantity_kind, right.quantity_kind):
            raise ValidationError("quantity_kind_mismatch", "Cannot add different quantity kinds")
        return left if op == "add" else None
    if op == "pow":
        if set(args[1]) != {"rational"}:
            raise ValidationError("unsupported_power", "Only exact rational exponents are supported")
        exponent = rational(args[1]["rational"])
        return ScalarType(tuple(power * exponent for power in left.dimension), "derived", left.frame)
    frames = {item.frame for item in types if item.frame != "scalar"}
    if len(frames) > 1:
        raise ValidationError("frame_mismatch", f"Frame mismatch in {op}")
    direction = 1 if op == "mul" else -1
    return ScalarType(tuple(a + direction * b for a, b in zip(left.dimension, right.dimension)), "derived",
                      next(iter(frames), "scalar"))
