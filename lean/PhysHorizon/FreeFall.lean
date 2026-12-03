module

public import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Analysis.Calculus.Deriv.MeanValue
import Mathlib.Analysis.SpecialFunctions.Sqrt
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Ring

/-!
The first small, explicit semantics for the radial free-fall dialect.
Theorems quantify over real parameters and trajectories, not sampled numbers.
An ODE solution/domain witness is distinct from a comparison theorem about it.
-/

@[expose] public section

namespace PhysHorizon.FreeFall

noncomputable section

def gravity (R g z : ℝ) : ℝ := g * (R / (R + z)) ^ 2

def deltaGravity (H R g : ℝ) : ℝ := g * (1 - (R / (R + H)) ^ 2)

def AccelerationBound (H R g : ℝ) : Prop :=
  ∀ z : ℝ, 0 ≤ z → z ≤ H →
    0 ≤ g - gravity R g z ∧ g - gravity R g z ≤ deltaGravity H R g

theorem acceleration_bound (H R g : ℝ) (hH : 0 < H) (hR : 0 < R) (hg : 0 < g) :
    AccelerationBound H R g := by
  intro z hz hzH
  have hrz : 0 < R + z := by linarith
  have hrH : 0 < R + H := by linarith
  have hratio0 : 0 ≤ R / (R + z) := div_nonneg hR.le hrz.le
  have hratio1 : R / (R + z) ≤ 1 := (div_le_one hrz).2 (by linarith)
  have hratios : R / (R + H) ≤ R / (R + z) := by
    apply div_le_div_of_nonneg_left hR.le hrz
    linarith
  have hsquares : (R / (R + H)) ^ 2 ≤ (R / (R + z)) ^ 2 := by
    nlinarith [div_nonneg hR.le hrH.le]
  have hsquare1 : (R / (R + z)) ^ 2 ≤ 1 := by nlinarith
  constructor
  · unfold gravity
    nlinarith
  · unfold gravity deltaGravity
    nlinarith

