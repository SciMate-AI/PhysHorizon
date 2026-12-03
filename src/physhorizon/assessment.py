"""Execution state and semantic verdict are independent public axes."""

from dataclasses import dataclass, field

from .canonical import canonical_bytes
from .errors import ValidationError

STATES = ("pending", "completed", "unsupported", "stale")
VERDICTS = ("pass", "fail", "inconclusive")
DIMENSIONS = ("model_consistency", "law_instantiation", "derivation", "horizon_link",
              "numeric_enclosure", "error_budget", "error_budget_given_dependency_claims",
              "statistical_coverage", "empirical_fit")


@dataclass(frozen=True)
class CheckResult:
    execution_state: str
    verdict: object = None
    details: dict = field(default_factory=dict)
    evidence_refs: tuple = ()

    def __post_init__(self):
        if self.execution_state not in STATES:
            raise ValidationError("invalid_state", f"Unknown execution state: {self.execution_state}")
        if self.execution_state == "completed":
            if self.verdict not in VERDICTS:
                raise ValidationError("invalid_verdict", "A completed check must have a verdict")
        elif self.verdict is not None:
            raise ValidationError("invalid_verdict", "An unfinished check cannot have a verdict")
        canonical_bytes(self.details)

    def to_dict(self):
        return {"execution_state": self.execution_state, "verdict": self.verdict,
                "details": self.details, "evidence_refs": list(self.evidence_refs)}

    @classmethod
    def pending(cls, reason, **details):
        return cls("pending", details=dict(details, reason=reason))

    @classmethod
    def passed(cls, **details):
        return cls("completed", "pass", details)


def aggregate(results, required):
    required = tuple(required)
    if not required or len(set(required)) != len(required):
        raise ValidationError("invalid_acceptance", "Required dimensions must be nonempty and unique")
    checks = [results.get(name, CheckResult.pending("dimension_not_executed", dimension=name)) for name in required]
    # A proved violation is decisive even when another task has not yet run.
    if any(check.verdict == "fail" for check in checks):
        return CheckResult("completed", "fail", {"required_dimensions": list(required), "accepted": False})
    for state in ("stale", "unsupported", "pending"):
        if any(check.execution_state == state for check in checks):
            return CheckResult(state, details={"required_dimensions": list(required), "accepted": False})
    verdict = "pass" if all(check.verdict == "pass" for check in checks) else "inconclusive"
    return CheckResult("completed", verdict, {"required_dimensions": list(required), "accepted": verdict == "pass"})
