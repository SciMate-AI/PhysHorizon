module

public import PhysHorizon.Oscillations
public import Mathlib.Analysis.InnerProductSpace.Rayleigh
public import Mathlib.Analysis.Normed.Algebra.MatrixExponential

/-! Spectral extremal principles and a Floquet transport contract. The latter
uses an actual invertible fundamental matrix and periodic coefficient law;
it derives monodromy and solution transport, without presupposing a matrix
logarithm or claiming a general real Floquet factorization exists. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.SpectralFloquet
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames Matrix Finset
open scoped RealInnerProductSpace

theorem spectral_energy_bounds {n : ℕ} (M K S : Mat n) (lambda x : Vec n)
    (mass : S.transpose*M*S=1)
    (stiffness : S.transpose*K*S=Matrix.diagonal lambda) (lo hi : ℝ)
    (lower : ∀ i, lo≤lambda i) (upper : ∀ i, lambda i≤hi) :
    lo*((S*ᵥx) ⬝ᵥ(M*ᵥ(S*ᵥx)))≤(S*ᵥx) ⬝ᵥ(K*ᵥ(S*ᵥx)) ∧
      (S*ᵥx) ⬝ᵥ(K*ᵥ(S*ᵥx))≤hi*((S*ᵥx) ⬝ᵥ(M*ᵥ(S*ᵥx))) := by
  have hm : (S*ᵥx) ⬝ᵥ(M*ᵥ(S*ᵥx))=x ⬝ᵥx := by
    have he := PhysHorizon.Oscillations.quadratic_congruence M S x
    rw [mass] at he
    simp only [PhysHorizon.Oscillations.quadratic,Matrix.one_mulVec] at he
    linarith
  have hk : (S*ᵥx) ⬝ᵥ(K*ᵥ(S*ᵥx))=∑ i,lambda i*(x i)^2 := by
    have he := PhysHorizon.Oscillations.quadratic_congruence K S x
    rw [stiffness] at he
    have hx : (S*ᵥx) ⬝ᵥ(K*ᵥ(S*ᵥx))=x ⬝ᵥ((Matrix.diagonal lambda)*ᵥx) := by
      dsimp [PhysHorizon.Oscillations.quadratic] at he
      linarith
    rw [hx]
    simp only [dotProduct,Matrix.mulVec_diagonal]
    apply Finset.sum_congr rfl
    intro i _; ring
  rw [hm,hk]
  constructor
  · simp only [dotProduct,Finset.mul_sum]
    apply Finset.sum_le_sum
    intro i _
    nlinarith [mul_nonneg (sub_nonneg.mpr (lower i)) (sq_nonneg (x i))]
  · simp only [dotProduct,Finset.mul_sum]
    apply Finset.sum_le_sum
    intro i _
    nlinarith [mul_nonneg (sub_nonneg.mpr (upper i)) (sq_nonneg (x i))]

theorem rayleigh_extremum_is_mode {E : Type*} [NormedAddCommGroup E]
    [InnerProductSpace ℝ E] [CompleteSpace E]
    (K : E →L[ℝ] E) (symmetric : IsSelfAdjoint K) (x : E)
    (extremum : IsLocalExtrOn K.reApplyInnerSelf (Metric.sphere (0:E) ‖x‖) x) :
    K x=K.rayleighQuotient x • x :=
  symmetric.eq_smul_self_of_isLocalExtrOn_real extremum

structure Fundamental (n : ℕ) (A : ℝ → Mat n) where
  point : ℝ → Mat n
  inverse : ℝ → Mat n
  left_inverse : ∀ t, inverse t*point t=1
  right_inverse : ∀ t, point t*inverse t=1
  derivative : ∀ t i j, HasDerivAt (fun s => point s i j) ((A t*point t) i j) t
  inverse_derivative : ∀ t i j, HasDerivAt (fun s => inverse s i j) ((-inverse t*A t) i j) t

theorem matrix_product_derivative {n : ℕ} (P Q : ℝ → Mat n) (dP dQ : Mat n) (t : ℝ)
    (hp : ∀ i j, HasDerivAt (fun s => P s i j) (dP i j) t)
    (hq : ∀ i j, HasDerivAt (fun s => Q s i j) (dQ i j) t) (i j : Fin n) :
    HasDerivAt (fun s => (P s*Q s) i j) ((dP*Q t+P t*dQ) i j) t := by
  convert HasDerivAt.sum (u := Finset.univ) (fun k _ => (hp i k).mul (hq k j)) using 1
  · funext s
    simp only [Matrix.mul_apply,Finset.sum_apply,Pi.mul_apply]
  · simp only [Matrix.mul_apply,Matrix.add_apply,Finset.sum_add_distrib]

theorem monodromy {n : ℕ} (A : ℝ → Mat n) (F : Fundamental n A) (T : ℝ)
    (periodic : ∀ t, A (t+T)=A t) (identity : F.point 0=1) (t : ℝ) :
    F.point (t+T)=F.point t*F.point T := by
  have hd (s : ℝ) (i j : Fin n) :
      HasDerivAt (fun r => (F.inverse r*F.point (r+T)) i j) 0 s := by
    have hh := matrix_product_derivative F.inverse (fun r => F.point (r+T))
      (-F.inverse s*A s) (A (s+T)*F.point (s+T)) s (F.inverse_derivative s)
      (fun i j => by
        convert (F.derivative (s+T) i j).comp s ((hasDerivAt_id s).add_const T) using 1
        · rfl
        · simp) i j
    simpa only [periodic,neg_mul,Matrix.mul_assoc,neg_add_cancel,Matrix.zero_apply] using hh
  have he : F.inverse t*F.point (t+T)=F.point T := by
    ext i j
    have hc := is_const_of_deriv_eq_zero (fun s => (hd s i j).differentiableAt)
      (fun s => (hd s i j).deriv) t 0
    have hz : F.inverse 0=1 := by simpa only [identity,Matrix.mul_one] using F.left_inverse 0
    simpa only [zero_add,hz,Matrix.one_mul] using hc
  have hh := congrArg (fun M => F.point t*M) he
  simpa only [← Matrix.mul_assoc,F.right_inverse,Matrix.one_mul] using hh

