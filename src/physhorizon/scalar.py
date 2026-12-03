"""Theory-independent polynomial views, domain restriction and observable propagation."""

from fractions import Fraction

from .acceptance import assess_budgets, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields, require_text
from .composition import _certificate, validate_evidence_closure
from .contracts import ErrorContract, SensitivityContract, push_forward
from .domains import ClosedIntervalDomain, restrict_contract
from .errors import ValidationError
from .intervals import Interval
from .ir import Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, absolute_range, audit, literal, range_proof
from .plugins import Capability, check_claims
from .polynomial import add, enclosure, magnitude, polynomial, scale
from .quantities import unit_dimension

DIALECT = "physhorizon.scalar_polynomial/0.1"
PLUGIN_ID = "scalar.polynomial_pipeline"
CHECKER_ID = "lean4.scalar_polynomial"
STATEMENT_ID = "polynomial_domain_observable_pipeline.v1"


def package_payload():
    return {"package_id": "core.scalar_polynomial", "version": "0.1.0", "compatible_ir_versions": ["0.1"],
            "coefficient_order": "ascending", "max_degree": 8, "max_observable_degree": 2,
            "rules": ["exact_polynomial_identity", "closed_interval_restriction", "quadratic_lipschitz"],
            "statement_id": STATEMENT_ID}


def _interval(payload):
    require_fields(payload, ("lower", "upper"))
    from .intervals import rational
    return Interval(rational(payload["lower"]), rational(payload["upper"]))


class ScalarPolynomialLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("law_instance_check", "conditional_error_contract", "validated_enclosure", "domain_restriction", "lipschitz_propagation"),
            ("python_runtime", "exact_polynomial_algebra", "si_quantity_checker"))

    def validate(self, bundle):
        request = bundle.resolve(bundle.request_ref)
        p = request.payload
        require_fields(p, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        if request.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or p["observables"] != ["value"]:
            raise ValidationError("unsupported_request", "Scalar polynomial requests compare one value observable")
        context = bundle.get(p["context_ref"], "model_context")
        require_fields(context.payload, ("scenario_ref", "source_refs", "assumptions", "coordinate", "input_unit", "output_unit"))
        cp = context.payload
        if type(cp["source_refs"]) is not list or any(type(key) is not str for key in cp["source_refs"]):
            raise ValidationError("invalid_context", "Context source_refs must be source IDs")
        scenario = bundle.get(cp["scenario_ref"], "scenario")
        require_fields(scenario.payload, ("source_refs", "description", "parameter_slots"))
        require_text(scenario.payload["description"], "$.description")
        if (type(scenario.payload["parameter_slots"]) is not dict or type(cp["assumptions"]) is not list
                or any(type(item) is not str for item in cp["assumptions"])
                or type(scenario.payload["source_refs"]) is not list):
            raise ValidationError("invalid_context", "Declare parameter slots and explicit assumptions")
        for identity in cp["source_refs"] + scenario.payload["source_refs"]:
            bundle.get(identity, "source")
        require_text(cp["coordinate"], "$.coordinate")
        input_dim, output_dim = unit_dimension(cp["input_unit"]), unit_dimension(cp["output_unit"])
        views = []
        for key in ("source_view_ref", "target_view_ref"):
            view = bundle.get(p[key], "model_view")
            vp = view.payload
            require_fields(vp, ("context_ref", "law_id", "coefficients", "coefficient_units"))
            coefficients = polynomial(vp["coefficients"])
            if vp["context_ref"] != context.id or vp["law_id"] != "polynomial_map" or view.dialect != DIALECT:
                raise ValidationError("law_mismatch", "Declare a polynomial map in the shared context")
            if type(vp["coefficient_units"]) is not list or len(vp["coefficient_units"]) != len(vp["coefficients"]):
                raise ValidationError("unit_mismatch", "Each coefficient requires an explicit SI unit")
            for i, unit in enumerate(vp["coefficient_units"]):
                if unit_dimension(unit) != tuple(y - i*x for x, y in zip(input_dim, output_dim)):
                    raise ValidationError("dimension_mismatch", "Polynomial coefficient dimensions do not match input/output")
            views.append((view, coefficients))
        link = bundle.get(p["link_ref"], "horizon_link")
        lp = link.payload
        require_fields(lp, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "package_ref",
                            "proof_domain_ref", "domain_ref", "observable_ref", "claim_ref"))
        if lp["plugin_id"] != PLUGIN_ID or any(lp[key] != p[key] for key in ("context_ref", "source_view_ref", "target_view_ref")):
            raise ValidationError("link_mismatch", "Link changes the selected models or context")
        package = bundle.get(lp["package_ref"], "theory_package")
        if package.dialect != DIALECT or package.payload != package_payload():
            raise ValidationError("package_mismatch", "Polynomial semantics/version differs")
        domains = []
        for key in ("proof_domain_ref", "domain_ref"):
            artifact = bundle.get(lp[key], "domain")
            dp = artifact.payload
            require_fields(dp, ("context_ref", "coordinate", "unit", "interval"))
            if dp["context_ref"] != context.id or dp["coordinate"] != cp["coordinate"] or dp["unit"] != cp["input_unit"]:
                raise ValidationError("domain_mismatch", "Domain coordinate, context and unit must match")
            domains.append((artifact, _interval(dp["interval"])))
        proof_domain, requested = domains[0][1], domains[1][1]
        domain_parent = ClosedIntervalDomain.from_artifact(bundle, domains[0][0])
        domain_child = ClosedIntervalDomain.from_artifact(bundle, domains[1][0])
        if not domain_parent.contains(domain_child):
            raise ValidationError("domain_not_covered", "The requested domain must be contained in the proof domain")
        observable = bundle.get(lp["observable_ref"], "observable")
        op = observable.payload
        require_fields(op, ("context_ref", "input_unit", "output_unit", "coefficients", "coefficient_units"))
        coefficients = polynomial(op["coefficients"])
        if op["context_ref"] != context.id or op["input_unit"] != cp["output_unit"] or len(coefficients) > 3:
            raise ValidationError("observable_mismatch", "Observable must be a shared affine/quadratic map")
        observable_dim = unit_dimension(op["output_unit"])
        if type(op["coefficient_units"]) is not list or len(op["coefficient_units"]) != len(op["coefficients"]):
            raise ValidationError("unit_mismatch", "Every observable coefficient requires a unit")
        for i, unit in enumerate(op["coefficient_units"]):
            if unit_dimension(unit) != tuple(y - i*x for x, y in zip(output_dim, observable_dim)):
                raise ValidationError("dimension_mismatch", "Observable coefficient has the wrong dimensions")
        claim = bundle.get(lp["claim_ref"], "claim")
        expected = {key: value for key, value in lp.items() if key not in ("plugin_id", "claim_ref")}
        expected.update(theorem_id="polynomial_pipeline", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[])
        if claim.dialect != DIALECT or claim.payload != expected:
            raise ValidationError("claim_mismatch", "Polynomial theorem binding differs")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, ["value"], {"value": op["output_unit"]})
        return dict(request=request, context=context, scenario=scenario, source=views[0][0], target=views[1][0],
                    f=views[0][1], g=views[1][1], link=link, package=package, proof_domain=domains[0][0],
                    domain=domains[1][0], D=proof_domain, requested=requested, observable=observable, q=coefficients,
                    claim=claim, acceptance=acceptance)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle)
        numeric = calculate(o)
        claims, checked, certificates = check_claims(bundle, [o["claim"].id], checkers)
        dimensions = {"model_consistency": CheckResult.passed(method="typed_polynomial_and_domain_inclusion"),
                      "law_instantiation": CheckResult.passed(method="versioned_polynomial_maps"),
                      "derivation": checked, "horizon_link": checked,
                      "numeric_enclosure": CheckResult.passed(method="exact_horner_intervals", precision=precision)}
        contribution = o["link"].digest + ":value"
        state_contract = ErrorContract(o["source"].ref, o["target"].ref, o["context"].ref, o["proof_domain"].ref,
            "state", o["context"].payload["output_unit"], "absolute_difference", numeric["state_bound"],
            (o["claim"].ref,), tuple(item["certificate_digest"] for item in certificates), contribution_ids=(contribution,))
        state_contract = restrict_contract(state_contract, ClosedIntervalDomain.from_artifact(bundle, o["proof_domain"]),
            ClosedIntervalDomain.from_artifact(bundle, o["domain"]), o["claim"].ref, state_contract.evidence_refs)
        sensitivity = SensitivityContract(o["source"].ref, o["target"].ref, o["source"].ref, o["target"].ref,
            o["context"].ref, o["domain"].ref, o["claim"].ref, "state", "observable:" + o["observable"].digest,
            state_contract.unit, o["observable"].payload["output_unit"], numeric["L"], (o["claim"].ref,), state_contract.evidence_refs)
        contract = push_forward(state_contract, sensitivity)
        root = _certificate("polynomial_pipeline", {"request_ref": o["request"].ref.to_dict(), "contract": contract.to_dict(),
            "proof_domain_ref": o["proof_domain"].ref.to_dict(), "domain_ref": o["domain"].ref.to_dict(),
            "observable_ref": o["observable"].ref.to_dict(), "lipschitz": str(numeric["L"]), "lipschitz_unit": sensitivity.constant_unit,
            "state_bound": str(numeric["state_bound"])}, checked,
            [bundle.get(key).ref.to_dict() for key in bundle.closure(o["request"].id)], contract.evidence_refs,
            self.capability.to_dict())
        from dataclasses import replace
        published = replace(contract, evidence_refs=contract.evidence_refs + (root["certificate_digest"],))
        dimensions.update(assess_budgets({"value": Interval(Fraction(0), contract.upper_bound)}, o["acceptance"],
                                       {"value": contract.unit}, checked, precision))
        return {"dimensions": dimensions, "contracts": [published.to_dict()], "theorem_certificates": certificates,
                "composition_certificates": [root],
                "evidence_closure": validate_evidence_closure(certificates + [root], [root["certificate_digest"]]),
                "enclosures": {"state_error_bound": Interval.point(numeric["state_bound"]).to_dict(o["context"].payload["output_unit"], precision),
                               "value_error_bound": Interval.point(numeric["output_bound"]).to_dict(contract.unit, precision)},
                "obligation_plan": {"request_ref": o["request"].ref.to_dict(), "observables": ["value"],
                                    "claim_refs": [o["claim"].ref.to_dict()],
                                    "rules": ["polynomial_identity", "interval_bound", "domain_restriction", "lipschitz_propagation"]}}


