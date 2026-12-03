"""Parameter-free theorem requests for versioned library admission.

The input selects a trusted theorem template. The kernel checks its full universal
type, proof and axioms; merely listing a declaration never counts as a proof.
"""

from .acceptance import validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import validate_evidence_closure
from .errors import ValidationError
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit
from .packages import TheorySignature
from .plugins import Capability, check_claims

DIALECT = "physhorizon.theorem_query/0.1"
PLUGIN_ID = "library.universal_theorems"
CHECKER_ID = "lean4.library_theorems"

# All executable syntax below belongs to the installed adapter, never bundle data.
THEOREMS = {
    "scalar_triangle": ("∀ a b c e₁ e₂ : ℝ, |a-b| ≤ e₁ → |b-c| ≤ e₂ → |a-c| ≤ e₁+e₂",
                        "PhysHorizon.Composition.scalar_triangle"),
    "bounded_path": ("∀ (a b : ℝ) (es : List ℝ), BoundedPath a b es → |a-b| ≤ es.sum",
                     "fun _ _ _ h => h.bound"),
    "quadratic_lipschitz": ("∀ c a b x y M : ℝ, |x| ≤ M → |y| ≤ M → |(c+a*x+b*x^2)-(c+a*y+b*y^2)| ≤ (|a| + 2 * |b| * M) * |x-y|",
                            "PhysHorizon.Contracts.quadratic_lipschitz"),
    "radial_trajectories": ("∀ H R g : ℝ, 0 < H → 0 < R → 0 < g → PhysHorizon.FreeFall.CommonPreimpactDomain H R g",
                            "PhysHorizon.FreeFall.common_preimpact_domain"),
    "poisson_uniqueness": ("∀ (f u v du dv : ℝ → ℝ) (l r : ℝ), PhysHorizon.Poisson.Solution f u du l r → PhysHorizon.Poisson.Solution f v dv l r → ∀ x ∈ Set.Icc (0 : ℝ) 1, u x = v x",
                           "PhysHorizon.Poisson.unique"),
    "probability_union": ("∀ (Ω : Type) [MeasurableSpace Ω] (μ : MeasureTheory.Measure Ω) [MeasureTheory.IsProbabilityMeasure μ] (A B : Set Ω) (d₁ d₂ : ℝ), μ.real A ≤ d₁ → μ.real B ≤ d₂ → μ.real (A ∪ B) ≤ d₁+d₂",
                          "fun _ _ μ _ A B d₁ d₂ h₁ h₂ => PhysHorizon.Probability.union_failure μ A B d₁ d₂ h₁ h₂"),
}

