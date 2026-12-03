"""Versioned theory signatures and opt-in plugin requirements; declarations are not proofs."""

from dataclasses import dataclass

from .assessment import CheckResult
from .canonical import digest, require_fields, require_text
from .errors import ValidationError
from .ir import ArtifactRef


@dataclass(frozen=True)
class TheorySignature:
    package_id: str
    version: str
    concepts: tuple
    laws: tuple
    theorems: tuple
    observables: tuple

    @classmethod
    def from_dict(cls, payload):
        require_fields(payload, ("package_id", "version", "concepts", "laws", "theorems", "observables"))
        for name in ("package_id", "version"):
            require_text(payload[name], "$." + name)
        for name in ("concepts", "laws", "theorems", "observables"):
            values = payload[name]
            if type(values) is not list or any(type(value) is not str or not value for value in values) or len(set(values)) != len(values):
                raise ValidationError("invalid_signature", "Signature entries must be unique nonempty strings")
        return cls(payload["package_id"], payload["version"], *(tuple(payload[key]) for key in ("concepts", "laws", "theorems", "observables")))

    def to_dict(self):
        return {"package_id": self.package_id, "version": self.version, "concepts": list(self.concepts),
                "laws": list(self.laws), "theorems": list(self.theorems), "observables": list(self.observables)}

    @property
    def signature_digest(self):
        return digest(self.to_dict())

    def compare(self, successor):
        removed = {name: sorted(set(getattr(self, name)) - set(getattr(successor, name)))
                   for name in ("concepts", "laws", "theorems", "observables")}
        compatible = self.package_id == successor.package_id and not any(removed.values())
        return {"compatible_extension": compatible, "removed": removed,
                "before": self.signature_digest, "after": successor.signature_digest,
                "method": "signature_names_only_requires_explicit_semantic_migration"}


def requirements_result(requirements, capabilities):
    """Exact manifest negotiation, never a proof-validity check or auto-install."""
    index = {capability["plugin_id"]: capability for capability in capabilities}
    if type(requirements) is not list:
        raise ValidationError("invalid_requirement", "Plugin requirements must be a list")
    missing = []
    for requirement in requirements:
        require_fields(requirement, ("plugin_id", "dialect", "produces"), ("version", "implementation_digest"))
        identity = require_text(requirement["plugin_id"], "$.plugin_id")
        require_text(requirement["dialect"], "$.dialect")
        produces = requirement["produces"]
        if type(produces) is not list or any(type(value) is not str or not value for value in produces):
            raise ValidationError("invalid_requirement", "Required capabilities must be nonempty strings")
        if "implementation_digest" in requirement:
            ArtifactRef(identity, requirement["implementation_digest"])
        if "version" in requirement:
            require_text(requirement["version"], "$.version")
        current = index.get(identity)
        reasons = []
        if current is None:
            reasons.append("plugin_missing")
        else:
            if requirement["dialect"] not in current["dialects"]:
                reasons.append("dialect_missing")
            if not set(produces) <= set(current["produces"]):
                reasons.append("capability_missing")
            for key in ("version", "implementation_digest"):
                if key in requirement and requirement[key] != current[key]:
                    reasons.append(key + "_mismatch")
        if reasons:
            missing.append({"plugin_id": identity, "reasons": reasons})
    return CheckResult("unsupported", details={"missing": missing}) if missing else CheckResult.passed(method="explicit_capability_negotiation")
