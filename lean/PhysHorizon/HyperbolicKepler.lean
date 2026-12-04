module

public import PhysHorizon.ParabolicKepler
public import Mathlib.Analysis.SpecialFunctions.Arsinh

/-! The positive-energy Kepler branch with an actual inverse hyperbolic clock.
All real times are collision-free. This constructs the branch; classification
of arbitrary Cartesian initial data is a separate coordinate-reconstruction task. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.HyperbolicKepler
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Orbits Matrix Filter
open scoped Topology

structure Data where
  a : ℝ
  e : ℝ
  n : ℝ
  a_pos : 0<a
  e_gt_one : 1<e
  n_pos : 0<n

def clock (p : Data) (u : ℝ) := p.e*Real.sinh u-u

theorem clock_derivative (p : Data) (u : ℝ) : HasDerivAt (clock p) (p.e*Real.cosh u-1) u := by
  convert ((Real.hasDerivAt_sinh u).const_mul p.e).sub (hasDerivAt_id u) using 1
  · rfl

theorem denominator_positive (p : Data) (u : ℝ) : 0<p.e*Real.cosh u-1 := by
  nlinarith [Real.one_le_cosh u,p.e_gt_one]

theorem clock_strictMono (p : Data) : StrictMono (clock p) :=
  strictMono_of_hasDerivAt_pos (clock_derivative p) (denominator_positive p)

theorem clock_surjective (p : Data) : Function.Surjective (clock p) := by
  have hc : Continuous (clock p) := by unfold clock; fun_prop
  apply hc.surjective
  · apply tendsto_atTop_mono' atTop (f₁ := fun u : ℝ => (p.e-1)*u) ?_
      (tendsto_id.const_mul_atTop (sub_pos.mpr p.e_gt_one))
    filter_upwards [eventually_ge_atTop (0:ℝ)] with u hu
    have hs := Real.self_le_sinh_iff.mpr hu
    dsimp [clock]
    nlinarith [p.e_gt_one]
  · apply tendsto_atBot_mono' atBot (f₁ := fun u : ℝ => (p.e-1)*u) ?_
      (tendsto_id.const_mul_atBot (sub_pos.mpr p.e_gt_one))
    filter_upwards [eventually_le_atBot (0:ℝ)] with u hu
    have hs := Real.sinh_le_self_iff.mpr hu
    dsimp [clock]
    nlinarith [p.e_gt_one]

def clockIso (p : Data) : ℝ ≃o ℝ :=
  (clock_strictMono p).orderIsoOfSurjective (clock p) (clock_surjective p)
def anomaly (p : Data) (t : ℝ) := (clockIso p).symm (p.n*t)
def factor (p : Data) (t : ℝ) := p.e*Real.cosh (anomaly p t)-1
def rate (p : Data) (t : ℝ) := p.n/factor p t
def minor (p : Data) := p.a*Real.sqrt (p.e^2-1)
def mu (p : Data) := p.a^3*p.n^2

theorem clock_equation (p : Data) (t : ℝ) : clock p (anomaly p t)=p.n*t :=
  (clockIso p).apply_symm_apply _

theorem factor_positive (p : Data) (t : ℝ) : 0<factor p t := denominator_positive p _

theorem anomaly_derivative (p : Data) (t : ℝ) : HasDerivAt (anomaly p) (rate p t) t := by
  have hd := HasDerivAt.of_local_left_inverse (clockIso p).symm.continuous.continuousAt
    (clock_derivative p ((clockIso p).symm (p.n*t)))
    (denominator_positive p _).ne' (Eventually.of_forall (fun y => (clockIso p).apply_symm_apply y))
  convert hd.comp t ((hasDerivAt_id t).const_mul p.n) using 1
  · rfl
  · simp [rate,factor,anomaly,div_eq_mul_inv,mul_comm]

theorem minor_square (p : Data) : minor p^2=p.a^2*(p.e^2-1) := by
  dsimp [minor]
  rw [mul_pow,Real.sq_sqrt (by nlinarith [p.e_gt_one])]

theorem factor_derivative (p : Data) (t : ℝ) :
    HasDerivAt (factor p) (p.e*Real.sinh (anomaly p t)*rate p t) t := by
  convert (((anomaly_derivative p t).cosh.const_mul p.e).sub_const 1) using 1
  · rfl
  · ring

