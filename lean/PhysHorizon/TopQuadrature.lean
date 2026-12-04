module

public import PhysHorizon.HeavyTop
public import Mathlib.Analysis.Calculus.InverseFunctionTheorem.Deriv
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus

/-! The actual heavy-top motion gives a cubic height equation. Its regular
branches admit an integral and a local inverse. Turning points are separated
from those branches rather than divided away. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.TopQuadrature
noncomputable section
open PhysHorizon.Newton PhysHorizon.Lagrangian PhysHorizon.HeavyTop
open MeasureTheory Filter
open scoped Topology

def polynomial (a c d J K E u : ℝ) :=
  2*a*(E-K^2/(2*c)-d*u)*(1-u^2)-(J-K*u)^2
def height (q : Motion 3) (t : ℝ) := Real.cos (q.position t 1)
def heightRate (q : Motion 3) (t : ℝ) := -Real.sin (q.position t 1)*q.velocity t 1

theorem height_derivative (q : Motion 3) (t : ℝ) :
    HasDerivAt (height q) (heightRate q t) t := (q.position_derivative t 1).cos

theorem cubic_identity (a c d : ℝ) (hc : c≠0) (z : State 3) :
    a^2*(-Real.sin (z.2.1 1)*z.2.2 1)^2=
      polynomial a c d (momenta a c z 0) (momenta a c z 2)
        (kinetic a c z+potential d z) (Real.cos (z.2.1 1)) := by
  have hs : (Real.sin (z.2.1 1))^2=1-(Real.cos (z.2.1 1))^2 := by
    nlinarith [Real.sin_sq_add_cos_sq (z.2.1 1)]
  simp [polynomial,momenta,HeavyTop.kinetic,potential,axial,hs]
  rw [mul_pow,hs]
  field_simp [hc]
  <;> ring

theorem nutation_equation (a c d : ℝ) (hc : c≠0) (q : Motion 3) (t0 t1 : ℝ)
    (law : EulerLagrangeOn (jet a c d) q (Set.Icc t0 t1)) :
    ∀ t ∈ Set.Icc t0 t1,
      a^2*(heightRate q t)^2=polynomial a c d
        (momenta a c (state q t0) 0) (momenta a c (state q t0) 2)
        (kinetic a c (state q t0)+potential d (state q t0)) (height q t) := by
  intro t ht
  obtain ⟨hj,hk,he⟩ := conserved_quantities a c d q t0 t1 law t ht
  have hi := cubic_identity a c d hc (state q t)
  rw [hj,hk,he] at hi
  exact hi

theorem allowed_height (a c d J K E u rate : ℝ)
    (equation : a^2*rate^2=polynomial a c d J K E u) :
    0≤polynomial a c d J K E u := by rw [← equation]; positivity

theorem turning_point_iff (a c d J K E u rate : ℝ) (ha : a≠0)
    (equation : a^2*rate^2=polynomial a c d J K E u) :
    polynomial a c d J K E u=0 ↔ rate=0 := by rw [← equation]; simp [ha]

theorem cyclic_reconstruction (a c : ℝ) (ha : a≠0) (hc : c≠0) (z : State 3)
    (regular : Real.sin (z.2.1 1)≠0) :
    z.2.2 0=(momenta a c z 0-momenta a c z 2*Real.cos (z.2.1 1))/
      (a*(1-(Real.cos (z.2.1 1))^2)) ∧
    z.2.2 2=momenta a c z 2/c-Real.cos (z.2.1 1)*z.2.2 0 := by
  have hs : 1-(Real.cos (z.2.1 1))^2=(Real.sin (z.2.1 1))^2 := by
    nlinarith [Real.sin_sq_add_cos_sq (z.2.1 1)]
  constructor
  · simp [momenta,hs]
    field_simp [ha,regular]
  · simp [momenta,axial]
    field_simp [hc]
    <;> ring

def quadrature (P : ℝ → ℝ) (a u0 u : ℝ) := ∫ v in u0..u, a/Real.sqrt (P v)