# Preserve the original small entry point; applications may select any installed
# template. Each selection is checked against the full type, never its name alone.
DEFAULT_THEOREMS = tuple(sorted(THEOREMS))
THEOREMS.update({
    "scenario_typechecking": (
        "∀ (σ : PhysHorizon.Scenario.Signature) (a : PhysHorizon.Scenario.Formula), PhysHorizon.Scenario.wellTyped σ a = true ↔ PhysHorizon.Scenario.HasType σ a",
        "PhysHorizon.Scenario.typecheck_correct"),
    "scenario_semantic_compilation": (
        "∀ (ρ : Nat → Nat) (w : PhysHorizon.Scenario.World) (a : PhysHorizon.Scenario.Formula), PhysHorizon.Scenario.denote w (PhysHorizon.Scenario.compile ρ a) ↔ PhysHorizon.Scenario.denote (PhysHorizon.Scenario.pullback ρ w) a",
        "PhysHorizon.Scenario.compile_semantics"),
    "scenario_typed_compilation": (
        "∀ (σ τ : PhysHorizon.Scenario.Signature) (ρ : Nat → Nat), (∀ x, τ.entitySort (ρ x) = σ.entitySort x) → τ.predicateSorts = σ.predicateSorts → ∀ a, PhysHorizon.Scenario.HasType σ a → PhysHorizon.Scenario.HasType τ (PhysHorizon.Scenario.compile ρ a)",
        "PhysHorizon.Scenario.compile_typed"),
    "scalar_typechecking": (
        "∀ (Γ : Nat → PhysHorizon.Typed.Dimension) (t : PhysHorizon.Typed.Term) (d : PhysHorizon.Typed.Dimension), PhysHorizon.Typed.infer Γ t = some d ↔ PhysHorizon.Typed.HasType Γ t d",
        "fun Γ t d => ⟨PhysHorizon.Typed.infer_sound Γ t d, PhysHorizon.Typed.infer_complete⟩"),
    "expression_substitution": (
        "∀ (σ : String → PhysHorizon.Syntax.Expr) (env : String → ℝ) (a : PhysHorizon.Syntax.Expr), PhysHorizon.Syntax.eval env (PhysHorizon.Syntax.substitute σ a) = PhysHorizon.Syntax.eval (fun n => PhysHorizon.Syntax.eval env (σ n)) a",
        "PhysHorizon.Syntax.substitute_semantics"),
    "model_builder_correct": (
        "∀ (S O : Type) (a : PhysHorizon.Scenario.Formula) (ρ : Nat → Nat) (world : S → PhysHorizon.Scenario.World) (A H L : S → Prop) (obs : S → O) (s : S), (PhysHorizon.Modeling.build a ρ world A H L obs).realizes s ↔ PhysHorizon.Scenario.denote (PhysHorizon.Scenario.pullback ρ (world s)) a ∧ A s ∧ H s ∧ L s",
        "fun _ _ => PhysHorizon.Modeling.builder_correct"),
    "model_refinement_sound": (
        "∀ (S T O : Type) (m : PhysHorizon.Modeling.Model S O) (n : PhysHorizon.Modeling.Model T O), PhysHorizon.Modeling.Refinement m n → m.behavior ⊆ n.behavior",
        "fun _ _ _ _ _ => PhysHorizon.Modeling.refinement_sound"),
    "model_approximation_sound": (
        "∀ (S T O : Type) [PseudoMetricSpace O] (m : PhysHorizon.Modeling.Model S O) (n : PhysHorizon.Modeling.Model T O) (ε : ℝ), PhysHorizon.Modeling.Approximation m n ε → ∀ o ∈ m.behavior, ∃ p ∈ n.behavior, dist o p ≤ ε",
        "fun _ _ _ _ _ _ _ => PhysHorizon.Modeling.approximation_sound"),
    "model_approximation_composition": (
        "∀ (S T U O : Type) [PseudoMetricSpace O] (m : PhysHorizon.Modeling.Model S O) (n : PhysHorizon.Modeling.Model T O) (p : PhysHorizon.Modeling.Model U O) (ε δ : ℝ), PhysHorizon.Modeling.Approximation m n ε → PhysHorizon.Modeling.Approximation n p δ → ∀ o ∈ m.behavior, ∃ z ∈ p.behavior, dist o z ≤ ε+δ",
        "fun _ _ _ _ _ _ _ _ _ _ f g => PhysHorizon.Modeling.approximation_sound (f.comp g)"),
    "transformer_algebra": (
        "∀ f g h : PhysHorizon.Approximation.Transformer, (f.then g).then h = f.then (g.then h) ∧ (PhysHorizon.Approximation.Transformer.identity.then f = f) ∧ (f.then PhysHorizon.Approximation.Transformer.identity = f) ∧ Monotone f.apply ∧ ∀ e : ℝ, (f.then g).apply e = g.apply (f.apply e)",
        "fun f g h => ⟨f.assoc g h, f.identity_left, f.identity_right, f.monotone, f.then_apply g⟩"),
    "certificate_derivation_sound": (
        "∀ (X Y : Type) [PseudoMetricSpace Y] (D : Set X) (f g : X → Y) (ε : ℝ), PhysHorizon.Approximation.Derivation X D f g ε → PhysHorizon.Approximation.Bound D f g ε",
        "fun _ _ _ _ _ _ _ => PhysHorizon.Approximation.Derivation.sound"),
    "certificate_model_semantics": (
        "∀ (X Y : Type) [PseudoMetricSpace Y] (D : Set X) (f g : X → Y) (ε : ℝ), PhysHorizon.Approximation.Bound D f g ε → ∀ o ∈ (PhysHorizon.Approximation.mapModel D f).behavior, ∃ p ∈ (PhysHorizon.Approximation.mapModel D g).behavior, dist o p ≤ ε",
        "fun _ _ _ _ _ _ _ h => PhysHorizon.Modeling.approximation_sound (PhysHorizon.Approximation.modelApproximation h)"),
    "nonlinear_derivative_transport": (
        "∀ (q : ℝ → ℝ) (a b L : ℝ), (∀ x ∈ Set.Icc a b, DifferentiableAt ℝ q x) → (∀ x ∈ Set.Icc a b, ‖deriv q x‖ ≤ L) → ∀ x ∈ Set.Icc a b, ∀ y ∈ Set.Icc a b, |q x-q y| ≤ L*|x-y|",
        "fun _ _ _ _ => PhysHorizon.Approximation.derivative_transport"),
    "discrete_error_propagation": (
        "∀ e b L δ : ℕ → ℝ, e 0 ≤ b 0 → (∀ n, 0 ≤ L n) → (∀ n, e (n+1) ≤ L n * e n + δ n) → (∀ n, b (n+1) = L n * b n + δ n) → ∀ n, e n ≤ b n",
        "fun _ _ _ _ => PhysHorizon.Approximation.recurrence"),
    "dynamical_gronwall": (
        "∀ (E : Type) [NormedAddCommGroup E] [NormedSpace ℝ E] (f df : ℝ → E) (δ K ε a b : ℝ), ContinuousOn f (Set.Icc a b) → (∀ x ∈ Set.Ico a b, HasDerivWithinAt f (df x) (Set.Ici x) x) → ‖f a‖ ≤ δ → (∀ x ∈ Set.Ico a b, ‖df x‖ ≤ K*‖f x‖+ε) → ∀ x ∈ Set.Icc a b, ‖f x‖ ≤ gronwallBound δ K ε (x-a)",
        "fun _ _ _ _ _ _ _ _ _ _ => PhysHorizon.Approximation.dynamical_bound"),
    "probabilistic_metric_transport": (
        "∀ (Ω Y Z : Type) [PseudoMetricSpace Y] [PseudoMetricSpace Z] (f g : Ω → Y) (q r : Y → Z) (A B : Set Ω) (ε L δ : ℝ), (∀ x, x ∉ A → dist (f x) (g x) ≤ ε) → 0 ≤ L → (∀ a b, dist (q a) (q b) ≤ L*dist a b) → (∀ x, x ∉ B → dist (q (g x)) (r (g x)) ≤ δ) → ∀ x, x ∉ A ∪ B → dist (q (f x)) (r (g x)) ≤ L*ε+δ",
        "fun _ _ _ _ _ _ _ _ _ _ _ _ _ _ => PhysHorizon.Approximation.probabilistic_transport"),
    "probabilistic_failure_transport": (
        "∀ (Ω Y Z : Type) [MeasurableSpace Ω] [PseudoMetricSpace Y] [PseudoMetricSpace Z] (μ : MeasureTheory.Measure Ω) [MeasureTheory.IsProbabilityMeasure μ] (f g : Ω → Y) (q r : Y → Z) (A B : Set Ω) (ε L δ pA pB : ℝ), (∀ x, x ∉ A → dist (f x) (g x) ≤ ε) → 0 ≤ L → (∀ a b, dist (q a) (q b) ≤ L*dist a b) → (∀ x, x ∉ B → dist (q (g x)) (r (g x)) ≤ δ) → μ.real A ≤ pA → μ.real B ≤ pB → μ.real {x | L*ε+δ < dist (q (f x)) (r (g x))} ≤ pA+pB",
        "fun _ _ _ _ _ _ μ _ _ _ _ _ _ _ _ _ _ _ _ => PhysHorizon.Approximation.probabilistic_failure μ"),
    "poisson_continuous_existence": (
        "∀ (f : ℝ → ℝ), Continuous f → ∀ left right : ℝ, ∃ u du, PhysHorizon.Poisson.Solution f u du left right",
        "PhysHorizon.Poisson.exists_solution"),
    "poisson_residual_stability": (
        "∀ (f u du v dv ddv : ℝ → ℝ) (left right R : ℝ), PhysHorizon.Poisson.Solution f u du left right → (v 0 = left ∧ v 1 = right) → (∀ x ∈ Set.Icc (0 : ℝ) 1, HasDerivAt v (dv x) x) → (∀ x ∈ Set.Icc (0 : ℝ) 1, HasDerivAt dv (ddv x) x) → 0 ≤ R → (∀ x ∈ Set.Icc (0 : ℝ) 1, |f x+ddv x| ≤ R) → ∀ x ∈ Set.Icc (0 : ℝ) 1, |u x-v x| ≤ R ∧ |du x-dv x| ≤ R",
        "PhysHorizon.Poisson.residual_stability"),
})


