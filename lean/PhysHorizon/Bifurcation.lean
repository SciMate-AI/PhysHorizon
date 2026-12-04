module

public import PhysHorizon.Nonlinear
public import Mathlib.Analysis.SpecialFunctions.Sqrt

/-! A supercritical pitchfork is a parameterized vector field, not a label.
Equilibria, their existence, linear rates and a genuine Lyapunov derivative
are proved. These statements do not substitute linearization for a theorem
about nonlinear asymptotic stability. -/

set_option autoImplicit false
@[expose] public section
namespace PhysHorizon.Bifurcation
noncomputable section

def pitchfork (mu x : ℝ) := mu*x-x^3
def energy (mu x : ℝ) := x^4/4-mu*x^2/2

theorem field_derivative (mu x : ℝ) : HasDerivAt (pitchfork mu) (mu-3*x^2) x := by
  convert ((hasDerivAt_id x).const_mul mu).sub ((hasDerivAt_id x).pow 3) using 1 <;>
    first | rfl | (simp [id_eq])

theorem equilibrium_iff (mu x : ℝ) : pitchfork mu x=0 ↔ x=0 ∨ x^2=mu := by
  have he : pitchfork mu x=x*(mu-x^2) := by dsimp [pitchfork]; ring
  rw [he,mul_eq_zero]
  constructor <;> intro h
  · rcases h with h | h
    · exact Or.inl h
    · exact Or.inr (by linarith)
  · rcases h with h | h
    · exact Or.inl h
    · exact Or.inr (by linarith)

theorem nonpositive_unique (mu : ℝ) (h : mu≤0) :
    ∀ x, pitchfork mu x=0 ↔ x=0 := by
  intro x
  rw [equilibrium_iff]
  constructor
  · intro hx
    rcases hx with hx | hx
    · exact hx
    · have he : x^2=0 := le_antisymm (hx.trans_le h) (sq_nonneg _)
      exact sq_eq_zero_iff.mp he
  · exact Or.inl

theorem positive_equilibria (mu : ℝ) (h : 0<mu) :
    ∀ x, pitchfork mu x=0 ↔ x=0 ∨ x=Real.sqrt mu ∨ x= -Real.sqrt mu := by
  intro x
  rw [equilibrium_iff]
  have hs := Real.sq_sqrt h.le
  constructor
  · rintro (hx | hx)
    · exact Or.inl hx
    · have he : (x-Real.sqrt mu)*(x+Real.sqrt mu)=0 := by nlinarith
      rcases mul_eq_zero.mp he with he | he
      · exact Or.inr (Or.inl (by linarith))
      · exact Or.inr (Or.inr (by linarith))
  · rintro (hx | hx | hx)
    · exact Or.inl hx
    · right; rw [hx,hs]
    · right; rw [hx,neg_sq,hs]

theorem branch_rates (mu : ℝ) (h : 0<mu) :
    HasDerivAt (pitchfork mu) mu 0 ∧
    HasDerivAt (pitchfork mu) (-2*mu) (Real.sqrt mu) ∧
    HasDerivAt (pitchfork mu) (-2*mu) (-Real.sqrt mu) ∧
    0<mu ∧ -2*mu<0 := by
  have hs := Real.sq_sqrt h.le
  refine ⟨?_,?_,?_,h,by linarith⟩
  · simpa using field_derivative mu 0
  · convert field_derivative mu (Real.sqrt mu) using 1 <;> rw [hs] <;> ring
  · convert field_derivative mu (-Real.sqrt mu) using 1 <;> rw [neg_sq,hs] <;> ring

theorem energy_derivative (mu x : ℝ) : HasDerivAt (energy mu) (-pitchfork mu x) x := by
  convert (((hasDerivAt_id x).pow 4).div_const 4).sub
    (((hasDerivAt_id x).pow 2).const_mul (mu/2)) using 1 <;>
    first | (funext y; simp [energy]; ring) | (simp [id_eq,pitchfork]; ring)

theorem lyapunov_derivative (mu : ℝ) (x : ℝ → ℝ)
    (law : ∀ t, HasDerivAt x (pitchfork mu (x t)) t) (t : ℝ) :
    HasDerivAt (fun s => energy mu (x s)) (-(pitchfork mu (x t))^2) t := by
  convert (energy_derivative mu (x t)).comp t (law t) using 1 <;> first | rfl | ring

theorem vector_field_inward (mu x : ℝ) (outside : mu<x^2) :
    x*pitchfork mu x≤0 := by
  dsimp [pitchfork]
  nlinarith [mul_nonneg (sq_nonneg x) (sub_nonneg.mpr outside.le)]

end
end PhysHorizon.Bifurcation
