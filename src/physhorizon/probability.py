"""Exact finite probability spaces and union-bound error paths.

Probabilities are part of the declared model, not empirical confidence inferred
from unprovided data. Every leaf event is recomputed from pinned outcome tables.
"""

from fractions import Fraction

from .acceptance import assess_budgets, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields, require_text
from .composition import _certificate, validate_evidence_closure
from .errors import ValidationError
from .intervals import Interval, rational
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .plugins import Capability, check_claims
from .quantities import unit_dimension

DIALECT = "physhorizon.finite_probability/0.1"
PLUGIN_ID = "probability.finite_error_path"
CHECKER_ID = "lean4.finite_probability"


def package_payload():
    return {"package_id": "core.finite_probability", "version": "0.1.0", "compatible_ir_versions": ["0.1"],
            "semantics": "one_explicit_finite_probability_space", "combination": "failure_event_union_bound",
            "independence": "not_required", "statement_id": "finite_probability_path_guarantee.v1"}


class FiniteProbabilityLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("law_instance_check", "validated_enclosure", "probabilistic_error_contract", "union_bound"),
            ("python_runtime", "exact_outcome_tables", "declared_probability_space"))

    def validate(self, bundle):
        request = bundle.resolve(bundle.request_ref)
        p = request.payload
        require_fields(p, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        if request.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or p["observables"] != ["failure_probability"]:
            raise ValidationError("unsupported_request", "Finite probability paths report failure probability")
        context = bundle.get(p["context_ref"], "model_context")
        cp = context.payload
        require_fields(cp, ("scenario_ref", "source_refs", "assumptions"))
        if cp["assumptions"] != ["declared_finite_distribution", "shared_outcome_coupling"]:
            raise ValidationError("context_mismatch", "Declare finite distribution and shared outcome coupling")
        scenario = bundle.get(cp["scenario_ref"], "scenario")
        require_fields(scenario.payload, ("source_refs", "description", "parameter_slots"))
        for identity in cp["source_refs"] + scenario.payload["source_refs"]:
            bundle.get(identity, "source")
        link = bundle.get(p["link_ref"], "horizon_link")
        lp = link.payload
        require_fields(lp, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "package_ref", "space_ref", "view_refs", "edges", "claim_ref"), ("postprocess",))
        if lp["plugin_id"] != PLUGIN_ID or any(lp[key] != p[key] for key in ("context_ref", "source_view_ref", "target_view_ref")):
            raise ValidationError("link_mismatch", "Probability link changes path endpoints")
        package = bundle.get(lp["package_ref"], "theory_package")
        if package.payload != package_payload():
            raise ValidationError("package_mismatch", "Probability package differs")
        space = bundle.get(lp["space_ref"], "probability_space")
        require_fields(space.payload, ("context_ref", "probabilities", "semantics"))
        raw = space.payload["probabilities"]
        if (space.payload["context_ref"] != context.id or space.payload["semantics"] != "exact_model_probabilities"
                or type(raw) is not dict or not 1 <= len(raw) <= 64):
            raise ValidationError("probability_space_mismatch", "Declare 1..64 exact model outcomes in the shared context")
        weights = {require_text(key, "$.outcome"): rational(value) for key, value in raw.items()}
        if any(value < 0 for value in weights.values()) or sum(weights.values(), Fraction(0)) != 1:
            raise ValidationError("invalid_probability", "Probabilities must be nonnegative and sum exactly to one")
        refs, edges = lp["view_refs"], lp["edges"]
        if (type(refs) is not list or not 3 <= len(refs) <= 16 or any(type(key) is not str for key in refs)
                or len(set(refs)) != len(refs) or refs[0] != p["source_view_ref"] or refs[-1] != p["target_view_ref"]
                or type(edges) is not list or len(edges) != len(refs)-1):
            raise ValidationError("invalid_chain", "Declare 2..15 ordered probability edges")
        views, unit = [], None
        for identity in refs:
            view = bundle.get(identity, "model_view")
            vp = view.payload
            require_fields(vp, ("context_ref", "space_ref", "unit", "values"))
            if (vp["context_ref"] != context.id or vp["space_ref"] != space.id or type(vp["values"]) is not dict
                    or set(vp["values"]) != set(weights)):
                raise ValidationError("probability_space_mismatch", "All views must share the exact space/outcome coupling")
            unit_dimension(vp["unit"])
            if unit is not None and unit != vp["unit"]:
                raise ValidationError("unit_mismatch", "Probability path observations must share a unit")
            unit = vp["unit"]
            views.append((view, {key: rational(value) for key, value in vp["values"].items()}))
        contributions = set()
        for edge in edges:
            require_fields(edge, ("upper_bound", "failure_limit", "contribution_id"))
            if rational(edge["upper_bound"]) < 0 or not 0 <= rational(edge["failure_limit"]) <= 1:
                raise ValidationError("invalid_probability_contract", "Nonnegative error and probability in [0,1] required")
            identity = require_text(edge["contribution_id"], "$.contribution_id")
            if identity in contributions:
                raise ValidationError("duplicate_contribution", "Do not count a probability edge twice")
            contributions.add(identity)
        postprocess=lp.get("postprocess")
        if postprocess is not None:
            require_fields(postprocess,("slope","offset","input_unit","output_unit"))
            rational(postprocess["slope"]);rational(postprocess["offset"])
            if postprocess["input_unit"]!=unit:
                raise ValidationError("unit_mismatch","Probability postprocessing input differs")
            unit_dimension(postprocess["output_unit"])
        claim = bundle.get(lp["claim_ref"], "claim")
        expected = {key: value for key, value in lp.items() if key not in ("plugin_id", "claim_ref")}
        expected.update(theorem_id="finite_error_path", checker_id=CHECKER_ID, statement_id=package_payload()["statement_id"], premise_refs=[])
        if claim.payload != expected:
            raise ValidationError("claim_mismatch", "Probability theorem binding differs")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, ["failure_probability"], {"failure_probability": "1"})
        return dict(request=request, context=context, link=link, package=package, space=space, weights=weights, views=views,
                    edges=edges, claim=claim, acceptance=acceptance, unit=unit,postprocess=postprocess)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle)
        n = calculate(o)
        _, checked, certificates = check_claims(bundle, [o["claim"].id], checkers)
        dimensions = {"model_consistency": CheckResult.passed(method="shared_exact_finite_probability_space"),
                      "law_instantiation": CheckResult.passed(method="finite_distribution_and_union_rule"),
                      "derivation": checked, "horizon_link": checked,
                      "numeric_enclosure": CheckResult.passed(method="exact_failure_event_enumeration", precision=precision)}
        root = _certificate("finite_probability_composition", {"request_ref": o["request"].ref.to_dict(),
            "space_ref": o["space"].ref.to_dict(), "error_bound": str(n["error"]), "failure_bound": str(n["failure_bound"]),
            "actual_failure_probability": str(n["actual_failure"]), "leaf_failures": [str(value) for value in n["leaf_failures"]]},
            checked, [bundle.get(key).ref.to_dict() for key in bundle.closure(o["request"].id)],
            [item["certificate_digest"] for item in certificates], self.capability.to_dict())
        # Model-exact probability is available; unlike a bound alone it can certify rejection.
        dimensions.update(assess_budgets({"failure_probability": Interval.point(n["actual_failure"])}, o["acceptance"],
                                       {"failure_probability": "1"}, checked, precision))
        return {"dimensions": dimensions, "contracts": [], "theorem_certificates": certificates,
                "probabilistic_contracts": [{"space_ref": o["space"].ref.to_dict(), "source": o["views"][0][0].ref.to_dict(),
                    "target": o["views"][-1][0].ref.to_dict(), "context": o["context"].ref.to_dict(),
                    "guarantee_kind": "failure_probability_bound", "error_bound": str(n["error"]), "unit": n["unit"],
                    "postprocess":o["postprocess"],
                    "failure_probability_bound": str(n["failure_bound"]), "actual_failure_probability": str(n["actual_failure"]),
                    "contribution_ids": sorted(edge["contribution_id"] for edge in o["edges"]),
                    "evidence_refs": [root["certificate_digest"]]}],
                "composition_certificates": [root], "evidence_closure": validate_evidence_closure(certificates + [root], [root["certificate_digest"]]),
                "enclosures": {"failure_probability": Interval.point(n["actual_failure"]).to_dict("1", precision),
                               "union_failure_bound": Interval.point(n["failure_bound"]).to_dict("1", precision)},
                "obligation_plan": {"request_ref": o["request"].ref.to_dict(), "observables": ["failure_probability"],
                                    "claim_refs": [o["claim"].ref.to_dict()], "rules": ["shared_probability_space", "leaf_event_bounds", "union_bound"]}}


