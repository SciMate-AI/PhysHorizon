module

public import PhysHorizon.Nonlinear
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.DerivHyp
public import Mathlib.Analysis.SpecialFunctions.Exp

/-! A genuine nonlinear homoclinic trajectory and a sensitivity theorem
for the logistic dynamics. Their derivatives and iterates are calculated;
linearized instability is not substituted for a nonlinear orbit. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.NonlinearOrbits
noncomputable section
open PhysHorizon.Newton PhysHorizon.Nonlinear Filter
open scoped Topology

def pulse (a w t : ℝ) := a/Real.cosh (w*t)
def pulseRate (a w t : ℝ) := -a*w*Real.sinh (w*t)/(Real.cosh (w*t))^2
def pulseAcceleration (a w t : ℝ) :=
  a*w^2*((Real.sinh (w*t))^2-1)/(Real.cosh (w*t))^3

theorem pulse_derivative (a w t : ℝ) : HasDerivAt (pulse a w) (pulseRate a w t) t := by
  convert (hasDerivAt_const t a).div (((hasDerivAt_id t).const_mul w).cosh)
    (Real.cosh_pos _).ne' using 1
  · funext s; simp [pulse,mul_comm]
  · simp [pulseRate,mul_comm,mul_left_comm,mul_assoc]

