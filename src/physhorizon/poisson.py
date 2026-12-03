"""Dimensionless 1D Poisson with explicit external-candidate reconstruction.

Two independent adapters produce rational polynomials: Galerkin bubble FEM and
Bernstein control values. The checker validates the continuous problem and actual
reconstruction rather than trusting the producer label or its success flag.
"""

from fractions import Fraction

from .acceptance import assess_budgets, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import _certificate, validate_evidence_closure
from .contracts import ErrorContract
from .errors import ValidationError
from .intervals import Interval, rational
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, absolute_range, audit, derivative_proof, literal, range_proof
from .plugins import Capability, check_claims
from .polynomial import add, derivative, enclosure, evaluate, magnitude, mul, polynomial, scale

DIALECT = "physhorizon.poisson1d/0.1"
PLUGIN_ID = "pde.poisson1d.polynomial_candidate"
CHECKER_ID = "lean4.poisson1d"
STATEMENT_ID = "poisson_dirichlet_unique_solution_candidate_bounds.v1"


def package_payload():
    return {"package_id": "pde.poisson1d", "version": "0.1.0", "compatible_ir_versions": ["0.1"],
            "problem": "-u''=f on [0,1]; prescribed Dirichlet endpoints", "space": "classical_C2_dimensionless",
            "candidate": "exact_polynomial_reconstruction", "statement_id": STATEMENT_ID}


def solve_exact(forcing, left, right):
    second = [Fraction(0), Fraction(0)] + [-value / ((i+1)*(i+2)) for i, value in enumerate(forcing)]
    second[0] = left
    second[1] = right - left - sum(second[2:], Fraction(0))
    return tuple(second)


def integral(coefficients):
    return sum((value / (i+1) for i, value in enumerate(coefficients)), Fraction(0))


def fem_bubble(forcing):
    """One quadratic H1_0 bubble, exact stiffness and load integrals."""
    bubble = (Fraction(0), Fraction(1), Fraction(-1))
    db = derivative(bubble)
    stiffness = integral(mul(db, db))
    load = integral(mul(forcing, bubble))
    return {"representation": "power_polynomial", "coefficients": [str(value) for value in scale(bubble, load/stiffness)],
            "producer": {"adapter_id": "fem.quadratic_bubble", "version": "0.1.0", "stiffness": str(stiffness), "load": str(load)}}


def bernstein_candidate(control_values):
    """A separate polynomial surrogate representation, not a claim of NN training."""
    from math import comb
    controls = tuple(rational(value) for value in control_values)
    degree = len(controls) - 1
    if not 1 <= degree <= 8:
        raise ValidationError("invalid_candidate", "Bernstein degree must be 1..8")
    coefficients = (Fraction(0),)
    for i, value in enumerate(controls):
        basis = (Fraction(1),)
        for _ in range(degree - i):
            basis = mul(basis, (Fraction(1), Fraction(-1)))
        coefficients = add(coefficients, (Fraction(0),) * i + scale(basis, value * comb(degree, i)))
    return {"representation": "power_polynomial", "coefficients": [str(value) for value in coefficients],
            "producer": {"adapter_id": "surrogate.bernstein", "version": "0.1.0", "control_values": list(control_values)}}


class PoissonLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("law_instance_check", "conditional_error_contract", "validated_enclosure", "solver_output_validation"),
            ("python_runtime", "exact_polynomial_reconstruction", "fixed_poisson_semantics"))

    def validate(self, bundle, reference=True):
        request = bundle.resolve(bundle.request_ref)
        p = request.payload
        require_fields(p, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        observables = p["observables"]
        if (request.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or type(observables) is not list or not observables
                or any(type(name) is not str or name not in ("value", "gradient") for name in observables) or len(set(observables)) != len(observables)):
            raise ValidationError("unsupported_request", "Select value/gradient Poisson error observables")
        context = bundle.get(p["context_ref"], "model_context")
        cp = context.payload
        require_fields(cp, ("scenario_ref", "source_refs", "assumptions", "coordinate", "unit_system"))
        if cp["coordinate"] != "x" or cp["unit_system"] != "dimensionless" or cp["assumptions"] != ["classical_scalar_poisson", "closed_unit_interval"]:
            raise ValidationError("context_mismatch", "Unsupported Poisson context")
        scenario = bundle.get(cp["scenario_ref"], "scenario")
        require_fields(scenario.payload, ("source_refs", "description", "parameter_slots"))
        for identity in cp["source_refs"] + scenario.payload["source_refs"]:
            bundle.get(identity, "source")
        problem = bundle.get(p["source_view_ref"], "model_view")
        pp = problem.payload
        require_fields(pp, ("context_ref", "law_id", "forcing", "domain", "boundary"))
        require_fields(pp["boundary"], ("kind", "left", "right"))
        if (pp["context_ref"] != context.id or pp["law_id"] != "negative_second_derivative"
                or pp["domain"] != {"lower": "0", "upper": "1"} or pp["boundary"]["kind"] != "dirichlet"):
            raise ValidationError("problem_mismatch", "Declare -u''=f on [0,1] with Dirichlet endpoints")
        forcing = polynomial(pp["forcing"])
        if len(forcing) > 7:
            raise ValidationError("unsupported_degree", "Forcing degree at most six")
        left, right = rational(pp["boundary"]["left"]), rational(pp["boundary"]["right"])
        candidate = bundle.get(p["target_view_ref"], "model_view")
        vp = candidate.payload
        require_fields(vp, ("context_ref", "problem_ref", "representation", "coefficients", "producer"))
        if vp["context_ref"] != context.id or vp["problem_ref"] != problem.id or vp["representation"] != "power_polynomial":
            raise ValidationError("candidate_mismatch", "Candidate must bind the exact problem and reconstruction")
        candidate_coefficients = polynomial(vp["coefficients"])
        if evaluate(candidate_coefficients, Fraction(0)) != left or evaluate(candidate_coefficients, Fraction(1)) != right:
            raise ValidationError("boundary_mismatch", "Reconstructed candidate does not satisfy the specified boundary conditions")
        if type(vp["producer"]) is not dict or not vp["producer"].get("adapter_id") or not vp["producer"].get("version"):
            raise ValidationError("invalid_candidate", "Record the actual producer and version")
        link = bundle.get(p["link_ref"], "horizon_link")
        lp = link.payload
        require_fields(lp, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "package_ref", "domain_ref", "claim_ref"))
        if lp["plugin_id"] != PLUGIN_ID or any(lp[key] != p[key] for key in ("context_ref", "source_view_ref", "target_view_ref")):
            raise ValidationError("link_mismatch", "Poisson link changes the selected problem/candidate")
        package = bundle.get(lp["package_ref"], "theory_package")
        if package.payload != package_payload():
            raise ValidationError("package_mismatch", "Unsupported Poisson semantics/version")
        domain = bundle.get(lp["domain_ref"], "domain")
        if domain.payload != {"context_ref": context.id, "interval": {"lower": "0", "upper": "1"}, "coordinate": "x", "unit": "1"}:
            raise ValidationError("domain_mismatch", "Poisson error is certified on the closed unit interval")
        claim = bundle.get(lp["claim_ref"], "claim")
        expected = {key: value for key, value in lp.items() if key not in ("plugin_id", "claim_ref")}
        expected.update(theorem_id="poisson_candidate", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[])
        if claim.payload != expected:
            raise ValidationError("claim_mismatch", "Poisson claim binding differs")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, observables, {name: "1" for name in observables})
        return dict(request=request, context=context, source=problem, target=candidate, link=link, package=package,
                    domain=domain, claim=claim, acceptance=acceptance, forcing=forcing, candidate=candidate_coefficients,
                    exact=solve_exact(forcing, left, right) if reference else None, left=left, right=right)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle)
        n = calculate(o)
        _, checked, certificates = check_claims(bundle, [o["claim"].id], checkers)
        dimensions = {"model_consistency": CheckResult.passed(method="continuous_problem_and_reconstructed_boundary_check"),
                      "law_instantiation": CheckResult.passed(method="poisson_dirichlet_polynomial"),
                      "derivation": checked, "horizon_link": checked,
                      "numeric_enclosure": CheckResult.passed(method="exact_polynomial_intervals", precision=precision)}
        contracts = [ErrorContract(o["source"].ref, o["target"].ref, o["context"].ref, o["domain"].ref,
            "poisson:" + name, "1", "absolute_difference", n["bounds"][name], (o["claim"].ref,),
            tuple(item["certificate_digest"] for item in certificates), contribution_ids=(o["target"].digest + ":" + name,))
            for name in o["request"].payload["observables"]]
        root = _certificate("poisson_candidate", {"request_ref": o["request"].ref.to_dict(),
            "contracts": [contract.to_dict() for contract in contracts], "residual_coefficients": [str(value) for value in n["residual"]],
            "residual_bound": str(n["residual_bound"]), "candidate_ref": o["target"].ref.to_dict()}, checked,
            [bundle.get(key).ref.to_dict() for key in bundle.closure(o["request"].id)],
            [item["certificate_digest"] for item in certificates], self.capability.to_dict())
        from dataclasses import replace
        published = [replace(contract, evidence_refs=contract.evidence_refs + (root["certificate_digest"],)).to_dict() for contract in contracts]
        intervals = {name: Interval(Fraction(0), n["bounds"][name]) for name in o["request"].payload["observables"]}
        dimensions.update(assess_budgets(intervals, o["acceptance"], {name: "1" for name in intervals}, checked, precision))
        return {"dimensions": dimensions, "contracts": published, "theorem_certificates": certificates,
                "composition_certificates": [root], "evidence_closure": validate_evidence_closure(certificates + [root], [root["certificate_digest"]]),
                "enclosures": {name + "_error_bound": Interval.point(value).to_dict("1", precision) for name, value in n["bounds"].items()},
                "solver_evidence": {"candidate_ref": o["target"].ref.to_dict(), "producer": o["target"].payload["producer"],
                                    "exact_solution_coefficients": [str(value) for value in o["exact"]],
                                    "residual_coefficients": [str(value) for value in n["residual"]],
                                    "residual_bound": str(n["residual_bound"]), "boundary_checked": True},
                "obligation_plan": {"request_ref": o["request"].ref.to_dict(), "observables": o["request"].payload["observables"],
                                    "claim_refs": [o["claim"].ref.to_dict()], "rules": ["solution_existence", "dirichlet_uniqueness", "reconstruction", "uniform_error"]}}