def calculate(o):
    difference = add(o["f"], scale(o["g"], Fraction(-1)))
    error = enclosure(difference, o["D"])
    frange, grange = enclosure(o["f"], o["D"]), enclosure(o["g"], o["D"])
    M = max(magnitude(frange), magnitude(grange))
    q = o["q"] + (Fraction(0),) * (3 - len(o["q"]))
    L = abs(q[1]) + 2*abs(q[2])*M
    return {"difference": difference, "error_range": error, "frange": frange, "grange": grange,
            "M": M, "L": L, "state_bound": magnitude(error), "output_bound": L*magnitude(error)}


class LeanScalarPolynomialChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        from . import lean_scalar
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__),
            "encoder": _file_digest(lean_scalar.__file__),
            "environment": self.backend.status()}), (DIALECT,), ("formal_proof",),
            ("lean_kernel", "exact_polynomial_decoder", "si_quantity_checker"))

    def check(self, claim, bundle, premise_results):
        o = ScalarPolynomialLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != o["claim"].ref or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected polynomial claim/premises")
        n = calculate(o)
        d, r = o["D"], o["requested"]
        lo, hi, a, b = (literal(value) for value in (d.lower, d.upper, r.lower, r.upper))
        source = HEADER + f"abbrev DOMAIN_LO : ℝ := {lo}\nabbrev DOMAIN_HI : ℝ := {hi}\n"
        for name, values in (("f", o["f"]), ("g", o["g"]), ("difference", n["difference"])):
            code, _ = range_proof(name, values, d)
            source += code
        source += absolute_range("difference", n["error_range"], n["state_bound"])
        source += f'''theorem identity (x : ℝ) : f x - g x = difference x := by
  simp only [f, g, difference]; ring
theorem stateBound (x : ℝ) (hx : {lo} ≤ x ∧ x ≤ {hi}) : |f x - g x| ≤ {literal(n['state_bound'])} := by
  rw [identity]; exact errorBound x hx
theorem restricted (x : ℝ) (hx : {a} ≤ x ∧ x ≤ {b}) : |f x - g x| ≤ {literal(n['state_bound'])} :=
  restrict_bound (fun y hy hz => stateBound y ⟨hy,hz⟩) (by norm_num) (by norm_num) x hx.1 hx.2
'''
        M, L, e = literal(n["M"]), literal(n["L"]), literal(n["output_bound"])
        q = o["q"] + (Fraction(0),) * (3 - len(o["q"]))
        c, u, v = (literal(value) for value in q)
        source += f"def q (x : ℝ) : ℝ := {c} + {u} * x + {v} * x^2\n"
        for name, interval in (("f", n["frange"]), ("g", n["grange"])):
            source += absolute_range(name, interval, n["M"], theorem=name + "Magnitude")
        source += f'''theorem outputBound (x : ℝ) (hx : {a} ≤ x ∧ x ≤ {b}) : |q (f x) - q (g x)| ≤ {e} := by
  have hd : {lo} ≤ x ∧ x ≤ {hi} := ⟨(show {lo} ≤ {a} by norm_num).trans hx.1,
    hx.2.trans (show {b} ≤ {hi} by norm_num)⟩
  have hq := quadratic_lipschitz {c} {u} {v} (f x) (g x) {M} (fMagnitude x hd) (gMagnitude x hd)
  have hL : |{u}| + 2 * |{v}| * {M} = {L} := by norm_num
  rw [hL] at hq
  calc
    |q (f x) - q (g x)| ≤ {L} * |f x - g x| := by simpa only [q] using hq
    _ ≤ {L} * {literal(n['state_bound'])} := mul_le_mul_of_nonneg_left (restricted x hx) (by norm_num)
    _ = {e} := by norm_num
'''
        expected = f'''({lo} ≤ {a} ∧ {a} ≤ {b} ∧ {b} ≤ {hi}) ∧
  (∀ x : ℝ, {lo} ≤ x → x ≤ {hi} → |f x - g x| ≤ {literal(n['state_bound'])}) ∧
  (∀ x : ℝ, {a} ≤ x → x ≤ {b} → |q (f x) - q (g x)| ≤ {e})'''
        proof = "⟨by norm_num, fun x hx hy => stateBound x ⟨hx,hy⟩, fun x hx hy => outputBound x ⟨hx,hy⟩⟩"
        return self.backend.check_source(audit(source, expected, proof, claim.digest), claim.digest)
