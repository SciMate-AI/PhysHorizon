module

public import PhysHorizon.Orbits
public import Mathlib.Analysis.Calculus.Deriv.Inverse
public import Mathlib.Topology.Order.IntermediateValue
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Bounds
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.KeplerTime
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Orbits Matrix Finset
open Filter
open scoped Topology

structure Ellipse where
  a : ℝ
  e : ℝ
  n : ℝ
  a_pos : 0<a
  e_nonneg : 0≤e
  e_lt_one : e<1
  n_pos : 0<n

def mean (p : Ellipse) (u : ℝ) := u-p.e*Real.sin u

theorem mean_derivative (p : Ellipse) (u : ℝ) :
    HasDerivAt (mean p) (1-p.e*Real.cos u) u := by
  convert (hasDerivAt_id u).sub ((Real.hasDerivAt_sin u).const_mul p.e) using 1 <;> first | rfl | ring

theorem denominator_pos (p : Ellipse) (u : ℝ) : 0<1-p.e*Real.cos u := by
  have hh := mul_le_mul_of_nonneg_left (Real.cos_le_one u) p.e_nonneg
  nlinarith [p.e_lt_one]

theorem mean_strictMono (p : Ellipse) : StrictMono (mean p) :=
  strictMono_of_hasDerivAt_pos (mean_derivative p) (denominator_pos p)

theorem mean_bounds (p : Ellipse) (u : ℝ) : u-p.e≤mean p u ∧ mean p u≤u+p.e := by
  have hl := mul_le_mul_of_nonneg_left (Real.neg_one_le_sin u) p.e_nonneg
  have hu := mul_le_mul_of_nonneg_left (Real.sin_le_one u) p.e_nonneg
  dsimp [mean]
  constructor <;> nlinarith

theorem mean_surjective (p : Ellipse) : Function.Surjective (mean p) := by
  have hc : Continuous (mean p) := continuous_id.sub (continuous_const.mul Real.continuous_sin)
  apply hc.surjective
  · apply tendsto_atTop_mono (fun u => (mean_bounds p u).1)
    exact tendsto_atTop_add_const_right atTop (-p.e) tendsto_id
  · apply tendsto_atBot_mono (fun u => (mean_bounds p u).2)
    exact tendsto_atBot_add_const_right atBot p.e tendsto_id

def meanIso (p : Ellipse) : ℝ ≃o ℝ :=
  (mean_strictMono p).orderIsoOfSurjective (mean p) (mean_surjective p)

def eccentricAnomaly (p : Ellipse) (t : ℝ) := (meanIso p).symm (p.n*t)

theorem kepler_equation (p : Ellipse) (t : ℝ) :
    eccentricAnomaly p t-p.e*Real.sin (eccentricAnomaly p t)=p.n*t :=
  (meanIso p).apply_symm_apply (p.n*t)

theorem anomaly_derivative (p : Ellipse) (t : ℝ) :
    HasDerivAt (eccentricAnomaly p) (p.n/(1-p.e*Real.cos (eccentricAnomaly p t))) t := by
  have hd := HasDerivAt.of_local_left_inverse (meanIso p).symm.continuous.continuousAt
    (mean_derivative p ((meanIso p).symm (p.n*t)))
    (ne_of_gt (denominator_pos p _))
    (Filter.Eventually.of_forall (fun y => (meanIso p).apply_symm_apply y))
  convert hd.comp t ((hasDerivAt_id t).const_mul p.n) using 1 <;> first | rfl | (simp [eccentricAnomaly,div_eq_mul_inv,mul_comm])


theorem anomaly_unique (p : Ellipse) (t u : ℝ) :
    u-p.e*Real.sin u=p.n*t ↔ u=eccentricAnomaly p t := by
  constructor
  · intro h
    apply (mean_strictMono p).injective
    exact h.trans (kepler_equation p t).symm
  · intro h
    rw [h]
    exact kepler_equation p t

def factor (p : Ellipse) (t : ℝ) := 1-p.e*Real.cos (eccentricAnomaly p t)
def rate (p : Ellipse) (t : ℝ) := p.n/factor p t
def minor (p : Ellipse) := p.a*Real.sqrt (1-p.e^2)
def mu (p : Ellipse) := p.a^3*p.n^2

theorem factor_pos (p : Ellipse) (t : ℝ) : 0<factor p t := denominator_pos p _
theorem minor_pos (p : Ellipse) : 0<minor p := by
  apply mul_pos p.a_pos (Real.sqrt_pos.mpr ?_)
  nlinarith [p.e_nonneg,p.e_lt_one]
theorem minor_square (p : Ellipse) : minor p^2=p.a^2*(1-p.e^2) := by
  dsimp [minor]
  rw [mul_pow,Real.sq_sqrt (by nlinarith [p.e_nonneg,p.e_lt_one])]

