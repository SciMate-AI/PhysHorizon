module

public import PhysHorizon.Mesh

@[expose] public section

namespace PhysHorizon.Relu
noncomputable section

/-- Exact real semantics for a one-hidden-layer network. Learned floating
weights are interpreted as their exact stored rational values. -/
structure Network where
  bias : ℝ
  slope : ℝ
  neurons : List (ℝ × ℝ) -- (output weight, activation knot), gain = 1

def Network.eval (n : Network) (x : ℝ) : ℝ :=
  n.bias+n.slope*x+(n.neurons.map (fun p => p.1*max 0 (x-p.2))).sum

theorem active (x k : ℝ) (h : k ≤ x) : max 0 (x-k) = x-k := max_eq_right (sub_nonneg.mpr h)
theorem inactive (x k : ℝ) (h : x ≤ k) : max 0 (x-k) = 0 := max_eq_left (sub_nonpos.mpr h)

/-- The actual network has the certified cell derivative at every interior
point. At a knot the public certificate instead reports a selected one-sided slope. -/
theorem cell_derivative (network : Network) (p : ℝ → ℝ) (a b x d : ℝ)
    (equal : ∀ y ∈ Set.Icc a b, network.eval y=p y)
    (inside : x ∈ Set.Ioo a b) (hp : HasDerivAt p d x) :
    HasDerivAt network.eval d x := by
  apply hp.congr_of_eventuallyEq
  filter_upwards [Icc_mem_nhds inside.1 inside.2] with y hy
  exact equal y hy

/-- Transfer the already proved continuous certificate to the actual network,
not just its nodal samples. -/
theorem network_transfer {n} (m : PhysHorizon.Mesh.IntervalMesh n)
    (network : Network) (piece : Fin n → ℝ → ℝ)
    (equal_on_cells : ∀ i x, x ∈ Set.Icc (m.left i) (m.right i) → network.eval x = piece i x)
    (u : ℝ → ℝ) (E : ℝ)
    (bound : ∀ x ∈ Set.Icc (0 : ℝ) 1, |u x-piece (m.select x) x| ≤ E) :
    ∀ x ∈ Set.Icc (0 : ℝ) 1, |u x-network.eval x| ≤ E := by
  intro x hx
  rw [equal_on_cells _ _ (m.covers x hx)]
  exact bound x hx

end
end PhysHorizon.Relu
