module

public import PhysHorizon.RigidStability
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv

/-! Actual nonlinear intermediate-axis escape. The rational hyperbolic
parameterization below solves the full Euler equations, not their linearization.
Its initial distance can be arbitrarily small while a later transverse component
is fixed. The positive coefficients cover every strictly ordered positive triple
of principal moments. -/

set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.NonlinearEscape
noncomputable section
open PhysHorizon.Newton PhysHorizon.Bodies PhysHorizon.RigidDynamics Matrix

def pulse (z : ℝ) := 2*z/(1+z^2)
def switch (z : ℝ) := (z^2-1)/(1+z^2)

theorem denominator_positive (z : ℝ) : 0<1+z^2 := by positivity

theorem pulse_derivative (z : ℝ) :
    HasDerivAt pulse (2*(1-z^2)/(1+z^2)^2) z := by
  convert (((hasDerivAt_id z).const_mul 2).div
    (((hasDerivAt_id z).pow 2).const_add 1) (ne_of_gt (denominator_positive z))) using 1
  · rfl
  · simp [id_eq]; ring

theorem switch_derivative (z : ℝ) :
    HasDerivAt switch (4*z/(1+z^2)^2) z := by
  convert ((((hasDerivAt_id z).pow 2).sub_const 1).div
    (((hasDerivAt_id z).pow 2).const_add 1) (ne_of_gt (denominator_positive z))) using 1
  · rfl
  · simp [id_eq]; ring

theorem pulse_identity (z : ℝ) : (pulse z)^2+(switch z)^2=1 := by
  dsimp [pulse,switch]
  field_simp
  <;> ring

theorem initial_bounds (d : ℝ) (hd : 0≤d) (small : d≤1) :
    |pulse d|≤2*d ∧ |switch d+1|≤2*d := by
  have hp := denominator_positive d
  have he : switch d+1=2*d^2/(1+d^2) := by
    dsimp [switch]; field_simp; ring
  rw [he,abs_of_nonneg (div_nonneg (by positivity) hp.le)]
  constructor
  · change |2*d/(1+d^2)|≤2*d
    rw [abs_of_nonneg (div_nonneg (by positivity) hp.le)]
    apply (div_le_iff₀ hp).mpr
    nlinarith [mul_nonneg hd (sq_nonneg d)]
  · apply (div_le_iff₀ hp).mpr
    nlinarith [sq_nonneg d,mul_nonneg hd (sq_nonneg d)]

structure Data where
  I1 : ℝ
  I2 : ℝ
  I3 : ℝ
  A : ℝ
  C : ℝ
  rate : ℝ
  A_pos : 0<A
  C_pos : 0<C
  rate_pos : 0<rate
  first : I1*A*rate=(I3-I2)*C
  second : I2*rate=(I3-I1)*A*C
  third : I3*C*rate=(I2-I1)*A

def exponent (p : Data) (d t : ℝ) := d*Real.exp (p.rate*t)

def spin (p : Data) (d : ℝ) : Spin where
  omega t := ![p.A*pulse (exponent p d t),switch (exponent p d t),
    p.C*pulse (exponent p d t)]
  alpha t :=
    let z := exponent p d t
    ![p.A*(2*(1-z^2)/(1+z^2)^2)*(p.rate*z),
      (4*z/(1+z^2)^2)*(p.rate*z),
      p.C*(2*(1-z^2)/(1+z^2)^2)*(p.rate*z)]
  derivative t i := by
    have hz : HasDerivAt (exponent p d) (p.rate*exponent p d t) t := by
      convert (((hasDerivAt_id t).const_mul p.rate).exp.const_mul d) using 1
      · rfl
      · dsimp [exponent]; ring
    fin_cases i
    · convert ((pulse_derivative _).comp t hz).const_mul p.A using 1 <;> simp <;> ring
    · exact (switch_derivative _).comp t hz
    · convert ((pulse_derivative _).comp t hz).const_mul p.C using 1 <;> simp <;> ring

theorem full_euler_law (p : Data) (d : ℝ) :
    EulerLaw (Matrix.diagonal ![p.I1,p.I2,p.I3]) (spin p d) (fun _ => 0) := by
  intro t
  ext i
  have h1 := p.first
  have h2 := p.second
  have h3 := p.third
  have hn := ne_of_gt (denominator_positive (exponent p d t))
  fin_cases i <;>
    simp [spin,angularMomentum,cross,Matrix.mulVec,dotProduct,Fin.sum_univ_succ,pulse,switch]
  all_goals
    field_simp
    ring_nf
  · linear_combination (2*exponent p d t-2*(exponent p d t)^3)*h1
  · linear_combination (4*(exponent p d t)^2)*h2
  · linear_combination (2*exponent p d t-2*(exponent p d t)^3)*h3

def equilibrium : Vec 3 := ![0,-1,0]

theorem near_initial (p : Data) (d : ℝ) (hd : 0≤d) (small : d≤1) :
    ∀ i, |(spin p d).omega 0 i-equilibrium i|≤2*(p.A+p.C+1)*d := by
  obtain ⟨hp,hs⟩ := initial_bounds d hd small
  have ha := p.A_pos
  have hc := p.C_pos
  intro i
  fin_cases i <;> simp [spin,exponent,equilibrium]
  · rw [abs_of_pos ha]
    nlinarith [mul_le_mul_of_nonneg_left hp ha.le,mul_nonneg hc.le hd]
  · nlinarith [mul_nonneg ha.le hd,mul_nonneg hc.le hd]
  · rw [abs_of_pos hc]
    nlinarith [mul_le_mul_of_nonneg_left hp hc.le,mul_nonneg ha.le hd]

