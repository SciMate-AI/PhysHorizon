module

public import PhysHorizon.Typed
public import Mathlib.LinearAlgebra.Matrix.Trace
public import Mathlib.Analysis.Calculus.ContDiff.Operations
public import Mathlib.Analysis.Normed.Module.FiniteDimension

@[expose] public section

namespace PhysHorizon.Geometry
noncomputable section
open Matrix

abbrev Vec (n : ℕ) := Fin n → ℝ
abbrev Mat (n : ℕ) := Matrix (Fin n) (Fin n) ℝ

/-- A global affine chart on the ordinary real manifold ℝⁿ. Both inverse
identities are obligations, rather than an unchecked invertibility flag. -/
structure AffineChart (n : ℕ) where
  forward : Mat n
  inverse : Mat n
  offset : Vec n
  left_inverse : inverse * forward = 1
  right_inverse : forward * inverse = 1

def AffineChart.coord {n} (c : AffineChart n) (x : Vec n) := c.forward *ᵥ x + c.offset
def AffineChart.uncoord {n} (c : AffineChart n) (x : Vec n) := c.inverse *ᵥ (x-c.offset)

theorem AffineChart.uncoord_coord {n} (c : AffineChart n) (x : Vec n) :
    c.uncoord (c.coord x) = x := by
  simp [uncoord, coord, c.left_inverse]

theorem AffineChart.coord_uncoord {n} (c : AffineChart n) (x : Vec n) :
    c.coord (c.uncoord x) = x := by
  simp [uncoord, coord, c.right_inverse]

theorem AffineChart.smooth_coord {n} (c : AffineChart n) : ContDiff ℝ ⊤ c.coord := by
  have h := c.forward.mulVecLin.toContinuousLinearMap.contDiff (n := ⊤)
  exact h.add contDiff_const

theorem AffineChart.smooth_uncoord {n} (c : AffineChart n) : ContDiff ℝ ⊤ c.uncoord := by
  have h := c.inverse.mulVecLin.toContinuousLinearMap.contDiff (n := ⊤)
  exact h.comp (contDiff_id.sub contDiff_const)

theorem AffineChart.jacobian {n} (c : AffineChart n) (x : Vec n) :
    HasFDerivAt c.coord c.forward.mulVecLin.toContinuousLinearMap x := by
  exact (c.forward.mulVecLin.toContinuousLinearMap.hasFDerivAt).add_const c.offset

def transition {n} (a b : AffineChart n) (x : Vec n) := b.coord (a.uncoord x)

theorem transition_cocycle {n} (a b c : AffineChart n) (x : Vec n) :
    transition b c (transition a b x) = transition a c x := by
  simp only [transition, b.uncoord_coord]

theorem transition_smooth {n} (a b : AffineChart n) : ContDiff ℝ ⊤ (transition a b) :=
  b.smooth_coord.comp a.smooth_uncoord

theorem dual_pairing {n} (A B : Mat n) (h : B*A = 1) (a v : Vec n) :
    (B.transpose *ᵥ a) ⬝ᵥ (A *ᵥ v) = a ⬝ᵥ v := by
  rw [mulVec_transpose, dotProduct_mulVec, vecMul_vecMul, h, vecMul_one]

theorem covariant_bilinear {n} (A B g : Mat n) (h : B*A = 1) (v w : Vec n) :
    (A *ᵥ v) ⬝ᵥ ((B.transpose*g*B) *ᵥ (A *ᵥ w)) = v ⬝ᵥ (g *ᵥ w) := by
  have hi : (B.transpose*g*B)*A = B.transpose*g := by
    rw [Matrix.mul_assoc, h, Matrix.mul_one]
  rw [mulVec_mulVec, hi, ← mulVec_mulVec, dotProduct_comm]
  rw [dual_pairing A B h, dotProduct_comm]

theorem mixed_trace {n} (A B T : Mat n) (h : B*A = 1) :
    Matrix.trace (A*T*B) = Matrix.trace T := by
  rw [Matrix.trace_mul_comm, ← Matrix.mul_assoc, h, Matrix.one_mul]

theorem mixed_action {n} (A B T : Mat n) (h : B*A = 1) (v : Vec n) :
    (A*T*B) *ᵥ (A *ᵥ v) = A *ᵥ (T *ᵥ v) := by
  rw [mulVec_mulVec]
  have hi : (A*T*B)*A = A*T := by rw [Matrix.mul_assoc, h, Matrix.mul_one]
  rw [hi, mulVec_mulVec]

inductive Variance where
  | up | down
  deriving DecidableEq, Repr

structure TensorType where
  size : ℕ
  chart : String
  slots : List Variance
  unit : PhysHorizon.Typed.Dimension
  deriving DecidableEq

/-- Only a dual pair of slots in the same declared space/chart can contract. -/
def contractType (t : TensorType) : Option TensorType :=
  if t.slots = [.up,.down] ∨ t.slots = [.down,.up] then some {t with slots := []} else none

theorem contract_type_sound (t u : TensorType) (h : contractType t = some u) :
    (t.slots = [.up,.down] ∨ t.slots = [.down,.up]) ∧
    u.slots = [] ∧ u.size = t.size ∧ u.chart = t.chart ∧ u.unit = t.unit := by
  unfold contractType at h
  split_ifs at h with hs
  · cases Option.some.inj h
    exact ⟨hs,rfl,rfl,rfl,rfl⟩

end
end PhysHorizon.Geometry
