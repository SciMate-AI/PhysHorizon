module

public import PhysHorizon.HamiltonExistence
public import Mathlib.Analysis.SpecialFunctions.Exponential

/-! Complete linear flows on real Banach state spaces. The exponential is
an actual solution, not a supplied trajectory. Initial-data derivatives,
the group law and uniqueness are proved independently of a solver. -/
set_option autoImplicit false
set_option backward.isDefEq.respectTransparency false
set_option linter.unusedSectionVars false
@[expose] public section
namespace PhysHorizon.LinearDynamics
noncomputable section
open Filter
open scoped Topology
variable {E : Type} [NormedAddCommGroup E] [NormedSpace ℝ E] [CompleteSpace E]
local instance : NormedAlgebra ℚ (E →L[ℝ] E) := .restrictScalars ℚ ℝ _

def flow (A : E →L[ℝ] E) (t : ℝ) (x : E) : E := NormedSpace.exp (t • A) x

theorem flow_initial (A : E →L[ℝ] E) (x : E) : flow A 0 x=x := by
  simp [flow]

theorem flow_derivative (A : E →L[ℝ] E) (x : E) (t : ℝ) :
    HasDerivAt (fun s => flow A s x) (A (flow A t x)) t := by
  have h := (hasDerivAt_exp_smul_const' A t).clm_apply
    (hasDerivAt_const t x)
  simpa [flow] using h

theorem flow_add (A : E →L[ℝ] E) (s t : ℝ) (x : E) :
    flow A (s+t) x=flow A s (flow A t x) := by
  simp only [flow,add_smul,NormedSpace.exp_add_of_commute
    (((Commute.refl A).smul_left s).smul_right t),mul_apply_eq_comp]

theorem flow_inverse (A : E →L[ℝ] E) (t : ℝ) (x : E) :
    flow A (-t) (flow A t x)=x := by
  rw [← flow_add,neg_add_cancel,flow_initial]

theorem initial_derivative (A : E →L[ℝ] E) (t : ℝ) (x : E) :
    HasFDerivAt (flow A t) (NormedSpace.exp (t • A)) x :=
  (NormedSpace.exp (t • A)).hasFDerivAt

theorem initial_lipschitz (A : E →L[ℝ] E) (t : ℝ) (x y : E) :
    ‖flow A t x-flow A t y‖≤‖NormedSpace.exp (t • A)‖*‖x-y‖ := by
  rw [flow,flow,← map_sub]
  exact ContinuousLinearMap.le_opNorm _ _

theorem unique_on (A : E →L[ℝ] E) (q : ℝ → E) (a b : ℝ)
    (law : ∀ t∈Set.Icc a b, HasDerivAt q (A (q t)) t) :
    ∀ t∈Set.Icc a b, q t=flow A (t-a) (q a) := by
  have hr (t : ℝ) : HasDerivAt (fun s => flow A (s-a) (q a))
      (A (flow A (t-a) (q a))) t := by
    have ht : HasDerivAt (fun s : ℝ => s-a) 1 t := by simpa using (hasDerivAt_id t).sub_const a
    convert (flow_derivative A (q a) (t-a)).scomp t ht using 1 <;> simp [Function.comp_def]
  apply ODE_solution_unique (fun _ => A.lipschitzWith)
    (HasDerivAt.continuousOn law) (fun t ht => (law t ⟨ht.1,ht.2.le⟩).hasDerivWithinAt)
    (HasDerivAt.continuousOn (fun t _ => hr t))
    (fun t _ => (hr t).hasDerivWithinAt)
  simp [flow_initial]

theorem global_exists_unique (A : E →L[ℝ] E) (x : E) :
    ∃! q : ℝ → E, q 0=x ∧ ∀ t, HasDerivAt q (A (q t)) t := by
  refine ⟨fun t => flow A t x,⟨flow_initial A x,flow_derivative A x⟩,?_⟩
  intro q hq
  exact ODE_solution_unique_univ (fun _ => A.lipschitzWith.lipschitzOnWith)
    (fun t => ⟨hq.2 t,Set.mem_univ _⟩)
    (fun t => ⟨flow_derivative A x t,Set.mem_univ _⟩)
    (hq.1.trans (flow_initial A x).symm)

/-- Every local solution extends to the constructed complete flow. -/
theorem extends_local (A : E →L[ℝ] E) (q : ℝ → E) (a b : ℝ)
    (law : ∀ t∈Set.Icc a b, HasDerivAt q (A (q t)) t) :
    ∃ r : ℝ → E, (∀ t, HasDerivAt r (A (r t)) t) ∧ Set.EqOn q r (Set.Icc a b) := by
  refine ⟨fun t => flow A (t-a) (q a),?_,unique_on A q a b law⟩
  intro t
  have ht : HasDerivAt (fun s : ℝ => s-a) 1 t := by simpa using (hasDerivAt_id t).sub_const a
  convert (flow_derivative A (q a) (t-a)).scomp t ht using 1 <;> simp [Function.comp_def]

end
end PhysHorizon.LinearDynamics
