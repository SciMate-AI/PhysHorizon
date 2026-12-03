"""First supported theory dialect and Horizon link.

Law templates and expressions are structured, versioned and checked. The analytic
ODE comparison theorems have explicit checker slots; no proof is invented here.
"""

from fractions import Fraction

from .assessment import CheckResult
from .acceptance import assess_budgets, validate_acceptance
from .canonical import canonical_bytes, require_fields, require_text
from .contracts import ErrorContract
from .errors import MissingParameter, ValidationError
from .intervals import Interval, sqrt_interval
from .plugins import Capability, check_claims
from .quantities import QuantityValue, ScalarType, infer

DIALECT = "physhorizon.free_fall/0.1"
PLUGIN_ID = "newtonian.radial.inverse_to_constant"
ASSUMPTIONS = ("vacuum", "fixed_spherical_source", "radial_motion", "test_particle", "rest_release")
THEOREMS = ("acceleration_comparison", "common_preimpact_domain", "position_comparison", "first_crossing_comparison")
OBSERVABLE_UNITS = {"acceleration": "m/s^2", "position": "m", "impact_time": "s"}
OBSERVABLE_CLAIMS = {"acceleration": ("acceleration_comparison",),
                     "position": ("acceleration_comparison", "common_preimpact_domain", "position_comparison"),
                     "impact_time": THEOREMS}


def var(name):
    return {"var": name}


def number(value):
    return {"rational": str(value)}


def op(name, *args):
    return {"op": name, "args": list(args)}


def variable_types():
    return {name: {"unit": unit, "quantity_kind": kind, "frame": "radial_inertial", "value_space": "linear"}
            for name, unit, kind in (("z", "m", "radial_length"), ("H", "m", "radial_length"),
                                     ("R", "m", "radial_length"), ("v", "m/s", "radial_velocity"),
                                     ("g0", "m/s^2", "radial_acceleration"), ("mu", "m^3/s^2", "gravitational_parameter"))}


def equations(law):
    acceleration = var("g0") if law == "constant_gravity_particle" else op("div", var("mu"), op("pow", op("add", var("R"), var("z")), number(2)))
    return [op("eq", op("d_dt", var("z")), var("v")),
            op("eq", op("d_dt", var("v")), op("neg", acceleration))]


def law_templates():
    return {law: {"equations": equations(law), "initial_conditions": {"z": var("H"), "v": number(0)},
                  "parameter_bindings": {"mu": op("mul", var("g0"), op("pow", var("R"), number(2)))} if law == "spherical_gravity_particle" else {},
                  "event": {"observable": "z", "level": "0", "direction": "decreasing", "selection": "first_positive_time"}}
            for law in ("constant_gravity_particle", "spherical_gravity_particle")}


def theorem_templates():
    return {
        "acceleration_comparison": {"checker_id": "lean4.free_fall", "premises": [],
                                    "statement_id": "radial_gravity_difference_on_closed_altitude_interval.v1"},
        "common_preimpact_domain": {"checker_id": "lean4.free_fall", "premises": [],
                                    "statement_id": "positive_parameters_unique_trajectories_and_common_preimpact_domain.v1"},
        "position_comparison": {"checker_id": "lean4.free_fall", "premises": ["acceleration_comparison", "common_preimpact_domain"],
                                "statement_id": "integrated_acceleration_difference_at_T0.v1"},
        "first_crossing_comparison": {"checker_id": "lean4.free_fall", "premises": ["acceleration_comparison", "common_preimpact_domain"],
                                      "statement_id": "unique_first_crossing_delay_at_most_T0_times_H_over_R.v1"},
    }


def bound_expressions():
    delta = op("mul", var("g0"), op("sub", number(1), op("pow", op("div", var("R"), op("add", var("R"), var("H"))), number(2))))
    time = op("sqrt", op("div", op("mul", number(2), var("H")), var("g0")))
    return {"delta_g": delta, "T0": time,
            "position": op("div", op("mul", delta, op("div", op("mul", number(2), var("H")), var("g0"))), number(2)),
            "impact_time": op("div", op("mul", time, var("H")), var("R"))}