def calculate(o):
    difference = add(o["exact"], scale(o["candidate"], Fraction(-1)))
    residual = add(o["forcing"], derivative(derivative(o["candidate"])))
    D = Interval(Fraction(0), Fraction(1))
    return {"difference": difference, "gradient": derivative(difference), "residual": residual,
            "residual_bound": magnitude(enclosure(residual, D)),
            "bounds": {"value": magnitude(enclosure(difference, D)), "gradient": magnitude(enclosure(derivative(difference), D))}}


class LeanPoissonChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__), "environment": self.backend.status()}),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "polynomial_decoder", "continuous_poisson_semantics"))

    def check(self, claim, bundle, premise_results):
        o = PoissonLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != o["claim"].ref or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected Poisson theorem/premises")
        n, D = calculate(o), Interval(Fraction(0), Fraction(1))
        source = HEADER + "open PhysHorizon.Poisson\nabbrev DOMAIN_LO : ℝ := (0 : ℝ) / 1\nabbrev DOMAIN_HI : ℝ := (1 : ℝ) / 1\n"
        for name, values in (("u", o["exact"]), ("du", derivative(o["exact"])), ("ddu", derivative(derivative(o["exact"]))),
                             ("v", o["candidate"]), ("dv", derivative(o["candidate"])), ("ddv", derivative(derivative(o["candidate"]))),
                             ("forcing", o["forcing"]), ("error", n["difference"]), ("gradient", n["gradient"]), ("resid", n["residual"])):
            code, interval = range_proof(name, values, D)
            source += code
            if name in ("error", "gradient", "resid"):
                bound = n["bounds"]["value" if name == "error" else "gradient"] if name != "resid" else n["residual_bound"]
                source += absolute_range(name, interval, bound, name + "Bound")
        for name, values, derivative_name in (("u", o["exact"], "du"), ("du", derivative(o["exact"]), "ddu"),
                                               ("v", o["candidate"], "dv"), ("dv", derivative(o["candidate"]), "ddv")):
            source += derivative_proof(name, values, derivative_name)
        left, right = literal(o["left"]), literal(o["right"])
        source += f'''theorem solution : Solution forcing u du {left} {right} := by
  refine ⟨?_, ?_, fun x _ => uDerivative x, ?_⟩
  · norm_num [u]
  · norm_num [u]
  · intro x _
    have h := duDerivative x
    have he : ddu x = -forcing x := by simp only [ddu, forcing]; ring
    rwa [he] at h
theorem uniqueness : ∀ w dw, Solution forcing w dw {left} {right} →
    ∀ x ∈ Set.Icc (0 : ℝ) 1, w x = u x := by
  intro w dw hw
  exact PhysHorizon.Poisson.unique forcing w u dw du {left} {right} hw solution
theorem boundary : v 0 = {left} ∧ v 1 = {right} := by constructor <;> norm_num [v]
theorem errorIdentity (x : ℝ) : u x - v x = error x := by simp only [u,v,error]; ring
theorem gradientIdentity (x : ℝ) : du x - dv x = gradient x := by simp only [du,dv,gradient]; ring
theorem residualIdentity (x : ℝ) : forcing x + ddv x = resid x := by simp only [forcing,ddv,resid]; ring
'''
        source += f'''theorem errors (x : ℝ) (hx : (0 : ℝ) ≤ x ∧ x ≤ 1) :
    |u x - v x| ≤ {literal(n['bounds']['value'])} ∧ |du x - dv x| ≤ {literal(n['bounds']['gradient'])} ∧
    |forcing x + ddv x| ≤ {literal(n['residual_bound'])} := by
  rw [errorIdentity, gradientIdentity, residualIdentity]
  have hd : DOMAIN_LO ≤ x ∧ x ≤ DOMAIN_HI := by simpa only [DOMAIN_LO,DOMAIN_HI,div_one] using hx
  exact ⟨errorBound x hd, gradientBound x hd, residBound x hd⟩
'''
        expected = f'''Solution forcing u du {left} {right} ∧
  (∀ w dw, Solution forcing w dw {left} {right} → ∀ x ∈ Set.Icc (0 : ℝ) 1, w x = u x) ∧
  (v 0 = {left} ∧ v 1 = {right}) ∧
  (∀ x : ℝ, HasDerivAt v (dv x) x ∧ HasDerivAt dv (ddv x) x) ∧
  (∀ x : ℝ, 0 ≤ x → x ≤ 1 → |u x - v x| ≤ {literal(n['bounds']['value'])} ∧
    |du x - dv x| ≤ {literal(n['bounds']['gradient'])} ∧ |forcing x + ddv x| ≤ {literal(n['residual_bound'])})'''
        proof = "⟨solution, uniqueness, boundary, fun x => ⟨vDerivative x, dvDerivative x⟩, fun x hx hy => errors x ⟨hx,hy⟩⟩"
        return self.backend.check_source(audit(source, expected, proof, claim.digest), claim.digest)
