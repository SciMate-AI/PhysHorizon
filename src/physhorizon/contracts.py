"""Same-observable triangle composition, with explicit compatibility guards."""

from dataclasses import dataclass
from fractions import Fraction

from .errors import ValidationError
from .canonical import require_fields
from .intervals import rational
from .ir import ArtifactRef
from .quantities import dimension_unit, unit_dimension


@dataclass(frozen=True)
class ErrorContract:
    source: ArtifactRef
    target: ArtifactRef
    context: ArtifactRef
    domain: ArtifactRef
    observable: str
    unit: str
    metric: str
    upper_bound: Fraction
    premise_refs: tuple = ()
    evidence_refs: tuple = ()
    guarantee_kind: str = "deterministic_bound"
    # Identities for distinct error contributions, preventing duplicate summation.
    contribution_ids: tuple = ()
    comparison_semantics: str = "pointwise_total_observable_maps"

    def __post_init__(self):
        if any(not isinstance(ref, ArtifactRef) for ref in (self.source, self.target, self.context, self.domain)):
            raise ValidationError("invalid_reference", "Contract scope and models require pinned ArtifactRefs")
        unit_dimension(self.unit)
        if not isinstance(self.upper_bound, Fraction) or self.upper_bound < 0:
            raise ValidationError("invalid_bound", "An exact nonnegative upper bound is required")
        if self.guarantee_kind != "deterministic_bound":
            raise ValidationError("unsupported_guarantee", "Triangle composer currently accepts deterministic bounds")
        if self.comparison_semantics != "pointwise_total_observable_maps":
            raise ValidationError("unsupported_alignment", "Composition currently requires single-valued observable maps on the same domain")
        if not self.observable or self.metric != "absolute_difference":
            raise ValidationError("unsupported_metric", "Declare a scalar observable and absolute_difference metric")
        if any(not isinstance(ref, ArtifactRef) for ref in self.premise_refs):
            raise ValidationError("invalid_reference", "Contract premises require pinned ArtifactRefs")
        if any(type(ref) is not str or not ref for ref in self.evidence_refs):
            raise ValidationError("invalid_evidence_reference", "Evidence references must be nonempty strings")
        if len(set(self.contribution_ids)) != len(self.contribution_ids):
            raise ValidationError("duplicate_contribution", "A contract cannot count one contribution twice")
        if any(type(item) is not str or not item for item in self.contribution_ids):
            raise ValidationError("invalid_contribution", "Contribution IDs must be nonempty strings")

    def to_dict(self):
        return {"source": self.source.to_dict(), "target": self.target.to_dict(),
                "context": self.context.to_dict(), "domain": self.domain.to_dict(),
                "observable": self.observable, "unit": self.unit, "metric": self.metric,
                "upper_bound": str(self.upper_bound), "guarantee_kind": self.guarantee_kind,
                "comparison_semantics": self.comparison_semantics,
                "premise_refs": [ref.to_dict() for ref in sorted(self.premise_refs)],
                "evidence_refs": sorted(self.evidence_refs), "contribution_ids": sorted(self.contribution_ids)}

    @classmethod
    def from_dict(cls, value):
        require_fields(value, ("source", "target", "context", "domain", "observable", "unit", "metric",
                               "upper_bound", "guarantee_kind", "comparison_semantics", "premise_refs",
                               "evidence_refs", "contribution_ids"))
        for name in ("premise_refs", "evidence_refs", "contribution_ids"):
            if type(value[name]) is not list:
                raise ValidationError("invalid_contract", f"{name} must be a list")
        return cls(*(ArtifactRef.from_dict(value[name]) for name in ("source", "target", "context", "domain")),
                   value["observable"], value["unit"], value["metric"], rational(value["upper_bound"]),
                   tuple(ArtifactRef.from_dict(ref) for ref in value["premise_refs"]),
                   tuple(value["evidence_refs"]), value["guarantee_kind"], tuple(value["contribution_ids"]),
                   value["comparison_semantics"])


