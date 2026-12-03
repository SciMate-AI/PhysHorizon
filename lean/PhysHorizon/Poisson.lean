module

public import PhysHorizon.Contracts
public import Mathlib.Analysis.Calculus.Deriv.Polynomial
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus

@[expose] public section

namespace PhysHorizon.Poisson

noncomputable section
open Set

/-- A dimensionless strong Dirichlet problem; no solver is trusted in this definition. -/
def Solution (f u du : ℝ → ℝ) (left right : ℝ) : Prop :=
  u 0 = left ∧ u 1 = right ∧
  (∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt u (du x) x) ∧
  (∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt du (-f x) x)

/-- Existence for continuous loads, without computing a polynomial reference. -/
theorem exists_solution (f : ℝ → ℝ) (hf : Continuous f) (left right : ℝ) :
    ∃ u du, Solution f u du left right := by
  let F : ℝ → ℝ := fun x => ∫ t in (0 : ℝ)..x, -f t
  have hF (x : ℝ) : HasDerivAt F (-f x) x :=
    (hf.neg.integral_hasStrictDerivAt 0 x).hasDerivAt
  have Fc : Continuous F := continuous_iff_continuousAt.mpr (fun x => (hF x).continuousAt)
  let G : ℝ → ℝ := fun x => ∫ t in (0 : ℝ)..x, F t
  have hG (x : ℝ) : HasDerivAt G (F x) x :=
    (Fc.integral_hasStrictDerivAt 0 x).hasDerivAt
  let k := right-left-G 1
  refine ⟨fun x => left+k*x+G x, fun x => k+F x, ?_, ?_, ?_, ?_⟩
  · simp [G]
  · dsimp [k]; ring
  · intro x _
    convert (((hasDerivAt_id x).const_mul k).const_add left).add (hG x) using 1 <;>
      first | (funext y; rfl) | ring
  · intro x _
    exact (hF x).const_add k

theorem unique (f u v du dv : ℝ → ℝ) (left right : ℝ)
    (hu : Solution f u du left right) (hv : Solution f v dv left right) :
    ∀ x ∈ Icc (0 : ℝ) 1, u x = v x := by
  have hdcont : ContinuousOn (fun x => du x - dv x) (Icc (0 : ℝ) 1) := by
    intro x hx
    exact ((hu.2.2.2 x hx).continuousAt.sub (hv.2.2.2 x hx).continuousAt).continuousWithinAt
  have hd : ∀ x ∈ Icc (0 : ℝ) 1, du x - dv x = du 0 - dv 0 := by
    apply constant_of_has_deriv_right_zero hdcont
    intro x hx
    have h := (hu.2.2.2 x (mem_Icc_of_Ico hx)).sub (hv.2.2.2 x (mem_Icc_of_Ico hx))
    have hz : -f x - -f x = 0 := sub_self _
    rw [hz] at h
    exact h.hasDerivWithinAt
  let k := du 0 - dv 0
  have hecont : ContinuousOn (fun x => u x - v x - k*x) (Icc (0 : ℝ) 1) := by
    intro x hx
    exact (((hu.2.2.1 x hx).continuousAt.sub (hv.2.2.1 x hx).continuousAt).sub
      (continuousAt_const.mul continuousAt_id)).continuousWithinAt
  have he : ∀ x ∈ Icc (0 : ℝ) 1, u x - v x - k*x = u 0 - v 0 - k*0 := by
    apply constant_of_has_deriv_right_zero hecont
    intro x hx
    have h := ((hu.2.2.1 x (mem_Icc_of_Ico hx)).sub (hv.2.2.1 x (mem_Icc_of_Ico hx))).sub
      ((hasDerivAt_id x).const_mul k)
    have hz : du x - dv x - k*1 = 0 := by rw [hd x (mem_Icc_of_Ico hx)]; simp [k]
    rw [hz] at h
    exact h.hasDerivWithinAt
  have hk : k = 0 := by
    have h := he 1 (by constructor <;> norm_num)
    rw [hu.1, hv.1, hu.2.1, hv.2.1] at h
    linarith
  intro x hx
  have h := he x hx
  rw [hu.1, hv.1, hk] at h
  linarith