theorem factor_derivative (p : Ellipse) (t : ℝ) :
    HasDerivAt (factor p) (p.e*Real.sin (eccentricAnomaly p t)*rate p t) t := by
  convert (((anomaly_derivative p t).cos.const_mul p.e).const_sub 1) using 1 <;>
    first | rfl | (dsimp [factor,rate]; ring)

theorem rate_derivative (p : Ellipse) (t : ℝ) :
    HasDerivAt (rate p) (-p.e*Real.sin (eccentricAnomaly p t)*p.n^2/factor p t^3) t := by
  convert (hasDerivAt_const t p.n).div (factor_derivative p t) (ne_of_gt (factor_pos p t)) using 1
  · rfl
  · dsimp [rate]
    field_simp
    <;> ring

def position (p : Ellipse) (t : ℝ) : Vec 3 :=
  ![p.a*(Real.cos (eccentricAnomaly p t)-p.e),minor p*Real.sin (eccentricAnomaly p t),0]
def velocity (p : Ellipse) (t : ℝ) : Vec 3 :=
  ![-p.a*Real.sin (eccentricAnomaly p t)*rate p t,minor p*Real.cos (eccentricAnomaly p t)*rate p t,0]

theorem position_derivative (p : Ellipse) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => position p s i) (velocity p t i) t := by
  fin_cases i
  · convert (((anomaly_derivative p t).cos.sub_const p.e).const_mul p.a) using 1 <;>
      first | rfl | (dsimp [velocity,rate,factor]; ring)
  · convert ((anomaly_derivative p t).sin.const_mul (minor p)) using 1 <;>
      first | rfl | (dsimp [velocity,rate,factor]; ring)
  · exact hasDerivAt_const t 0

theorem velocity_derivative (p : Ellipse) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => velocity p s i) ((-p.n^2/factor p t^3)*position p t i) t := by
  have hn := ne_of_gt (factor_pos p t)
  have trig := Real.sin_sq_add_cos_sq (eccentricAnomaly p t)
  fin_cases i
  · convert (((anomaly_derivative p t).sin.const_mul (-p.a)).mul (rate_derivative p t)) using 1
    · rfl
    · dsimp [position,rate,factor] at *
      field_simp [hn]
      <;> linear_combination -p.n^2*p.a*p.e*trig
  · convert (((anomaly_derivative p t).cos.const_mul (minor p)).mul (rate_derivative p t)) using 1
    · rfl
    · dsimp [position,rate,factor] at *
      field_simp [hn]
      <;> ring
  · simpa [position,velocity] using hasDerivAt_const t (0:ℝ)

def motion (p : Ellipse) : Motion 3 where
  position := position p
  velocity := velocity p
  acceleration t := (-p.n^2/factor p t^3) • position p t
  position_derivative := position_derivative p
  velocity_derivative := velocity_derivative p

theorem radius_formula (p : Ellipse) (t : ℝ) :
    radius ((motion p).position t)=p.a*factor p t := by
  have hs := minor_square p
  have trig := Real.sin_sq_add_cos_sq (eccentricAnomaly p t)
  have hsq : squared (position p t)=(p.a*factor p t)^2 := by
    simp [position,squared,dotProduct,Fin.sum_univ_succ,factor]
    nlinarith [hs,trig]
  change Real.sqrt (squared (position p t))=_
  rw [hsq,Real.sqrt_sq (mul_pos p.a_pos (factor_pos p t)).le]

theorem kepler_law (p : Ellipse) : KeplerOn (mu p) (motion p) Set.univ := by
  intro t _
  constructor
  · rw [← radius_square,radius_formula]
    exact sq_pos_of_pos (mul_pos p.a_pos (factor_pos p t))
  · change (-p.n^2/factor p t^3) • position p t=_
    rw [radius_formula]
    congr 1
    dsimp [mu]
    field_simp [ne_of_gt p.a_pos]
    <;> ring

theorem angular_momentum (p : Ellipse) (t : ℝ) :
    hvec (motion p) t=![0,0,p.a*minor p*p.n] := by
  ext i
  fin_cases i <;> simp [hvec,motion,position,velocity,PhysHorizon.Bodies.cross,rate]
  have hn := ne_of_gt (factor_pos p t)
  have trig := Real.sin_sq_add_cos_sq (eccentricAnomaly p t)
  have hnum : Real.cos (eccentricAnomaly p t)*(Real.cos (eccentricAnomaly p t)-p.e)+
      Real.sin (eccentricAnomaly p t)^2=1-Real.cos (eccentricAnomaly p t)*p.e := by nlinarith [trig]
  dsimp [factor] at *
  calc
    _=(p.a*minor p*p.n)*(Real.cos (eccentricAnomaly p t)*(Real.cos (eccentricAnomaly p t)-p.e)+
        Real.sin (eccentricAnomaly p t)^2)/(1-p.e*Real.cos (eccentricAnomaly p t)) := by ring
    _=p.a*minor p*p.n := by
      rw [hnum,mul_comm (Real.cos (eccentricAnomaly p t)) p.e]
      exact mul_div_cancel_right₀ _ hn

