"""A second physical link: constant gravity with an explicitly changed parameter.

All comparisons use the original release time T0. Monotone positive gravity
changes keep every compared trajectory above the surface at that time.
"""

from fractions import Fraction

from .assessment import CheckResult
from .acceptance import assess_budgets, validate_acceptance
from .canonical import require_fields
from .contracts import ErrorContract
from .errors import MissingParameter, ValidationError
from .free_fall import FreeFallLink, exact_parameters, law_templates, variable_types
from .intervals import Interval, sqrt_interval
from .ir import Bundle
from .plugins import Capability, check_claims
from .quantities import QuantityValue

DIALECT = "physhorizon.uniform_gravity/0.1"
PLUGIN_ID = "newtonian.uniform.parameter_change"
CHECKER_ID = "lean4.uniform_parameter_change"
UNITS = {"position": "m", "impact_time": "s"}
OBSERVABLES = {"position": "radial_position_at_T0", "impact_time": "first_surface_crossing_time"}


def package_payload():
    return {"package_id": "classical.uniform_parameter_change", "version": "0.1.0",
            "law_template": law_templates()["constant_gravity_particle"],
            "parameter_order": "0<g_target<=g_source<=g_reference",
            "reference_time": "sqrt(2*H/g_reference)",
            "position_bound": "(g_source-g_target)*H/g_reference",
            "impact_bound": "sqrt(2*H/g_target)-sqrt(2*H/g_source)",
            "statement_id": "ordered_uniform_gravity_trajectories_at_reference_time.v1"}


def validate_observables(observables, units):
    if (type(observables) is not list or not observables
            or any(type(name) is not str or name not in units for name in observables)
            or len(set(observables)) != len(observables)):
        raise ValidationError("unsupported_request", "Declare unique supported observables")


def uniform_parameter(bundle, view, base):
    if view.ref == base["target"].ref:
        return QuantityValue.from_dict(base["context"].payload["parameters"]["g0"])
    payload = view.payload
    require_fields(payload, ("base_view_ref", "scenario_ref", "context_ref", "law_id", "variables",
                             "mathematical_problem", "gravity"))
    if (view.kind != "model_view" or view.dialect != DIALECT or payload["base_view_ref"] != base["target"].id
            or payload["scenario_ref"] != base["scenario"].id or payload["context_ref"] != base["context"].id
            or payload["law_id"] != "constant_gravity_particle" or payload["variables"] != variable_types()
            or payload["mathematical_problem"] != law_templates()["constant_gravity_particle"]):
        raise ValidationError("law_mismatch", "Changed gravity view must retain the same law, initial data, frame and entities")
    parameter = QuantityValue.from_dict(payload["gravity"])
    if parameter.kind != "Unknown" and parameter.unit != "m/s^2":
        raise ValidationError("unit_mismatch", "Gravity requires m/s^2")
    if parameter.kind == "Exact" and parameter.value <= 0:
        raise ValidationError("empty_parameter_domain", "Gravity must be positive")
    if parameter.kind == "Interval" and parameter.value.lower <= 0:
        raise ValidationError("parameter_domain_not_covered", "The gravity range must be positive")
    return parameter


def parameters(objects):
    base = exact_parameters(objects["context"])
    base["source_g"] = objects["source_g"].require_exact("source_g", "m/s^2")
    base["target_g"] = objects["target_g"].require_exact("target_g", "m/s^2")
    if not 0 < base["target_g"] <= base["source_g"] <= base["g0"]:
        raise ValidationError("parameter_domain_not_covered", "Require 0<target_g<=source_g<=reference_g")
    return base


def numeric_bounds(values, precision=60):
    H, g, a, b = (values[name] for name in ("H", "g0", "source_g", "target_g"))
    source_time = sqrt_interval(2 * H / a, precision)
    target_time = sqrt_interval(2 * H / b, precision)
    # Identical parameters have exactly zero difference, including irrational times.
    delay = Fraction(0) if a == b else target_time.upper - source_time.lower
    return {"bounds": {"position": (a - b) * H / g, "impact_time": delay},
            "times": {"source": source_time, "target": target_time},
            "radicands": {"source": 2 * H / a, "target": 2 * H / b}}


class UniformGravityLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
                                    ("law_instance_check", "conditional_error_contract", "validated_enclosure"),
                                    ("python_runtime", "rational_arithmetic", "ordered_uniform_gravity_dialect"))

    def validate(self, bundle):
        request = bundle.resolve(bundle.request_ref)
        p = request.payload
        require_fields(p, ("plugin_id", "reference_request_ref", "context_ref", "domain_ref", "source_view_ref",
                           "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        if request.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID:
            raise ValidationError("unsupported_dialect", "Unsupported uniform-gravity request")
        validate_observables(p["observables"], UNITS)
        reference = bundle.get(p["reference_request_ref"], "evaluation_request")
        base = FreeFallLink(self.capability.implementation_digest).validate(Bundle(bundle.artifacts, reference.ref))
        if p["context_ref"] != base["context"].id or p["domain_ref"] != base["domain"].id:
            raise ValidationError("domain_mismatch", "Parameter link must use the reference context and comparison domain")
        source, target = (bundle.get(p[key], "model_view") for key in ("source_view_ref", "target_view_ref"))
        source_g, target_g = (uniform_parameter(bundle, view, base) for view in (source, target))
        if source.ref == target.ref:
            raise ValidationError("invalid_chain", "A parameter link requires distinct model views")
        link = bundle.get(p["link_ref"], "horizon_link")
        lp = link.payload
        shared = {key: p[key] for key in ("reference_request_ref", "context_ref", "domain_ref", "source_view_ref", "target_view_ref")}
        require_fields(lp, tuple(shared) + ("plugin_id", "package_ref", "claim_ref", "observable_alignment"))
        if (lp["plugin_id"] != PLUGIN_ID or any(lp[key] != value for key, value in shared.items())
                or lp["observable_alignment"] != {"position": "same_z_at_T0", "impact_time": "same_first_surface_crossing"}):
            raise ValidationError("link_mismatch", "Parameter link changes the selected models or observation alignment")
        package = bundle.get(lp["package_ref"], "theory_package")
        if package.dialect != DIALECT or package.payload != package_payload():
            raise ValidationError("package_mismatch", "Uniform parameter package differs from implemented semantics")
        claim = bundle.get(lp["claim_ref"], "claim")
        expected = dict(shared, theorem_id="uniform_parameter_comparison", checker_id=CHECKER_ID,
                        statement_id=package_payload()["statement_id"], package_ref=package.id, premise_refs=[])
        if claim.dialect != DIALECT or claim.payload != expected:
            raise ValidationError("claim_mismatch", "The uniform-parameter theorem binding differs")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], base["context"].id, p["observables"], UNITS)
        objects = dict(base, request=request, reference_request=reference, source=source, target=target,
                       source_g=source_g, target_g=target_g, link=link, claim=claim, package=package, acceptance=acceptance)
        try:
            parameters(objects)
        except MissingParameter:
            pass
        return objects

    def instantiate_and_check(self, bundle, checkers, precision=60):
        if type(precision) is not int or not 20 <= precision <= 500:
            raise ValidationError("invalid_precision", "Use 20..500 decimal digits")
        objects = self.validate(bundle)
        claim = objects["claim"]
        claims, summary, certificates = check_claims(bundle, [claim.id], checkers)
        dimensions = {"model_consistency": CheckResult.passed(method="uniform_gravity_scope_and_law_types"),
                      "law_instantiation": CheckResult.passed(method="versioned_uniform_gravity_template", package_digest=objects["package"].digest),
                      "derivation": CheckResult(summary.execution_state, summary.verdict,
                                                {"claims": {key: value.to_dict() for key, value in claims.items()}}),
                      "horizon_link": CheckResult(summary.execution_state, summary.verdict, {"link_ref": objects["link"].id})}
        result = {"dimensions": dimensions, "enclosures": {}, "contracts": [], "theorem_certificates": certificates,
                  "obligation_plan": {"request_ref": objects["request"].ref.to_dict(),
                                      "observables": objects["request"].payload["observables"], "claim_refs": [claim.ref.to_dict()]}}
        try:
            values = parameters(objects)
        except MissingParameter as error:
            for name in (("numeric_enclosure", "error_budget", "error_budget_given_dependency_claims")
                         if objects["acceptance"].payload["error_limits"] else ("numeric_enclosure",)):
                dimensions[name] = CheckResult.pending("missing_exact_parameter", parameter=error.path)
            return result
        numeric = numeric_bounds(values, precision)
        dimensions["numeric_enclosure"] = CheckResult.passed(method="exact_rationals_and_integer_square_enclosure",
            precision=precision, sqrt_certificates={name: {"radicand": str(numeric["radicands"][name]),
                "lower": str(interval.lower), "upper": str(interval.upper)} for name, interval in numeric["times"].items()})
        result["enclosures"] = {name + "_impact_time_s": interval.to_dict("s", precision)
                                for name, interval in numeric["times"].items()}
        intervals = {}
        for name in objects["request"].payload["observables"]:
            bound = numeric["bounds"][name]
            enclosure = Interval(Fraction(0), bound)
            intervals[name] = enclosure
            result["contracts"].append(ErrorContract(objects["source"].ref, objects["target"].ref,
                objects["context"].ref, objects["domain"].ref, OBSERVABLES[name], UNITS[name], "absolute_difference", bound,
                (claim.ref,), tuple(item["certificate_digest"] for item in certificates),
                contribution_ids=(objects["link"].digest + ":" + name,)).to_dict())
        dimensions.update(assess_budgets(intervals, objects["acceptance"], UNITS, summary, precision))
        return result
