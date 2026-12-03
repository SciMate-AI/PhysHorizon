module

public import PhysHorizon.Trajectory

/-! Scalar composition and a second physical link: changing constant gravity.
The rounded model uses the same release height, frame and reference time.
-/

@[expose] public section

namespace PhysHorizon.Composition

open PhysHorizon.FreeFall
noncomputable section

theorem scalar_triangle (a b c e₁ e₂ : ℝ) (h₁ : |a - b| ≤ e₁) (h₂ : |b - c| ≤ e₂) :
    |a - c| ≤ e₁ + e₂ := by
  calc
    |a - c| = |(a - b) + (b - c)| := by congr 1; ring
    _ ≤ |a - b| + |b - c| := abs_add_le _ _
    _ ≤ e₁ + e₂ := add_le_add h₁ h₂

/-- Each edge uses exactly the same intermediate scalar as its successor. -/
inductive BoundedPath : ℝ → ℝ → List ℝ → Prop where
  | nil (a : ℝ) : BoundedPath a a []
  | cons {a b c e : ℝ} {es : List ℝ} :
      |a - b| ≤ e → BoundedPath b c es → BoundedPath a c (e :: es)

theorem BoundedPath.bound {a b : ℝ} {es : List ℝ} (h : BoundedPath a b es) :
    |a - b| ≤ es.sum := by
  induction h with
  | nil a => simp
  | cons hstep _ ih => exact scalar_triangle _ _ _ _ _ hstep ih

def impactTime (H g : ℝ) : ℝ := Real.sqrt (2 * H / g)

/-- The square bounds used by the exact numerical checker also suffice in Lean. -/
theorem sqrt_enclosure (x lo hi : ℝ) (hx : 0 ≤ x) (_hlo : 0 ≤ lo) (hhi : 0 ≤ hi)
    (hlosq : lo ^ 2 ≤ x) (hhisq : x ≤ hi ^ 2) : lo ≤ Real.sqrt x ∧ Real.sqrt x ≤ hi := by
  constructor
  · nlinarith [Real.sq_sqrt hx, Real.sqrt_nonneg x]
  · nlinarith [Real.sq_sqrt hx, Real.sqrt_nonneg x]

def UniformParameterComparison (H g a b : ℝ) : Prop :=
  (0 < impactTime H a ∧
    UniformSolutionOn H a (impactTime H a) (constantPosition H a) (constantVelocity a) ∧
    constantPosition H a (impactTime H a) = 0 ∧
    (∀ t ∈ Set.Ico 0 (impactTime H a), 0 < constantPosition H a t)) ∧
  (0 < impactTime H b ∧
    UniformSolutionOn H b (impactTime H b) (constantPosition H b) (constantVelocity b) ∧
    constantPosition H b (impactTime H b) = 0 ∧
    (∀ t ∈ Set.Ico 0 (impactTime H b), 0 < constantPosition H b t)) ∧
  impactTime H g ≤ impactTime H a ∧ impactTime H a ≤ impactTime H b ∧
  |constantPosition H a (impactTime H g) - constantPosition H b (impactTime H g)| =
    (a - b) * H / g ∧
  |impactTime H a - impactTime H b| = impactTime H b - impactTime H a

theorem impactTime_antitone (H a b : ℝ) (hH : 0 < H) (hb : 0 < b) (hba : b ≤ a) :
    impactTime H a ≤ impactTime H b := by
  exact Real.sqrt_le_sqrt (div_le_div_of_nonneg_left (by positivity) hb hba)

theorem uniform_parameter_comparison (H g a b : ℝ) (hH : 0 < H) (hg : 0 < g)
    (ha : 0 < a) (hb : 0 < b) (hag : a ≤ g) (hba : b ≤ a) :
    UniformParameterComparison H g a b := by
  have hga := impactTime_antitone H g a hH ha hag
  have hab := impactTime_antitone H a b hH hb hba
  refine ⟨uniform_first_impact H a hH ha, uniform_first_impact H b hH hb, hga, hab, ?_, ?_⟩
  · have hs : (impactTime H g) ^ 2 = 2 * H / g := Real.sq_sqrt (by positivity)
    have heq : constantPosition H a (impactTime H g) - constantPosition H b (impactTime H g) =
        -((a - b) * H / g) := by
      unfold constantPosition
      rw [hs]
      ring
    rw [heq, abs_neg, abs_of_nonneg (by positivity)]
  · exact abs_of_nonpos (sub_nonpos.mpr hab) |>.trans (by ring)

/-- End-to-end position bound, including radial existence/uniqueness and both
constant-gravity solutions. `e` is the exact rational composed budget. -/
def CertifiedChainPosition (H R g b e : ℝ) : Prop :=
  CommonPreimpactDomain H R g ∧ UniformParameterComparison H g g b ∧
  ∃ (T : ℝ) (z v : ℝ → ℝ), 0 < T ∧ RadialSolutionOn H R g T z v ∧ z T = 0 ∧
    impactTime H g ≤ T ∧ |z (impactTime H g) - constantPosition H b (impactTime H g)| ≤ e

theorem certified_chain_position (H R g b e : ℝ) (hc : CommonPreimpactDomain H R g)
    (hp : CertifiedPositionBound H R g) (hu : UniformParameterComparison H g g b)
    (he : deltaGravity H R g * (2 * H / g) / 2 + (g - b) * H / g ≤ e) :
    CertifiedChainPosition H R g b e := by
  obtain ⟨T, z, v, hT, hs, hcross, hT0, hlo, hhi⟩ := hp.2
  refine ⟨hc, hu, T, z, v, hT, hs, hcross, hT0, ?_⟩
  have hb : |z (impactTime H g) - constantPosition H g (impactTime H g)| ≤
      deltaGravity H R g * (2 * H / g) / 2 := by
    unfold impactTime
    rwa [abs_of_nonneg hlo]
  exact (scalar_triangle _ _ _ _ _ hb hu.2.2.2.2.1.le).trans he

def CertifiedChainImpact (H R g b e : ℝ) : Prop :=
  CommonPreimpactDomain H R g ∧ UniformParameterComparison H g g b ∧
  ∃ (T : ℝ) (z v : ℝ → ℝ), 0 < T ∧ RadialSolutionOn H R g T z v ∧
    z T = 0 ∧ (∀ t ∈ Set.Ico 0 T, 0 < z t) ∧ v T < 0 ∧ |T - impactTime H b| ≤ e

theorem certified_chain_impact (H R g b e : ℝ) (hc : CommonPreimpactDomain H R g)
    (ht : CertifiedFirstCrossingBound H R g) (hu : UniformParameterComparison H g g b)
    (he : impactTime H g * H / R + (impactTime H b - impactTime H g) ≤ e) :
    CertifiedChainImpact H R g b e := by
  obtain ⟨T, z, v, hT, hs, hcross, hbefore, hvneg, hlo, hhi⟩ := ht.2
  refine ⟨hc, hu, T, z, v, hT, hs, hcross, hbefore, hvneg, ?_⟩
  have hb : |T - impactTime H g| ≤ impactTime H g * H / R := by
    unfold impactTime
    rwa [abs_of_nonneg hlo]
  exact (scalar_triangle _ _ _ _ _ hb hu.2.2.2.2.2.le).trans he

end
end PhysHorizon.Composition
