module

public import PhysHorizon.MaterialTransport
public import PhysHorizon.MechanicsInstances

/-! An expanding three-dimensional material body. Density and occupied
volume both change; conservation follows from the actual determinant,
not from a fixed-domain or zero-velocity special case. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.DilationTransport
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Continuum PhysHorizon.Analytical
open PhysHorizon.MaterialTransport Matrix Finset MeasureTheory

def body (r : ℝ) : Deformation where
  point t X := Real.exp (r*t) • X
  velocity t X := (r*Real.exp (r*t)) • X
  jacobian t _ := Real.exp (r*t) • (1 : Mat 3)
  jacobianRate t _ := (r*Real.exp (r*t)) • (1 : Mat 3)
  time_derivative t X := by
    convert (((hasDerivAt_id t).const_mul r).exp).smul_const X using 1 <;>
      simp [mul_comm]
  space_derivative t X := by
    convert ((Real.exp (r*t)) • (ContinuousLinearMap.id ℝ (Vec 3))).hasFDerivAt (x := X) using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro u
      simp [smul_mulVec]
  mixed_derivative t _ i j := by
    convert (((hasDerivAt_id t).const_mul r).exp).mul_const ((1 : Mat 3) i j) using 1 <;>
      simp [mul_comm]

def velocityField (r : ℝ) : VectorField 3 := fun i =>
  MechanicsInstances.affineField 0 0 (r • Pi.single i 1)

def density (c r : ℝ) : ScalarField 3 where
  value z := c*Real.exp (-3*r*z.1)
  dt z := c*(-3*r)*Real.exp (-3*r*z.1)
  grad _ := 0
  derivative z := by
    have ht := (ContinuousLinearMap.fst ℝ ℝ (Vec 3)).hasFDerivAt (x := z)
    convert ((ht.const_mul (-3*r)).exp).const_mul c using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro w
      simp [Continuum.differential,potentialDifferential,dotProductBilin]
      ring

theorem advected (r t : ℝ) (X : Vec 3) :
    (body r).velocity t X=Continuum.velocity (velocityField r) (t,(body r).point t X) := by
  ext i
  simp [body,Continuum.velocity,velocityField,MechanicsInstances.affineField,
    dotProduct,Pi.single_apply,ite_mul]
  ring

theorem gradient_transport (r t : ℝ) (X : Vec 3) :
    (body r).jacobianRate t X=Continuum.gradient (velocityField r) (t,(body r).point t X)*(body r).jacobian t X := by
  have hg : Continuum.gradient (velocityField r) (t,(body r).point t X)=r • (1 : Mat 3) := by
    ext i j
    simp [Continuum.gradient,velocityField,MechanicsInstances.affineField,
      Pi.single_apply,Matrix.one_apply,eq_comm]
  rw [hg]
  simp only [body,Matrix.smul_mul,Matrix.mul_smul,Matrix.one_mul,smul_smul]
  congr 1
  ring

theorem continuity (c r : ℝ) : Continuity (density c r) (velocityField r) Set.univ := by
  intro z _
  rw [flux_product]
  simp [density,divergence,velocityField,MechanicsInstances.affineField,
    Pi.single_apply,Fin.sum_univ_succ]
  ring

theorem positive_volume (r t : ℝ) (X : Vec 3) : 0<((body r).jacobian t X).det := by
  simp [body,Matrix.det_smul]
  positivity

theorem injective (r t : ℝ) : Function.Injective ((body r).point t) := by
  intro X Y he
  have h := congrArg (fun u : Vec 3 => (Real.exp (r*t))⁻¹ • u) he
  simpa [body,smul_smul,(Real.exp_pos _).ne'] using h

theorem pulled_density (c r t : ℝ) (X : Vec 3) :
    pulledDensity (density c r) (body r) t X=c := by
  simp only [pulledDensity,density,body,Matrix.det_smul,Matrix.det_one,mul_one,
    Fintype.card_fin]
  rw [← Real.exp_nat_mul, mul_assoc, ← Real.exp_add]
  norm_num only [Nat.cast_ofNat]
  have he : -3*r*t+3*(r*t)=0 := by ring
  rw [he,Real.exp_zero,mul_one]

theorem physical_mass (c r t : ℝ) (D : Set (Vec 3)) (measurable : MeasurableSet D) :
    (∫ x in (body r).point t '' D, (density c r).value (t,x))=(∫ _ in D, c) := by
  rw [moving_domain_integral (density c r) (body r) D t measurable (injective r t).injOn
    (fun X _ => (positive_volume r t X).le)]
  simp only [pulled_density]

end
end PhysHorizon.DilationTransport
