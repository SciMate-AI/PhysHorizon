module

public import PhysHorizon.FreeFall
public import Mathlib.Analysis.ODE.ExistUnique
import Mathlib.Analysis.Calculus.Deriv.Prod
import Mathlib.Analysis.Calculus.ContDiff.RCLike
import Mathlib.Topology.MetricSpace.Lipschitz

/-!
Existence and first-impact coverage for the radial free-fall dialect.
Clipping is used only to construct an auxiliary bounded vector field.  Its solution
is proved to satisfy the original, unclipped equations until the first surface hit.
-/

@[expose] public section

namespace PhysHorizon.FreeFall

open Set Metric
open scoped NNReal
noncomputable section

def clip (a b x : ℝ) : ℝ := max a (min b x)

theorem clip_mem {a b : ℝ} (hab : a ≤ b) (x : ℝ) : clip a b x ∈ Icc a b := by
  exact ⟨le_max_left _ _, max_le hab (min_le_left _ _)⟩

theorem clip_eq {a b x : ℝ} (hx : x ∈ Icc a b) : clip a b x = x := by
  simp [clip, min_eq_right hx.2, max_eq_right hx.1]

theorem clip_lipschitz (a b : ℝ) : LipschitzWith 1 (clip a b) :=
  (LipschitzWith.id.const_min b).const_max a

theorem gravity_smooth (H R g : ℝ) (hR : 0 < R) :
    ContDiffOn ℝ 1 (gravity R g) (Icc 0 H) := by
  unfold gravity
  apply contDiffOn_const.mul
  apply ContDiffOn.pow
  apply contDiffOn_const.div (contDiffOn_const.add contDiffOn_id)
  intro z hz
  change R + z ≠ 0
  linarith [hz.1]

theorem clipped_gravity_lipschitz (H R g : ℝ) (hH : 0 < H) (hR : 0 < R) :
    ∃ K : ℝ≥0, LipschitzWith K (fun z => gravity R g (clip 0 H z)) := by
  obtain ⟨K, hK⟩ := (gravity_smooth H R g hR).exists_lipschitzOnWith
    (by decide) (convex_Icc 0 H) isCompact_Icc
  refine ⟨K, ?_⟩
  simpa only [Function.comp_def, mul_one] using lipschitzOnWith_univ.mp
    (hK.comp (clip_lipschitz 0 H).lipschitzOnWith (fun z _ => clip_mem hH.le z))

