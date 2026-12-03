module

public import PhysHorizon.Canonical
public import Mathlib.Analysis.SpecialFunctions.Integrals.Basic
public import Mathlib.Analysis.SpecialFunctions.Sqrt
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.ActionAngle
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical Matrix

def oscillator (m w : ℝ) : Observable 1 where
  value z := (z.2 0)^2/(2*m)+(m*w^2/2)*(z.1 0)^2
  dq z := ![m*w^2*z.1 0]
  dp z := ![z.2 0/m]
  derivative z := by
    have hq := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_fst
    have hp := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_snd
    convert ((hp.pow 2).mul_const (1/(2*m))).add ((hq.pow 2).const_mul (m*w^2/2)) using 1
    · funext y; dsimp; ring
    · apply ContinuousLinearMap.ext
      intro v
      simp [differential_apply,Fin.sum_univ_succ]
      ring

/-- The chart is defined on positive action, with a chosen real angle lift.
It is locally canonical; the periodic angle is not a global real coordinate. -/
def chart (scale : ℝ) (z : Phase 1) : Phase 1 :=
  (![Real.sqrt (2*z.2 0)/scale*Real.sin (z.1 0)],
   ![Real.sqrt (2*z.2 0)*scale*Real.cos (z.1 0)])

def chartDifferential (scale : ℝ) (z : Phase 1) : Phase 1 →L[ℝ] Phase 1 :=
  ContinuousLinearMap.pi (fun _ : Fin 1 =>
    (Real.sqrt (2*z.2 0)/scale*Real.cos (z.1 0)) •
      ((ContinuousLinearMap.proj (0:Fin 1)).comp (ContinuousLinearMap.fst ℝ (Vec 1) (Vec 1)))+
    (Real.sin (z.1 0)/(scale*Real.sqrt (2*z.2 0))) •
      ((ContinuousLinearMap.proj (0:Fin 1)).comp (ContinuousLinearMap.snd ℝ (Vec 1) (Vec 1)))) |>.prod
  (ContinuousLinearMap.pi (fun _ : Fin 1 =>
    (-Real.sqrt (2*z.2 0)*scale*Real.sin (z.1 0)) •
      ((ContinuousLinearMap.proj (0:Fin 1)).comp (ContinuousLinearMap.fst ℝ (Vec 1) (Vec 1)))+
    (scale*Real.cos (z.1 0)/Real.sqrt (2*z.2 0)) •
      ((ContinuousLinearMap.proj (0:Fin 1)).comp (ContinuousLinearMap.snd ℝ (Vec 1) (Vec 1)))))

theorem chart_derivative (scale : ℝ) (z : Phase 1) (positive : 0<z.2 0) :
    HasFDerivAt (chart scale) (chartDifferential scale z) z := by
  have ht := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_fst
  have hj := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_snd
  have hr := (hj.const_mul 2).sqrt (by positivity : (2:ℝ)*z.2 0 ≠ 0)
  have hq := hasFDerivAt_pi.mpr (fun _ : Fin 1 => (hr.mul_const (1/scale)).mul ht.sin)
  have hp := hasFDerivAt_pi.mpr (fun _ : Fin 1 => (hr.const_mul scale).mul ht.cos)
  convert hq.prodMk hp using 1
  · funext y; apply Prod.ext <;> ext i <;> fin_cases i <;> dsimp [chart] <;> ring
  · apply ContinuousLinearMap.ext
    intro v
    apply Prod.ext <;> ext i <;> fin_cases i <;>
      simp only [chartDifferential,ContinuousLinearMap.prod_apply,ContinuousLinearMap.pi_apply,
        add_apply,smul_apply,ContinuousLinearMap.comp_apply,ContinuousLinearMap.proj_apply,
        ContinuousLinearMap.coe_fst,ContinuousLinearMap.coe_snd,smul_eq_mul,Function.comp_apply] <;> ring

theorem chart_symplectic (scale : ℝ) (nonzero : scale ≠ 0) (z : Phase 1)
    (positive : 0<z.2 0) (u v : Phase 1) :
    omega (chartDifferential scale z u) (chartDifferential scale z v)=omega u v := by
  have hr : Real.sqrt (2*z.2 0) ≠ 0 := ne_of_gt (Real.sqrt_pos.mpr (by positivity))
  have trig := Real.sin_sq_add_cos_sq (z.1 0)
  dsimp [omega,chartDifferential,dotProduct]
  simp only [Fin.sum_univ_succ,Fin.sum_univ_zero,add_zero]
  simp only [add_apply,smul_apply,ContinuousLinearMap.comp_apply,
    ContinuousLinearMap.proj_apply,ContinuousLinearMap.coe_fst,ContinuousLinearMap.coe_snd,
    smul_eq_mul,Function.comp_apply]
  change (Real.sqrt (2*z.2 0)/scale*Real.cos (z.1 0)*u.1 0+
    Real.sin (z.1 0)/(scale*Real.sqrt (2*z.2 0))*u.2 0)*
    (-Real.sqrt (2*z.2 0)*scale*Real.sin (z.1 0)*v.1 0+
    scale*Real.cos (z.1 0)/Real.sqrt (2*z.2 0)*v.2 0)-
    (-Real.sqrt (2*z.2 0)*scale*Real.sin (z.1 0)*u.1 0+
    scale*Real.cos (z.1 0)/Real.sqrt (2*z.2 0)*u.2 0)*
    (Real.sqrt (2*z.2 0)/scale*Real.cos (z.1 0)*v.1 0+
    Real.sin (z.1 0)/(scale*Real.sqrt (2*z.2 0))*v.2 0)=_
  field_simp [hr,nonzero]
  <;> linear_combination (u.1 0*v.2 0-u.2 0*v.1 0)*Real.sqrt (2*z.2 0)^2*trig