theorem pulse_rate_derivative (a w t : ℝ) :
    HasDerivAt (pulseRate a w) (pulseAcceleration a w t) t := by
  have ht : HasDerivAt (fun s : ℝ => w*s) w t := by simpa using (hasDerivAt_id t).const_mul w
  convert (ht.sinh.const_mul (-a*w)).div (ht.cosh.pow 2) (pow_ne_zero 2 (Real.cosh_pos _).ne') using 1
  · rfl
  · have hs := Real.cosh_sq_sub_sinh_sq (w*t)
    dsimp [pulseAcceleration]
    field_simp
    linear_combination a*w^2*hs

def homoclinic (a w : ℝ) : Motion 1 where
  position t := ![pulse a w t]
  velocity t := ![pulseRate a w t]
  acceleration t := ![pulseAcceleration a w t]
  position_derivative t i := by fin_cases i; exact pulse_derivative a w t
  velocity_derivative t i := by fin_cases i; exact pulse_rate_derivative a w t

theorem homoclinic_duffing (a w : ℝ) (ha : a≠0) (t : ℝ) :
    (homoclinic a w).acceleration t 0=
      w^2*(homoclinic a w).position t 0-
        (2*w^2/a^2)*((homoclinic a w).position t 0)^3 := by
  have hs := Real.cosh_sq_sub_sinh_sq (w*t)
  simp [homoclinic,pulse,pulseAcceleration]
  field_simp [ha,(Real.cosh_pos (w*t)).ne']
  nlinarith [hs]

theorem homoclinic_zero_energy (a w : ℝ) (ha : a≠0) (t : ℝ) :
    (pulseRate a w t)^2/2-w^2*(pulse a w t)^2/2+
      (w^2/(2*a^2))*(pulse a w t)^4=0 := by
  have hs := Real.cosh_sq_sub_sinh_sq (w*t)
  dsimp [pulse,pulseRate]
  field_simp [ha,(Real.cosh_pos (w*t)).ne']
  linear_combination -a^2*w^2*hs

theorem pulse_bound (a w t : ℝ) :
    |pulse a w t|≤2*|a| *Real.exp (-|w*t|) := by
  have hc : Real.exp (|w*t|)/2≤Real.cosh (w*t) := by
    rw [← Real.cosh_abs,Real.cosh_eq]
    linarith [Real.exp_pos (-|w*t|)]
  rw [pulse,abs_div,abs_of_pos (Real.cosh_pos _)]
  apply (div_le_iff₀ (Real.cosh_pos _)).mpr
  have he : Real.exp (-|w*t|)*Real.exp (|w*t|)=1 := by
    rw [← Real.exp_add,neg_add_cancel,Real.exp_zero]
  have hh := mul_le_mul_of_nonneg_left hc
    (mul_nonneg (abs_nonneg a) (Real.exp_pos (-|w*t|)).le)
  have hid : |a| * Real.exp (-|w*t|) * (Real.exp |w*t| / 2)=|a|/2 := by
    calc
      _ = |a|/2*(Real.exp (-|w*t|)*Real.exp |w*t|) := by ring
      _ = _ := by rw [he]; ring
  rw [hid] at hh
  nlinarith

theorem pulse_limit_forward (a w : ℝ) (positive : 0<w) :
    Tendsto (pulse a w) atTop (𝓝 0) := by
  have ht : Tendsto (fun t : ℝ => w*t) atTop atTop :=
    tendsto_id.const_mul_atTop positive
  have he : Tendsto (fun t : ℝ => 2*|a| *Real.exp (-(w*t))) atTop (𝓝 0) := by
    simpa using (Real.tendsto_exp_neg_atTop_nhds_zero.comp ht).const_mul (2*|a|)
  apply squeeze_zero_norm' _ he
  filter_upwards [eventually_ge_atTop (0:ℝ)] with t ht
  simpa [Real.norm_eq_abs,abs_of_nonneg (mul_nonneg positive.le ht)] using pulse_bound a w t

theorem pulse_limit_backward (a w : ℝ) (positive : 0<w) :
    Tendsto (pulse a w) atBot (𝓝 0) := by
  have ht := (pulse_limit_forward a w positive).comp tendsto_neg_atBot_atTop
  convert ht using 1
  funext t
  simp [pulse,Real.cosh_neg]

theorem rate_bound (a w t : ℝ) : |pulseRate a w t|≤|w| *|pulse a w t| := by
  have hs : |Real.sinh (w*t)|≤Real.cosh (w*t) := by
    have he := Real.cosh_sq_sub_sinh_sq (w*t)
    have ha := sq_abs (Real.sinh (w*t))
    nlinarith [abs_nonneg (Real.sinh (w*t)),Real.cosh_pos (w*t)]
  simp only [pulseRate,pulse,abs_div,abs_mul,abs_neg,abs_pow,
    abs_of_pos (Real.cosh_pos _)]
  apply (div_le_iff₀ (sq_pos_of_pos (Real.cosh_pos _))).mpr
  calc
    _ ≤ |a| * |w| * Real.cosh (w*t) :=
      mul_le_mul_of_nonneg_left hs (mul_nonneg (abs_nonneg a) (abs_nonneg w))
    _ = _ := by field_simp

theorem rate_limit_forward (a w : ℝ) (positive : 0<w) :
    Tendsto (pulseRate a w) atTop (𝓝 0) := by
  have he : Tendsto (fun t => |w| *|pulse a w t|) atTop (𝓝 0) := by
    simpa using ((pulse_limit_forward a w positive).abs.const_mul |w|)
  exact squeeze_zero_norm (fun t => by simpa using rate_bound a w t) he

theorem rate_limit_backward (a w : ℝ) (positive : 0<w) :
    Tendsto (pulseRate a w) atBot (𝓝 0) := by
  have he : Tendsto (fun t => |w| *|pulse a w t|) atBot (𝓝 0) := by
    simpa using ((pulse_limit_backward a w positive).abs.const_mul |w|)
  exact squeeze_zero_norm (fun t => by simpa using rate_bound a w t) he

theorem logistic_sine (x : ℝ) : logistic 4 ((Real.sin x)^2)=(Real.sin (2*x))^2 := by
  have hs := Real.sin_sq_add_cos_sq x
  rw [Real.sin_two_mul]
  dsimp [logistic]
  nlinarith [hs]

theorem logistic_iterates (n : ℕ) (x : ℝ) :
    (logistic 4)^[n] ((Real.sin x)^2)=(Real.sin ((2:ℝ)^n*x))^2 := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [Function.iterate_succ_apply',ih,logistic_sine]
    congr 2
    rw [pow_succ]
    ring

theorem logistic_separating_initial (n : ℕ) :
    (logistic 4)^[n] ((Real.sin (Real.pi/(2:ℝ)^(n+1)))^2)=1 := by
  rw [logistic_iterates]
  have he : (2:ℝ)^n*(Real.pi/(2:ℝ)^(n+1))=Real.pi/2 := by
    rw [pow_succ]
    field_simp
  rw [he,Real.sin_pi_div_two]
  norm_num

theorem logistic_sensitivity_at_zero (delta : ℝ) (positive : 0<delta) :
    ∃ (x : ℝ) (n : ℕ), 0≤x ∧ x≤1 ∧ |x|<delta ∧
      |(logistic 4)^[n] x-(logistic 4)^[n] 0|=1 := by
  have hp : Tendsto (fun n : ℕ => (1/2:ℝ)^n) atTop (𝓝 0) :=
    tendsto_pow_atTop_nhds_zero_of_lt_one (by norm_num) (by norm_num)
  have he : Tendsto (fun n : ℕ => (Real.sin (Real.pi/(2:ℝ)^(n+1)))^2) atTop (𝓝 0) := by
    have hi := ((Real.continuous_sin.tendsto _).comp
      ((hp.mul_const (1/2:ℝ)).const_mul Real.pi)).pow 2
    convert hi using 1
    · funext n
      congr 2
      dsimp
      simp [pow_succ,one_div,inv_pow,div_eq_mul_inv,mul_assoc,mul_comm]
    · simp
  obtain ⟨n,hn⟩ := (he.eventually (gt_mem_nhds positive)).exists
  refine ⟨(Real.sin (Real.pi/(2:ℝ)^(n+1)))^2,n,sq_nonneg _,?_,?_,?_⟩
  · exact (sq_le_one_iff_abs_le_one _).mpr (Real.abs_sin_le_one _)
  · rwa [abs_of_nonneg (sq_nonneg _)]
  · have hz : ∀ j : ℕ, (logistic 4)^[j] 0=0 := by
      intro j
      induction j with
      | zero => rfl
      | succ j ih => rw [Function.iterate_succ_apply',ih]; norm_num [logistic]
    rw [logistic_separating_initial,hz n]
    norm_num

end
end PhysHorizon.NonlinearOrbits
