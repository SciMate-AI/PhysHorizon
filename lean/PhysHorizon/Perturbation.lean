module

public import PhysHorizon.Nonlinear
public import PhysHorizon.Mechanics
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Bounds

/-! A nonlinear pendulum and the small-angle Horizon, with a proved domain
residual and an actual trajectory comparison. A first-order averaging
corrector is differentiated explicitly; its residual is second order in eps.
No tolerance or global existence is implicit in these declarations. -/

set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.Perturbation
noncomputable section
open PhysHorizon.Newton PhysHorizon.Mechanics PhysHorizon.Nonlinear

def Pendulum (omega : ℝ) (q : Motion 1) : Prop :=
  ∀ t, q.acceleration t 0= -omega^2*Real.sin (q.position t 0)

theorem sine_residual (omega x R : ℝ) (domain : |x|≤R) :
    |(-omega^2*Real.sin x)-(-omega^2*x)|≤omega^2*R^3/6 := by
  have hr : 0≤R := (abs_nonneg x).trans domain
  have he : (-omega^2*Real.sin x)-(-omega^2*x)=omega^2*(x-Real.sin x) := by ring
  rw [he,abs_mul,abs_of_nonneg (sq_nonneg omega)]
  have hp := pow_le_pow_left₀ (abs_nonneg x) domain 3
  nlinarith [mul_le_mul_of_nonneg_left (Real.abs_sub_sin_le x) (sq_nonneg omega),
    mul_le_mul_of_nonneg_left hp (sq_nonneg omega)]

def linearField (omega : ℝ) (z : ℝ × ℝ) := (z.2,-omega^2*z.1)

theorem linear_lipschitz (omega : ℝ) (u v : ℝ × ℝ) :
    ‖linearField omega u-linearField omega v‖≤max 1 (omega^2)*‖u-v‖ := by
  simp only [linearField,Prod.mk_sub_mk,Prod.norm_def,Real.norm_eq_abs]
  have he : -omega^2*u.1-(-omega^2*v.1)= -omega^2*(u.1-v.1) := by ring
  rw [he,abs_mul,abs_neg,abs_of_nonneg (sq_nonneg omega)]
  apply max_le
  · calc
      _ ≤ 1*max |u.1-v.1| |u.2-v.2| := by simpa using le_max_right |u.1-v.1| |u.2-v.2|
      _ ≤ _ := mul_le_mul_of_nonneg_right (le_max_left _ _) (by positivity)
  · exact mul_le_mul (le_max_right _ _) (le_max_left _ _) (abs_nonneg _) (by positivity)

theorem pendulum_linear_bound (omega : ℝ) (nonlinear linear : Motion 1)
    (law : Pendulum omega nonlinear)
    (linearLaw : ∀ t, linear.acceleration t 0= -omega^2*linear.position t 0)
    (a b R delta : ℝ)
    (domain : ∀ t ∈ Set.Icc a b, |nonlinear.position t 0|≤R)
    (initial : ‖(linear.position a 0,linear.velocity a 0)-
      (nonlinear.position a 0,nonlinear.velocity a 0)‖≤delta) :
    ∀ t ∈ Set.Icc a b,
      ‖(linear.position t 0,linear.velocity t 0)-
        (nonlinear.position t 0,nonlinear.velocity t 0)‖≤
          gronwallBound delta (max 1 (omega^2)) (omega^2*R^3/6) (t-a) := by
  apply residual_flow_bound (fun _ => linearField omega)
    (fun t => (linear.position t 0,linear.velocity t 0))
    (fun t => (nonlinear.position t 0,nonlinear.velocity t 0))
    (fun t => (linear.velocity t 0,linear.acceleration t 0))
    (fun t => (nonlinear.velocity t 0,nonlinear.acceleration t 0))
    Set.univ a b delta (max 1 (omega^2)) (omega^2*R^3/6)
    (fun t => (linear.position_derivative t 0).prodMk (linear.velocity_derivative t 0))
    (fun t => (nonlinear.position_derivative t 0).prodMk (nonlinear.velocity_derivative t 0))
    (fun _ _ => ⟨Set.mem_univ _,Set.mem_univ _⟩)
    (fun _ _ u _ v _ => linear_lipschitz omega u v) _ _ initial
  · intro t _
    simp [linearField,linearLaw]
  · intro t ht
    have hr : 0≤R := (abs_nonneg _).trans (domain t ht)
    simp only [linearField,Prod.mk_sub_mk,sub_self,Prod.norm_def,Real.norm_eq_abs,abs_zero]
    have hh := sine_residual omega (nonlinear.position t 0) R (domain t ht)
    rw [law t]
    apply max_le (by positivity)
    simpa only [sub_neg_eq_add] using hh