theorem transported_solution {n : ℕ} (A : ℝ → Mat n) (F : Fundamental n A)
    (x0 : Vec n) (t : ℝ) (i : Fin n) :
    HasDerivAt (fun s => (F.point s*ᵥx0) i) ((A t*ᵥ(F.point t*ᵥx0)) i) t := by
  convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (F.derivative t i j).mul_const (x0 j)) using 1
  · funext s
    simp only [Matrix.mulVec,dotProduct,Finset.sum_apply]
  · change (A t*ᵥ(F.point t*ᵥx0)) i=((A t*F.point t)*ᵥx0) i
    rw [Matrix.mulVec_mulVec]

def scalarPeriodic (a b : ℝ) : Fundamental 1 (fun t => !![a+b*Real.cos t]) where
  point t := !![Real.exp (a*t+b*Real.sin t)]
  inverse t := !![Real.exp (-(a*t+b*Real.sin t))]
  left_inverse t := by
    ext i j; fin_cases i; fin_cases j
    simp [Matrix.mul_apply,Fin.sum_univ_succ,← Real.exp_add]
  right_inverse t := by
    ext i j; fin_cases i; fin_cases j
    simp [Matrix.mul_apply,Fin.sum_univ_succ,← Real.exp_add]
  derivative t i j := by
    fin_cases i; fin_cases j
    convert (((hasDerivAt_id t).const_mul a).add ((Real.hasDerivAt_sin t).const_mul b)).exp using 1
    · rfl
    · simp [Matrix.mul_apply,Fin.sum_univ_succ]; ring
  inverse_derivative t i j := by
    fin_cases i; fin_cases j
    convert ((((hasDerivAt_id t).const_mul a).add ((Real.hasDerivAt_sin t).const_mul b)).neg).exp using 1
    · rfl
    · simp [Matrix.mul_apply,Fin.sum_univ_succ]; ring

theorem periodic_multiplier (a b : ℝ) :
    (scalarPeriodic a b).point (2*Real.pi)=!![Real.exp (2*Real.pi*a)] := by
  simp only [scalarPeriodic,Real.sin_two_pi,mul_zero,add_zero]
  congr 2
  ring

/-- A Floquet factor is constructed when a real monodromy logarithm has
been supplied and checked. Existence of that logarithm is not assumed for
every real matrix; periodicity is a derived conclusion. -/
def periodicFactor {n : ℕ} (F : ℝ → Mat n) (B : Mat n) (t : ℝ) :=
  F t*NormedSpace.exp ((-t) • B)

theorem inverse_exponential {n : ℕ} (B : Mat n) (t : ℝ) :
    NormedSpace.exp ((-t) • B)*NormedSpace.exp (t • B)=1 := by
  rw [← Matrix.exp_add_of_commute _ _ (((Commute.refl B).smul_left (-t)).smul_right t)]
  simp

theorem floquet_factorization {n : ℕ} (F : ℝ → Mat n) (B : Mat n) (t : ℝ) :
    periodicFactor F B t*NormedSpace.exp (t • B)=F t := by
  rw [periodicFactor,Matrix.mul_assoc,inverse_exponential,Matrix.mul_one]

theorem floquet_periodicity {n : ℕ} (A : ℝ → Mat n) (F : Fundamental n A) (T : ℝ)
    (periodic : ∀ t, A (t+T)=A t) (identity : F.point 0=1)
    (B : Mat n) (logarithm : NormedSpace.exp (T • B)=F.point T) (t : ℝ) :
    periodicFactor F.point B (t+T)=periodicFactor F.point B t := by
  unfold periodicFactor
  rw [monodromy A F T periodic identity,← logarithm]
  have he : (-(t+T)) • B=(-T) • B+(-t) • B := by rw [← add_smul]; congr 1; ring
  rw [he,Matrix.exp_add_of_commute _ _ (((Commute.refl B).smul_left (-T)).smul_right (-t))]
  rw [Matrix.mul_assoc,← Matrix.mul_assoc (NormedSpace.exp (T • B))]
  have hi : NormedSpace.exp (T • B)*NormedSpace.exp ((-T) • B)=1 := by
    rw [← Matrix.exp_add_of_commute _ _ (((Commute.refl B).smul_left T).smul_right (-T))]
    simp
  rw [hi,Matrix.one_mul]

theorem scalar_floquet (a b t : ℝ) :
    (scalarPeriodic a b).point t=!![Real.exp (b*Real.sin t)]*!![Real.exp (a*t)] ∧
      Real.exp (b*Real.sin (t+2*Real.pi))=Real.exp (b*Real.sin t) := by
  constructor
  · ext i j; fin_cases i; fin_cases j
    simp [scalarPeriodic,Matrix.mul_apply,Real.exp_add,mul_comm]
  · rw [Real.sin_add_two_pi]

end
end PhysHorizon.SpectralFloquet
