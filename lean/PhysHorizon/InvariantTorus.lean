module

public import PhysHorizon.Nonlinear
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv

/-! Invariant-torus certificates and the finite Fourier homological equation.
The embedding equation is checked against the vector field; an approximate
embedding gives a residual-to-trajectory bound. Small divisors are retained.
This does not assert the general nonlinear KAM existence theorem. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.InvariantTorus
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical Matrix Finset
variable {n : ℕ} {E : Type} [NormedAddCommGroup E] [NormedSpace ℝ E]

def angle (theta omega : Vec n) (t : ℝ) := theta+t • omega

theorem angle_derivative (theta omega : Vec n) (t : ℝ) :
    HasDerivAt (angle theta omega) omega t := by
  convert ((hasDerivAt_id t).smul_const omega).const_add theta using 1
  · rfl
  · simp only [one_smul]

theorem embedded_derivative (K : Vec n → E) (dK : Vec n → Vec n →L[ℝ] E)
    (derivative : ∀ theta, HasFDerivAt K (dK theta) theta)
    (theta omega : Vec n) (t : ℝ) :
    HasDerivAt (fun s => K (angle theta omega s)) (dK (angle theta omega t) omega) t :=
  (derivative _).comp_hasDerivAt t (angle_derivative theta omega t)

theorem invariant_trajectory (F : E → E) (K : Vec n → E)
    (dK : Vec n → Vec n →L[ℝ] E)
    (derivative : ∀ theta, HasFDerivAt K (dK theta) theta) (omega : Vec n)
    (invariant : ∀ theta, dK theta omega=F (K theta)) (theta : Vec n) :
    (K (angle theta omega 0)=K theta) ∧
      ∀ t, HasDerivAt (fun s => K (angle theta omega s)) (F (K (angle theta omega t))) t := by
  refine ⟨by simp [angle],?_⟩
  intro t
  simpa only [invariant] using embedded_derivative K dK derivative theta omega t

theorem residual_trajectory_bound (F : E → E) (K : Vec n → E)
    (dK : Vec n → Vec n →L[ℝ] E)
    (derivative : ∀ theta, HasFDerivAt K (dK theta) theta)
    (omega theta : Vec n) (q dq : ℝ → E) (D : Set E) (a b delta L eps : ℝ)
    (actual : ∀ t, HasDerivAt q (dq t) t)
    (law : ∀ t∈Set.Icc a b, dq t=F (q t))
    (tube : ∀ t∈Set.Icc a b, q t∈D ∧ K (angle theta omega t)∈D)
    (lipschitz : ∀ x∈D, ∀ y∈D, ‖F x-F y‖≤L*‖x-y‖)
    (residual : ∀ t∈Set.Icc a b,
      ‖dK (angle theta omega t) omega-F (K (angle theta omega t))‖≤eps)
    (initial : ‖q a-K (angle theta omega a)‖≤delta) :
    ∀ t∈Set.Icc a b, ‖q t-K (angle theta omega t)‖≤gronwallBound delta L eps (t-a) := by
  exact PhysHorizon.Nonlinear.residual_flow_bound (fun _ => F) q
    (fun t => K (angle theta omega t)) dq
    (fun t => dK (angle theta omega t) omega) D a b delta L eps
    actual (embedded_derivative K dK derivative theta omega) tube
    (fun _ _ => lipschitz) law residual initial

def mode (A B : ℝ) (k theta : Vec n) := A*Real.cos (k ⬝ᵥ theta)+B*Real.sin (k ⬝ᵥ theta)
def corrector (A B : ℝ) (k omega theta : Vec n) :=
  (A*Real.sin (k ⬝ᵥ theta)-B*Real.cos (k ⬝ᵥ theta))/(k ⬝ᵥ omega)

theorem mode_primitive (A B : ℝ) (k omega theta : Vec n) (nonresonant : k ⬝ᵥ omega≠0) (t : ℝ) :
    HasDerivAt (fun s => corrector A B k omega (angle theta omega s))
      (mode A B k (angle theta omega t)) t := by
  have hd := (potentialDifferential k).hasFDerivAt.comp_hasDerivAt t (angle_derivative theta omega t)
  have he : potentialDifferential k omega=k ⬝ᵥ omega := rfl
  rw [he] at hd
  convert ((hd.sin.const_mul A).sub (hd.cos.const_mul B)).div_const (k ⬝ᵥ omega) using 1
  · rfl
  · dsimp [mode]
    have hpot (x : Vec n) : potentialDifferential k x=k ⬝ᵥ x := rfl
    simp only [hpot]
    field_simp [nonresonant]
    <;> ring

theorem corrector_bound (A B : ℝ) (k omega theta : Vec n) :
    |corrector A B k omega theta|≤(|A|+|B|)/|k ⬝ᵥ omega| := by
  rw [corrector,abs_div]
  apply div_le_div_of_nonneg_right _ (abs_nonneg _)
  calc
    _ ≤ |A*Real.sin (k ⬝ᵥ theta)|+|B*Real.cos (k ⬝ᵥ theta)| := abs_sub _ _
    _ ≤ _ := by
      simp only [abs_mul]
      nlinarith [mul_le_mul_of_nonneg_left (Real.abs_sin_le_one (k ⬝ᵥ theta)) (abs_nonneg A),
        mul_le_mul_of_nonneg_left (Real.abs_cos_le_one (k ⬝ᵥ theta)) (abs_nonneg B)]

theorem finite_homological {m : ℕ} (A B : Fin m → ℝ) (k : Fin m → Vec n)
    (omega theta : Vec n) (nonresonant : ∀ j, k j ⬝ᵥ omega≠0) (t : ℝ) :
    HasDerivAt (fun s => ∑ j, corrector (A j) (B j) (k j) omega (angle theta omega s))
      (∑ j, mode (A j) (B j) (k j) (angle theta omega t)) t := by
  convert HasDerivAt.sum (u := Finset.univ) (fun j _ => mode_primitive (A j) (B j) (k j) omega theta
    (nonresonant j) t) using 1
  funext s
  simp only [Finset.sum_apply]

theorem finite_corrector_bound {m : ℕ} (A B : Fin m → ℝ) (k : Fin m → Vec n) (omega theta : Vec n) :
    |∑ j, corrector (A j) (B j) (k j) omega theta|≤∑ j, (|A j|+|B j|)/|k j ⬝ᵥ omega| :=
  (Finset.abs_sum_le_sum_abs _ _).trans (Finset.sum_le_sum (fun j _ => corrector_bound (A j) (B j) _ _ _))

theorem small_divisor_bound (A B gamma : ℝ) (k omega theta : Vec n)
    (positive : 0<gamma) (divisor : gamma≤|k ⬝ᵥ omega|) :
    |corrector A B k omega theta|≤(|A|+|B|)/gamma := by
  exact (corrector_bound A B k omega theta).trans
    (div_le_div_of_nonneg_left (by positivity) positive divisor)

/-- A resonant constant mode is an obstruction, rather than a zero
corrector silently obtained from the totalized inverse at zero. -/
theorem resonance_obstruction (A : ℝ) (nonzero : A≠0) :
    ¬ HasDerivAt (fun t : ℝ => corrector A 0 (0 : Vec n) 0 (angle 0 0 t)) A 0 := by
  intro hd
  have he : (fun t : ℝ => corrector A 0 (0 : Vec n) 0 (angle 0 0 t))=fun _ => 0 := by
    funext t; simp [corrector]
  rw [he] at hd
  exact nonzero (hd.unique (hasDerivAt_const 0 (0:ℝ)))

end
end PhysHorizon.InvariantTorus