def package_payload():
    return {"package_id": "classical.particle", "version": "0.1.0", "compatible_ir_versions": ["0.1"],
            "law_templates": law_templates(), "theorem_templates": theorem_templates(),
            "bound_expressions": bound_expressions(), "assumptions": list(ASSUMPTIONS),
            "semantics_id": "newtonian_radial_scalar_ode.v1"}


def exact_parameters(context):
    parameters = context.payload["parameters"]
    result = {name: QuantityValue.from_dict(parameters[name]).require_exact(name, unit)
              for name, unit in (("H", "m"), ("R", "m"), ("g0", "m/s^2"))}
    if min(result.values()) <= 0:
        raise ValidationError("empty_parameter_domain", "H, R and g0 must be positive")
    return result


def validate_scenario(scenario):
    payload = scenario.payload
    require_fields(payload, ("source_refs", "entities", "assertions", "parameter_slots"))
    if type(payload["entities"]) is not list or type(payload["assertions"]) is not list or type(payload["parameter_slots"]) is not dict:
        raise ValidationError("invalid_scenario", "Expected entity/assertion lists and a parameter-slot object")
    entity_ids, assertion_ids, polarities = set(), set(), {}
    for entity in payload["entities"]:
        require_fields(entity, ("id", "label"))
        require_text(entity["label"], "$.entities.label")
        identity = require_text(entity["id"], "$.entities.id")
        if identity in entity_ids:
            raise ValidationError("duplicate_entity", f"Duplicate entity: {identity}")
        entity_ids.add(identity)
    for assertion in payload["assertions"]:
        require_fields(assertion, ("id", "proposition", "declared_polarity", "epistemic_role", "source_refs"), ("interpretation_note",))
        identity = require_text(assertion["id"], "$.assertions.id")
        if identity in assertion_ids:
            raise ValidationError("duplicate_assertion", f"Duplicate assertion: {identity}")
        assertion_ids.add(identity)
        proposition = assertion["proposition"]
        require_fields(proposition, ("predicate", "subject"), ("source_entity",))
        require_text(proposition["predicate"], "$.proposition.predicate")
        subject = require_text(proposition["subject"], "$.proposition.subject")
        source_entity = require_text(proposition["source_entity"], "$.proposition.source_entity") if "source_entity" in proposition else None
        if subject not in entity_ids or (source_entity is not None and source_entity not in entity_ids):
            raise ValidationError("unknown_entity", "Assertion refers to an undeclared entity")
        if assertion["declared_polarity"] not in ("positive", "negative") or assertion["epistemic_role"] not in ("user_asserted", "measured", "estimated", "inferred", "proposed"):
            raise ValidationError("invalid_assertion", "Invalid assertion polarity or epistemic role")
        key = canonical_bytes(proposition)
        polarities.setdefault(key, set()).add(assertion["declared_polarity"])
    if any(len(values) > 1 for values in polarities.values()):
        raise ValidationError("conflicting_assertions", "Select a consistent scenario branch before evaluating this model")
    for value in payload["parameter_slots"].values():
        QuantityValue.from_dict(value)
    from .scenario import legacy_free_fall_assertions
    legacy_free_fall_assertions(scenario)


def calculate_bounds(height, radius, gravity, digits=60):
    if any(not isinstance(value, Fraction) for value in (height, radius, gravity)):
        raise ValidationError("inexact_number", "Free-fall bounds require exact Fraction parameters")
    if min(height, radius, gravity) <= 0:
        raise ValidationError("empty_parameter_domain", "H, R and g0 must be positive")
    time_squared = 2 * height / gravity
    time = sqrt_interval(time_squared, digits)
    delta = gravity * (1 - (radius / (radius + height))**2)
    position = delta * time_squared / 2
    delay = time.scale_nonnegative(height / radius)
    values = {"delta_g_m_per_s2": (Interval.point(delta), "m/s^2"),
              "constant_gravity_impact_time_s": (time, "s"),
              "position_bound_expression_at_T0_m": (Interval.point(position), "m"),
              "velocity_bound_expression_at_T0_m_per_s": (time.scale_nonnegative(delta), "m/s"),
              "impact_delay_bound_expression_s": (delay, "s")}
    enclosures = {key: interval.to_dict(unit, digits) for key, (interval, unit) in values.items()}
    certificate = {"radicand": str(time_squared), "lower": str(time.lower), "upper": str(time.upper)}
    return {"enclosures": enclosures, "sqrt_certificate": certificate,
            "error_intervals": {"acceleration": Interval(Fraction(0), delta), "position": Interval(Fraction(0), position),
                                "impact_time": Interval(Fraction(0), delay.upper)}}


class FreeFallLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
                                     ("law_instance_check", "conditional_error_contract", "validated_enclosure"),
                                     ("python_runtime", "rational_arithmetic", "dialect_validator", "law_templates"))

    def validate(self, bundle):
        request = bundle.resolve(bundle.request_ref)
        if request.dialect != DIALECT:
            raise ValidationError("unsupported_dialect", f"Unsupported request dialect: {request.dialect}")
        for key in bundle.closure(request.id):
            if bundle.get(key).dialect != DIALECT:
                raise ValidationError("unsupported_dialect", f"No dialect bridge for {key}")
        p = request.payload
        require_fields(p, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        observables = p["observables"]
        if (p["plugin_id"] != PLUGIN_ID or type(observables) is not list or not observables
                or any(type(name) is not str or name not in OBSERVABLE_UNITS for name in observables)
                or len(set(observables)) != len(observables)):
            raise ValidationError("unsupported_request", "Select unique supported observables: acceleration, position, impact_time")
        context = bundle.get(p["context_ref"], "model_context")
        require_fields(context.payload, ("scenario_ref", "source_refs", "assumptions", "parameters", "frame", "coordinate"))
        cp = context.payload
        if cp["assumptions"] != list(ASSUMPTIONS) or cp["frame"] != "radial_inertial" or cp["coordinate"] != "outward_altitude_above_spherical_surface":
            raise ValidationError("unsupported_context", "Context does not match the radial comparison dialect")
        require_fields(cp["parameters"], ("H", "R", "g0"))
        for name, unit in (("H", "m"), ("R", "m"), ("g0", "m/s^2")):
            quantity = QuantityValue.from_dict(cp["parameters"][name])
            if quantity.kind != "Unknown" and quantity.unit != unit:
                raise ValidationError("unit_mismatch", f"{name} requires {unit}")
            if quantity.kind == "Exact" and quantity.value <= 0:
                raise ValidationError("empty_parameter_domain", f"{name} must be positive")
            if quantity.kind == "Interval" and quantity.value.lower <= 0:
                raise ValidationError("parameter_domain_not_covered", f"The entire declared range of {name} must be positive")
        scenario = bundle.get(cp["scenario_ref"], "scenario")
        validate_scenario(scenario)
        for source_id in cp["source_refs"] + scenario.payload["source_refs"]:
            bundle.get(source_id, "source")
        for assertion in scenario.payload["assertions"]:
            for source_id in assertion["source_refs"]:
                bundle.get(source_id, "source")

        link = bundle.get(p["link_ref"], "horizon_link")
        lp = link.payload
        require_fields(lp, ("plugin_id", "package_ref", "context_ref", "domain_ref", "source_view_ref", "target_view_ref", "claim_refs", "observable_alignment"))
        if lp["plugin_id"] != PLUGIN_ID or any(lp[name] != p[name] for name in ("context_ref", "source_view_ref", "target_view_ref")):
            raise ValidationError("link_mismatch", "Request and link select different models/context")
        if lp["observable_alignment"] != {"position": "same_z_at_T0", "impact_time": "same_first_surface_crossing"}:
            raise ValidationError("observable_mismatch", "Unsupported observable alignment")
        package = bundle.get(lp["package_ref"], "theory_package")
        if package.payload != package_payload():
            raise ValidationError("package_mismatch", "Package content differs from the implemented semantics/version")
        domain = bundle.get(lp["domain_ref"], "domain")
        if domain.payload != {"context_ref": context.id, "altitude": {"lower": "0", "upper_parameter": "H"},
                              "time_window": "common_preimpact_including_T0", "parameter_predicates": ["H>0", "R>0", "g0>0"]}:
            raise ValidationError("domain_mismatch", "Unsupported comparison domain")
        views = []
        interpretation = None
        for name, law in (("source_view_ref", "spherical_gravity_particle"), ("target_view_ref", "constant_gravity_particle")):
            view = bundle.get(p[name], "model_view")
            vp = view.payload
            require_fields(vp, ("scenario_ref", "context_ref", "package_ref", "horizon_ref", "law_id", "interpretation", "variables", "mathematical_problem"))
            if vp["scenario_ref"] != scenario.id or vp["context_ref"] != context.id or vp["package_ref"] != package.id:
                raise ValidationError("context_mismatch", "Model view does not use the selected scenario/context/package")
            mapping = vp["interpretation"]
            require_fields(mapping, ("particle_entity_id", "source_entity_id"))
            entity_ids = {entity["id"] for entity in scenario.payload["entities"]}
            for key, value in mapping.items():
                if require_text(value, f"$.interpretation.{key}") not in entity_ids:
                    raise ValidationError("unknown_entity", "Model interpretation selects an undeclared scenario entity")
            if len(set(mapping.values())) != 2 or (interpretation is not None and mapping != interpretation):
                raise ValidationError("interpretation_mismatch", "Compared models must map the same particle and distinct gravity source")
            interpretation = mapping
            if type(vp["variables"]) is not dict:
                raise ValidationError("invalid_variables", "Variables must be a map of scalar types")
            require_fields(vp["mathematical_problem"], ("equations", "initial_conditions", "parameter_bindings", "event"))
            if type(vp["mathematical_problem"]["equations"]) is not list:
                raise ValidationError("invalid_equations", "Equations must be a list")
            variables = {key: ScalarType.from_dict(value) for key, value in vp["variables"].items()}
            for expression in vp["mathematical_problem"]["equations"]:
                if infer(expression, variables) is not None:
                    raise ValidationError("invalid_equation", "ODE entries must be equations")
            if vp["variables"] != variable_types() or vp["law_id"] != law or vp["mathematical_problem"] != law_templates()[law]:
                raise ValidationError("law_mismatch", "ODE, initial conditions or event differ from the selected law template")
            horizon = bundle.get(vp["horizon_ref"], "horizon")
            if horizon.payload != {"context_ref": context.id, "domain_ref": domain.id, "package_ref": package.id,
                                  "law_id": law, "retained_state": ["z", "v"]}:
                raise ValidationError("horizon_mismatch", "Horizon does not match the model")
            views.append(view)

        if type(lp["claim_refs"]) is not list or len(lp["claim_refs"]) != len(THEOREMS):
            raise ValidationError("missing_claim", "Link requires all four analytic dependency claims")
        claims = {}
        for claim_id in lp["claim_refs"]:
            claim = bundle.get(claim_id, "claim")
            c = claim.payload
            require_fields(c, ("theorem_id", "checker_id", "statement_id", "package_ref", "context_ref", "domain_ref", "source_view_ref", "target_view_ref", "premise_refs", "binding"))
            if c["theorem_id"] not in THEOREMS or c["theorem_id"] in claims:
                raise ValidationError("claim_mismatch", "Duplicate or unsupported dependency theorem")
            template = theorem_templates()[c["theorem_id"]]
            if c["checker_id"] != template["checker_id"] or c["statement_id"] != template["statement_id"]:
                raise ValidationError("claim_mismatch", "Claim changes the selected theorem or checker")
            if any(c[name] != lp[name] for name in ("package_ref", "context_ref", "domain_ref", "source_view_ref", "target_view_ref")):
                raise ValidationError("claim_scope_mismatch", "Claim scope differs from the link")
            if c["binding"] != {"H": "context.parameters.H", "R": "context.parameters.R", "g0": "context.parameters.g0"}:
                raise ValidationError("claim_binding_mismatch", "Unsupported theorem parameter binding")
            claims[c["theorem_id"]] = claim
        for theorem, claim in claims.items():
            expected = sorted(claims[key].id for key in theorem_templates()[theorem]["premises"])
            if sorted(claim.payload["premise_refs"]) != expected:
                raise ValidationError("claim_dependency_mismatch", "Theorem dependency was removed or changed")

        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, observables, OBSERVABLE_UNITS)
        return {"request": request, "context": context, "scenario": scenario, "link": link, "package": package,
                "domain": domain, "source": views[0], "target": views[1], "claims": claims, "acceptance": acceptance}

    def obligations(self, bundle):
        objects = self.validate(bundle)
        required = {name for observable in objects["request"].payload["observables"] for name in OBSERVABLE_CLAIMS[observable]}
        return {"request_ref": objects["request"].ref.to_dict(),
                "observables": objects["request"].payload["observables"],
                "claim_refs": [objects["claims"][name].ref.to_dict() for name in THEOREMS if name in required]}

    def instantiate_and_check(self, bundle, checkers, precision=60):
        if type(precision) is not int or not 20 <= precision <= 500:
            raise ValidationError("invalid_precision", "Use 20..500 decimal digits")
        objects = self.validate(bundle)
        context, link, acceptance = (objects[key] for key in ("context", "link", "acceptance"))
        results = {"model_consistency": CheckResult.passed(method="scalar_types_and_pinned_scope", scope_ref=context.id),
                   "law_instantiation": CheckResult.passed(method="versioned_law_template_instantiation", package_digest=objects["package"].digest)}
        plan = self.obligations(bundle)
        claim_ids = [ref["id"] for ref in plan["claim_refs"]]
        claim_results, theorem_summary, certificates = check_claims(bundle, claim_ids, checkers)
        results["derivation"] = CheckResult(theorem_summary.execution_state, theorem_summary.verdict,
                                              {"claims": {key: value.to_dict() for key, value in sorted(claim_results.items())}})
        results["horizon_link"] = CheckResult(theorem_summary.execution_state, theorem_summary.verdict,
                                                {"link_ref": link.id, "scope_ref": context.id,
                                                 "reason": "dependency_theorems_checked" if theorem_summary.verdict == "pass" else "dependency_theorems_not_discharged"})
        try:
            parameters = exact_parameters(context)
        except MissingParameter as error:
            for name in (("numeric_enclosure", "error_budget", "error_budget_given_dependency_claims")
                         if acceptance.payload["error_limits"] else ("numeric_enclosure",)):
                results[name] = CheckResult.pending("missing_exact_parameter", parameter=error.path)
            return {"dimensions": results, "enclosures": {}, "contracts": [], "theorem_certificates": certificates,
                    "obligation_plan": plan}

        numeric = calculate_bounds(parameters["H"], parameters["R"], parameters["g0"], precision)
        results["numeric_enclosure"] = CheckResult.passed(method="exact_rationals_and_integer_square_enclosure",
                                                            sqrt_certificate=numeric["sqrt_certificate"], precision=precision)
        contracts = []
        for name in objects["request"].payload["observables"]:
            interval = numeric["error_intervals"][name]
            unit = OBSERVABLE_UNITS[name]
            contracts.append(ErrorContract(objects["source"].ref, objects["target"].ref, context.ref, objects["domain"].ref,
                                            {"acceleration": "radial_acceleration_on_closed_altitude_interval",
                                             "position": "radial_position_at_T0", "impact_time": "first_surface_crossing_time"}[name],
                                            unit, "absolute_difference", interval.upper,
                                            tuple(objects["claims"][key].ref for key in OBSERVABLE_CLAIMS[name]),
                                            tuple(item["certificate_digest"] for item in certificates),
                                            contribution_ids=(link.digest + ":" + name,)).to_dict())
        results.update(assess_budgets({name: numeric["error_intervals"][name] for name in objects["request"].payload["observables"]},
                                     acceptance, OBSERVABLE_UNITS, theorem_summary, precision))
        return {"dimensions": results, "enclosures": numeric["enclosures"], "contracts": contracts,
                "theorem_certificates": certificates, "obligation_plan": plan}