/-- F = average + d_t corrector; all partials have genuine derivatives. -/
structure AveragingData where
  average : ℝ → ℝ
  corrector : ℝ → ℝ → ℝ
  dt : ℝ → ℝ → ℝ
  dx : ℝ → ℝ → ℝ
  field : ℝ → ℝ → ℝ
  derivative : ∀ t x, HasFDerivAt (fun z : ℝ × ℝ => corrector z.1 z.2)
    (dt t x • ContinuousLinearMap.fst ℝ ℝ ℝ+
      dx t x • ContinuousLinearMap.snd ℝ ℝ ℝ) (t,x)
  splitting : ∀ t x, field t x=average x+dt t x

def corrected (p : AveragingData) (eps : ℝ) (z : ℝ → ℝ) (t : ℝ) :=
  z t+eps*p.corrector t (z t)

theorem corrector_derivative (p : AveragingData) (eps : ℝ) (z : ℝ → ℝ)
    (t : ℝ) (law : HasDerivAt z (eps*p.average (z t)) t) :
    HasDerivAt (corrected p eps z)
      (eps*p.field t (z t)+eps^2*p.dx t (z t)*p.average (z t)) t := by
  have hh := law.add (((p.derivative t (z t)).comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk law)).const_mul eps)
  convert hh using 1
  · rfl
  · simp [p.splitting]
    ring

theorem averaging_residual (p : AveragingData) (eps K U D B t : ℝ) (z : ℝ → ℝ)
    (lipschitz : |p.field t (z t)-p.field t (corrected p eps z t)|≤
      K*|z t-corrected p eps z t|)
    (boundU : |p.corrector t (z t)|≤U) (boundD : |p.dx t (z t)|≤D)
    (boundB : |p.average (z t)|≤B) (positiveK : 0≤K) (positiveD : 0≤D) :
    |(eps*p.field t (z t)+eps^2*p.dx t (z t)*p.average (z t))-
      eps*p.field t (corrected p eps z t)|≤eps^2*(K*U+D*B) := by
  have he : (eps*p.field t (z t)+eps^2*p.dx t (z t)*p.average (z t))-
      eps*p.field t (corrected p eps z t)=
      eps*(p.field t (z t)-p.field t (corrected p eps z t))+
        eps^2*p.dx t (z t)*p.average (z t) := by ring
  rw [he]
  have hgap : |z t-corrected p eps z t|=|eps| *|p.corrector t (z t)| := by
    simp [corrected,abs_mul]
  rw [hgap] at lipschitz
  have hfirst := mul_le_mul_of_nonneg_left lipschitz (abs_nonneg eps)
  have habs : |eps| *(K*(|eps| *|p.corrector t (z t)|))=
      eps^2*K*|p.corrector t (z t)| := by
    calc
      _ = |eps|^2*K*|p.corrector t (z t)| := by ring
      _ = _ := by rw [sq_abs]
  rw [habs] at hfirst
  have hu := mul_le_mul_of_nonneg_left boundU (mul_nonneg (sq_nonneg eps) positiveK)
  have hdb := mul_le_mul boundD boundB (abs_nonneg _) positiveD
  have hsecond := mul_le_mul_of_nonneg_left hdb (sq_nonneg eps)
  have hh := abs_add_le (eps*(p.field t (z t)-p.field t (corrected p eps z t)))
    (eps^2*p.dx t (z t)*p.average (z t))
  simp only [abs_mul,abs_pow,abs_of_nonneg (sq_nonneg eps)] at hh
  linarith

