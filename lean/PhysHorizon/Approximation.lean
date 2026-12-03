module

public import PhysHorizon.Modeling
public import PhysHorizon.Contracts
public import PhysHorizon.Probability
public import Mathlib.Analysis.ODE.Gronwall

@[expose] public section

namespace PhysHorizon.Approximation

/-- Monotone affine error transformers, ordered in execution order. -/
structure Transformer where
  gain : ℝ
  offset : ℝ
  gain_nonneg : 0 ≤ gain
  offset_nonneg : 0 ≤ offset

def Transformer.apply (t : Transformer) (e : ℝ) := t.gain * e + t.offset
def Transformer.identity : Transformer := ⟨1, 0, by norm_num, le_rfl⟩
def Transformer.then (f g : Transformer) : Transformer :=
  ⟨g.gain*f.gain, g.gain*f.offset+g.offset, mul_nonneg g.gain_nonneg f.gain_nonneg,
    add_nonneg (mul_nonneg g.gain_nonneg f.offset_nonneg) g.offset_nonneg⟩

theorem Transformer.then_apply (f g : Transformer) (e : ℝ) :
    (f.then g).apply e = g.apply (f.apply e) := by simp [Transformer.then, Transformer.apply]; ring

theorem Transformer.monotone (f : Transformer) : Monotone f.apply := by
  intro a b h
  exact add_le_add (mul_le_mul_of_nonneg_left h f.gain_nonneg) le_rfl

theorem Transformer.assoc (f g h : Transformer) : (f.then g).then h = f.then (g.then h) := by
  cases f; cases g; cases h
  simp only [Transformer.then, Transformer.mk.injEq]
  constructor <;> ring

theorem Transformer.identity_left (f : Transformer) : Transformer.identity.then f = f := by
  cases f; simp [Transformer.then, Transformer.identity]

theorem Transformer.identity_right (f : Transformer) : f.then Transformer.identity = f := by
  cases f; simp [Transformer.then, Transformer.identity]

def Bound {X Y : Type*} [PseudoMetricSpace Y] (D : Set X) (f g : X → Y) (ε : ℝ) : Prop :=
  ∀ x ∈ D, dist (f x) (g x) ≤ ε

theorem restrict {X Y : Type*} [PseudoMetricSpace Y] {D E : Set X} {f g : X → Y} {ε : ℝ}
    (h : Bound D f g ε) (hED : E ⊆ D) : Bound E f g ε := fun x hx => h x (hED hx)

theorem triangle {X Y : Type*} [PseudoMetricSpace Y] {D : Set X} {f g h : X → Y} {ε δ : ℝ}
    (hfg : Bound D f g ε) (hgh : Bound D g h δ) : Bound D f h (ε+δ) := by
  intro x hx
  exact (dist_triangle _ (g x) _).trans (add_le_add (hfg x hx) (hgh x hx))

/-- Image coverage is explicit; q and r may themselves differ by delta. -/
theorem transport {X Y Z : Type*} [PseudoMetricSpace Y] [PseudoMetricSpace Z]
    {D : Set X} {C : Set Y} {f g : X → Y} {q r : Y → Z} {ε L δ : ℝ}
    (h : Bound D f g ε) (hL : 0 ≤ L)
    (coverF : ∀ x ∈ D, f x ∈ C) (coverG : ∀ x ∈ D, g x ∈ C)
    (lip : ∀ a ∈ C, ∀ b ∈ C, dist (q a) (q b) ≤ L*dist a b)
    (approx : Bound C q r δ) : Bound D (q ∘ f) (r ∘ g) (L*ε+δ) := by
  intro x hx
  calc
    dist (q (f x)) (r (g x)) ≤ dist (q (f x)) (q (g x)) + dist (q (g x)) (r (g x)) := dist_triangle _ _ _
    _ ≤ L*dist (f x) (g x) + δ := add_le_add (lip _ (coverF x hx) _ (coverG x hx)) (approx _ (coverG x hx))
    _ ≤ L*ε+δ := add_le_add (mul_le_mul_of_nonneg_left (h x hx) hL) le_rfl

theorem cover {X Y : Type*} [PseudoMetricSpace Y] {D : Set X} {cells : List (Set X)}
    {f g : X → Y} {ε : ℝ} (coverage : ∀ x ∈ D, ∃ C ∈ cells, x ∈ C)
    (localBounds : ∀ C ∈ cells, Bound C f g ε) : Bound D f g ε := by
  intro x hx
  obtain ⟨C, hC, hxC⟩ := coverage x hx
  exact localBounds C hC x hxC

