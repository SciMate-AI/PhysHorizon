module

public import PhysHorizon.Continuum
public import PhysHorizon.Variational
public import Mathlib.Analysis.Calculus.ParametricIntervalIntegral

/-! Integral balance on a fixed one-dimensional control interval. The
domination record contains analytic conditions on the density integrand,
never the desired conservation statement. A rod/string mode has genuine
space/time derivatives and checked fixed-end boundary conditions. -/

set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.ContinuumIntegral
noncomputable section
open PhysHorizon.Newton PhysHorizon.Continuum MeasureTheory intervalIntegral Filter
open scoped Topology Interval

def mass (rho : ScalarField 1) (a b t : ℝ) :=
  ∫ x in a..b, rho.value (t,![x])

structure Domination (rho : ScalarField 1) (a b t : ℝ) where
  neighborhood : Set ℝ
  at_time : neighborhood ∈ 𝓝 t
  bound : ℝ → ℝ
  measurable : ∀ᶠ s in 𝓝 t, AEStronglyMeasurable (fun x => rho.value (s,![x]))
    (volume.restrict (Ι a b))
  initial_integrable : IntervalIntegrable (fun x => rho.value (t,![x])) volume a b
  derivative_measurable : AEStronglyMeasurable (fun x => rho.dt (t,![x]))
    (volume.restrict (Ι a b))
  derivative_bound : ∀ᵐ x ∂volume, x ∈ Ι a b → ∀ s ∈ neighborhood,
    ‖rho.dt (s,![x])‖≤bound x
  bound_integrable : IntervalIntegrable bound volume a b

theorem mass_derivative (rho : ScalarField 1) (a b t : ℝ)
    (regular : Domination rho a b t) :
    HasDerivAt (mass rho a b) (∫ x in a..b, rho.dt (t,![x])) t :=
  (intervalIntegral.hasDerivAt_integral_of_dominated_loc_of_deriv_le regular.at_time
    regular.measurable regular.initial_integrable regular.derivative_measurable
    regular.derivative_bound regular.bound_integrable
    (Eventually.of_forall (fun x _ s _ => eulerian_local_derivative rho s ![x]))).2

theorem spatial_derivative (f : ScalarField 1) (t x : ℝ) :
    HasDerivAt (fun y => f.value (t,![y])) (f.grad (t,![x]) 0) x := by
  have hd := (f.derivative (t,![x])).comp_hasDerivAt x
    ((hasDerivAt_const x t).prodMk
      (show HasDerivAt (fun y : ℝ => (![y]:Vec 1)) (![1]:Vec 1) x from
        hasDerivAt_pi.mpr (fun i => by fin_cases i; exact hasDerivAt_id x)))
  convert hd using 1
  · rfl
  · simp [differential,PhysHorizon.Analytical.potentialDifferential,
      dotProductBilin,dotProduct,Fin.sum_univ_succ,Matrix.vecHead]

theorem control_interval_balance (rho : ScalarField 1) (v : VectorField 1)
    (a b t : ℝ) (regular : Domination rho a b t)
    (flux_continuous : Continuous (fun x => (massFlux rho v 0).grad (t,![x]) 0))
    (law : ∀ x ∈ Set.uIcc a b,
      rho.dt (t,![x])+divergence (massFlux rho v) (t,![x])=0) :
    HasDerivAt (mass rho a b)
      ((massFlux rho v 0).value (t,![a])-(massFlux rho v 0).value (t,![b])) t := by
  have he : (∫ x in a..b, rho.dt (t,![x]))=
      (massFlux rho v 0).value (t,![a])-(massFlux rho v 0).value (t,![b]) := by
    calc
      _ = ∫ x in a..b, -((massFlux rho v 0).grad (t,![x]) 0) := by
        apply integral_congr
        intro x hx
        have hh := law x hx
        simp [divergence,Fin.sum_univ_succ] at hh
        linarith
      _ = _ := by
        rw [intervalIntegral.integral_neg,integral_eq_sub_of_hasDerivAt
          (fun x _ => spatial_derivative (massFlux rho v 0) t x)
          (flux_continuous.intervalIntegrable a b)]
        ring
  simpa only [he] using mass_derivative rho a b t regular

