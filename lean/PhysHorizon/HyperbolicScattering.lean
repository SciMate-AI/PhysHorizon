module

public import PhysHorizon.HyperbolicKepler
public import PhysHorizon.Scattering
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Inverse
/-! Asymptotic velocities and observed deflection of actual all-time Kepler
trajectories. The impact parameter is recovered from angular momentum,
and its cross section uses the physical scale mu / v_infinity squared. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.HyperbolicScattering
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Orbits PhysHorizon.HyperbolicKepler Filter Matrix
open scoped Topology

theorem anomaly_forward (p : Data) : Tendsto (anomaly p) atTop atTop :=
  (clockIso p).symm.tendsto_atTop.comp (tendsto_id.const_mul_atTop p.n_pos)

theorem anomaly_odd (p : Data) (t : ℝ) : anomaly p (-t) = -anomaly p t := by
  apply (clock_strictMono p).injective
  rw [clock_equation]
  simp only [clock,Real.sinh_neg,mul_neg]
  have h := clock_equation p t
  dsimp [clock] at h
  linarith

private theorem ratios (e u : ℝ) :
    Real.sinh u/(e*Real.cosh u-1) =
      (1-Real.exp (-u)^2)/(e*(1+Real.exp (-u)^2)-2*Real.exp (-u)) ∧
    Real.cosh u/(e*Real.cosh u-1) =
      (1+Real.exp (-u)^2)/(e*(1+Real.exp (-u)^2)-2*Real.exp (-u)) := by
  have he := Real.exp_pos (-u)
  have hp : Real.exp u * Real.exp (-u)=1 := by rw [← Real.exp_add]; simp
  have hc : Real.cosh u=(1+Real.exp (-u)^2)/(2*Real.exp (-u)) := by
    rw [Real.cosh_eq]
    apply (eq_div_iff (by positivity : (2:ℝ)*Real.exp (-u)≠0)).mpr
    nlinarith
  have hs : Real.sinh u=(1-Real.exp (-u)^2)/(2*Real.exp (-u)) := by
    rw [Real.sinh_eq]
    apply (eq_div_iff (by positivity : (2:ℝ)*Real.exp (-u)≠0)).mpr
    nlinarith
  rw [hc,hs]
  constructor <;> field_simp

def incoming (p : Data) : Vec 3 := ![p.a*p.n/p.e,minor p*p.n/p.e,0]
def outgoing (p : Data) : Vec 3 := ![-p.a*p.n/p.e,minor p*p.n/p.e,0]

theorem velocity_forward (p : Data) : Tendsto (velocity p) atTop (𝓝 (outgoing p)) := by
  have hz : Tendsto (fun t => Real.exp (-anomaly p t)) atTop (𝓝 0) :=
    Real.tendsto_exp_neg_atTop_nhds_zero.comp (anomaly_forward p)
  have he : p.e≠0 := by linarith [p.e_gt_one]
  have hd : Tendsto (fun t => p.e*(1+Real.exp (-anomaly p t)^2)-2*Real.exp (-anomaly p t))
      atTop (𝓝 p.e) := by
    simpa using (((hz.pow 2).const_add 1).const_mul p.e).sub (hz.const_mul 2)
  have hs : Tendsto (fun t => Real.sinh (anomaly p t)/(p.e*Real.cosh (anomaly p t)-1))
      atTop (𝓝 (1/p.e)) := by
    simpa using ((((hz.pow 2).const_sub 1).div hd he).congr
      (fun t => (ratios p.e (anomaly p t)).1.symm))
  have hc : Tendsto (fun t => Real.cosh (anomaly p t)/(p.e*Real.cosh (anomaly p t)-1))
      atTop (𝓝 (1/p.e)) := by
    simpa using ((((hz.pow 2).const_add 1).div hd he).congr
      (fun t => (ratios p.e (anomaly p t)).2.symm))
  apply tendsto_pi_nhds.mpr
  intro i
  fin_cases i
  · convert hs.const_mul (-p.a*p.n) using 1 <;>
      simp [velocity,outgoing,rate,factor] <;> first | (funext t; ring) | ring
  · convert hc.const_mul (minor p*p.n) using 1 <;>
      simp [velocity,outgoing,rate,factor] <;> first | (funext t; ring) | ring
  · exact tendsto_const_nhds


theorem velocity_backward (p : Data) : Tendsto (velocity p) atBot (𝓝 (incoming p)) := by
  have h := (velocity_forward p).comp tendsto_neg_atBot_atTop
  apply tendsto_pi_nhds.mpr
  intro i
  have hi := (tendsto_pi_nhds.mp h) i
  fin_cases i
  · convert hi.neg using 1
    · funext t
      simp [velocity,anomaly_odd,rate,factor,Real.cosh_neg,Real.sinh_neg]
    · simp [incoming,outgoing]; ring
  · convert hi using 1
    · funext t
      simp [velocity,anomaly_odd,rate,factor,Real.cosh_neg,Real.sinh_neg]
    · simp [incoming,outgoing]
  · exact tendsto_const_nhds

def speed (p : Data) := p.a*p.n

theorem asymptotic_speed (p : Data) : radius (incoming p)=speed p ∧ radius (outgoing p)=speed p := by
  have he : p.e≠0 := by linarith [p.e_gt_one]
  have hi : squared (incoming p)=(speed p)^2 := by
    simp [squared,incoming,speed,dotProduct,Fin.sum_univ_succ]
    field_simp
    nlinarith [minor_square p]
  have ho : squared (outgoing p)=(speed p)^2 := by
    simp [squared,outgoing,speed,dotProduct,Fin.sum_univ_succ]
    field_simp
    nlinarith [minor_square p]
  constructor
  · change Real.sqrt (squared (incoming p))=speed p
    rw [hi,Real.sqrt_sq (show 0≤speed p from (mul_pos p.a_pos p.n_pos).le)]
  · change Real.sqrt (squared (outgoing p))=speed p
    rw [ho,Real.sqrt_sq (show 0≤speed p from (mul_pos p.a_pos p.n_pos).le)]