/-- Proof rules are indexed by their exact domain, maps and error. Output types
may change at transport nodes; leaf proofs are the only trusted entry points. -/
inductive Derivation (X : Type) : {Y : Type} → [PseudoMetricSpace Y] →
    (D : Set X) → (f g : X → Y) → (ε : ℝ) → Prop where
  | leaf {Y : Type} [PseudoMetricSpace Y] {D : Set X} {f g : X → Y} {ε : ℝ} :
      Bound D f g ε → Derivation X D f g ε
  | triangle {Y : Type} [PseudoMetricSpace Y] {D : Set X} {f g h : X → Y} {ε δ : ℝ} :
      Derivation X D f g ε → Derivation X D g h δ → Derivation X D f h (ε+δ)
  | restrict {Y : Type} [PseudoMetricSpace Y] {D E : Set X} {f g : X → Y} {ε : ℝ} :
      Derivation X D f g ε → E ⊆ D → Derivation X E f g ε
  | weaken {Y : Type} [PseudoMetricSpace Y] {D : Set X} {f g : X → Y} {ε δ : ℝ} :
      Derivation X D f g ε → ε ≤ δ → Derivation X D f g δ
  | transport {Y Z : Type} [PseudoMetricSpace Y] [PseudoMetricSpace Z]
      {D : Set X} {C : Set Y} {f g : X → Y} {q r : Y → Z} {ε L δ : ℝ} :
      Derivation X D f g ε → 0 ≤ L →
      (∀ x ∈ D, f x ∈ C) → (∀ x ∈ D, g x ∈ C) →
      (∀ a ∈ C, ∀ b ∈ C, dist (q a) (q b) ≤ L*dist a b) →
      Bound C q r δ → Derivation X D (q ∘ f) (r ∘ g) (L*ε+δ)
  | cover {Y : Type} [PseudoMetricSpace Y] {D : Set X} {cells : List (Set X)}
      {f g : X → Y} {ε : ℝ} :
      (∀ x ∈ D, ∃ C ∈ cells, x ∈ C) →
      (∀ C ∈ cells, Derivation X C f g ε) → Derivation X D f g ε

theorem Derivation.sound {X Y : Type} [PseudoMetricSpace Y] {D : Set X}
    {f g : X → Y} {ε : ℝ} (d : Derivation X D f g ε) : Bound D f g ε := by
  induction d with
  | leaf h => exact h
  | triangle _ _ ih₁ ih₂ => exact PhysHorizon.Approximation.triangle ih₁ ih₂
  | restrict _ sub ih => exact PhysHorizon.Approximation.restrict ih sub
  | weaken _ le ih => exact fun x hx => (ih x hx).trans le
  | transport _ hL hf hg lip approx ih => exact PhysHorizon.Approximation.transport ih hL hf hg lip approx
  | cover coverage _ ih => exact PhysHorizon.Approximation.cover coverage ih

/-- Embed certified maps into the same realization semantics used by model builders. -/
def mapModel {X Y : Type*} (D : Set X) (f : X → Y) : Modeling.Model X Y :=
  ⟨fun _ => ⟨id, fun _ _ => True⟩, .truth, fun _ => True, fun x => x ∈ D,
    fun _ => True, f⟩

theorem mapModel_realizes {X Y : Type*} (D : Set X) (f : X → Y) (x : X) :
    (mapModel D f).realizes x ↔ x ∈ D := by
  simp [Modeling.Model.realizes, mapModel, Scenario.denote]

def modelApproximation {X Y : Type*} [PseudoMetricSpace Y] {D : Set X}
    {f g : X → Y} {ε : ℝ} (h : Bound D f g ε) :
    Modeling.Approximation (mapModel D f) (mapModel D g) ε where
  relation x y := x = y
  total x hx := ⟨x, (mapModel_realizes D g x).mpr ((mapModel_realizes D f x).mp hx), rfl⟩
  bound x y hx _ hxy := by
    subst y
    exact h x ((mapModel_realizes D f x).mp hx)

/-- Probabilistic transport keeps the shared event space; no independence claim. -/
theorem probabilistic_transport {Ω Y Z : Type*} [PseudoMetricSpace Y] [PseudoMetricSpace Z]
    {f g : Ω → Y} {q r : Y → Z} {A B : Set Ω} {ε L δ : ℝ}
    (hfg : ∀ x, x ∉ A → dist (f x) (g x) ≤ ε) (hL : 0 ≤ L)
    (lip : ∀ a b, dist (q a) (q b) ≤ L*dist a b)
    (hqr : ∀ x, x ∉ B → dist (q (g x)) (r (g x)) ≤ δ) :
    ∀ x, x ∉ A ∪ B → dist (q (f x)) (r (g x)) ≤ L*ε+δ := by
  intro x hx
  exact (dist_triangle _ (q (g x)) _).trans (add_le_add
    ((lip _ _).trans (mul_le_mul_of_nonneg_left (hfg x (fun ha => hx (Or.inl ha))) hL))
    (hqr x (fun hb => hx (Or.inr hb))))