/-- The corrector residual is consumed by the same trajectory certificate
as other approximations. Domain and regularity remain explicit premises. -/
theorem averaging_flow_bound (p : AveragingData) (eps K U D B a b delta : ℝ)
    (x z : ℝ → ℝ) (S : Set ℝ)
    (exact : ∀ t, HasDerivAt x (eps*p.field t (x t)) t)
    (averaged : ∀ t, HasDerivAt z (eps*p.average (z t)) t)
    (tube : ∀ t ∈ Set.Icc a b, x t ∈ S ∧ corrected p eps z t ∈ S)
    (base_tube : ∀ t ∈ Set.Icc a b, z t ∈ S)
    (lip : ∀ t ∈ Set.Icc a b, ∀ u ∈ S, ∀ v ∈ S,
      |p.field t u-p.field t v|≤K*|u-v|)
    (bounds : ∀ t ∈ Set.Icc a b,
      |p.corrector t (z t)|≤U ∧ |p.dx t (z t)|≤D ∧ |p.average (z t)|≤B)
    (positiveK : 0≤K) (positiveD : 0≤D)
    (initial : |x a-corrected p eps z a|≤delta) :
    ∀ t ∈ Set.Icc a b, |x t-corrected p eps z t|≤
      gronwallBound delta (|eps| *K) (eps^2*(K*U+D*B)) (t-a) := by
  apply residual_flow_bound (fun t u => eps*p.field t u) x (corrected p eps z)
    (fun t => eps*p.field t (x t))
    (fun t => eps*p.field t (z t)+eps^2*p.dx t (z t)*p.average (z t))
    S a b delta (|eps| *K) (eps^2*(K*U+D*B)) exact
    (fun t => corrector_derivative p eps z t (averaged t)) tube _ _ _ initial
  · intro t ht u hu v hv
    simp only [Real.norm_eq_abs,← mul_sub,abs_mul]
    nlinarith [mul_le_mul_of_nonneg_left (lip t ht u hu v hv) (abs_nonneg eps)]
  · intro _ _
    rfl
  · intro t ht
    exact averaging_residual p eps K U D B t z
      (lip t ht _ (base_tube t ht) _ (tube t ht).2)
      (bounds t ht).1 (bounds t ht).2.1 (bounds t ht).2.2 positiveK positiveD

/-- A nonempty oscillatory example with a genuine periodic corrector. -/
def sinusoidalData (a b : ℝ) : AveragingData where
  average _ := a
  corrector t _ := -b*Real.cos t
  dt t _ := b*Real.sin t
  dx _ _ := 0
  field t _ := a+b*Real.sin t
  derivative t x := by
    have hd := hasFDerivAt_fst.cos.const_mul (-b) (x := (t,x))
    convert hd using 1
    apply ContinuousLinearMap.ext
    intro u
    simp
    ring
  splitting _ _ := rfl

def oscillatorySolution (a b eps x0 t : ℝ) := x0+eps*a*t+eps*b*(1-Real.cos t)

theorem sinusoidal_solution (a b eps x0 t : ℝ) :
    HasDerivAt (oscillatorySolution a b eps x0)
      (eps*(sinusoidalData a b).field t (oscillatorySolution a b eps x0 t)) t := by
  convert (((hasDerivAt_id t).const_mul (eps*a)).const_add x0).add
    (((Real.hasDerivAt_cos t).const_sub 1).const_mul (eps*b)) using 1
  · rfl
  · simp [sinusoidalData]
    ring

theorem sinusoidal_averaging_bound (a b eps x0 t : ℝ) :
    |oscillatorySolution a b eps x0 t-(x0+eps*a*t)|≤2*|eps*b| := by
  have he : oscillatorySolution a b eps x0 t-(x0+eps*a*t)=eps*b*(1-Real.cos t) := by
    dsimp [oscillatorySolution]
    ring
  rw [he,abs_mul,abs_of_nonneg (sub_nonneg.mpr (Real.cos_le_one _))]
  nlinarith [mul_le_mul_of_nonneg_left (Real.neg_one_le_cos t) (abs_nonneg (eps*b))]

end
end PhysHorizon.Perturbation