theorem quadrature_local_inverse (P : ℝ → ℝ) (smooth : Continuous P)
    (a u0 u : ℝ) (ha : a≠0) (positive : 0<P u)
    (integrable : IntervalIntegrable (fun v => a/Real.sqrt (P v)) volume u0 u) :
    ∃ inverse : ℝ → ℝ,
      inverse (quadrature P a u0 u)=u ∧
      (∀ᶠ v in 𝓝 u, inverse (quadrature P a u0 v)=v) ∧
      (∀ᶠ t in 𝓝 (quadrature P a u0 u), quadrature P a u0 (inverse t)=t) ∧
      HasDerivAt inverse (Real.sqrt (P u)/a) (quadrature P a u0 u) := by
  have hroot : Real.sqrt (P u)≠0 := (Real.sqrt_pos.mpr positive).ne'
  have hcont : ContinuousAt (fun v => a/Real.sqrt (P v)) u :=
    continuousAt_const.div (Real.continuous_sqrt.continuousAt.comp smooth.continuousAt) hroot
  have hm : StronglyMeasurableAtFilter (fun v => a/Real.sqrt (P v)) (𝓝 u) :=
    (measurable_const.div (Real.continuous_sqrt.measurable.comp smooth.measurable)).stronglyMeasurable.stronglyMeasurableAtFilter
  have hd : HasStrictDerivAt (quadrature P a u0) (a/Real.sqrt (P u)) u :=
    intervalIntegral.integral_hasStrictDerivAt_right integrable
      hm hcont
  have hn : a/Real.sqrt (P u)≠0 := div_ne_zero ha hroot
  have hi : hd.localInverse _ _ _ hn (quadrature P a u0 u)=u :=
    Filter.EventuallyEq.eq_of_nhds (hd.eventually_left_inverse hn)
  exact ⟨hd.localInverse _ _ _ hn,hi,
    hd.eventually_left_inverse hn,hd.eventually_right_inverse hn,
    by simpa only [inv_div] using (hd.to_localInverse hn).hasDerivAt⟩

/-- A specified sign selects one regular segment. The integral clock has
unit speed along that actual branch; no time parameter is guessed. -/
theorem branch_clock (P : ℝ → ℝ) (smooth : Continuous P)
    (a u0 t : ℝ) (ha : a≠0) (u : ℝ → ℝ)
    (positive : 0<P (u t))
    (integrable : IntervalIntegrable (fun v => a/Real.sqrt (P v)) volume u0 (u t))
    (branch : HasDerivAt u (Real.sqrt (P (u t))/a) t) :
    HasDerivAt (fun s => quadrature P a u0 (u s)) 1 t := by
  have hc : ContinuousAt (fun v => a/Real.sqrt (P v)) (u t) :=
    continuousAt_const.div (Real.continuous_sqrt.continuousAt.comp smooth.continuousAt)
      (Real.sqrt_pos.mpr positive).ne'
  have hm : StronglyMeasurableAtFilter (fun v => a/Real.sqrt (P v)) (𝓝 (u t)) :=
    (measurable_const.div (Real.continuous_sqrt.measurable.comp smooth.measurable)).stronglyMeasurable.stronglyMeasurableAtFilter
  convert (intervalIntegral.integral_hasDerivAt_right integrable hm hc).comp t branch using 1
  · rfl
  · field_simp [ha,(Real.sqrt_pos.mpr positive).ne']

theorem positive_branch (a rate value : ℝ) (ha : 0<a) (hr : 0≤rate)
    (equation : a^2*rate^2=value) : rate=Real.sqrt value/a := by
  have hs : Real.sqrt value=a*rate := by
    rw [← equation,← mul_pow,Real.sqrt_sq (mul_nonneg ha.le hr)]
  rw [hs]
  field_simp

theorem nutation_clock (a c d : ℝ) (ha : 0<a) (hc : c≠0) (q : Motion 3)
    (t0 t1 t : ℝ) (law : EulerLagrangeOn (jet a c d) q (Set.Icc t0 t1))
    (inside : t∈Set.Icc t0 t1)
    (regular : 0<polynomial a c d (momenta a c (state q t0) 0)
      (momenta a c (state q t0) 2)
      (HeavyTop.kinetic a c (state q t0)+potential d (state q t0)) (height q t))
    (ascending : 0≤heightRate q t)
    (integrable : IntervalIntegrable (fun u => a/Real.sqrt
      (polynomial a c d (momenta a c (state q t0) 0) (momenta a c (state q t0) 2)
        (HeavyTop.kinetic a c (state q t0)+potential d (state q t0)) u))
      volume (height q t0) (height q t)) :
    HasDerivAt (fun s => quadrature
      (polynomial a c d (momenta a c (state q t0) 0) (momenta a c (state q t0) 2)
        (HeavyTop.kinetic a c (state q t0)+potential d (state q t0))) a (height q t0) (height q s)) 1 t := by
  apply branch_clock _ (by unfold polynomial; fun_prop) a _ t ha.ne' (height q) regular integrable
  have he := positive_branch a (heightRate q t) _ ha ascending (nutation_equation a c d hc q t0 t1 law t inside)
  simpa only [← he] using height_derivative q t

end
end PhysHorizon.TopQuadrature