/-- A derivative comparison on a closed interval, with explicit endpoint data. -/
theorem le_of_derivative_le {f q df dq : ℝ → ℝ} {T : ℝ} (hT : 0 ≤ T)
    (hf : ContinuousOn f (Set.Icc 0 T)) (hq : ContinuousOn q (Set.Icc 0 T))
    (hdf : ∀ t ∈ Set.Icc 0 T, HasDerivAt f (df t) t)
    (hdq : ∀ t ∈ Set.Icc 0 T, HasDerivAt q (dq t) t)
    (h0 : f 0 ≤ q 0) (hbound : ∀ t ∈ Set.Icc 0 T, df t ≤ dq t) : f T ≤ q T := by
  let d := fun t => q t - f t
  have hd : ContinuousOn d (Set.Icc 0 T) := hq.sub hf
  have hdiff : DifferentiableOn ℝ d (interior (Set.Icc 0 T)) := by
    intro t ht
    have ht' := interior_subset ht
    exact ((hdq t ht').sub (hdf t ht')).differentiableAt.differentiableWithinAt
  have hderiv : ∀ t ∈ interior (Set.Icc 0 T), 0 ≤ deriv d t := by
    intro t ht
    have ht' := interior_subset ht
    change 0 ≤ deriv (q - f) t
    rw [((hdq t ht').sub (hdf t ht')).deriv]
    exact sub_nonneg.mpr (hbound t ht')
  have hm := monotoneOn_of_deriv_nonneg (convex_Icc 0 T) hd hdiff hderiv
  have h := hm ⟨le_rfl, hT⟩ ⟨hT, le_rfl⟩ hT
  dsimp [d] at h
  linarith

def RadialSolutionOn (H R g T : ℝ) (z v : ℝ → ℝ) : Prop :=
  ContinuousOn z (Set.Icc 0 T) ∧ ContinuousOn v (Set.Icc 0 T) ∧
  z 0 = H ∧ v 0 = 0 ∧
  (∀ t ∈ Set.Icc 0 T, HasDerivAt z (v t) t) ∧
  (∀ t ∈ Set.Icc 0 T, HasDerivAt v (-gravity R g (z t)) t) ∧
  (∀ t ∈ Set.Icc 0 T, 0 ≤ z t ∧ z t ≤ H)

def PositionComparison (H R g : ℝ) : Prop :=
  ∀ (T : ℝ) (z v : ℝ → ℝ), 0 ≤ T → RadialSolutionOn H R g T z v →
    0 ≤ z T - (H - g * T ^ 2 / 2) ∧
    z T - (H - g * T ^ 2 / 2) ≤ deltaGravity H R g * T ^ 2 / 2

theorem position_comparison (H R g : ℝ) (hab : AccelerationBound H R g) :
    PositionComparison H R g := by
  intro T z v hT hs
  rcases hs with ⟨hz, hv, hz0, hv0, hdz, hdv, hregion⟩
  have velocity_bounds : ∀ t ∈ Set.Icc 0 T,
      -g * t ≤ v t ∧ v t ≤ (-g + deltaGravity H R g) * t := by
    intro t ht
    have subdomain : Set.Icc 0 t ⊆ Set.Icc 0 T := fun s hs => ⟨hs.1, hs.2.trans ht.2⟩
    have bounds := fun s (hs : s ∈ Set.Icc 0 t) => hab (z s) (hregion s (subdomain hs)).1 (hregion s (subdomain hs)).2
    constructor
    · apply le_of_derivative_le ht.1 (continuousOn_const.mul continuousOn_id) (hv.mono subdomain)
        (fun s _ => (hasDerivAt_id s).const_mul (-g)) (fun s hs => hdv s (subdomain hs))
      · simp [hv0]
      · intro s hs
        linarith [(bounds s hs).1]
    · apply le_of_derivative_le ht.1 (hv.mono subdomain) (continuousOn_const.mul continuousOn_id)
        (fun s hs => hdv s (subdomain hs)) (fun s _ => (hasDerivAt_id s).const_mul (-g + deltaGravity H R g))
      · simp [hv0]
      · intro s hs
        linarith [(bounds s hs).2]
  have parabola_deriv (a t : ℝ) :
      HasDerivAt (fun s : ℝ => H + a * s ^ 2 / 2) (a * t) t := by
    have h := (hasDerivAt_const t H).add (((hasDerivAt_id t).pow 2).const_mul a |>.div_const 2)
    convert h using 1
    · rfl
    · dsimp
      ring
  have lower : H + (-g) * T ^ 2 / 2 ≤ z T := by
    apply le_of_derivative_le hT (by fun_prop) hz (fun s _ => parabola_deriv (-g) s) hdz
    · simp [hz0]
    · intro t ht
      exact (velocity_bounds t ht).1
  have upper : z T ≤ H + (-g + deltaGravity H R g) * T ^ 2 / 2 := by
    apply le_of_derivative_le hT hz (by fun_prop) hdz (fun s _ => parabola_deriv (-g + deltaGravity H R g) s)
    · simp [hz0]
    · intro t ht
      exact (velocity_bounds t ht).2
  constructor <;> nlinarith

def EventComparison (H R g : ℝ) : Prop :=
  ∀ (T : ℝ) (z v : ℝ → ℝ), 0 ≤ T → RadialSolutionOn H R g T z v → z T = 0 →
    let T0 := Real.sqrt (2 * H / g)
    0 ≤ T - T0 ∧ T - T0 ≤ T0 * H / R

theorem event_comparison (H R g : ℝ) (hH : 0 < H) (hR : 0 < R) (hg : 0 < g)
    (hposition : PositionComparison H R g) : EventComparison H R g := by
  intro T z v hT hs hcross
  have hp := hposition T z v hT hs
  rw [hcross] at hp
  let T0 := Real.sqrt (2 * H / g)
  have hT0 : 0 ≤ T0 := Real.sqrt_nonneg _
  have hT0sq : T0 ^ 2 = 2 * H / g := Real.sq_sqrt (by positivity)
  have hgT0 : g * T0 ^ 2 = 2 * H := by
    rw [hT0sq]
    field_simp
  have hlow : T0 ≤ T := by
    have hsquares : T0 ^ 2 ≤ T ^ 2 := by nlinarith [hp.1]
    exact (sq_le_sq₀ hT0 hT).1 hsquares
  have hsum : 0 < R + H := by linarith
  have hmin : 0 < g - deltaGravity H R g := by
    unfold deltaGravity
    have : 0 < g * (R / (R + H)) ^ 2 := mul_pos hg (sq_pos_of_pos (div_pos hR hsum))
    nlinarith
  have hminsq : (g - deltaGravity H R g) * (T0 * (1 + H / R)) ^ 2 = 2 * H := by
    unfold deltaGravity
    have : (1 + H / R) = (R + H) / R := by field_simp
    rw [this]
    field_simp
    nlinarith [hgT0]
  have hupper0 : 0 ≤ T0 * (1 + H / R) := mul_nonneg hT0 (by positivity)
  have hupper : T ≤ T0 * (1 + H / R) := by
    have hTsq : (g - deltaGravity H R g) * T ^ 2 ≤ 2 * H := by nlinarith [hp.2]
    have hsquares : T ^ 2 ≤ (T0 * (1 + H / R)) ^ 2 := by nlinarith
    nlinarith [sq_nonneg (T - T0 * (1 + H / R))]
  constructor
  · exact sub_nonneg.mpr hlow
  · change T - Real.sqrt (2 * H / g) ≤ Real.sqrt (2 * H / g) * H / R
    change T - T0 ≤ T0 * H / R
    calc
      T - T0 ≤ T0 * (1 + H / R) - T0 := sub_le_sub_right hupper T0
      _ = T0 * H / R := by ring

end
end PhysHorizon.FreeFall