/-- The observed angle is defined from the actual asymptotic velocity vectors. -/
def deflection (p : Data) := Real.arccos
  ((incoming p ⬝ᵥ outgoing p)/(radius (incoming p)*radius (outgoing p)))

theorem deflection_cosine (p : Data) :
    (incoming p ⬝ᵥ outgoing p)/(radius (incoming p)*radius (outgoing p))=1-2/p.e^2 := by
  rw [(asymptotic_speed p).1,(asymptotic_speed p).2]
  have he : p.e≠0 := by linarith [p.e_gt_one]
  dsimp [incoming,outgoing,speed]
  simp [dotProduct,Fin.sum_univ_succ]
  field_simp [p.a_pos.ne',p.n_pos.ne',he]
  nlinarith [minor_square p]

theorem deflection_formula (p : Data) : deflection p=2*Real.arcsin (1/p.e) := by
  have he : 0<p.e := by linarith [p.e_gt_one]
  have hx : 0<1/p.e := by positivity
  have hy : 1/p.e<1 := (div_lt_one he).mpr p.e_gt_one
  unfold deflection
  rw [deflection_cosine]
  apply Real.arccos_eq_of_eq_cos
  · exact mul_nonneg (by norm_num) (Real.arcsin_nonneg.mpr hx.le)
  · linarith [Real.arcsin_le_pi_div_two (1/p.e)]
  · rw [Real.cos_two_mul,Real.cos_arcsin, Real.sq_sqrt (by nlinarith)]
    field_simp
    ring

theorem half_angle (p : Data) :
    Real.sin (deflection p/2)=1/p.e ∧ 0<Real.cos (deflection p/2) := by
  have he : 0<p.e := by linarith [p.e_gt_one]
  have hy : 1/p.e<1 := (div_lt_one he).mpr p.e_gt_one
  rw [deflection_formula]
  have hh : 2*Real.arcsin (1/p.e)/2=Real.arcsin (1/p.e) := by ring
  rw [hh]
  constructor
  · exact Real.sin_arcsin (by linarith [one_div_pos.mpr he]) hy.le
  · apply Real.cos_pos_of_mem_Ioo
    constructor
    · linarith [Real.arcsin_nonneg.mpr (by positivity : 0≤1/p.e),Real.pi_pos]
    · exact Real.arcsin_lt_pi_div_two.mpr hy

theorem impact_parameter_relation (p : Data) :
    minor p=Scattering.impact p.a (deflection p) := by
  apply Scattering.impact_from_eccentricity p.a (minor p) p.e (deflection p/2)
    p.a_pos (mul_nonneg p.a_pos.le (Real.sqrt_nonneg _)) (by linarith [p.e_gt_one])
    (half_angle p).1 (half_angle p).2.le
  have hm := minor_square p
  field_simp [p.a_pos.ne']
  nlinarith



/-- Impact parameter is angular momentum per unit asymptotic speed. -/
theorem angular_momentum (p : Data) (t : ℝ) :
    hvec (motion p) t=![0,0,minor p*p.a*p.n] := by
  have hs := Real.cosh_sq_sub_sinh_sq (anomaly p t)
  ext i
  fin_cases i
  · simp [hvec,motion,position,velocity,PhysHorizon.Bodies.cross]
  · simp [hvec,motion,position,velocity,PhysHorizon.Bodies.cross]
  change p.a*(p.e-Real.cosh (anomaly p t))*(minor p*Real.cosh (anomaly p t)*rate p t)-
    minor p*Real.sinh (anomaly p t)*(-p.a*Real.sinh (anomaly p t)*rate p t)=minor p*p.a*p.n
  dsimp [rate]
  field_simp [(factor_positive p t).ne']
  dsimp [factor]
  linear_combination -minor p*p.a*p.n*hs

theorem physical_impact (p : Data) (t : ℝ) :
    radius (hvec (motion p) t)/speed p=minor p := by
  rw [angular_momentum]
  have hm : 0≤minor p := mul_nonneg p.a_pos.le (Real.sqrt_nonneg _)
  have hr : squared (![0,0,minor p*p.a*p.n]:Vec 3)=(minor p*p.a*p.n)^2 := by
    simp [squared,dotProduct,Fin.sum_univ_succ,pow_two]
  unfold radius
  rw [hr,Real.sqrt_sq (mul_nonneg (mul_nonneg hm p.a_pos.le) p.n_pos.le)]
  dsimp [speed]
  field_simp [p.a_pos.ne',p.n_pos.ne']

theorem kepler_scattering_scale (p : Data) : mu p/(speed p)^2=p.a := by
  dsimp [mu,speed]
  field_simp [p.a_pos.ne',p.n_pos.ne']

theorem rutherford_from_trajectory (p : Data) :
    Scattering.crossSection (Scattering.impact (mu p/(speed p)^2)) (deflection p)=
      (mu p/(speed p)^2)^2/(4*(Real.sin (deflection p/2))^4) :=
  Scattering.rutherford _ _ (by rw [(half_angle p).1]; exact one_div_pos.mpr (by linarith [p.e_gt_one]))
    (half_angle p).2
end
end PhysHorizon.HyperbolicScattering