theorem escape_at (p : Data) (d : ℝ) (positive : 0<d) :
    (spin p d).omega (Real.log (1/d)/p.rate)=![p.A,0,p.C] := by
  have he : exponent p d (Real.log (1/d)/p.rate)=1 := by
    dsimp [exponent]
    rw [mul_div_cancel₀ _ (ne_of_gt p.rate_pos),Real.exp_log (div_pos (by norm_num) positive)]
    field_simp
  change ![p.A*pulse (exponent p d (Real.log (1/d)/p.rate)),
    switch (exponent p d (Real.log (1/d)/p.rate)),
    p.C*pulse (exponent p d (Real.log (1/d)/p.rate))]=_
  rw [he]
  norm_num [pulse,switch]

theorem nonlinear_escape (p : Data) (eps : ℝ) (positive : 0<eps) :
    ∃ (d T : ℝ), 0<d ∧ 0<T ∧
      (∀ i, |(spin p d).omega 0 i-equilibrium i|<eps) ∧
      (spin p d).omega T 0=p.A ∧
      EulerLaw (Matrix.diagonal ![p.I1,p.I2,p.I3]) (spin p d) (fun _ => 0) := by
  let K := 2*(p.A+p.C+1)
  have hk : 0<K := by dsimp [K]; linarith [p.A_pos,p.C_pos]
  let d := min (1/2) (eps/(2*K))
  have hd : 0<d := lt_min (by norm_num) (div_pos positive (by positivity))
  have hs : d<1 := lt_of_le_of_lt (min_le_left _ _) (by norm_num)
  have hbound : K*d≤eps/2 := by
    have h := min_le_right (1/2:ℝ) (eps/(2*K))
    have hh := mul_le_mul_of_nonneg_left h hk.le
    dsimp [d]
    convert hh using 1 <;> field_simp <;> ring
  have ht : 0<Real.log (1/d)/p.rate := div_pos
    (Real.log_pos ((one_lt_div hd).mpr hs)) p.rate_pos
  refine ⟨d,Real.log (1/d)/p.rate,hd,ht,?_,?_,full_euler_law p d⟩
  · intro i
    exact (near_initial p d hd.le hs.le i).trans_lt (hbound.trans_lt (by linarith))
  · exact congrFun (escape_at p d hd) 0

/-- Construct the escape family for every strictly ordered positive inertia
triple. The separation rate is derived, not fitted to a desired trajectory. -/
def ordered (I1 I2 I3 : ℝ) (positive : 0<I1) (order12 : I1<I2) (order23 : I2<I3) :
    Data := by
  let A := Real.sqrt (I2*(I3-I2)/(I1*(I3-I1)))
  let C := Real.sqrt (I2*(I2-I1)/(I3*(I3-I1)))
  have hi2 : 0<I2 := lt_trans positive order12
  have hi3 : 0<I3 := lt_trans hi2 order23
  have ha : 0<A := Real.sqrt_pos.mpr
    (div_pos (mul_pos hi2 (sub_pos.mpr order23))
      (mul_pos positive (sub_pos.mpr (lt_trans order12 order23))))
  have hc : 0<C := Real.sqrt_pos.mpr
    (div_pos (mul_pos hi2 (sub_pos.mpr order12))
      (mul_pos hi3 (sub_pos.mpr (lt_trans order12 order23))))
  have hasq : A^2=I2*(I3-I2)/(I1*(I3-I1)) := Real.sq_sqrt (le_of_lt
    (div_pos (mul_pos hi2 (sub_pos.mpr order23))
      (mul_pos positive (sub_pos.mpr (lt_trans order12 order23)))))
  have hcsq : C^2=I2*(I2-I1)/(I3*(I3-I1)) := Real.sq_sqrt (le_of_lt
    (div_pos (mul_pos hi2 (sub_pos.mpr order12))
      (mul_pos hi3 (sub_pos.mpr (lt_trans order12 order23)))))
  have hA : I1*(I3-I1)*A^2=I2*(I3-I2) := by
    rw [hasq]
    field_simp [positive.ne', (sub_pos.mpr (lt_trans order12 order23)).ne']
  have hC : I3*(I3-I1)*C^2=I2*(I2-I1) := by
    rw [hcsq]
    field_simp [hi3.ne', (sub_pos.mpr (lt_trans order12 order23)).ne']
  refine ⟨I1,I2,I3,A,C,(I3-I1)*A*C/I2,ha,hc,?_,?_,?_,?_⟩
  · exact div_pos (mul_pos (mul_pos (sub_pos.mpr (lt_trans order12 order23)) ha) hc) hi2
  · field_simp [hi2.ne']
    linear_combination hA
  · field_simp
  · field_simp [hi2.ne']
    linear_combination hC

theorem ordered_middle_axis_unstable (I1 I2 I3 : ℝ) (positive : 0<I1)
    (order12 : I1<I2) (order23 : I2<I3) :
    ∃ distance : ℝ, 0<distance ∧ ∀ eps : ℝ, 0<eps →
      ∃ (w : Spin) (T : ℝ), 0<T ∧
        EulerLaw (Matrix.diagonal ![I1,I2,I3]) w (fun _ => 0) ∧
        (∀ i, |w.omega 0 i-equilibrium i|<eps) ∧ |w.omega T 0|=distance := by
  let p := ordered I1 I2 I3 positive order12 order23
  refine ⟨p.A,p.A_pos,fun eps heps => ?_⟩
  obtain ⟨d,T,hd,hT,hnear,hfar,hlaw⟩ := nonlinear_escape p eps heps
  exact ⟨spin p d,T,hT,hlaw,hnear,by rw [hfar,abs_of_pos p.A_pos]⟩

end
end PhysHorizon.NonlinearEscape
