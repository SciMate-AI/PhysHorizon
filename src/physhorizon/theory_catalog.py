"""Installed, fully typed theorem catalogues; bundle data never supplies Lean code."""

from .acceptance import PROFILES, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import validate_evidence_closure
from .errors import ValidationError
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit
from .packages import TheorySignature
from .plugins import Capability, check_claims

DIALECT = "physhorizon.theory_catalog/0.1"
PLUGIN_ID = "library.installed_theory"
CHECKER_ID = "lean4.installed_theory"
W = "PhysHorizon.WeakComputation"
N = "PhysHorizon.Newton"
HILBERT = "∀ (V : Type) [NormedAddCommGroup V] [InnerProductSpace ℝ V] [CompleteSpace V]"
WEAK = {
    "existence": (HILBERT+f" (p : {W}.Problem V), ∃ u, p.Solves u", f"fun _ _ _ _ => {W}.Problem.exists_solution"),
    "uniqueness": (HILBERT+f" (p : {W}.Problem V) (u v : V), p.Solves u → p.Solves v → u=v", f"fun _ _ _ _ => {W}.Problem.unique"),
    "residual_error": (HILBERT+f" (p : {W}.Problem V) (u v : V), p.Solves u → ‖u-v‖ ≤ ‖p.residual v‖/p.alpha", f"fun _ _ _ _ => {W}.Problem.error_bound"),
    "observable_error": (HILBERT+f" (p : {W}.Problem V) (u v : V), p.Solves u → ∀ (J : V →L[ℝ] ℝ) (rho : ℝ), ‖p.residual v‖ ≤ rho → |J u-J v| ≤ ‖J‖*(rho/p.alpha)", f"fun _ _ _ _ => {W}.Problem.observable_bound"),
    "reconstruction_error": (HILBERT+f" (S : Type) (p : {W}.Problem V) (u : V), p.Solves u → ∀ (reconstruct : S → V) (observe : S → ℝ) (J : V →L[ℝ] ℝ) (s : S) (rho delta : ℝ), ‖p.residual (reconstruct s)‖ ≤ rho → |J (reconstruct s)-observe s| ≤ delta → |J u-observe s| ≤ ‖J‖*(rho/p.alpha)+delta", f"fun _ _ _ _ _ => {W}.Problem.reconstruction_bound"),
}
NEWTON = {
    "momentum": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n), {N}.SecondLaw m q force → ∀ (t : ℝ) (i : Fin n), HasDerivAt (fun s => {N}.momentum m q s i) (force t i) t", f"fun _ => {N}.momentum_derivative"),
    "kinetic_power": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n), {N}.SecondLaw m q force → ∀ t, HasDerivAt ({N}.kinetic m q) ({N}.power q force t) t", f"fun _ => {N}.kinetic_derivative"),
    "energy_conservation": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n), {N}.SecondLaw m q force → ∀ (U : ℝ → ℝ) (T : ℝ), (∀ t ∈ Set.Icc (0 : ℝ) T, HasDerivAt U (-{N}.power q force t) t) → ∀ t ∈ Set.Icc (0 : ℝ) T, {N}.kinetic m q t+U t = {N}.kinetic m q 0+U 0", f"fun _ => {N}.energy_conservation"),
    "inertial_motion": (f"∀ (n : ℕ) (m : ℝ), 0 < m → ∀ (q : {N}.Motion n) (force : ℝ → {N}.Vec n), {N}.SecondLaw m q force → (∀ t i, force t i=0) → ∀ T, ∀ t ∈ Set.Icc (0 : ℝ) T, q.velocity t=q.velocity 0", f"fun _ => {N}.first_law"),
    "galilean_invariance": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n) (origin boost : {N}.Vec n), {N}.SecondLaw m ({N}.galilean q origin boost) force ↔ {N}.SecondLaw m q force", f"fun _ => {N}.galilean_invariance"),
    "constant_force": (f"∀ (n : ℕ) (m : ℝ), 0 < m → ∀ q0 v0 force : {N}.Vec n, {N}.SecondLaw m ({N}.constantForce m q0 v0 force) (fun _ => force)", f"fun _ => {N}.constant_force_law"),
    "initial_state": (f"∀ (n : ℕ) (m : ℝ) (q0 v0 force : {N}.Vec n), ({N}.constantForce m q0 v0 force).position 0=q0 ∧ ({N}.constantForce m q0 v0 force).velocity 0=v0", f"fun _ => {N}.constant_force_initial"),
    "two_body_momentum": (f"∀ (n : ℕ) (m₁ m₂ : ℝ) (q₁ q₂ : {N}.Motion n) (F₁ F₂ : ℝ → {N}.Vec n), {N}.SecondLaw m₁ q₁ F₁ → {N}.SecondLaw m₂ q₂ F₂ → (∀ t i, F₁ t i+F₂ t i=0) → ∀ (t : ℝ) (i : Fin n), HasDerivAt (fun s => {N}.momentum m₁ q₁ s i+{N}.momentum m₂ q₂ s i) 0 t", f"fun _ => {N}.two_body_momentum"),
}
M = "PhysHorizon.Mechanics"
CENTRAL = {
    "torque_balance": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n), {N}.SecondLaw m q force → ∀ (t : ℝ) (i j : Fin n), HasDerivAt (fun s => {M}.angular m q s i j) ({M}.torque q force t i j) t", f"fun _ => {M}.angular_derivative"),
    "central_zero_torque": (f"∀ (n : ℕ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n), {M}.Central q force → ∀ t i j, {M}.torque q force t i j=0", f"fun _ => {M}.central_torque"),
    "angular_conservation": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n), {N}.SecondLaw m q force → {M}.Central q force → ∀ T, ∀ t ∈ Set.Icc (0 : ℝ) T, ∀ i j, {M}.angular m q t i j={M}.angular m q 0 i j", f"fun _ => {M}.angular_conservation"),
    "two_body_conservation": (f"∀ (n : ℕ) (m₁ m₂ : ℝ) (q₁ q₂ : {N}.Motion n) (F₁ F₂ : ℝ → {N}.Vec n), {N}.SecondLaw m₁ q₁ F₁ → {N}.SecondLaw m₂ q₂ F₂ → (∀ t i, F₁ t i+F₂ t i=0) → ∀ T, ∀ t ∈ Set.Icc (0 : ℝ) T, ∀ i, {N}.momentum m₁ q₁ t i+{N}.momentum m₂ q₂ t i={N}.momentum m₁ q₁ 0 i+{N}.momentum m₂ q₂ 0 i", f"fun _ => {M}.two_body_conservation"),
}
HARMONIC = {
    "harmonic_law": (f"∀ (n : ℕ) (m k ω : ℝ) (A B : {N}.Vec n), k=m*ω^2 → {M}.Hooke m k ({M}.harmonic ω A B)", f"fun _ => {M}.harmonic_law"),
    "harmonic_initial": (f"∀ (n : ℕ) (ω : ℝ), ω ≠ 0 → ∀ q0 v0 : {N}.Vec n, ({M}.harmonic ω q0 (fun i => v0 i/ω)).position 0=q0 ∧ ({M}.harmonic ω q0 (fun i => v0 i/ω)).velocity 0=v0", f"fun _ => {M}.harmonic_initial"),
    "spring_potential_derivative": (f"∀ (n : ℕ) (k : ℝ) (q : {N}.Motion n) (t : ℝ), HasDerivAt ({M}.springPotential k q) (-{N}.power q (fun s i => -k*q.position s i) t) t", f"fun _ => {M}.spring_potential_derivative"),
    "harmonic_energy": (f"∀ (n : ℕ) (m k : ℝ) (q : {N}.Motion n), {M}.Hooke m k q → ∀ T, ∀ t ∈ Set.Icc (0 : ℝ) T, {N}.kinetic m q t+{M}.springPotential k q t={N}.kinetic m q 0+{M}.springPotential k q 0", f"fun _ => {M}.harmonic_energy"),
    "harmonic_uniqueness": (f"∀ (n : ℕ) (m k : ℝ), 0<m → 0<k → ∀ q r : {N}.Motion n, {M}.Hooke m k q → {M}.Hooke m k r → q.position 0=r.position 0 → q.velocity 0=r.velocity 0 → ∀ T, ∀ t ∈ Set.Icc (0 : ℝ) T, q.position t=r.position t ∧ q.velocity t=r.velocity t", f"fun _ => {M}.harmonic_unique"),
}
ANALYTICAL = {
    "lagrangian_partials": (f"∀ (m : ℝ) (U dU : ℝ → ℝ), (∀ x, HasDerivAt U (dU x) x) → ∀ x v, HasDerivAt (fun z => {M}.lagrangian m U x z) (m*v) v ∧ HasDerivAt (fun z => {M}.lagrangian m U z v) (-dU x) x", f"{M}.lagrangian_partials"),
    "hamiltonian_partials": (f"∀ (m : ℝ), m ≠ 0 → ∀ (U dU : ℝ → ℝ), (∀ x, HasDerivAt U (dU x) x) → ∀ x p, HasDerivAt (fun z => {M}.hamiltonian m U z p) (dU x) x ∧ HasDerivAt (fun z => {M}.hamiltonian m U x z) (p/m) p", f"{M}.hamiltonian_partials"),
    "newton_euler_lagrange": (f"∀ (m : ℝ) (q : {N}.Motion 1) (dU : ℝ → ℝ), {N}.SecondLaw m q (fun t _ => -dU (q.position t 0)) ↔ {M}.EulerLagrange m q dU", f"{M}.newton_euler_lagrange"),
    "newton_hamilton": (f"∀ (m : ℝ), m ≠ 0 → ∀ (q : {N}.Motion 1) (dU : ℝ → ℝ), {N}.SecondLaw m q (fun t _ => -dU (q.position t 0)) ↔ {M}.HamiltonEquations m q dU", f"{M}.newton_hamilton"),
    "legendre_energy": (f"∀ (m : ℝ), m ≠ 0 → ∀ (U : ℝ → ℝ) (x v : ℝ), (m*v)*v-{M}.lagrangian m U x v={M}.hamiltonian m U x (m*v)", f"{M}.legendre_energy"),
    "potential_chain_rule": (f"∀ (q : {N}.Motion 1) (U dU : ℝ → ℝ), (∀ x, HasDerivAt U (dU x) x) → ∀ t, HasDerivAt (fun s => U (q.position s 0)) (-{N}.power q (fun s _ => -dU (q.position s 0)) t) t", f"{M}.potential_along_derivative"),
    "conservative_energy": (f"∀ (m : ℝ) (q : {N}.Motion 1) (U dU : ℝ → ℝ), (∀ x, HasDerivAt U (dU x) x) → {N}.SecondLaw m q (fun t _ => -dU (q.position t 0)) → ∀ T, ∀ t ∈ Set.Icc (0 : ℝ) T, {N}.kinetic m q t+U (q.position t 0)={N}.kinetic m q 0+U (q.position 0 0)", f"{M}.conservative_energy"),
}
CATALOGS = {
    "mechanics.central_force": (CENTRAL, ("angular_momentum_tensor", "torque", "central_force"), ("second_law", "central_force_condition", "third_law")),
    "mechanics.harmonic_oscillator": (HARMONIC, ("trigonometric_motion", "spring_potential", "initial_value_problem"), ("second_law", "hooke_law")),
    "mechanics.analytical_1d": (ANALYTICAL, ("natural_lagrangian", "canonical_momentum", "legendre_transform", "hamiltonian"), ("second_law", "conservative_force", "euler_lagrange", "hamilton_equations")),
    "analysis.coercive_weak": (WEAK, ("hilbert_space", "continuous_bilinear_form", "coercivity", "residual"), ()),
    "mechanics.newton_particle": (NEWTON, ("inertial_cartesian_frame", "differentiable_motion", "fixed_mass", "momentum", "energy"), ("second_law", "third_law", "conservative_power")),
}
from .mechanics_catalog import CATALOGS as MECHANICS_CATALOGS
CATALOGS.update(MECHANICS_CATALOGS)
from .electromagnetism_catalog import CATALOGS as ELECTROMAGNETISM_CATALOGS
CATALOGS.update(ELECTROMAGNETISM_CATALOGS)
CATALOGS["semantics.admissible_observations"] = ({
    "state_unique_sufficient": ("∀ (S O : Type) (A : S → Prop) (obs : S → O) (s : S), A s → (∀ t, A t → t=s) → PhysHorizon.Behavior.Identifies A obs (obs s)", "fun _ _ => PhysHorizon.Behavior.from_state_unique"),
    "candidate_laws": ("∀ (L S O : Type) (allowed : L → Prop) (A : L → S → Prop) (obs : S → O) (P : O → Prop), (∃ l, allowed l) → (∀ l, allowed l → PhysHorizon.Behavior.CertifiedObservation (A l) obs P) → PhysHorizon.Behavior.CertifiedObservation (fun s => ∃ l, allowed l ∧ A l s) obs P", "fun _ _ _ => PhysHorizon.Behavior.across_candidate_laws"),
    "answer_unique": ("∀ (S O : Type) (A : S → Prop) (obs : S → O) (a b : O), PhysHorizon.Behavior.Identifies A obs a → PhysHorizon.Behavior.Identifies A obs b → a=b", "fun _ _ _ _ _ _ => PhysHorizon.Behavior.identification_unique"),
    "different_observations": ("∀ (S O : Type) (A : S → Prop) (obs : S → O) (s t : S), A s → A t → obs s ≠ obs t → ¬∃ answer, PhysHorizon.Behavior.Identifies A obs answer", "fun _ _ _ _ => PhysHorizon.Behavior.distinguishable_not_identified"),
    "hidden_state": ("∀ x : ℝ, (∃ s t : ℝ × ℝ, s≠t ∧ s.1=x ∧ t.1=x) ∧ PhysHorizon.Behavior.Identifies (fun s : ℝ × ℝ => s.1=x) Prod.fst x", "PhysHorizon.Behavior.hidden_state_not_required"),
    "interval": ("∀ (S : Type) (A : S → Prop) (obs : S → ℝ) (lo hi : ℝ), (∃ s, A s) → (∀ s, A s → lo≤obs s ∧ obs s≤hi) → PhysHorizon.Behavior.CertifiedObservation A obs (fun o => o ∈ Set.Icc lo hi)", "fun _ => PhysHorizon.Behavior.certified_interval"),
}, ("admissible_behavior", "observable_identification", "unknown_law_family"), ())