def package_payload():
    signature = TheorySignature("core.certified_theorems", "0.2.0", ("scalar", "path", "trajectory", "poisson", "probability_space", "typed_scenario", "model_realization", "certificate_derivation"),
        (), tuple(sorted(THEOREMS)), ())
    return {"signature": signature.to_dict(), "signature_digest": signature.signature_digest,
            "compatible_ir_versions": ["0.1"], "templates": {name: name + ".universal.v1" for name in sorted(THEOREMS)}}


class LibraryTheoremLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("universal_theorem_plan", "law_instance_check"), ("installed_theorem_templates",))

    def validate(self, bundle):
        request = bundle.resolve(bundle.request_ref)
        p = request.payload
        require_fields(p, ("plugin_id", "context_ref", "package_ref", "claim_refs", "acceptance_ref", "observables"), ("plugin_requirements",))
        if request.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or p["observables"] != []:
            raise ValidationError("unsupported_request", "A universal theorem request has no numerical observable")
        context = bundle.get(p["context_ref"], "model_context")
        if context.payload != {"mode": "universal_theorems", "assumptions": "quantified_in_theorem_types"}:
            raise ValidationError("context_mismatch", "Library hypotheses must remain quantified in exact theorem types")
        package = bundle.get(p["package_ref"], "theory_package")
        if package.dialect != DIALECT or package.payload != package_payload():
            raise ValidationError("package_mismatch", "The theorem package/signature differs from the installed adapter")
        identities = p["claim_refs"]
        if type(identities) is not list or not identities or any(type(key) is not str for key in identities) or len(set(identities)) != len(identities):
            raise ValidationError("invalid_claim", "Select unique theorem claims")
        claims = []
        for identity in identities:
            claim = bundle.get(identity, "claim")
            cp = claim.payload
            require_fields(cp, ("context_ref", "package_ref", "theorem_id", "checker_id", "statement_id", "premise_refs"))
            name = cp["theorem_id"]
            if (type(name) is not str or name not in THEOREMS or cp != {"context_ref": context.id, "package_ref": package.id,
                    "theorem_id": name, "checker_id": CHECKER_ID, "statement_id": name + ".universal.v1", "premise_refs": []}):
                raise ValidationError("claim_mismatch", "Unknown theorem or statement binding")
            claims.append(claim)
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, [], {})
        if acceptance.payload["evidence_profile"] != "formal_theorems":
            raise ValidationError("evidence_profile_mismatch", "Universal theorem requests require formal_theorems profile")
        return dict(request=request, context=context, package=package, claims=claims, acceptance=acceptance)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle)
        results, checked, certificates = check_claims(bundle, [claim.id for claim in o["claims"]], checkers)
        roots = [item["certificate_digest"] for item in certificates]
        return {"dimensions": {"model_consistency": CheckResult.passed(method="versioned_theory_signature"),
                    "law_instantiation": CheckResult.passed(method="quantified_hypotheses_in_exact_types"),
                    "derivation": CheckResult(checked.execution_state, checked.verdict, {"claims": {key: value.to_dict() for key, value in results.items()}})},
                "contracts": [], "enclosures": {}, "theorem_certificates": certificates,
                "evidence_closure": validate_evidence_closure(certificates, roots),
                "obligation_plan": {"request_ref": o["request"].ref.to_dict(), "observables": [], "claim_refs": [claim.ref.to_dict() for claim in o["claims"]]}}


class LeanLibraryChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__), "environment": self.backend.status()}),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "installed_universal_theorem_templates"))

    def check(self, claim, bundle, premise_results):
        o = LibraryTheoremLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref not in [item.ref for item in o["claims"]] or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected library claim")
        expected, proof = THEOREMS[claim.payload["theorem_id"]]
        return self.backend.check_source(audit(HEADER, expected, proof, claim.digest), claim.digest)
