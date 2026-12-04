module

public import PhysHorizon.IntegrableDynamics
public import PhysHorizon.PhaseGeometry

/-! Nonlinear Hamiltonian dynamics constructed by exact canonical conjugacy.
The map, inverse, observable relation and equations are checked separately.
Composing a complete action flow with a nonlinear canonical map constructs
a full family of nonlinear trajectories, not an assumed flow jet. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.ConjugateDynamics
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical

def flow {n : ℕ} (A : IntegrableDynamics.ActionEnergy n) (S : Generator n)
    (z : Phase n) : Curve n :=
  mapCurve (generatingKick S) (fun x => (generating_kick_canonical S x).1)
    (IntegrableDynamics.flow A (inverseGeneratingKick S z))

theorem initial {n : ℕ} (A : IntegrableDynamics.ActionEnergy n) (S : Generator n)
    (z : Phase n) : (flow A S z).point 0=z := by
  change generatingKick S ((IntegrableDynamics.flow A (inverseGeneratingKick S z)).point 0)=z
  rw [IntegrableDynamics.flow_initial,(generating_kick_inverse S z).2]

theorem actual_hamilton {n : ℕ} (A : IntegrableDynamics.ActionEnergy n) (S : Generator n)
    (z : Phase n) : HamiltonOn (kickHamiltonian (IntegrableDynamics.hamiltonian A) S)
      (flow A S z) Set.univ :=
  (kick_hamilton_equivalence _ S _ Set.univ).mpr (IntegrableDynamics.flow_hamilton A _)

theorem group {n : ℕ} (A : IntegrableDynamics.ActionEnergy n) (S : Generator n)
    (z : Phase n) (s t : ℝ) :
    (flow A S z).point (s+t)=(flow A S ((flow A S z).point s)).point t := by
  change generatingKick S ((IntegrableDynamics.flow A (inverseGeneratingKick S z)).point (s+t))=
    generatingKick S ((IntegrableDynamics.flow A (inverseGeneratingKick S
      (generatingKick S ((IntegrableDynamics.flow A (inverseGeneratingKick S z)).point s)))).point t)
  rw [(generating_kick_inverse S _).1,IntegrableDynamics.flow_group]

theorem inverse {n : ℕ} (A : IntegrableDynamics.ActionEnergy n) (S : Generator n)
    (z : Phase n) (t : ℝ) : (flow A S ((flow A S z).point t)).point (-t)=z := by
  rw [← group,add_neg_cancel,initial]

/-- A canonical map transports the whole solution relation, in either
direction, without predicting the unknown trajectory in the input. -/
theorem solution_correspondence {n : ℕ} (H K : Observable n) (f : Phase n → Phase n)
    (canonical : IsCanonical f) (values : ∀ z, K.value (f z)=H.value z)
    (q : Curve n) (D : Set ℝ) :
    HamiltonOn K (mapCurve f (fun z => (canonical z).1) q) D ↔ HamiltonOn H q D :=
  canonical_hamilton_iff f canonical H K values q D

theorem observable_transport {n : ℕ} (F H : Observable n) (S : Generator n)
    (q : Curve n) (D : Set ℝ) (law : HamiltonOn H q D) :
    ∀ t∈D, HasDerivAt
      (fun s => (kickHamiltonian F S).value (generatingKick S (q.point s)))
      (bracket F H (q.point t)) t := by
  have he : (fun s => (kickHamiltonian F S).value (generatingKick S (q.point s)))=
      fun s => F.value (q.point s) := funext (fun s => kick_hamiltonian_value F S _)
  rw [he]
  exact poisson_evolution F H q D law

end
end PhysHorizon.ConjugateDynamics