/-- A reference-free residual certificate. The constant 1 is conservative on
the unit interval. Neither an explicit solution nor its coefficients are premises. -/
theorem residual_stability (f u du v dv ddv : ℝ → ℝ) (left right R : ℝ)
    (hu : Solution f u du left right)
    (hv : v 0 = left ∧ v 1 = right)
    (hdv : ∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt v (dv x) x)
    (hddv : ∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt dv (ddv x) x)
    (hR : 0 ≤ R) (residual : ∀ x ∈ Icc (0 : ℝ) 1, |f x + ddv x| ≤ R) :
    ∀ x ∈ Icc (0 : ℝ) 1, |u x-v x| ≤ R ∧ |du x-dv x| ≤ R := by
  let e : ℝ → ℝ := fun x => u x-v x
  let de : ℝ → ℝ := fun x => du x-dv x
  have he : ∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt e (de x) x :=
    fun x hx => (hu.2.2.1 x hx).sub (hdv x hx)
  have hde : ∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt de (-f x-ddv x) x :=
    fun x hx => (hu.2.2.2 x hx).sub (hddv x hx)
  have e0 : e 0 = 0 := by dsimp [e]; rw [hu.1,hv.1]; ring
  have e1 : e 1 = 0 := by dsimp [e]; rw [hu.2.1,hv.2]; ring
  have ec : ContinuousOn e (Icc (0 : ℝ) 1) :=
    fun x hx => (he x hx).continuousAt.continuousWithinAt
  obtain ⟨c,hc,hc0⟩ := exists_hasDerivAt_eq_zero (by norm_num : (0 : ℝ) < 1) ec
    (e0.trans e1.symm) (fun x hx => he x ⟨hx.1.le,hx.2.le⟩)
  have dep : ∀ x ∈ Icc (0 : ℝ) 1, ‖-f x-ddv x‖ ≤ R := by
    intro x hx
    have hid : -f x-ddv x = -(f x+ddv x) := by ring
    simpa only [Real.norm_eq_abs,hid,abs_neg] using residual x hx
  have deb : ∀ x ∈ Icc (0 : ℝ) 1, |de x| ≤ R := by
    intro x hx
    have h := (convex_Icc (0 : ℝ) 1).norm_image_sub_le_of_norm_hasDerivWithin_le
      (fun z hz => (hde z hz).hasDerivWithinAt) dep ⟨hc.1.le,hc.2.le⟩ hx
    have hxc : |x-c| ≤ 1 := abs_le.mpr ⟨by linarith [hx.1,hx.2,hc.1,hc.2],by linarith [hx.1,hx.2,hc.1,hc.2]⟩
    have h' : |de x| ≤ R*|x-c| := by simpa only [Real.norm_eq_abs,hc0,sub_zero] using h
    exact h'.trans ((mul_le_mul_of_nonneg_left hxc hR).trans_eq (mul_one R))
  intro x hx
  have h := (convex_Icc (0 : ℝ) 1).norm_image_sub_le_of_norm_hasDerivWithin_le
    (fun z hz => (he z hz).hasDerivWithinAt) (fun z hz => by simpa only [Real.norm_eq_abs] using deb z hz)
    (show (0 : ℝ) ∈ Icc (0 : ℝ) 1 by constructor <;> norm_num) hx
  have h' : |e x| ≤ R*|x| := by simpa only [Real.norm_eq_abs,e0,sub_zero] using h
  have hx1 : |x| ≤ 1 := by rw [abs_of_nonneg hx.1]; exact hx.2
  exact ⟨h'.trans ((mul_le_mul_of_nonneg_left hx1 hR).trans_eq (mul_one R)),deb x hx⟩

end
end PhysHorizon.Poisson
