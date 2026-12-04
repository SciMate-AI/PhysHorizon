module

public import Mathlib.Analysis.Calculus.Deriv.Basic
public import Mathlib.Basic.Real.Basic

/-! Shared Cartesian kinematics. The original Newton namespace is retained
so existing imports and proofs keep their types. No force or solution is chosen. -/
@[expose] public section
namespace PhysHorizon.Newton

abbrev Vec (n : ℕ) := Fin n → ℝ

structure Motion (n : ℕ) where
  position : ℝ → Vec n
  velocity : ℝ → Vec n
  acceleration : ℝ → Vec n
  position_derivative : ∀ t i, HasDerivAt (fun s => position s i) (velocity t i) t
  velocity_derivative : ∀ t i, HasDerivAt (fun s => velocity s i) (acceleration t i) t

end PhysHorizon.Newton
