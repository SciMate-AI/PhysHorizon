"""Caller-owned acceptance policies, separate from generating guarantees."""

from fractions import Fraction

from .assessment import CheckResult, DIMENSIONS, aggregate
from .canonical import require_fields
from .errors import ValidationError
from .intervals import Interval
from .quantities import QuantityValue

FORMAL = frozenset(("model_consistency", "law_instantiation", "derivation", "horizon_link", "numeric_enclosure"))
BUDGETS = frozenset(("error_budget", "error_budget_given_dependency_claims"))
PROFILES = {
    "scoped_formal_and_numeric": FORMAL | {"error_budget"},
    "numeric_contract_only": frozenset(("numeric_enclosure", "error_budget_given_dependency_claims")),
    "formal_guarantees": FORMAL,
    "numeric_guarantees": frozenset(("numeric_enclosure",)),
    "formal_theorems": frozenset(("model_consistency", "law_instantiation", "derivation")),
}
REPORT_PROFILES = frozenset(("formal_guarantees", "numeric_guarantees", "formal_theorems"))


def validate_acceptance(bundle, identity, context_id, observables, units):
    artifact = bundle.get(identity, "acceptance_spec")
    validate_policy(artifact.payload, context_id, observables, units)
    return artifact


def validate_policy(payload, context_id, observables, units):
    require_fields(payload, ("context_ref", "evidence_profile", "required_dimensions", "error_limits",
                             "interval_rule", "aggregation_rule"))
    required, profile = payload["required_dimensions"], payload["evidence_profile"]
    if (payload["context_ref"] != context_id or payload["interval_rule"] != "contained_disjoint_overlap"
            or payload["aggregation_rule"] != "all_required_pass"):
        raise ValidationError("unsupported_acceptance", "Scope or acceptance rule differs")
    if (type(required) is not list or not required
            or any(type(name) is not str or name not in DIMENSIONS for name in required)
            or len(set(required)) != len(required) or type(profile) is not str or profile not in PROFILES
            or not PROFILES[profile] <= set(required)):
        raise ValidationError("evidence_profile_mismatch", "Required dimensions cannot weaken the evidence profile")
    reporting = profile in REPORT_PROFILES
    if reporting and BUDGETS.intersection(required):
        raise ValidationError("evidence_profile_mismatch", "Guarantee-only requests cannot require a tolerance budget")
    require_fields(payload["error_limits"], () if reporting else observables)
    for name, value in payload["error_limits"].items():
        if QuantityValue.from_dict(value).require_exact(name, units[name]) < 0:
            raise ValidationError("invalid_limit", "Error tolerances must be nonnegative")
    return payload


def policy(context_id, units, limits=None, formal=True):
    """No thresholds are invented. None means generate guarantees only."""
    profile = ("formal_guarantees" if formal else "numeric_guarantees") if limits is None else (
        "scoped_formal_and_numeric" if formal else "numeric_contract_only")
    if limits is not None and (type(limits) is not dict or set(limits) != set(units)):
        raise ValidationError("invalid_limit", "Supply an explicit limit for every requested observable")
    payload = {"context_ref": context_id, "evidence_profile": profile,
               "required_dimensions": sorted(PROFILES[profile]),
               "error_limits": {} if limits is None else {
                   key: {"kind": "Exact", "value": value, "unit": units[key],
                         "epistemic_role": "acceptance_threshold"} for key, value in limits.items()},
               "interval_rule": "contained_disjoint_overlap", "aggregation_rule": "all_required_pass"}
    return validate_policy(payload, context_id, units, units)


def assess_budgets(intervals, acceptance, units, dependencies, precision=60):
    """Build optional budgets; certified bounds remain meaningful without them."""
    payload = acceptance.payload if hasattr(acceptance, "payload") else acceptance
    if payload["evidence_profile"] in REPORT_PROFILES:
        return {}
    limits = payload["error_limits"]
    if set(intervals) != set(limits):
        return {name: CheckResult.pending("error_enclosure_unavailable") for name in BUDGETS}
    bounds = {}
    for name, interval in intervals.items():
        limit = QuantityValue.from_dict(limits[name]).require_exact(name, units[name])
        bounds[name] = {"error_enclosure": interval.to_dict(units[name], precision), "limit": str(limit),
                        "verdict": interval.assess(Interval(Fraction(0), limit))}
    budget = aggregate({name: CheckResult("completed", value["verdict"]) for name, value in bounds.items()}, sorted(bounds))
    conditional = CheckResult(budget.execution_state, budget.verdict, {"observables": bounds})
    return {"error_budget_given_dependency_claims": conditional,
            "error_budget": conditional if dependencies.verdict == "pass" else
                CheckResult.pending("dependency_theorems_not_discharged")}


def summarize(dimensions, required):
    """Evidence status and request acceptance answer different questions."""
    guarantee_required = sorted(set(required) - BUDGETS)
    budget_required = sorted(set(required) & BUDGETS)
    guarantee = aggregate(dimensions, guarantee_required).to_dict() if guarantee_required else None
    acceptance = aggregate(dimensions, budget_required).to_dict() if budget_required else None
    return guarantee, acceptance