theorem closed_interval_mass (rho : ScalarField 1) (v : VectorField 1)
    (a b t0 t1 : ℝ) (regular : ∀ t ∈ Set.Icc t0 t1, Domination rho a b t)
    (flux_continuous : ∀ t ∈ Set.Icc t0 t1,
      Continuous (fun x => (massFlux rho v 0).grad (t,![x]) 0))
    (law : ∀ t ∈ Set.Icc t0 t1, ∀ x ∈ Set.uIcc a b,
      rho.dt (t,![x])+divergence (massFlux rho v) (t,![x])=0)
    (closed : ∀ t ∈ Set.Icc t0 t1,
      (massFlux rho v 0).value (t,![a])=(massFlux rho v 0).value (t,![b])) :
    ∀ t ∈ Set.Icc t0 t1, mass rho a b t=mass rho a b t0 := by
  have hd (t : ℝ) (ht : t ∈ Set.Icc t0 t1) : HasDerivAt (mass rho a b) 0 t := by
    simpa only [closed t ht,sub_self] using
      control_interval_balance rho v a b t (regular t ht) (flux_continuous t ht) (law t ht)
  exact constant_of_has_deriv_right_zero
    (fun t ht => (hd t ht).continuousAt.continuousWithinAt)
    (fun t ht => (hd t ⟨ht.1,ht.2.le⟩).hasDerivWithinAt)

structure Wave where
  value : ℝ → ℝ → ℝ
  dt : ℝ → ℝ → ℝ
  dx : ℝ → ℝ → ℝ
  dtt : ℝ → ℝ → ℝ
  dxx : ℝ → ℝ → ℝ
  time_derivative : ∀ t x, HasDerivAt (fun s => value s x) (dt t x) t
  space_derivative : ∀ t x, HasDerivAt (value t) (dx t x) x
  time_second : ∀ t x, HasDerivAt (fun s => dt s x) (dtt t x) t
  space_second : ∀ t x, HasDerivAt (dx t) (dxx t x) x

def WaveLaw (rho stiffness : ℝ) (u : Wave) : Prop :=
  ∀ t x, rho*u.dtt t x=stiffness*u.dxx t x

def standingWave (A k w : ℝ) : Wave where
  value t x := A*Real.sin (k*x)*Real.cos (w*t)
  dt t x := -A*Real.sin (k*x)*w*Real.sin (w*t)
  dx t x := A*k*Real.cos (k*x)*Real.cos (w*t)
  dtt t x := -w^2*(A*Real.sin (k*x)*Real.cos (w*t))
  dxx t x := -k^2*(A*Real.sin (k*x)*Real.cos (w*t))
  time_derivative t x := by
    convert ((hasDerivAt_id t).const_mul w).cos.const_mul (A*Real.sin (k*x)) using 1 <;>
      simp only [id_eq] <;> ring
  space_derivative t x := by
    convert (((hasDerivAt_id x).const_mul k).sin.const_mul A).mul_const (Real.cos (w*t)) using 1 <;>
      simp only [id_eq] <;> ring
  time_second t x := by
    convert ((hasDerivAt_id t).const_mul w).sin.const_mul (-A*Real.sin (k*x)*w) using 1 <;>
      simp only [id_eq] <;> ring
  space_second t x := by
    convert (((hasDerivAt_id x).const_mul k).cos.const_mul (A*k)).mul_const (Real.cos (w*t)) using 1 <;>
      simp only [id_eq] <;> ring

theorem standing_wave_law (rho stiffness A k w : ℝ)
    (dispersion : rho*w^2=stiffness*k^2) : WaveLaw rho stiffness (standingWave A k w) := by
  intro t x
  dsimp [standingWave]
  linear_combination -A*Real.sin (k*x)*Real.cos (w*t)*dispersion

theorem fixed_end_boundary (A k w L : ℝ) (mode : k*L=Real.pi) :
    ∀ t, (standingWave A k w).value t 0=0 ∧ (standingWave A k w).value t L=0 := by
  intro t
  simp [standingWave,mode]

theorem standing_initial (A k w : ℝ) :
    (∀ x, (standingWave A k w).value 0 x=A*Real.sin (k*x)) ∧
    (∀ x, (standingWave A k w).dt 0 x=0) := by
  simp [standingWave]

end
end PhysHorizon.ContinuumIntegral