/-- A bounded globally Lipschitz field has a trajectory on any finite interval.
The open interval is deliberately larger than the interval later used for physics. -/
theorem bounded_field_exists {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    [CompleteSpace E] (F : E → E) (x₀ : E) (B : ℝ) (hB : 0 < B)
    (K L : ℝ≥0) (hK : LipschitzWith K F) (hL : ∀ x, ‖F x‖ ≤ L) :
    ∃ p : ℝ → E, p 0 = x₀ ∧
      ∀ t ∈ Ioo (-B) B, HasDerivAt p (F (p t)) t := by
  let t₀ : Icc (-B) B := ⟨0, by constructor <;> linarith⟩
  let a : ℝ≥0 := L * ⟨B, hB.le⟩
  have hf : IsPicardLindelof (fun _ => F) t₀ x₀ a 0 L K := by
    constructor
    · intro t ht
      exact hK.lipschitzOnWith
    · intro x hx
      exact continuousOn_const
    · intro t ht x hx
      exact hL x
    · change (L : ℝ) * max (B - 0) (0 - -B) ≤ (L : ℝ) * B - 0
      simp
  obtain ⟨p, hp0, hp⟩ := hf.exists_eq_forall_mem_Icc_hasDerivWithinAt₀
  exact ⟨p, hp0, fun t ht => (hp t (Ioo_subset_Icc_self ht)).hasDerivAt
    (Icc_mem_nhds ht.1 ht.2)⟩

def boundedRadialField (H R g M : ℝ) (p : ℝ × ℝ) : ℝ × ℝ :=
  (clip (-M) M p.2, -gravity R g (clip 0 H p.1))

theorem bounded_radial_exists (H R g B M : ℝ) (hH : 0 < H) (hR : 0 < R)
    (hg : 0 < g) (hB : 0 < B) (hM : 0 < M) :
    ∃ p : ℝ → ℝ × ℝ, p 0 = (H, 0) ∧
      ∀ t ∈ Ioo (-B) B, HasDerivAt p (boundedRadialField H R g M (p t)) t := by
  obtain ⟨K, hK⟩ := clipped_gravity_lipschitz H R g hH hR
  have hlip : LipschitzWith (max 1 K) (boundedRadialField H R g M) := by
    change LipschitzWith (max 1 K)
      (fun p : ℝ × ℝ => (clip (-M) M p.2, -gravity R g (clip 0 H p.1)))
    simpa only [Function.comp_def, Pi.neg_apply, mul_one] using
      ((clip_lipschitz (-M) M).comp LipschitzWith.prod_snd).prodMk
        (hK.neg.comp LipschitzWith.prod_fst)
  apply bounded_field_exists _ (H, 0) B hB _ ⟨max M g, by positivity⟩ hlip
  intro p
  change max |clip (-M) M p.2| |-gravity R g (clip 0 H p.1)| ≤ max M g
  have hc := clip_mem (show -M ≤ M by linarith) p.2
  have hz := clip_mem hH.le p.1
  have ha := acceleration_bound H R g hH hR hg _ hz.1 hz.2
  have hg0 : 0 ≤ gravity R g (clip 0 H p.1) := by unfold gravity; positivity
  apply max_le
  · exact (abs_le.mpr hc).trans (le_max_left _ _)
  · simpa only [abs_neg, abs_of_nonneg hg0] using
      (show gravity R g (clip 0 H p.1) ≤ g by linarith).trans (le_max_right _ _)

theorem gravity_min_pos (H R g : ℝ) (hH : 0 < H) (hR : 0 < R) (hg : 0 < g) :
    0 < g - deltaGravity H R g := by
  have : 0 < g * (R / (R + H)) ^ 2 :=
    mul_pos hg (sq_pos_of_pos (div_pos hR (by linarith)))
  unfold deltaGravity
  linarith

/-- The constructed solution has the original velocity equation, and clipping of
velocity is inactive throughout the requested construction interval. -/
theorem radial_path_exists (H R g U : ℝ) (hH : 0 < H) (hR : 0 < R)
    (hg : 0 < g) (hU : 0 < U) :
    ∃ z v : ℝ → ℝ, z 0 = H ∧ v 0 = 0 ∧
      (∀ t ∈ Icc 0 U, HasDerivAt z (v t) t) ∧
      (∀ t ∈ Icc 0 U, HasDerivAt v (-gravity R g (clip 0 H (z t))) t) ∧
      (∀ t ∈ Icc 0 U, -g * t ≤ v t ∧ v t ≤ (-g + deltaGravity H R g) * t) := by
  let B := U + 1
  let M := g * B + 1
  have hB : 0 < B := by dsimp [B]; linarith
  have hM : 0 < M := by dsimp [M]; positivity
  obtain ⟨p, hp0, hp⟩ := bounded_radial_exists H R g B M hH hR hg hB hM
  let z := fun t => (p t).1
  let v := fun t => (p t).2
  have hd (t : ℝ) (ht : t ∈ Icc 0 U) := hp t (show t ∈ Ioo (-B) B by
    dsimp [B]; constructor <;> linarith [ht.1, ht.2])
  have hz0 : z 0 = H := by dsimp [z]; rw [hp0]
  have hv0 : v 0 = 0 := by dsimp [v]; rw [hp0]
  have hdz : ∀ t ∈ Icc 0 U, HasDerivAt z (clip (-M) M (v t)) t := by
    intro t ht
    exact (hasFDerivAt_fst (𝕜 := ℝ)).comp_hasDerivAt t (hd t ht)
  have hdv : ∀ t ∈ Icc 0 U, HasDerivAt v (-gravity R g (clip 0 H (z t))) t := by
    intro t ht
    exact (hasFDerivAt_snd (𝕜 := ℝ)).comp_hasDerivAt t (hd t ht)
  have hv : ContinuousOn v (Icc 0 U) := fun t ht => (hdv t ht).continuousAt.continuousWithinAt
  have hvel : ∀ t ∈ Icc 0 U, -g * t ≤ v t ∧ v t ≤ (-g + deltaGravity H R g) * t := by
    intro t ht
    have subdomain : Icc 0 t ⊆ Icc 0 U := fun s hs => ⟨hs.1, hs.2.trans ht.2⟩
    have bounds (s : ℝ) := acceleration_bound H R g hH hR hg _
      (clip_mem hH.le (z s)).1 (clip_mem hH.le (z s)).2
    constructor
    · apply le_of_derivative_le ht.1 (by fun_prop) (hv.mono subdomain)
        (fun s _ => (hasDerivAt_id s).const_mul (-g)) (fun s hs => hdv s (subdomain hs))
      · simp [hv0]
      · intro s hs
        linarith [(bounds s).1]
    · apply le_of_derivative_le ht.1 (hv.mono subdomain) (by fun_prop)
        (fun s hs => hdv s (subdomain hs))
        (fun s _ => (hasDerivAt_id s).const_mul (-g + deltaGravity H R g))
      · simp [hv0]
      · intro s hs
        linarith [(bounds s).2]
  refine ⟨z, v, hz0, hv0, ?_, hdv, hvel⟩
  intro t ht
  have hm := gravity_min_pos H R g hH hR hg
  have hc : v t ∈ Icc (-M) M := by
    have hb := hvel t ht
    have htB : t ≤ B := by dsimp [B]; linarith [ht.2]
    have hgt := mul_le_mul_of_nonneg_left htB hg.le
    have hnegative : (-g + deltaGravity H R g) * t ≤ 0 :=
      mul_nonpos_of_nonpos_of_nonneg (by linarith) ht.1
    dsimp [M]
    constructor <;> linarith
  simpa only [clip_eq hc] using hdz t ht

theorem radial_first_impact_exists (H R g : ℝ) (hH : 0 < H) (hR : 0 < R)
    (hg : 0 < g) :
    ∃ (T : ℝ) (z v : ℝ → ℝ), 0 < T ∧ RadialSolutionOn H R g T z v ∧
      z T = 0 ∧ (∀ t ∈ Ico 0 T, 0 < z t) ∧ Real.sqrt (2 * H / g) ≤ T := by
  let m := g - deltaGravity H R g
  have hm : 0 < m := gravity_min_pos H R g hH hR hg
  let U := Real.sqrt (2 * H / m) + 1
  have hU : 0 < U := by dsimp [U]; positivity
  obtain ⟨z, v, hz0, hv0, hdz, hdv, hvel⟩ := radial_path_exists H R g U hH hR hg hU
  have hz : ContinuousOn z (Icc 0 U) := fun t ht => (hdz t ht).continuousAt.continuousWithinAt
  have hv : ContinuousOn v (Icc 0 U) := fun t ht => (hdv t ht).continuousAt.continuousWithinAt
  have hvneg : ∀ t ∈ Ioc 0 U, v t < 0 := by
    intro t ht
    have hb := (hvel t ⟨ht.1.le, ht.2⟩).2
    have hn : (-g + deltaGravity H R g) * t < 0 :=
      mul_neg_of_neg_of_pos (by dsimp [m] at hm; linarith) ht.1
    linarith
  have hanti : StrictAntiOn z (Icc 0 U) := by
    apply strictAntiOn_of_deriv_neg (convex_Icc 0 U) hz
    intro t ht
    rw [interior_Icc] at ht
    rw [(hdz t ⟨ht.1.le, ht.2.le⟩).deriv]
    exact hvneg t ⟨ht.1, ht.2.le⟩
  have hupper : z U ≤ H - m * U ^ 2 / 2 := by
    have hdq (t : ℝ) : HasDerivAt (fun s : ℝ => H - m * s ^ 2 / 2) (-m * t) t := by
      have hd := (hasDerivAt_const t H).sub (((hasDerivAt_id t).pow 2).const_mul m |>.div_const 2)
      convert hd using 1
      · rfl
      · dsimp; ring
    apply le_of_derivative_le hU.le hz (by fun_prop) hdz (fun t _ => hdq t)
    · simp [hz0]
    · intro t ht
      convert (hvel t ht).2 using 1
      dsimp [m]
      ring
  have hzU : z U < 0 := by
    have hs : (Real.sqrt (2 * H / m)) ^ 2 = 2 * H / m := Real.sq_sqrt (by positivity)
    have hms : m * (Real.sqrt (2 * H / m)) ^ 2 = 2 * H := by
      rw [hs]; field_simp
    have hn := Real.sqrt_nonneg (2 * H / m)
    dsimp [U] at hupper
    nlinarith
  obtain ⟨T, hT, hcross⟩ := intermediate_value_Icc' hU.le hz
    (show (0 : ℝ) ∈ Icc (z U) (z 0) by rw [hz0]; exact ⟨hzU.le, hH.le⟩)
  have hTpos : 0 < T := by
    have hne : T ≠ 0 := by intro he; rw [he, hz0] at hcross; linarith
    exact lt_of_le_of_ne hT.1 (Ne.symm hne)
  have hsub : Icc 0 T ⊆ Icc 0 U := fun t ht => ⟨ht.1, ht.2.trans hT.2⟩
  have hregion : ∀ t ∈ Icc 0 T, 0 ≤ z t ∧ z t ≤ H := by
    intro t ht
    constructor
    · rw [← hcross]
      exact hanti.antitoneOn (hsub ht) hT ht.2
    · rw [← hz0]
      exact hanti.antitoneOn ⟨le_rfl, hU.le⟩ (hsub ht) ht.1
  have hs : RadialSolutionOn H R g T z v := by
    refine ⟨hz.mono hsub, hv.mono hsub, hz0, hv0, fun t ht => hdz t (hsub ht), ?_, hregion⟩
    intro t ht
    simpa only [clip_eq (hregion t ht)] using hdv t (hsub ht)
  refine ⟨T, z, v, hTpos, hs, hcross, ?_, ?_⟩
  · intro t ht
    rw [← hcross]
    exact hanti (hsub ⟨ht.1, ht.2.le⟩) hT ht.2
  · exact (sub_nonneg.mp ((event_comparison H R g hH hR hg
      (position_comparison H R g (acceleration_bound H R g hH hR hg))) T z v hTpos.le hs hcross).1)

theorem RadialSolutionOn.restrict {H R g T S : ℝ} {z v : ℝ → ℝ}
    (hs : RadialSolutionOn H R g T z v) (hST : S ≤ T) :
    RadialSolutionOn H R g S z v := by
  rcases hs with ⟨hz, hv, hz0, hv0, hdz, hdv, hregion⟩
  have hsub : Icc 0 S ⊆ Icc 0 T := fun t ht => ⟨ht.1, ht.2.trans hST⟩
  exact ⟨hz.mono hsub, hv.mono hsub, hz0, hv0,
    fun t ht => hdz t (hsub ht), fun t ht => hdv t (hsub ht), fun t ht => hregion t (hsub ht)⟩

theorem radial_solution_unique (H R g T : ℝ) (hH : 0 < H) (hR : 0 < R)
    (z v q w : ℝ → ℝ) (hs : RadialSolutionOn H R g T z v)
    (hq : RadialSolutionOn H R g T q w) :
    ∀ t ∈ Icc 0 T, z t = q t ∧ v t = w t := by
  obtain ⟨K, hK⟩ := clipped_gravity_lipschitz H R g hH hR
  let F := fun p : ℝ × ℝ => (p.2, -gravity R g (clip 0 H p.1))
  have hF : LipschitzWith (max 1 K) F := by
    simpa only [F, Function.comp_def, Pi.neg_apply, mul_one] using
      LipschitzWith.prod_snd.prodMk (hK.neg.comp LipschitzWith.prod_fst)
  rcases hs with ⟨hz, hv, hz0, hv0, hdz, hdv, hregion⟩
  rcases hq with ⟨hq, hw, hq0, hw0, hdq, hdw, hqregion⟩
  have hp : EqOn (fun t => (z t, v t)) (fun t => (q t, w t)) (Icc 0 T) := by
    apply ODE_solution_unique (v := fun _ => F) (fun _ => hF) (hz.prodMk hv) _ (hq.prodMk hw) _
    · simp [hz0, hv0, hq0, hw0]
    · intro t ht
      change HasDerivWithinAt (fun s => (z s, v s)) (v t, -gravity R g (clip 0 H (z t))) (Ici t) t
      rw [clip_eq (hregion t ⟨ht.1, ht.2.le⟩)]
      exact ((hdz t ⟨ht.1, ht.2.le⟩).prodMk (hdv t ⟨ht.1, ht.2.le⟩)).hasDerivWithinAt
    · intro t ht
      change HasDerivWithinAt (fun s => (q s, w s)) (w t, -gravity R g (clip 0 H (q t))) (Ici t) t
      rw [clip_eq (hqregion t ⟨ht.1, ht.2.le⟩)]
      exact ((hdq t ⟨ht.1, ht.2.le⟩).prodMk (hdw t ⟨ht.1, ht.2.le⟩)).hasDerivWithinAt
  intro t ht
  exact ⟨congrArg Prod.fst (hp ht), congrArg Prod.snd (hp ht)⟩

theorem radial_solution_strictAnti (H R g T : ℝ) (hH : 0 < H) (hR : 0 < R)
    (hg : 0 < g) (z v : ℝ → ℝ) (hs : RadialSolutionOn H R g T z v) :
    StrictAntiOn z (Icc 0 T) := by
  rcases hs with ⟨hz, hv, hz0, hv0, hdz, hdv, hregion⟩
  have hm := gravity_min_pos H R g hH hR hg
  apply strictAntiOn_of_deriv_neg (convex_Icc 0 T) hz
  intro t ht
  rw [interior_Icc] at ht
  rw [(hdz t ⟨ht.1.le, ht.2.le⟩).deriv]
  have hsub : Icc 0 t ⊆ Icc 0 T := fun s hs => ⟨hs.1, hs.2.trans ht.2.le⟩
  have hb : v t ≤ (-g + deltaGravity H R g) * t := by
    apply le_of_derivative_le ht.1.le (hv.mono hsub) (by fun_prop)
      (fun s hs => hdv s (hsub hs))
      (fun s _ => (hasDerivAt_id s).const_mul (-g + deltaGravity H R g))
    · simp [hv0]
    · intro s hs
      have ha := acceleration_bound H R g hH hR hg (z s)
        (hregion s (hsub hs)).1 (hregion s (hsub hs)).2
      linarith [ha.2]
  exact hb.trans_lt (mul_neg_of_neg_of_pos (by linarith) ht.1)

theorem radial_impact_velocity_neg (H R g T : ℝ) (hH : 0 < H) (hR : 0 < R)
    (hg : 0 < g) (hT : 0 < T) (z v : ℝ → ℝ) (hs : RadialSolutionOn H R g T z v) :
    v T < 0 := by
  rcases hs with ⟨_, hv, _, hv0, _, hdv, hregion⟩
  have hm := gravity_min_pos H R g hH hR hg
  have hb : v T ≤ (-g + deltaGravity H R g) * T := by
    apply le_of_derivative_le hT.le hv (by fun_prop) hdv
      (fun s _ => (hasDerivAt_id s).const_mul (-g + deltaGravity H R g))
    · simp [hv0]
    · intro s hs
      have ha := acceleration_bound H R g hH hR hg (z s) (hregion s hs).1 (hregion s hs).2
      linarith [ha.2]
  exact hb.trans_lt (mul_neg_of_neg_of_pos (by linarith) hT)

def constantPosition (H g t : ℝ) : ℝ := H - g * t ^ 2 / 2
def constantVelocity (g t : ℝ) : ℝ := -g * t

def UniformSolutionOn (H g T : ℝ) (z v : ℝ → ℝ) : Prop :=
  ContinuousOn z (Icc 0 T) ∧ ContinuousOn v (Icc 0 T) ∧ z 0 = H ∧ v 0 = 0 ∧
  (∀ t ∈ Icc 0 T, HasDerivAt z (v t) t) ∧
  (∀ t ∈ Icc 0 T, HasDerivAt v (-g) t) ∧
  (∀ t ∈ Icc 0 T, 0 ≤ z t ∧ z t ≤ H)

theorem constant_position_deriv (H g t : ℝ) :
    HasDerivAt (constantPosition H g) (constantVelocity g t) t := by
  have hd := (hasDerivAt_const t H).sub (((hasDerivAt_id t).pow 2).const_mul g |>.div_const 2)
  convert hd using 1
  · rfl
  · dsimp [constantVelocity]; ring

theorem constant_velocity_deriv (g t : ℝ) : HasDerivAt (constantVelocity g) (-g) t := by
  have hd := (hasDerivAt_id t).const_mul (-g)
  convert hd using 1
  · rfl
  · simp

theorem uniform_solution_unique (H g T : ℝ) (z v : ℝ → ℝ)
    (hs : UniformSolutionOn H g T z v) :
    ∀ t ∈ Icc 0 T, z t = constantPosition H g t ∧ v t = constantVelocity g t := by
  rcases hs with ⟨hz, hv, hz0, hv0, hdz, hdv, _⟩
  have hvel : ∀ t ∈ Icc 0 T, v t = constantVelocity g t := by
    intro t ht
    have subdomain : Icc 0 t ⊆ Icc 0 T := fun s hs => ⟨hs.1, hs.2.trans ht.2⟩
    apply le_antisymm
    · apply le_of_derivative_le ht.1 (hv.mono subdomain) (by fun_prop)
        (fun s hs => hdv s (subdomain hs)) (fun s _ => (hasDerivAt_id s).const_mul (-g))
      · simp [hv0]
      · intros; simp
    · apply le_of_derivative_le ht.1 (by fun_prop) (hv.mono subdomain)
        (fun s _ => (hasDerivAt_id s).const_mul (-g)) (fun s hs => hdv s (subdomain hs))
      · simp [hv0]
      · intros; simp
  intro t ht
  refine ⟨?_, hvel t ht⟩
  have subdomain : Icc 0 t ⊆ Icc 0 T := fun s hs => ⟨hs.1, hs.2.trans ht.2⟩
  apply le_antisymm
  · apply le_of_derivative_le ht.1 (hz.mono subdomain) (by unfold constantPosition; fun_prop)
      (fun s hs => hdz s (subdomain hs)) (fun s _ => constant_position_deriv H g s)
    · simp [hz0, constantPosition]
    · intro s hs; exact (hvel s (subdomain hs)).le
  · apply le_of_derivative_le ht.1 (by unfold constantPosition; fun_prop) (hz.mono subdomain)
      (fun s _ => constant_position_deriv H g s) (fun s hs => hdz s (subdomain hs))
    · simp [hz0, constantPosition]
    · intro s hs; exact (hvel s (subdomain hs)).ge

theorem uniform_first_impact (H g : ℝ) (hH : 0 < H) (hg : 0 < g) :
    let T0 := Real.sqrt (2 * H / g)
    0 < T0 ∧ UniformSolutionOn H g T0 (constantPosition H g) (constantVelocity g) ∧
      constantPosition H g T0 = 0 ∧
      (∀ t ∈ Ico 0 T0, 0 < constantPosition H g t) := by
  dsimp
  let T0 := Real.sqrt (2 * H / g)
  have ht0 : 0 < T0 := Real.sqrt_pos.mpr (by positivity)
  have hsq : T0 ^ 2 = 2 * H / g := Real.sq_sqrt (by positivity)
  have hgsq : g * T0 ^ 2 = 2 * H := by rw [hsq]; field_simp
  have hs : UniformSolutionOn H g T0 (constantPosition H g) (constantVelocity g) := by
    refine ⟨by unfold constantPosition; fun_prop, by unfold constantVelocity; fun_prop,
      by simp [constantPosition], by simp [constantVelocity],
      fun t _ => constant_position_deriv H g t,
      fun t _ => constant_velocity_deriv g t, ?_⟩
    intro t ht
    have htsq : t ^ 2 ≤ T0 ^ 2 := (sq_le_sq₀ ht.1 ht0.le).mpr ht.2
    dsimp [constantPosition]
    constructor <;> nlinarith [sq_nonneg t]
  refine ⟨ht0, hs, ?_, ?_⟩
  · change H - g * T0 ^ 2 / 2 = 0
    linarith
  · intro t ht
    have htsq : t ^ 2 < T0 ^ 2 := (sq_lt_sq₀ ht.1 ht0.le).mpr ht.2
    dsimp [constantPosition]
    nlinarith

theorem radial_first_impact_unique (H R g T S : ℝ) (hH : 0 < H) (hR : 0 < R)
    (hg : 0 < g) (hT : 0 < T) (hS : 0 < S) (z v q w : ℝ → ℝ)
    (hz : RadialSolutionOn H R g T z v) (hq : RadialSolutionOn H R g S q w)
    (hzT : z T = 0) (hqS : q S = 0) : S = T := by
  rcases le_total S T with hST | hTS
  · by_contra hne
    have hlt : S < T := lt_of_le_of_ne hST hne
    have heq := (radial_solution_unique H R g S hH hR z v q w (hz.restrict hST) hq S ⟨hS.le, le_rfl⟩).1
    have ha := radial_solution_strictAnti H R g T hH hR hg z v hz
      ⟨hS.le, hST⟩ ⟨hT.le, le_rfl⟩ hlt
    rw [hzT, heq, hqS] at ha
    exact (lt_irrefl 0 ha)
  · by_contra hne
    have hlt : T < S := lt_of_le_of_ne hTS (Ne.symm hne)
    have heq := (radial_solution_unique H R g T hH hR z v q w hz (hq.restrict hTS) T ⟨hT.le, le_rfl⟩).1
    have ha := radial_solution_strictAnti H R g S hH hR hg q w hq
      ⟨hT.le, hTS⟩ ⟨hS.le, le_rfl⟩ hlt
    rw [hqS, ← heq, hzT] at ha
    exact (lt_irrefl 0 ha)

/-- Existence, unique physical trajectories on overlap, and a unique first
surface hit; the constant-gravity hit lies in the radial pre-impact domain. -/
def CommonPreimpactDomain (H R g : ℝ) : Prop :=
  let T0 := Real.sqrt (2 * H / g)
  (∃ (T : ℝ) (z v : ℝ → ℝ), 0 < T ∧ RadialSolutionOn H R g T z v ∧
    z T = 0 ∧ (∀ t ∈ Ico 0 T, 0 < z t) ∧ T0 ≤ T ∧ v T < 0 ∧
    (∀ (S : ℝ) (q w : ℝ → ℝ), RadialSolutionOn H R g S q w →
      ∀ t ∈ Icc 0 (min S T), z t = q t ∧ v t = w t) ∧
    (∀ (S : ℝ) (q w : ℝ → ℝ), 0 < S → RadialSolutionOn H R g S q w → q S = 0 → S = T)) ∧
  (0 < T0 ∧ UniformSolutionOn H g T0 (constantPosition H g) (constantVelocity g) ∧
    constantPosition H g T0 = 0 ∧ (∀ t ∈ Ico 0 T0, 0 < constantPosition H g t)) ∧
  (∀ (S : ℝ) (q w : ℝ → ℝ), UniformSolutionOn H g S q w →
    ∀ t ∈ Icc 0 S, q t = constantPosition H g t ∧ w t = constantVelocity g t)

theorem common_preimpact_domain (H R g : ℝ) (hH : 0 < H) (hR : 0 < R) (hg : 0 < g) :
    CommonPreimpactDomain H R g := by
  obtain ⟨T, z, v, hT, hs, hcross, hbefore, hT0⟩ := radial_first_impact_exists H R g hH hR hg
  refine ⟨⟨T, z, v, hT, hs, hcross, hbefore, hT0,
    radial_impact_velocity_neg H R g T hH hR hg hT z v hs, ?_, ?_⟩,
    uniform_first_impact H g hH hg, uniform_solution_unique H g⟩
  · intro S q w hq t ht
    exact radial_solution_unique H R g (min S T) hH hR z v q w
      (hs.restrict (min_le_right _ _)) (hq.restrict (min_le_left _ _)) t ht
  · intro S q w hS hq hqS
    exact radial_first_impact_unique H R g T S hH hR hg hT hS z v q w hs hq hcross hqS

/-- A non-vacuous position comparison: existence of the trajectories and domain
coverage is part of the certified statement, not an unproved premise. -/
def CertifiedPositionBound (H R g : ℝ) : Prop :=
  CommonPreimpactDomain H R g ∧
  ∃ (T : ℝ) (z v : ℝ → ℝ), 0 < T ∧ RadialSolutionOn H R g T z v ∧ z T = 0 ∧
    let T0 := Real.sqrt (2 * H / g)
    T0 ≤ T ∧ 0 ≤ z T0 - constantPosition H g T0 ∧
      z T0 - constantPosition H g T0 ≤ deltaGravity H R g * (2 * H / g) / 2

theorem certified_position_bound (H R g : ℝ) (hc : CommonPreimpactDomain H R g)
    (hp : PositionComparison H R g) : CertifiedPositionBound H R g := by
  obtain ⟨T, z, v, hT, hs, hcross, _, hT0, _, _, _⟩ := hc.1
  have hb := hp (Real.sqrt (2 * H / g)) z v (Real.sqrt_nonneg _) (hs.restrict hT0)
  rw [Real.sq_sqrt (Real.sqrt_pos.mp hc.2.1.1).le] at hb
  refine ⟨hc, T, z, v, hT, hs, hcross, hT0, ?_⟩
  simpa only [constantPosition, Real.sq_sqrt (Real.sqrt_pos.mp hc.2.1.1).le] using hb

def CertifiedFirstCrossingBound (H R g : ℝ) : Prop :=
  CommonPreimpactDomain H R g ∧
  ∃ (T : ℝ) (z v : ℝ → ℝ), 0 < T ∧ RadialSolutionOn H R g T z v ∧
    z T = 0 ∧ (∀ t ∈ Ico 0 T, 0 < z t) ∧ v T < 0 ∧
    let T0 := Real.sqrt (2 * H / g)
    0 ≤ T - T0 ∧ T - T0 ≤ T0 * H / R

theorem certified_first_crossing_bound (H R g : ℝ) (hc : CommonPreimpactDomain H R g)
    (he : EventComparison H R g) : CertifiedFirstCrossingBound H R g := by
  obtain ⟨T, z, v, hT, hs, hcross, hbefore, _, hvneg, _, _⟩ := hc.1
  exact ⟨hc, T, z, v, hT, hs, hcross, hbefore, hvneg, he T z v hT.le hs hcross⟩

end
end PhysHorizon.FreeFall
