module

public import PhysHorizon.FluidTransport
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus

/-! The full steady plane Couette--Poiseuille family, including the actual
Navier--Stokes fields, wall velocities and integrated volume flux. Pressure
gradient, viscosity, width and both wall speeds are explicit parameters. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.ViscousChannel
noncomputable section
open PhysHorizon.Newton PhysHorizon.Continuum PhysHorizon.FluidTransport PhysHorizon.Analytical Matrix

def profile (mu H U0 U1 P y : ℝ) := U0+(U1-U0)/H*y+P/(2*mu)*y*(y-H)
def slope (mu H U0 U1 P y : ℝ) := (U1-U0)/H+P/(2*mu)*(2*y-H)

def axial (mu H U0 U1 P : ℝ) : ScalarField 2 where
  value z := profile mu H U0 U1 P (z.2 1)
  dt _ := 0
  grad z := ![0,slope mu H U0 U1 P (z.2 1)]
  derivative z := by
    have hy := ((ContinuousLinearMap.proj (1:Fin 2) : Vec 2 →L[ℝ] ℝ).comp
      (ContinuousLinearMap.snd ℝ ℝ (Vec 2))).hasFDerivAt (x := z)
    convert (hy.const_mul ((U1-U0)/H)).const_add U0 |>.add
      ((hy.const_mul (P/(2*mu))).mul (hy.sub_const H)) using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro w
      simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,slope,Fin.sum_univ_succ]
      ring

def pressure (p0 P : ℝ) : ScalarField 2 where
  value z := p0+P*z.2 0
  dt _ := 0
  grad _ := ![P,0]
  derivative z := by
    have hx := ((ContinuousLinearMap.proj (0:Fin 2) : Vec 2 →L[ℝ] ℝ).comp
      (ContinuousLinearMap.snd ℝ ℝ (Vec 2))).hasFDerivAt (x := z)
    convert (hx.const_mul P).const_add p0 using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro w
      simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]

def flow (mu H U0 U1 P : ℝ) : SmoothVelocity 2 where
  field := ![axial mu H U0 U1 P,constantField 0]
  second _ i j k := if i=0 ∧ j=1 ∧ k=1 then P/mu else 0
  derivative z i j := by
    have hy := ((ContinuousLinearMap.proj (1:Fin 2) : Vec 2 →L[ℝ] ℝ).comp
      (ContinuousLinearMap.snd ℝ ℝ (Vec 2))).hasFDerivAt (x := z)
    fin_cases i <;> fin_cases j
    · convert hasFDerivAt_const (0:ℝ) z using 1
      · rfl
      · apply ContinuousLinearMap.ext
        intro w
        simp [axial,Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · convert ((hy.const_mul 2).sub_const H |>.const_mul (P/(2*mu))).const_add ((U1-U0)/H) using 1
      · funext y
        simp [axial,slope]
      · apply ContinuousLinearMap.ext
        intro w
        simp [axial,slope,Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
        ring
    · convert hasFDerivAt_const (0:ℝ) z using 1
      · rfl
      · apply ContinuousLinearMap.ext
        intro w
        simp [constantField,Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · convert hasFDerivAt_const (0:ℝ) z using 1
      · rfl
      · apply ContinuousLinearMap.ext
        intro w
        simp [constantField,Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]

theorem actual_navier_stokes (rho mu H U0 U1 P p0 : ℝ) (hmu : mu≠0) :
    NavierStokes (constantField rho) (flow mu H U0 U1 P) (pressure p0 P)
      mu (fun _ => 0) Set.univ := by
  refine ⟨?_,?_,?_⟩
  · intro z _
    simp [Continuity,flow,constantField,massFlux,ScalarField.mul,divergence,axial,Fin.sum_univ_succ]
  · intro z _
    simp [flow,divergence,axial,constantField,Fin.sum_univ_succ]
  · intro z _ i
    fin_cases i <;> simp [flow,constantField,material,pressure,axial,laplacian,Fin.sum_univ_succ]
    field_simp [hmu]
    <;> ring

theorem no_slip_walls (mu H U0 U1 P : ℝ) (hH : H≠0) :
    profile mu H U0 U1 P 0=U0 ∧ profile mu H U0 U1 P H=U1 := by
  constructor <;> simp [profile,hH]

def primitive (mu H U0 U1 P y : ℝ) :=
  U0*y+((U1-U0)/H)*y^2/2+P/(2*mu)*(y^3/3-H*y^2/2)

theorem flux (mu H U0 U1 P : ℝ) (hH : H≠0) :
    (∫ y in (0:ℝ)..H, profile mu H U0 U1 P y)=H*(U0+U1)/2-P*H^3/(12*mu) := by
  have hd (y : ℝ) : HasDerivAt (primitive mu H U0 U1 P) (profile mu H U0 U1 P y) y := by
    convert ((hasDerivAt_id y).const_mul U0).add
      (((hasDerivAt_id y).pow 2).const_mul ((U1-U0)/H) |>.div_const 2) |>.add
      (((((hasDerivAt_id y).pow 3).div_const 3).sub
        (((hasDerivAt_id y).pow 2).const_mul H |>.div_const 2)).const_mul (P/(2*mu))) using 1
    · rfl
    · dsimp [profile]; ring
  rw [intervalIntegral.integral_eq_sub_of_hasDerivAt (fun y _ => hd y)
    (by apply Continuous.intervalIntegrable; unfold profile; fun_prop)]
  dsimp [primitive]
  field_simp [hH]
  <;> ring

end
end PhysHorizon.ViscousChannel
