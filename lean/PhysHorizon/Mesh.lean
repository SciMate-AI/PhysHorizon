module

public import PhysHorizon.Poisson

@[expose] public section

namespace PhysHorizon.Mesh
noncomputable section
open Set

/-- A finite interval mesh and an explicit selector, including its coverage
proof. The selector determines which one-sided cell derivative is reported at
an interior vertex; it does not assert a classical P1 derivative there. -/
structure IntervalMesh (n : ℕ) where
  left : Fin n → ℝ
  right : Fin n → ℝ
  select : ℝ → Fin n
  positive : ∀ i, left i < right i
  inside : ∀ i, 0 ≤ left i ∧ right i ≤ 1
  covers : ∀ x ∈ Icc (0 : ℝ) 1, x ∈ Icc (left (select x)) (right (select x))

/-- Exact integration is checked through an actual antiderivative theorem. -/
theorem exact_cell_integral (q Q : ℝ → ℝ) (a b : ℝ)
    (hq : Continuous q) (hQ : ∀ x, HasDerivAt Q (q x) x) :
    (∫ x in a..b, q x) = Q b-Q a :=
  intervalIntegral.integral_eq_sub_of_hasDerivAt (fun x _ => hQ x) (hq.intervalIntegrable a b)

/-- Transfer a certified smooth reconstruction to arbitrary cell candidates.
No Galerkin property, nodal equality, or reference solution is a premise. -/
theorem reconstruction_transfer {n} (m : IntervalMesh n)
    (f w dw ddw : ℝ → ℝ) (p dp : Fin n → ℝ → ℝ)
    (left right R V G : ℝ)
    (boundary : w 0 = left ∧ w 1 = right)
    (hd : ∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt w (dw x) x)
    (hdd : ∀ x ∈ Icc (0 : ℝ) 1, HasDerivAt dw (ddw x) x)
    (hR : 0 ≤ R)
    (residual : ∀ x ∈ Icc (0 : ℝ) 1, |f x+ddw x| ≤ R)
    (value : ∀ i x, x ∈ Icc (m.left i) (m.right i) → |w x-p i x| ≤ V)
    (gradient : ∀ i x, x ∈ Icc (m.left i) (m.right i) → |dw x-dp i x| ≤ G) :
    ∀ u du, PhysHorizon.Poisson.Solution f u du left right →
      ∀ x ∈ Icc (0 : ℝ) 1,
        |u x-p (m.select x) x| ≤ R+V ∧ |du x-dp (m.select x) x| ≤ R+G := by
  intro u du hu x hx
  have h := PhysHorizon.Poisson.residual_stability f u du w dw ddw left right R
    hu boundary hd hdd hR residual x hx
  exact ⟨(abs_sub_le (u x) (w x) (p (m.select x) x)).trans
      (add_le_add h.1 (value _ _ (m.covers x hx))),
    (abs_sub_le (du x) (dw x) (dp (m.select x) x)).trans
      (add_le_add h.2 (gradient _ _ (m.covers x hx)))⟩

end
end PhysHorizon.Mesh