def package_payload(catalog):
    if type(catalog) is not str or catalog not in CATALOGS:
        raise ValidationError("unsupported_catalog", "Select an installed theory catalogue")
    theorems, concepts, laws = CATALOGS[catalog]
    signature = TheorySignature(catalog, "0.1.0", concepts, laws, tuple(sorted(theorems)), ())
    return {"catalog_id": catalog, "signature": signature.to_dict(), "signature_digest": signature.signature_digest,
            "compatible_ir_versions": ["0.1"], "templates": {k: k+".universal.v1" for k in sorted(theorems)}}


def build_catalog(catalog, names=None):
    package = package_payload(catalog); names = sorted(CATALOGS[catalog][0]) if names is None else names
    items = {}
    def add(key, kind, p, refs=()):
        items[key] = Artifact.create(key, kind, DIALECT, p, [items[r].ref for r in refs]); return items[key]
    add("context", "model_context", {"mode": "universal_theorems", "assumptions": "quantified_in_theorem_types"})
    add("package", "theory_package", package)
    claims = []
    for name in names:
        key = "claim:"+name
        add(key, "claim", dict(context_ref="context", package_ref="package", theorem_id=name, checker_id=CHECKER_ID,
                              statement_id=name+".universal.v1", premise_refs=[]), ["context", "package"])
        claims.append(key)
    add("acceptance", "acceptance_spec", dict(context_ref="context", evidence_profile="formal_theorems",
        required_dimensions=sorted(PROFILES["formal_theorems"]), error_limits={},
        interval_rule="contained_disjoint_overlap", aggregation_rule="all_required_pass"), ["context"])
    req = add("request", "evaluation_request", dict(plugin_id=PLUGIN_ID, context_ref="context", package_ref="package",
        claim_refs=claims, acceptance_ref="acceptance", observables=[]), ["context", "package", "acceptance"]+claims)
    return Bundle(tuple(items.values()), req.ref)


class InstalledTheoryLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
                                    ("universal_theorem_plan", "law_instance_check"), ("installed_typed_theorems",))

    def validate(self, bundle):
        req = bundle.resolve(bundle.request_ref); p = req.payload
        require_fields(p, ("plugin_id", "context_ref", "package_ref", "claim_refs", "acceptance_ref", "observables"), ("plugin_requirements",))
        if req.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or p["observables"] != []:
            raise ValidationError("unsupported_request", "Installed theorem requests have no numerical observables")
        context = bundle.get(p["context_ref"], "model_context")
        if context.payload != {"mode": "universal_theorems", "assumptions": "quantified_in_theorem_types"}:
            raise ValidationError("context_mismatch", "Keep physical laws and analytic conditions in quantified types")
        package = bundle.get(p["package_ref"], "theory_package"); catalog = package.payload.get("catalog_id")
        if package.payload != package_payload(catalog):
            raise ValidationError("package_mismatch", "Installed signature differs")
        keys = p["claim_refs"]
        if type(keys) is not list or not keys or any(type(k) is not str for k in keys) or len(set(keys)) != len(keys):
            raise ValidationError("invalid_claim", "Select unique installed claims")
        claims = [bundle.get(k, "claim") for k in keys]
        for claim in claims:
            name = claim.payload.get("theorem_id")
            if type(name) is not str or name not in CATALOGS[catalog][0] or claim.payload != dict(context_ref=context.id,
                    package_ref=package.id, theorem_id=name, checker_id=CHECKER_ID, statement_id=name+".universal.v1", premise_refs=[]):
                raise ValidationError("claim_mismatch", "Unknown theorem or changed physical hypotheses")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, [], {})
        if acceptance.payload["evidence_profile"] != "formal_theorems":
            raise ValidationError("evidence_profile_mismatch", "The catalogue requires actual proofs")
        if any(x.dialect != DIALECT for x in [context, package, acceptance]+claims):
            raise ValidationError("dialect_mismatch", "Exact catalogue dialect required")
        return dict(request=req, context=context, package=package, catalog=catalog, claims=claims)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle)
        results, checked, certs = check_claims(bundle, [x.id for x in o["claims"]], checkers)
        return dict(dimensions={"model_consistency": CheckResult.passed(method="installed_theory_signature"),
            "law_instantiation": CheckResult.passed(method="explicit_law_hypotheses"), "derivation": checked},
            contracts=[], enclosures={}, theorem_certificates=certs,
            evidence_closure=validate_evidence_closure(certs, [x["certificate_digest"] for x in certs]),
            theory_catalog={"catalog_id": o["catalog"], "claims": {k:v.to_dict() for k,v in results.items()}},
            obligation_plan={"claim_refs": [x.ref.to_dict() for x in o["claims"]]})


class LeanInstalledTheoryChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__), "environment": self.backend.status()}),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "typed_theory_catalogue"))

    def check(self, claim, bundle, premise_results):
        o = InstalledTheoryLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref not in [x.ref for x in o["claims"]] or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected theorem")
        expected, proof = CATALOGS[o["catalog"]][0][claim.payload["theorem_id"]]
        header = HEADER + ("open Matrix\n" if o["catalog"] in MECHANICS_CATALOGS else "")
        return self.backend.check_source(audit(header, expected, proof, claim.digest), claim.digest)