def period (p : Ellipse) := 2*Real.pi/p.n

theorem anomaly_return (p : Ellipse) (t : ℝ) :
    eccentricAnomaly p (t+period p)=eccentricAnomaly p t+2*Real.pi := by
  symm
  apply (anomaly_unique p (t+period p) _).mp
  rw [Real.sin_add_two_pi]
  have he := kepler_equation p t
  dsimp [period]
  field_simp [ne_of_gt p.n_pos]
  <;> nlinarith [he]

theorem orbital_return (p : Ellipse) (t : ℝ) :
    (motion p).position (t+period p)=(motion p).position t ∧
    (motion p).velocity (t+period p)=(motion p).velocity t := by
  simp [motion,position,velocity,rate,factor,anomaly_return,Real.cos_add_two_pi,Real.sin_add_two_pi]

theorem third_law (p : Ellipse) :
    0<period p ∧ mu p*period p^2=4*Real.pi^2*p.a^3 := by
  constructor
  · exact div_pos (mul_pos (by norm_num) Real.pi_pos) p.n_pos
  · dsimp [mu,period]
    field_simp [ne_of_gt p.n_pos]
    <;> ring

/-- Signed area of the actual ellipse sector, measured from periapsis. -/
def sweptArea (p : Ellipse) (t : ℝ) :=
  p.a*minor p/2*(eccentricAnomaly p t-p.e*Real.sin (eccentricAnomaly p t))

theorem area_time (p : Ellipse) (t : ℝ) : sweptArea p t=p.a*minor p*p.n*t/2 := by
  dsimp [sweptArea]
  rw [kepler_equation]
  ring

theorem area_derivative (p : Ellipse) (t : ℝ) :
    HasDerivAt (sweptArea p) ((hvec (motion p) t 2)/2) t := by
  rw [angular_momentum]
  simp only [Matrix.cons_val_two,Matrix.vecHead,Matrix.vecTail]
  have hfun : sweptArea p=(fun s => (p.a*minor p*p.n/2)*s) := by
    funext s
    rw [area_time]
    ring
  rw [hfun]
  simpa using (hasDerivAt_id t).const_mul (p.a*minor p*p.n/2)


/-- A solver may return any anomaly candidate. This residual certificate is
uniform on the entire real line and contains no fixed numerical tolerance. -/
theorem inverse_residual (p : Ellipse) (t u : ℝ) :
    |u-eccentricAnomaly p t| ≤ |mean p u-p.n*t|/(1-p.e) := by
  let v := eccentricAnomaly p t
  have he : mean p v=p.n*t := kepler_equation p t
  have hs := Real.abs_sin_sub_sin_le u v
  have hid : u-v=(mean p u-mean p v)+p.e*(Real.sin u-Real.sin v) := by dsimp [mean]; ring
  have hb : |u-v|≤|mean p u-mean p v|+p.e*|u-v| := by
    calc
      _=|(mean p u-mean p v)+p.e*(Real.sin u-Real.sin v)| := congrArg abs hid
      _≤|mean p u-mean p v|+|p.e*(Real.sin u-Real.sin v)| := abs_add_le _ _
      _≤|mean p u-mean p v|+p.e*|u-v| := by
        rw [abs_mul,abs_of_nonneg p.e_nonneg]
        exact add_le_add_right (mul_le_mul_of_nonneg_left hs p.e_nonneg) _
  apply (le_div_iff₀ (by linarith [p.e_lt_one])).mpr
  rw [← he]
  nlinarith [hb]

theorem periapsis (p : Ellipse) : eccentricAnomaly p 0=0 ∧
    (motion p).position 0=![p.a*(1-p.e),0,0] ∧
    radius ((motion p).position 0)=p.a*(1-p.e) := by
  have hz : eccentricAnomaly p 0=0 := by
    symm
    apply (anomaly_unique p 0 0).mp
    simp
  refine ⟨hz,?_,?_⟩
  · simp [motion,position,hz]
  · rw [radius_formula]
    simp [factor,hz]

theorem area_integral (p : Ellipse) (t : ℝ) :
    (∫ s in (0:ℝ)..t, ((motion p).position s 0*(motion p).velocity s 1-
      (motion p).position s 1*(motion p).velocity s 0)/2)=sweptArea p t := by
  have hf (s : ℝ) : ((motion p).position s 0*(motion p).velocity s 1-
      (motion p).position s 1*(motion p).velocity s 0)/2=p.a*minor p*p.n/2 := by
    have h := congrFun (angular_momentum p s) 2
    simpa [hvec,PhysHorizon.Bodies.cross] using congrArg (fun x : ℝ => x/2) h
  simp_rw [hf]
  rw [intervalIntegral.integral_const,area_time]
  simp [smul_eq_mul]
  <;> ring

end
end PhysHorizon.KeplerTime
