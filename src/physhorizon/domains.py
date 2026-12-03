"""Pinned closed scalar intervals and explicit, conservative domain restriction."""

from dataclasses import dataclass, replace

from .canonical import require_fields, require_text
from .errors import ValidationError
from .intervals import Interval, rational
from .ir import ArtifactRef
from .quantities import unit_dimension


@dataclass(frozen=True)
class ClosedIntervalDomain:
    ref: ArtifactRef
    context: ArtifactRef
    coordinate: str
    unit: str
    interval: Interval

    def __post_init__(self):
        if not isinstance(self.ref, ArtifactRef) or not isinstance(self.context, ArtifactRef) or not isinstance(self.interval, Interval):
            raise ValidationError("invalid_domain", "Use pinned refs and an exact closed Interval")
        require_text(self.coordinate, "$.coordinate")
        unit_dimension(self.unit)

    @classmethod
    def from_artifact(cls, bundle, artifact):
        if artifact.kind != "domain":
            raise ValidationError("invalid_domain", "A domain artifact is required")
        payload = artifact.payload
        require_fields(payload, ("context_ref", "coordinate", "unit", "interval"))
        require_fields(payload["interval"], ("lower", "upper"))
        return cls(artifact.ref, bundle.get(payload["context_ref"], "model_context").ref,
                   payload["coordinate"], payload["unit"],
                   Interval(rational(payload["interval"]["lower"]), rational(payload["interval"]["upper"])))

    def contains(self, child):
        if any(getattr(self, name) != getattr(child, name) for name in ("context", "coordinate", "unit")):
            raise ValidationError("domain_mismatch", "Domain restriction requires identical context, coordinate and unit")
        return self.interval.lower <= child.interval.lower <= child.interval.upper <= self.interval.upper


def restrict_contract(contract, parent, child, inclusion_claim, evidence_refs=()):
    """Preserve the bound on a smaller domain; proof references stay explicit."""
    from .contracts import ErrorContract
    if (not isinstance(contract, ErrorContract) or not isinstance(parent, ClosedIntervalDomain)
            or not isinstance(child, ClosedIntervalDomain) or not isinstance(inclusion_claim, ArtifactRef)):
        raise ValidationError("invalid_domain", "Restriction needs a contract, pinned domains and an inclusion claim")
    if contract.domain != parent.ref or contract.context != parent.context:
        raise ValidationError("domain_mismatch", "The input contract must refer to the parent domain/context")
    if not parent.contains(child):
        raise ValidationError("domain_not_covered", "Cannot extend a guarantee outside its certified domain")
    if any(type(value) is not str or not value for value in evidence_refs):
        raise ValidationError("invalid_evidence", "Evidence references must be strings")
    return replace(contract, domain=child.ref,
                   premise_refs=tuple(sorted(set(contract.premise_refs + (inclusion_claim,)))),
                   evidence_refs=tuple(sorted(set(contract.evidence_refs + tuple(evidence_refs)))))
