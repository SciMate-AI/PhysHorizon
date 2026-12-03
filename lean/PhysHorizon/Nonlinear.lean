module

public import PhysHorizon.Analytical
public import PhysHorizon.Approximation

/-! Dissipative/anharmonic motion and perturbation certificates. Nonlinear
truncation carries its exact force residual; no small parameter is assigned
an implicit numerical value. The flow estimate handles arbitrary normed real
state spaces, explicit domains, and actual candidate residuals. -/

@[expose] public section
namespace PhysHorizon.Nonlinear
noncomputable section
open PhysHorizon.Newton PhysHorizon.Mechanics PhysHorizon.Analytical Finset

def duffingForce (k beta gamma : ℝ) (q : Motion 1) (t : ℝ) : Vec 1 :=
  fun _ => -k*q.position t 0-beta*(q.position t 0)^3-gamma*q.velocity t 0
def potential (k beta : ℝ) (x : ℝ) := k/2*x^2+beta/4*x^4

theorem potential_derivative (k beta x : ℝ) :
    HasDerivAt (potential k beta) (k*x+beta*x^3) x := by
  convert (((hasDerivAt_id x).pow 2).const_mul (k/2)).add
    (((hasDerivAt_id x).pow 4).const_mul (beta/4)) using 1
  · rfl
  · simp; ring

theorem dissipative_energy_derivative (m k beta gamma : ℝ) (q : Motion 1)
    (law : SecondLaw m q (duffingForce k beta gamma q)) (t : ℝ) :
    HasDerivAt (fun s => kinetic m q s+potential k beta (q.position s 0))
      (-gamma*(q.velocity t 0)^2) t := by
  have hh := (kinetic_derivative m q _ law t).add
    ((potential_derivative k beta (q.position t 0)).comp t (q.position_derivative t 0))
  convert hh using 1
  · rfl
  · simp [power,duffingForce]
    ring

theorem dissipation_nonpositive (gamma : ℝ) (h : 0≤gamma) (v : ℝ) : -gamma*v^2≤0 := by
  exact mul_nonpos_of_nonpos_of_nonneg (neg_nonpos.mpr h) (sq_nonneg v)

theorem cubic_lipschitz (k beta x y M : ℝ) (hx : |x|≤M) (hy : |y|≤M) :
    |(-k*x-beta*x^3)-(-k*y-beta*y^3)|≤(|k|+3*|beta| *M^2)*|x-y| := by
  have hm : 0≤M := (abs_nonneg x).trans hx
  have hxs : x^2≤M^2 := by nlinarith [abs_le.mp hx]
  have hys : y^2≤M^2 := by nlinarith [abs_le.mp hy]
  have hxy : |x*y|≤M^2 := by
    rw [abs_mul]
    nlinarith [mul_le_mul hx hy (abs_nonneg y) hm]
  have hs : |x^2+x*y+y^2|≤3*M^2 := by
    calc
      _ ≤ |x^2|+|x*y|+|y^2| := (abs_add_le _ _).trans (by gcongr; exact abs_add_le _ _)
      _ ≤ 3*M^2 := by rw [abs_of_nonneg (sq_nonneg x),abs_of_nonneg (sq_nonneg y)]; linarith
  have he : (-k*x-beta*x^3)-(-k*y-beta*y^3)=(-k-beta*(x^2+x*y+y^2))*(x-y) := by ring
  rw [he,abs_mul]
  apply mul_le_mul_of_nonneg_right _ (abs_nonneg _)
  calc
    _ ≤ |k|+|beta| *|x^2+x*y+y^2| := by
      have h := abs_sub (-k) (beta*(x^2+x*y+y^2))
      rw [abs_neg,abs_mul] at h
      exact h
    _ ≤ |k|+3*|beta| *M^2 := by nlinarith [abs_nonneg beta]

