module

public import PhysHorizon.Orbits
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv

/-! Axisymmetric classical scattering: the differential cross section is
the impact-annulus/solid-angle Jacobian, evaluated from an actual derivative.
The Coulomb/Kepler deflection relation and its physical scale remain explicit.
The forward singular direction is excluded, never regularized silently. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.Scattering
noncomputable section

def impact (scale theta : ℝ) := scale*Real.cos (theta/2)/Real.sin (theta/2)
def crossSection (b : ℝ → ℝ) (theta : ℝ) := |b theta*deriv b theta|/Real.sin theta

theorem impact_derivative (scale theta : ℝ) (regular : Real.sin (theta/2)≠0) :
    HasDerivAt (impact scale) (-scale/(2*(Real.sin (theta/2))^2)) theta := by
  have ht := (hasDerivAt_id theta).div_const 2
  convert ((ht.cos.const_mul scale).div ht.sin regular) using 1
  · rfl
  · have hs := Real.sin_sq_add_cos_sq (theta/2)
    simp only [id_eq,div_one,mul_one]
    field_simp
    linear_combination scale*hs

theorem rutherford (scale theta : ℝ) (hs : 0<Real.sin (theta/2))
    (hc : 0<Real.cos (theta/2)) :
    crossSection (impact scale) theta=scale^2/(4*(Real.sin (theta/2))^4) := by
  have hd := (impact_derivative scale theta hs.ne').deriv
  have hdouble : Real.sin theta=2*Real.sin (theta/2)*Real.cos (theta/2) := by
    convert Real.sin_two_mul (theta/2) using 1 <;> congr 1 <;> ring
  have hp : impact scale theta*(-scale/(2*(Real.sin (theta/2))^2))≤0 := by
    dsimp [impact]
    have he : scale*Real.cos (theta/2)/Real.sin (theta/2)*(-scale/(2*Real.sin (theta/2)^2))=
      -(scale^2*Real.cos (theta/2)/(2*Real.sin (theta/2)^3)) := by field_simp
    rw [he]
    exact neg_nonpos.mpr (by positivity)
  rw [crossSection,hd,abs_of_nonpos hp,hdouble,impact]
  field_simp [hs.ne',hc.ne']
  <;> ring

theorem impact_from_eccentricity (scale b e halfAngle : ℝ)
    (hs : 0<scale) (hb : 0≤b) (he : 0<e)
    (sine : Real.sin halfAngle=1/e) (cosine : 0≤Real.cos halfAngle)
    (invariants : e^2=1+(b/scale)^2) : b=scale*Real.cos halfAngle/Real.sin halfAngle := by
  have hsin : 0<Real.sin halfAngle := by rw [sine]; positivity
  have htrig := Real.sin_sq_add_cos_sq halfAngle
  have hbs : b^2*(Real.sin halfAngle)^2=scale^2*(Real.cos halfAngle)^2 := by
    rw [sine] at *
    field_simp [hs.ne',he.ne'] at invariants htrig ⊢
    nlinarith
  apply (eq_div_iff hsin.ne').mpr
  nlinarith [mul_nonneg hb hsin.le,mul_nonneg hs.le cosine]

end
end PhysHorizon.Scattering