theorem energy_action (m w : ℝ) (positiveM : 0<m) (positiveW : 0<w)
    (z : Phase 1) (positiveJ : 0≤z.2 0) :
    (oscillator m w).value (chart (Real.sqrt (m*w)) z)=w*z.2 0 := by
  have hs := Real.sq_sqrt (mul_nonneg positiveM.le positiveW.le)
  have hr := Real.sq_sqrt (mul_nonneg (by norm_num : (0:ℝ)≤2) positiveJ)
  have hn : Real.sqrt (m*w) ≠ 0 := ne_of_gt (Real.sqrt_pos.mpr (mul_pos positiveM positiveW))
  have trig := Real.sin_sq_add_cos_sq (z.1 0)
  change (Real.sqrt (2*z.2 0)*Real.sqrt (m*w)*Real.cos (z.1 0))^2/(2*m)+
    (m*w^2/2)*(Real.sqrt (2*z.2 0)/Real.sqrt (m*w)*Real.sin (z.1 0))^2=w*z.2 0
  simp only [mul_pow,div_pow,hs,hr]
  field_simp [positiveM.ne',positiveW.ne']
  linear_combination z.2 0*trig

/-- The actual time-parameterized oscillator generated by constant action. -/
def path (m w J phase : ℝ) : Curve 1 where
  point t := chart (Real.sqrt (m*w)) (![phase+w*t],![J])
  tangent t :=
    (![Real.sqrt (2*J)/Real.sqrt (m*w)*w*Real.cos (phase+w*t)],
     ![-Real.sqrt (2*J)*Real.sqrt (m*w)*w*Real.sin (phase+w*t)])
  derivative t := by
    apply HasDerivAt.prodMk <;> apply hasDerivAt_pi.mpr <;> intro i <;> fin_cases i
    · convert (((hasDerivAt_id t).const_mul w).const_add phase).sin.const_mul
        (Real.sqrt (2*J)/Real.sqrt (m*w)) using 1
      · rfl
      · simp; ring
    · convert (((hasDerivAt_id t).const_mul w).const_add phase).cos.const_mul
        (Real.sqrt (2*J)*Real.sqrt (m*w)) using 1
      · rfl
      · simp; ring

theorem path_hamilton (m w J phase : ℝ) (positiveM : 0<m) (positiveW : 0<w) :
    HamiltonOn (oscillator m w) (path m w J phase) Set.univ := by
  intro t _
  have hn : Real.sqrt (m*w) ≠ 0 := ne_of_gt (Real.sqrt_pos.mpr (mul_pos positiveM positiveW))
  have hs := Real.sq_sqrt (mul_nonneg positiveM.le positiveW.le)
  apply Prod.ext <;> ext i <;> fin_cases i
  · change Real.sqrt (2*J)/Real.sqrt (m*w)*w*Real.cos (phase+w*t)=
      Real.sqrt (2*J)*Real.sqrt (m*w)*Real.cos (phase+w*t)/m
    field_simp [hn,positiveM.ne']
    rw [hs]
    ring
  · change -Real.sqrt (2*J)*Real.sqrt (m*w)*w*Real.sin (phase+w*t)=
      -(m*w^2*(Real.sqrt (2*J)/Real.sqrt (m*w)*Real.sin (phase+w*t)))
    field_simp [hn]
    rw [hs]
    ring

/-- The action really equals (2*pi)^(-1) times the p dq contour integral. -/
theorem contour_action (scale J : ℝ) (nonzero : scale ≠ 0) (positive : 0≤J) :
    (∫ theta in (0:ℝ)..2*Real.pi,
      (chart scale (![theta],![J])).2 0*
        (Real.sqrt (2*J)/scale*Real.cos theta))=2*Real.pi*J := by
  have hr := Real.sq_sqrt (mul_nonneg (by norm_num : (0:ℝ)≤2) positive)
  have hf (theta : ℝ) : (chart scale (![theta],![J])).2 0*
      (Real.sqrt (2*J)/scale*Real.cos theta)=2*J*(Real.cos theta)^2 := by
    change (Real.sqrt (2*J)*scale*Real.cos theta)*
      (Real.sqrt (2*J)/scale*Real.cos theta)=2*J*(Real.cos theta)^2
    field_simp [nonzero]
    linear_combination (Real.cos theta)^2*hr
  simp_rw [hf]
  rw [intervalIntegral.integral_const_mul,integral_cos_sq]
  simp
  <;> ring

end
end PhysHorizon.ActionAngle
