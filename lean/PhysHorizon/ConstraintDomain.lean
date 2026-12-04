module

public import PhysHorizon.ConstrainedFlow

/-! Constraint rank determines the admissible domain for the Gram inverse.
The matrix inverse is constructed from rank, rather than supplied by name.
The invariant-constraint theorem below only needs rank along the actual
trajectory, so it does not demand global rank on every possible state. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.ConstraintDomain
noncomputable section
open PhysHorizon.Newton PhysHorizon.Nonholonomic PhysHorizon.ConstrainedFlow Matrix

def gramInverse {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ) := (A*A.transpose)⁻¹

theorem gram_positive {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ)
    (rank : Function.Injective A.vecMul) : (A*A.transpose).PosDef := by
  simpa only [Matrix.conjTranspose_eq_transpose_of_trivial] using
    Matrix.PosDef.mul_conjTranspose_self A rank

theorem gram_inverse_laws {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ)
    (rank : Function.Injective A.vecMul) :
    (A*A.transpose)*gramInverse A=1 ∧ gramInverse A*(A*A.transpose)=1 := by
  have hn := (gram_positive A rank).det_pos.ne'
  exact ⟨Matrix.mul_nonsing_inv _ (isUnit_iff_ne_zero.mpr hn),
    Matrix.nonsing_inv_mul _ (isUnit_iff_ne_zero.mpr hn)⟩

theorem rank_acceleration {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ)
    (rank : Function.Injective A.vecMul) (m : ℝ) (hm : m≠0) (force : Vec n) (rhs : Vec r) :
    A*ᵥconstrainedAcceleration A (gramInverse A) m force rhs=rhs :=
  acceleration_constraint A _ m hm (gram_inverse_laws A rank).1 force rhs

theorem preserved_on_rank_domain {n r : ℕ} (C : SmoothConstraint n r)
    (m : ℝ) (hm : m≠0) (F : State n → Vec n) (q : ℝ → State n)
    (a b t0 : ℝ) (initial_time : t0∈Set.Ioo a b)
    (rank : ∀ t∈Set.Ioo a b, Function.Injective (C.coefficients (q t).1 (q t).2.1).vecMul)
    (law : ∀ t∈Set.Ioo a b, HasDerivAt q
      (field C (fun s x => gramInverse (C.coefficients s x)) m F (q t)) t)
    (initial : residual C.toConstraint (q t0)=0) :
    ∀ t∈Set.Ioo a b, residual C.toConstraint (q t)=0 := by
  intro t ht
  ext k
  have hd (s : ℝ) (hs : s∈Set.Ioo a b) := residual_derivative C
    (fun s x => gramInverse (C.coefficients s x)) m hm F q s
    (gram_inverse_laws _ (rank s hs)).1 (law s hs) k
  have he := isOpen_Ioo.is_const_of_deriv_eq_zero (convex_Ioo a b).isPreconnected
    (fun s hs => (hd s hs).differentiableAt.differentiableWithinAt)
    (fun s hs => (hd s hs).deriv) ht initial_time
  rw [he,initial]

end
end PhysHorizon.ConstraintDomain