theorem truncation_residual (k beta x M : ℝ) (hx : |x|≤M) :
    |(-k*x-beta*x^3)-(-k*x)|≤|beta| *M^3 := by
  have hm : 0≤M := (abs_nonneg x).trans hx
  have he : (-k*x-beta*x^3)-(-k*x)= -beta*x^3 := by ring
  rw [he,abs_mul,abs_neg,abs_pow]
  exact mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (abs_nonneg x) hx 3) (abs_nonneg beta)

def logistic (r x : ℝ) := r*x*(1-x)

theorem logistic_interval (r x : ℝ) (hr : 0≤r ∧ r≤4) (hx : 0≤x ∧ x≤1) :
    0≤logistic r x ∧ logistic r x≤1 := by
  dsimp [logistic]
  constructor
  · exact mul_nonneg (mul_nonneg hr.1 hx.1) (by linarith)
  · have hq : x*(1-x)≤1/4 := by nlinarith [sq_nonneg (x-1/2)]
    nlinarith [mul_nonneg hr.1 (mul_nonneg hx.1 (by linarith : 0≤1-x))]

theorem logistic_fixed (r : ℝ) (hr : r ≠ 0) :
    logistic r 0=0 ∧ logistic r (1-1/r)=1-1/r := by
  constructor
  · simp [logistic]
  · dsimp [logistic]
    field_simp
    ring

theorem logistic_derivative (r x : ℝ) : HasDerivAt (logistic r) (r*(1-2*x)) x := by
  convert (((hasDerivAt_id x).const_mul r).mul ((hasDerivAt_id x).const_sub 1)) using 1
  · rfl
  · simp; ring

/-- A posteriori perturbation bound from the actual candidate residual.
The vector field is Lipschitz only on an explicitly named tube S, and both
curves must stay in S. This theorem is usable for truncation or averaging
after separately bounding the transformed vector-field residual. -/
theorem residual_flow_bound {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    (F : ℝ → E → E) (x y dx dy : ℝ → E) (S : Set E) (a b delta K eps : ℝ)
    (hx : ∀ t, HasDerivAt x (dx t) t) (hy : ∀ t, HasDerivAt y (dy t) t)
    (tube : ∀ t ∈ Set.Icc a b, x t ∈ S ∧ y t ∈ S)
    (lip : ∀ t ∈ Set.Icc a b, ∀ u ∈ S, ∀ v ∈ S, ‖F t u-F t v‖≤K*‖u-v‖)
    (exact : ∀ t ∈ Set.Icc a b, dx t=F t (x t))
    (residual : ∀ t ∈ Set.Icc a b, ‖dy t-F t (y t)‖≤eps)
    (initial : ‖x a-y a‖≤delta) :
    ∀ t ∈ Set.Icc a b, ‖x t-y t‖≤gronwallBound delta K eps (t-a) := by
  apply norm_le_gronwallBound_of_norm_deriv_right_le
    ((continuous_iff_continuousAt.mpr (fun t => (hx t).continuousAt)).sub
      (continuous_iff_continuousAt.mpr (fun t => (hy t).continuousAt))).continuousOn
    (fun t _ => (hx t).sub (hy t) |>.hasDerivWithinAt) initial
  intro t ht
  have hm : t ∈ Set.Icc a b := ⟨ht.1,ht.2.le⟩
  have hl := lip t hm (x t) (tube t hm).1 (y t) (tube t hm).2
  have hr := residual t hm
  rw [exact t hm]
  calc
    ‖F t (x t)-dy t‖ ≤ ‖F t (x t)-F t (y t)‖+‖F t (y t)-dy t‖ := by
      have he : F t (x t)-dy t=(F t (x t)-F t (y t))+(F t (y t)-dy t) := by abel
      rw [he]
      exact norm_add_le _ _
    _ ≤ K*‖x t-y t‖+eps := by rw [norm_sub_rev (F t (y t)) (dy t)]; linarith

end
end PhysHorizon.Nonlinear
