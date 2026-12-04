module

public import PhysHorizon.LinearDynamics
public import PhysHorizon.HamiltonFlow

/-! Complete linear Hamiltonian systems. The flow, its spatial derivative and
its mixed derivative are constructed from the operator exponential. Thus the
HamiltonFlow theorems now apply to an entire class of actual flows, including
coupled positive, zero and unstable quadratic modes. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.LinearHamilton
noncomputable section
open PhysHorizon.Canonical PhysHorizon.HamiltonFlow
open MeasureTheory
local instance {n : ℕ} : NormedAlgebra ℚ (Phase n →L[ℝ] Phase n) :=
  .restrictScalars ℚ ℝ _

def jet {n : ℕ} (A : Phase n →L[ℝ] Phase n) : Jet n where
  point := LinearDynamics.flow A
  rate t z := A (LinearDynamics.flow A t z)
  spatial t _ := NormedSpace.exp (t • A)
  mixed t _ := A.comp (NormedSpace.exp (t • A))
  time_derivative := fun t z => LinearDynamics.flow_derivative A z t
  space_derivative := LinearDynamics.initial_derivative A
  rate_derivative t z := (A.comp (NormedSpace.exp (t • A))).hasFDerivAt
  spatial_time t _ u := by
    convert (hasDerivAt_exp_smul_const' A t).clm_apply (hasDerivAt_const t u) using 1
    simp [ContinuousLinearMap.comp_apply,mul_apply_eq_comp]

theorem actual_flow {n : ℕ} (H : Observable n) (A : Phase n →L[ℝ] Phase n)
    (linear : ∀ z, hamiltonianVector H z=A z) : Solves H (jet A) := by
  intro t z
  exact (linear _).symm

theorem initial {n : ℕ} (A : Phase n →L[ℝ] Phase n) : ∀ z, (jet A).point 0 z=z :=
  LinearDynamics.flow_initial A

theorem group {n : ℕ} (A : Phase n →L[ℝ] Phase n) (s t : ℝ) (z : Phase n) :
    (jet A).point s ((jet A).point t z)=(jet A).point (s+t) z :=
  (LinearDynamics.flow_add A s t z).symm

theorem canonical {n : ℕ} (H : SecondOrder n) (A : Phase n →L[ℝ] Phase n)
    (linear : ∀ z, hamiltonianVector H.toObservable z=A z) (t : ℝ) :
    IsCanonical ((jet A).point t) :=
  flow_canonical H (jet A) (actual_flow H.toObservable A linear) (initial A) t

theorem volume_preserved {n : ℕ} (H : SecondOrder n) (A : Phase n →L[ℝ] Phase n)
    (linear : ∀ z, hamiltonianVector H.toObservable z=A z) (t : ℝ)
    (D : Set (Phase n)) (measurable : MeasurableSet D) :
    ((volume : Measure (PhysHorizon.Newton.Vec n)).prod volume) ((jet A).point t '' D)=
      ((volume : Measure (PhysHorizon.Newton.Vec n)).prod volume) D :=
  flow_volume H (jet A) (actual_flow H.toObservable A linear) (initial A) t D measurable
    (group_injective (jet A) (initial A) (group A) t).injOn

theorem all_solutions {n : ℕ} (H : Observable n) (A : Phase n →L[ℝ] Phase n)
    (linear : ∀ z, hamiltonianVector H z=A z) (q : Curve n) (a b : ℝ)
    (law : HamiltonOn H q (Set.Icc a b)) :
    ∀ t∈Set.Icc a b, q.point t=(jet A).point (t-a) (q.point a) := by
  apply LinearDynamics.unique_on A q.point a b
  intro t ht
  have hd := q.derivative t
  rw [law t ht] at hd
  change HasDerivAt q.point (hamiltonianVector H (q.point t)) t at hd
  rw [linear] at hd
  exact hd

end
end PhysHorizon.LinearHamilton
