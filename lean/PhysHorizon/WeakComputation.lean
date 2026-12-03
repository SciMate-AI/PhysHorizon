module

public import Mathlib.Analysis.InnerProductSpace.LaxMilgram

@[expose] public section

namespace PhysHorizon.WeakComputation
noncomputable section

variable {V : Type*} [NormedAddCommGroup V] [InnerProductSpace ℝ V] [CompleteSpace V]

/-- The load, bilinear form and quantitative coercivity are semantic inputs.
No dimension, mesh, PDE, or solver implementation is fixed here. -/
structure Problem (V : Type*) [NormedAddCommGroup V] [InnerProductSpace ℝ V] where
  form : V →L[ℝ] V →L[ℝ] ℝ
  load : V →L[ℝ] ℝ
  alpha : ℝ
  positive : 0 < alpha
  coercive : ∀ v, alpha * ‖v‖ * ‖v‖ ≤ form v v

def Problem.Solves (p : Problem V) (u : V) : Prop := ∀ w, p.form u w = p.load w
def Problem.residual (p : Problem V) (v : V) : V →L[ℝ] ℝ := p.load - p.form v

theorem Problem.exists_solution (p : Problem V) : ∃ u, p.Solves u := by
  let h : IsCoercive p.form := ⟨p.alpha,p.positive,p.coercive⟩
  let e := h.continuousLinearEquivOfBilin
  let f := (InnerProductSpace.toDual ℝ V).symm p.load
  refine ⟨e.symm f,fun w => ?_⟩
  have he := h.continuousLinearEquivOfBilin_apply (e.symm f) w
  have hf : e (e.symm f) = f := e.apply_symm_apply f
  rw [← he]
  change inner ℝ (e (e.symm f)) w = p.load w
  rw [hf]
  exact InnerProductSpace.toDual_symm_apply

theorem Problem.error_bound (p : Problem V) (u v : V) (hu : p.Solves u) :
    ‖u-v‖ ≤ ‖p.residual v‖ / p.alpha := by
  have hi : p.form (u-v) (u-v) = p.residual v (u-v) := by
    change ∀ w, p.form u w = p.load w at hu
    simp [Problem.residual,map_sub,hu]
  have hb := p.coercive (u-v)
  rw [hi] at hb
  have hd := (p.residual v).le_opNorm (u-v)
  have hab : p.residual v (u-v) ≤ ‖p.residual v (u-v)‖ := Real.le_norm_self _
  have hc : p.alpha * ‖u-v‖ * ‖u-v‖ ≤ ‖p.residual v‖ * ‖u-v‖ := hb.trans (hab.trans hd)
  by_cases h : 0 < ‖u-v‖
  · have := (mul_le_mul_iff_left₀ h).mp hc
    apply (le_div_iff₀ p.positive).mpr
    nlinarith
  · have hz : ‖u-v‖ = 0 := le_antisymm (le_of_not_gt h) (norm_nonneg _)
    rw [hz]
    exact div_nonneg (norm_nonneg _) p.positive.le

theorem Problem.unique (p : Problem V) (u v : V) (hu : p.Solves u) (hv : p.Solves v) : u=v := by
  have hr : p.residual v = 0 := by
    change ∀ w, p.form v w = p.load w at hv
    ext w
    simp [Problem.residual,hv]
  have hb := p.error_bound u v hu
  rw [hr,norm_zero,zero_div] at hb
  exact sub_eq_zero.mp (norm_eq_zero.mp (le_antisymm hb (norm_nonneg _)))

theorem Problem.observable_bound (p : Problem V) (u v : V) (hu : p.Solves u)
    (J : V →L[ℝ] ℝ) (rho : ℝ) (hr : ‖p.residual v‖ ≤ rho) :
    |J u-J v| ≤ ‖J‖ * (rho/p.alpha) := by
  have h := (J.le_opNorm (u-v)).trans
    (mul_le_mul_of_nonneg_left ((p.error_bound u v hu).trans
      (div_le_div_of_nonneg_right hr p.positive.le)) (norm_nonneg J))
  simpa only [map_sub,Real.norm_eq_abs] using h

/-- Nonconforming solvers and learned surrogates supply an admissible
reconstruction plus an independently checked observable defect. -/
theorem Problem.reconstruction_bound {S : Type*} (p : Problem V) (u : V) (hu : p.Solves u)
    (reconstruct : S → V) (observe : S → ℝ) (J : V →L[ℝ] ℝ)
    (s : S) (rho delta : ℝ) (hr : ‖p.residual (reconstruct s)‖ ≤ rho)
    (hd : |J (reconstruct s)-observe s| ≤ delta) :
    |J u-observe s| ≤ ‖J‖*(rho/p.alpha)+delta :=
  (abs_sub_le (J u) (J (reconstruct s)) (observe s)).trans
    (add_le_add (p.observable_bound u (reconstruct s) hu J rho hr) hd)

end
end PhysHorizon.WeakComputation