theorem rate_derivative (p : Data) (t : ℝ) :
    HasDerivAt (rate p) (-p.e*Real.sinh (anomaly p t)*p.n^2/factor p t^3) t := by
  convert (hasDerivAt_const t p.n).div (factor_derivative p t) (factor_positive p t).ne' using 1
  · rfl
  · dsimp [rate]
    field_simp [(factor_positive p t).ne']
    ring

def position (p : Data) (t : ℝ) : Vec 3 :=
  ![p.a*(p.e-Real.cosh (anomaly p t)),minor p*Real.sinh (anomaly p t),0]
def velocity (p : Data) (t : ℝ) : Vec 3 :=
  ![-p.a*Real.sinh (anomaly p t)*rate p t,minor p*Real.cosh (anomaly p t)*rate p t,0]

theorem position_derivative (p : Data) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => position p s i) (velocity p t i) t := by
  fin_cases i
  · convert (((anomaly_derivative p t).cosh.const_sub p.e).const_mul p.a) using 1
    · rfl
    · dsimp [velocity]; ring
  · convert ((anomaly_derivative p t).sinh).const_mul (minor p) using 1
    · rfl
    · dsimp [velocity]; ring
  · exact hasDerivAt_const t 0

theorem velocity_derivative (p : Data) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => velocity p s i) ((-p.n^2/factor p t^3)*position p t i) t := by
  have hn := (factor_positive p t).ne'
  have hs := Real.cosh_sq_sub_sinh_sq (anomaly p t)
  fin_cases i
  · convert (((anomaly_derivative p t).sinh.const_mul (-p.a)).mul (rate_derivative p t)) using 1
    · rfl
    · dsimp [position,rate,factor] at *
      field_simp [hn]
      linear_combination p.a*p.n^2*p.e*hs
  · convert (((anomaly_derivative p t).cosh.const_mul (minor p)).mul (rate_derivative p t)) using 1
    · rfl
    · dsimp [position,rate,factor]
      field_simp [hn]
      ring
  · simpa [position,velocity] using hasDerivAt_const t (0:ℝ)

def motion (p : Data) : Motion 3 where
  position := position p
  velocity := velocity p
  acceleration t := (-p.n^2/factor p t^3) • position p t
  position_derivative := position_derivative p
  velocity_derivative := velocity_derivative p

theorem radius_formula (p : Data) (t : ℝ) : radius ((motion p).position t)=p.a*factor p t := by
  have hs := Real.cosh_sq_sub_sinh_sq (anomaly p t)
  have hm := minor_square p
  have he : squared (position p t)=(p.a*factor p t)^2 := by
    have heq : squared (position p t)=(p.a*(p.e-Real.cosh (anomaly p t)))^2+
      (minor p*Real.sinh (anomaly p t))^2 := by
      simp [squared,position,dotProduct,Fin.sum_univ_succ,pow_two]
    rw [heq]
    change (p.a*(p.e-Real.cosh (anomaly p t)))^2+
      (minor p*Real.sinh (anomaly p t))^2=(p.a*factor p t)^2
    rw [mul_pow (minor p),hm]
    dsimp [factor]
    linear_combination -p.a^2*(p.e^2-1)*hs
  change Real.sqrt (squared (position p t))=_
  rw [he,Real.sqrt_sq (mul_pos p.a_pos (factor_positive p t)).le]

theorem hyperbolic_law (p : Data) : KeplerOn (mu p) (motion p) Set.univ := by
  intro t _
  constructor
  · rw [← radius_square,radius_formula]
    exact sq_pos_of_pos (mul_pos p.a_pos (factor_positive p t))
  · change (-p.n^2/factor p t^3) • position p t=_
    rw [radius_formula]
    congr 1
    dsimp [mu]
    field_simp [p.a_pos.ne']

theorem positive_energy (p : Data) (t : ℝ) :
    specificEnergy (mu p) (motion p) t=p.a^2*p.n^2/2 := by
  rw [specificEnergy,radius_formula]
  have hs := Real.cosh_sq_sub_sinh_sq (anomaly p t)
  have hm := minor_square p
  have heq : squared ((motion p).velocity t)=
      (-p.a*Real.sinh (anomaly p t)*rate p t)^2+
      (minor p*Real.cosh (anomaly p t)*rate p t)^2 := by
    simp [motion,velocity,squared,dotProduct,Fin.sum_univ_succ,pow_two]
  rw [heq]
  dsimp [rate,mu]
  simp only [mul_pow,neg_sq]
  rw [hm]
  field_simp [p.a_pos.ne',(factor_positive p t).ne']
  dsimp [factor]
  linear_combination -p.n^2*hs

end
end PhysHorizon.HyperbolicKepler