def calculate(o):
    error = sum((rational(edge["upper_bound"]) for edge in o["edges"]), Fraction(0))
    limits = [rational(edge["failure_limit"]) for edge in o["edges"]]
    leaf_failures = [sum((weight for key, weight in o["weights"].items()
        if abs(a[1][key] - b[1][key]) > rational(edge["upper_bound"])), Fraction(0))
        for a, b, edge in zip(o["views"], o["views"][1:], o["edges"])]
    raw_error=error;source,target=o["views"][0][1],o["views"][-1][1];unit=o["unit"]
    if o["postprocess"] is not None:
        t=o["postprocess"];slope,offset=rational(t["slope"]),rational(t["offset"])
        source={k:slope*v+offset for k,v in source.items()};target={k:slope*v+offset for k,v in target.items()}
        error=abs(slope)*error;unit=t["output_unit"]
    actual = sum((weight for key, weight in o["weights"].items() if abs(source[key]-target[key]) > error), Fraction(0))
    return {"error": error, "leaf_failures": leaf_failures, "limits": limits,
            "failure_bound": min(Fraction(1), sum(limits, Fraction(0))), "actual_failure": actual,
            "raw_error":raw_error,"endpoint_source":source,"endpoint_target":target,"unit":unit,
            "leaves_valid": all(failure <= limit for failure, limit in zip(leaf_failures, limits))}


class LeanFiniteProbabilityChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__), "environment": self.backend.status()}),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "finite_exact_probability_semantics"))

    def check(self, claim, bundle, premise_results):
        o = FiniteProbabilityLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != o["claim"].ref or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected probability claim/premises")
        n = calculate(o)
        source = HEADER
        propositions = []
        for weight in o["weights"].values():
            propositions.append(f"(0 : ℝ) ≤ {literal(weight)}")
        probabilities = " + ".join(literal(weight) for key, weight in sorted(o["weights"].items()))
        propositions.append(f"({probabilities}) = 1")
        def probability_event(a, b, bound):
            return " + ".join(f"(if |{literal(a[key])} - {literal(b[key])}| > {literal(bound)} then {literal(weight)} else 0)"
                              for key, weight in sorted(o["weights"].items()))
        for (a, b, edge, failure, limit) in zip(o["views"], o["views"][1:], o["edges"], n["leaf_failures"], n["limits"]):
            event = probability_event(a[1], b[1], rational(edge["upper_bound"]))
            propositions.append(f"({event}) = {literal(failure)}")
            propositions.append(f"({event}) ≤ {literal(limit)}")
        endpoint = probability_event(n["endpoint_source"],n["endpoint_target"], n["error"])
        propositions.append(f"({endpoint}) = {literal(n['actual_failure'])}")
        propositions.append(f"({endpoint}) ≤ {literal(n['failure_bound'])}")
        expected = " ∧\n ".join("(" + value + ")" for value in propositions)
        proof="by norm_num [Expected]"
        if o["postprocess"] is not None:
            slope,offset=(literal(rational(o["postprocess"][k]))for k in ("slope","offset"))
            gain=literal(abs(rational(o["postprocess"]["slope"])));e=literal(n["raw_error"])
            for name,values in (("pf",o["views"][0][1]),("pg",o["views"][-1][1])):
                table=" ".join(f"if i = {i} then {literal(values[key])} else"for i,key in enumerate(sorted(o["weights"])))+" 0"
                source+=f"def {name} (i : Nat) : ℝ := {table}\n"
            source+=f"def post (x : ℝ) := {slope}*x+{offset}\ndef bad : Set Nat := {{i | {e} < dist (pf i) (pg i)}}\n"
            source+=f"theorem postBound : ∀ i, i ∉ bad → dist (post (pf i)) (post (pg i)) ≤ {literal(n['error'])} := by\n  have h : ∀ i, i ∉ bad ∪ (∅ : Set Nat) → dist (post (pf i)) (post (pg i)) ≤ {gain}*{e}+0 := by\n    apply PhysHorizon.Approximation.probabilistic_transport (q := post) (r := post)\n    · intro i hi; exact le_of_not_gt hi\n    · norm_num\n    · intro a b\n      have he : ({slope}*a+{offset})-({slope}*b+{offset}) = {slope}*(a-b) := by ring\n      simp only [post,Real.dist_eq,he,abs_mul]\n      norm_num\n    · intro i _; simp\n  intro i hi\n  convert h i (by simpa using hi) using 1 <;> norm_num\n"
            expected=f"({expected}) ∧ (∀ i, i ∉ bad → dist (post (pf i)) (post (pg i)) ≤ {literal(n['error'])})"
            proof="by constructor; norm_num; exact postBound"
        return self.backend.check_source(audit(source, expected, proof, claim.digest), claim.digest)
