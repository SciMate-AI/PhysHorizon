"""Grounded many-sorted scenario syntax and open-world relational semantics.

Names are data. Interpretation belongs to a pinned theory/context, never Python
callbacks or executable code uploaded with a bundle. Unknown is distinct from false.
"""

from dataclasses import dataclass

from .canonical import require_fields, require_text
from .errors import ValidationError


def _names(values, name, allow_empty=False):
    if type(values) is not list or (not values and not allow_empty):
        raise ValidationError("invalid_signature", name + " must be a list")
    result = tuple(require_text(value, name) for value in values)
    if len(set(result)) != len(result):
        raise ValidationError("duplicate_name", "Duplicate " + name)
    return result


@dataclass(frozen=True)
class Vocabulary:
    sorts: tuple
    predicates: tuple

    @classmethod
    def from_dict(cls, payload):
        require_fields(payload, ("sorts", "predicates"))
        sorts = _names(payload["sorts"], "sorts")
        if type(payload["predicates"]) is not dict or len(payload["predicates"]) > 128:
            raise ValidationError("invalid_signature", "Declare at most 128 predicate signatures")
        predicates = []
        for name, args in sorted(payload["predicates"].items()):
            require_text(name, "predicate")
            if type(args) is not list or len(args) > 16 or any(type(sort) is not str or sort not in sorts for sort in args):
                raise ValidationError("invalid_signature", "Predicate arguments require declared sorts")
            predicates.append((name, tuple(args)))
        return cls(sorts, tuple(predicates))

    def to_dict(self):
        return {"sorts": list(self.sorts), "predicates": {name: list(args) for name, args in self.predicates}}

    def signature(self, name):
        signatures = dict(self.predicates)
        if name not in signatures:
            raise ValidationError("undeclared_predicate", "No predicate interpretation registered: " + str(name))
        return signatures[name]


def entity_table(values, vocabulary):
    if type(values) is not list or not values or len(values) > 128:
        raise ValidationError("invalid_entities", "Declare one to 128 sorted entities")
    entities = {}
    for value in values:
        require_fields(value, ("id", "sort"), ("label",))
        identity = require_text(value["id"], "entity.id")
        if identity in entities:
            raise ValidationError("duplicate_entity", "Duplicate entity: " + identity)
        if type(value["sort"]) is not str or value["sort"] not in vocabulary.sorts:
            raise ValidationError("undeclared_sort", "Entity requires a declared sort")
        if "label" in value:
            require_text(value["label"], "entity.label")
        entities[identity] = value["sort"]
    return entities


@dataclass(frozen=True)
class Formula:
    op: str
    args: tuple = ()
    predicate: str = ""

    @classmethod
    def from_dict(cls, payload, depth=0):
        if depth > 32:
            raise ValidationError("formula_depth", "Formula depth exceeds 32")
        if type(payload) is not dict or type(payload.get("op")) is not str:
            raise ValidationError("invalid_formula", "Expected a tagged formula")
        op = payload["op"]
        if op == "atom":
            require_fields(payload, ("op", "predicate", "arguments"))
            if type(payload["arguments"]) is not list or len(payload["arguments"]) > 16:
                raise ValidationError("predicate_arity", "Declare at most 16 arguments")
            return cls(op, tuple(require_text(x, "argument") for x in payload["arguments"]),
                       require_text(payload["predicate"], "predicate"))
        arities = {"equal": 2, "not": 1, "and": 2, "or": 2, "true": 0}
        require_fields(payload, ("op", "args"))
        if op not in arities or type(payload["args"]) is not list or len(payload["args"]) != arities[op]:
            raise ValidationError("formula_arity", "Unknown connective or wrong arity")
        args = tuple(require_text(x, "entity") for x in payload["args"]) if op == "equal" else tuple(
            cls.from_dict(x, depth+1) for x in payload["args"])
        return cls(op, args)

    def to_dict(self):
        if self.op == "atom":
            return {"op": self.op, "predicate": self.predicate, "arguments": list(self.args)}
        return {"op": self.op, "args": list(self.args) if self.op == "equal" else [a.to_dict() for a in self.args]}

    def check_type(self, vocabulary, entities):
        if self.op in ("atom", "equal"):
            if any(name not in entities for name in self.args):
                raise ValidationError("unknown_entity", "Formula uses an undeclared entity")
            actual = tuple(entities[name] for name in self.args)
            expected = vocabulary.signature(self.predicate) if self.op == "atom" else (actual[0], actual[0])
            if len(actual) != len(expected):
                raise ValidationError("predicate_arity", "Predicate arity differs from signature")
            if actual != expected:
                raise ValidationError("predicate_sort_mismatch", "Formula argument sorts differ")
        else:
            for arg in self.args:
                arg.check_type(vocabulary, entities)
        return self

    def rename(self, mapping):
        if self.op in ("atom", "equal"):
            if any(name not in mapping for name in self.args):
                raise ValidationError("incomplete_interpretation", "Every used entity needs an explicit interpretation")
            return Formula(self.op, tuple(mapping[name] for name in self.args), self.predicate)
        return Formula(self.op, tuple(arg.rename(mapping) for arg in self.args))

    def evaluate(self, facts):
        """Strong Kleene truth. Missing facts never acquire a closed-world value."""
        if self.op == "atom":
            return facts.get((self.predicate, self.args))
        if self.op == "equal":
            return self.args[0] == self.args[1]
        if self.op == "true":
            return True
        values = tuple(arg.evaluate(facts) for arg in self.args)
        if self.op == "not":
            return None if values[0] is None else not values[0]
        if self.op == "and":
            return False if False in values else (None if None in values else True)
        return True if True in values else (None if None in values else False)


def conjunction(formulas):
    result = Formula("true")
    for formula in reversed(tuple(formulas)):
        result = Formula("and", (formula, result))
    return result


def validate_interpretation(mapping, source_entities, target_entities):
    if type(mapping) is not dict or set(mapping) != set(source_entities):
        raise ValidationError("incomplete_interpretation", "Interpretation must cover exactly the scenario entities")
    for name, target in mapping.items():
        if type(target) is not str or target not in target_entities:
            raise ValidationError("unknown_entity", "Interpretation selects an undeclared model entity")
        if source_entities[name] != target_entities[target]:
            raise ValidationError("interpretation_sort_mismatch", "Entity interpretation must preserve sorts")


def legacy_free_fall_assertions(scenario):
    """The existing dialect has an installed, version-bound two-predicate vocabulary."""
    accepted = {"subject_to_earth_gravity": {"predicate", "subject", "source_entity"},
                "described_as_point_particle": {"predicate", "subject"}}
    for assertion in scenario.payload["assertions"]:
        proposition = assertion["proposition"]
        name = proposition["predicate"]
        if name not in accepted:
            raise ValidationError("undeclared_predicate", "No registered free-fall predicate: " + name)
        if set(proposition) != accepted[name]:
            raise ValidationError("predicate_arity", "Scenario predicate arguments differ")