/-- Combine metric transport with an actual measure bound on its failure event. -/
theorem probabilistic_failure {Ω Y Z : Type*} [MeasurableSpace Ω]
    [PseudoMetricSpace Y] [PseudoMetricSpace Z]
    (μ : MeasureTheory.Measure Ω) [MeasureTheory.IsProbabilityMeasure μ]
    {f g : Ω → Y} {q r : Y → Z} {A B : Set Ω} {ε L δ pA pB : ℝ}
    (hfg : ∀ x, x ∉ A → dist (f x) (g x) ≤ ε) (hL : 0 ≤ L)
    (lip : ∀ a b, dist (q a) (q b) ≤ L*dist a b)
    (hqr : ∀ x, x ∉ B → dist (q (g x)) (r (g x)) ≤ δ)
    (hA : μ.real A ≤ pA) (hB : μ.real B ≤ pB) :
    μ.real {x | L*ε+δ < dist (q (f x)) (r (g x))} ≤ pA+pB := by
  have sub : {x | L*ε+δ < dist (q (f x)) (r (g x))} ⊆ A ∪ B := by
    intro x hx
    by_contra hn
    exact (not_lt_of_ge (probabilistic_transport hfg hL lip hqr x hn)) hx
  exact (MeasureTheory.measureReal_mono sub).trans
    (PhysHorizon.Probability.union_failure μ A B pA pB hA hB)

/-- General nonlinear real observables: certify their derivative on an interval. -/
theorem derivative_transport {q : ℝ → ℝ} {a b L : ℝ}
    (hq : ∀ x ∈ Set.Icc a b, DifferentiableAt ℝ q x)
    (hd : ∀ x ∈ Set.Icc a b, ‖deriv q x‖ ≤ L) :
    ∀ x ∈ Set.Icc a b, ∀ y ∈ Set.Icc a b, |q x-q y| ≤ L*|x-y| := by
  intro x hx y hy
  simpa only [Real.norm_eq_abs] using
    (convex_Icc a b).norm_image_sub_le_of_norm_deriv_le hq hd hy hx

/-- Horner recursion proves arbitrary finite polynomial sensitivity. -/
theorem horner_lipschitz (a x y u v L M : ℝ)
    (_hL : 0 ≤ L) (hy : |y| ≤ M) (hu : |u| ≤ L)
    (hv : |u-v| ≤ L*|x-y|) :
    |(a+x*u)-(a+y*v)| ≤ (L+M*L)*|x-y| := by
  have he : (a+x*u)-(a+y*v) = (x-y)*u+y*(u-v) := by ring
  rw [he]
  calc
    |(x-y)*u+y*(u-v)| ≤ |(x-y)*u|+|y*(u-v)| := abs_add_le _ _
    _ = |x-y| * |u| + |y| * |u-v| := by rw [abs_mul, abs_mul]
    _ ≤ |x-y| * L+M*(L * |x-y|) := add_le_add
      (mul_le_mul_of_nonneg_left hu (abs_nonneg _))
      (mul_le_mul hy hv (abs_nonneg _) (le_trans (abs_nonneg _) hy))
    _ = (L+M*L) * |x-y| := by ring

/-- One-step stability plus local error yields a global accumulated bound. -/
theorem recurrence {e b L δ : ℕ → ℝ} (he : e 0 ≤ b 0)
    (hL : ∀ n, 0 ≤ L n) (step : ∀ n, e (n+1) ≤ L n * e n + δ n)
    (budget : ∀ n, b (n+1) = L n * b n + δ n) : ∀ n, e n ≤ b n := by
  intro n
  induction n with
  | zero => exact he
  | succ n ih =>
      rw [budget n]
      exact (step n).trans (add_le_add (mul_le_mul_of_nonneg_left ih (hL n)) le_rfl)

/-- Vector-valued dynamical error, with all continuity/derivative obligations exposed. -/
theorem dynamical_bound {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    {f df : ℝ → E} {δ K ε a b : ℝ}
    (hf : ContinuousOn f (Set.Icc a b))
    (hd : ∀ x ∈ Set.Ico a b, HasDerivWithinAt f (df x) (Set.Ici x) x)
    (initial : ‖f a‖ ≤ δ) (residual : ∀ x ∈ Set.Ico a b, ‖df x‖ ≤ K*‖f x‖+ε) :
    ∀ x ∈ Set.Icc a b, ‖f x‖ ≤ gronwallBound δ K ε (x-a) :=
  norm_le_gronwallBound_of_norm_deriv_right_le hf hd initial residual

end PhysHorizon.Approximation