def compose_triangle(first, second):
    if first.target != second.source:
        raise ValidationError("intermediate_mismatch", "Intermediate model and digest must match")
    for name in ("context", "domain", "observable", "unit", "metric", "guarantee_kind", "comparison_semantics"):
        if getattr(first, name) != getattr(second, name):
            raise ValidationError("contract_mismatch", f"Incompatible contract {name}")
    if not first.contribution_ids or not second.contribution_ids:
        raise ValidationError("missing_contributions", "Composition requires error contribution identities")
    if set(first.contribution_ids) & set(second.contribution_ids):
        raise ValidationError("duplicate_contribution", "Composition would double count an error contribution")
    return ErrorContract(first.source, second.target, first.context, first.domain, first.observable,
                         first.unit, first.metric, first.upper_bound + second.upper_bound,
                         tuple(sorted(set(first.premise_refs + second.premise_refs))),
                         tuple(sorted(set(first.evidence_refs + second.evidence_refs))),
                         contribution_ids=tuple(sorted(first.contribution_ids + second.contribution_ids)))


def compose_chain(contracts):
    """Compose an ordered nonempty path. This algebra does not certify premises."""
    contracts = tuple(contracts)
    if not contracts or any(not isinstance(item, ErrorContract) for item in contracts):
        raise ValidationError("invalid_chain", "A nonempty sequence of ErrorContracts is required")
    result = contracts[0]
    if not result.contribution_ids:
        raise ValidationError("missing_contributions", "Composition requires error contribution identities")
    for contract in contracts[1:]:
        result = compose_triangle(result, contract)
    return result


@dataclass(frozen=True)
class SensitivityContract:
    """Conditional Lipschitz transport; formal evidence is discharged separately."""
    source: ArtifactRef
    target: ArtifactRef
    mapped_source: ArtifactRef
    mapped_target: ArtifactRef
    context: ArtifactRef
    domain: ArtifactRef
    coverage: ArtifactRef
    input_observable: str
    output_observable: str
    input_unit: str
    output_unit: str
    lipschitz_constant: Fraction
    premise_refs: tuple = ()
    evidence_refs: tuple = ()

    def __post_init__(self):
        if type(self.premise_refs) is not tuple or type(self.evidence_refs) is not tuple:
            raise ValidationError("invalid_sensitivity", "Use immutable tuples for sensitivity dependencies")
        if any(not isinstance(ref, ArtifactRef) for ref in (self.source, self.target, self.mapped_source,
                self.mapped_target, self.context, self.domain, self.coverage) + self.premise_refs):
            raise ValidationError("invalid_reference", "Sensitivity models, coverage and premises require pinned refs")
        unit_dimension(self.input_unit)
        unit_dimension(self.output_unit)
        if not isinstance(self.lipschitz_constant, Fraction) or self.lipschitz_constant < 0:
            raise ValidationError("invalid_lipschitz", "Lipschitz constant must be an exact nonnegative Fraction")
        if any(type(value) is not str or not value for value in (self.input_observable, self.output_observable) + self.evidence_refs):
            raise ValidationError("invalid_sensitivity", "Declare observable names and evidence references")

    @property
    def constant_unit(self):
        return dimension_unit(tuple(b - a for a, b in zip(unit_dimension(self.input_unit), unit_dimension(self.output_unit))))


def push_forward(contract, sensitivity):
    """L*e propagation on certified coverage; this algebra does not check proofs."""
    if not isinstance(contract, ErrorContract) or not isinstance(sensitivity, SensitivityContract):
        raise ValidationError("invalid_contract", "Expected error and sensitivity contracts")
    for key, other in (("source", "source"), ("target", "target"), ("context", "context"),
                       ("domain", "domain"), ("observable", "input_observable"), ("unit", "input_unit")):
        if getattr(contract, key) != getattr(sensitivity, other):
            raise ValidationError("contract_mismatch", "Sensitivity input differs in " + key)
    return ErrorContract(sensitivity.mapped_source, sensitivity.mapped_target, contract.context, contract.domain,
        sensitivity.output_observable, sensitivity.output_unit, contract.metric,
        sensitivity.lipschitz_constant * contract.upper_bound,
        tuple(sorted(set(contract.premise_refs + sensitivity.premise_refs + (sensitivity.coverage,)))),
        tuple(sorted(set(contract.evidence_refs + sensitivity.evidence_refs))),
        contribution_ids=contract.contribution_ids)
