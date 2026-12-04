module

public import PhysHorizon.HamiltonFlow
public import Mathlib.Analysis.ODE.ExistUnique

/-! Local Hamilton solutions are constructed from C1 regularity of the
actual vector field. This supplies existence independently of the Jet flow
record; differentiable dependence on initial data remains a separate theorem. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.HamiltonExistence
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical Filter
open scoped Topology

theorem local_solution {n : ℕ} (H : Observable n) (z0 : Phase n) (t0 : ℝ)
    (regular : ContDiffAt ℝ 1 (hamiltonianVector H) z0) :
    ∃ (q : ℝ → Phase n) (eps : ℝ), 0<eps ∧ q t0=z0 ∧
      ∀ t∈Set.Ioo (t0-eps) (t0+eps), HasDerivAt q (hamiltonianVector H (q t)) t := by
  obtain ⟨q,hi,eps,hp,hd⟩ := regular.exists_forall_mem_closedBall_exists_eq_forall_mem_Ioo_hasDerivAt₀ t0
  exact ⟨q,eps,hp,hi,hd⟩

theorem local_uniqueness {n : ℕ} (H : Observable n) (q r : ℝ → Phase n) (t0 : ℝ)
    (regular : ContDiffAt ℝ 1 (hamiltonianVector H) (q t0))
    (hq : ∀ᶠ t in 𝓝 t0, HasDerivAt q (hamiltonianVector H (q t)) t)
    (hr : ∀ᶠ t in 𝓝 t0, HasDerivAt r (hamiltonianVector H (r t)) t)
    (initial : q t0=r t0) : q =ᶠ[𝓝 t0] r := by
  obtain ⟨K,S,hs,hlip⟩ := regular.exists_lipschitzOnWith
  have hqc := (hq.self_of_nhds).continuousAt
  have hrc := (hr.self_of_nhds).continuousAt
  have hqm : ∀ᶠ t in 𝓝 t0, q t∈S := hqc.preimage_mem_nhds hs
  have hrm : ∀ᶠ t in 𝓝 t0, r t∈S := hrc.preimage_mem_nhds (by simpa only [← initial] using hs)
  exact ODE_solution_unique_of_eventually (Eventually.of_forall (fun _ => hlip))
    (hq.and hqm) (hr.and hrm) initial

theorem exists_unique_germ {n : ℕ} (H : Observable n) (z0 : Phase n) (t0 : ℝ)
    (regular : ContDiffAt ℝ 1 (hamiltonianVector H) z0) :
    ∃ q : ℝ → Phase n, q t0=z0 ∧
      (∀ᶠ t in 𝓝 t0, HasDerivAt q (hamiltonianVector H (q t)) t) ∧
      ∀ r : ℝ → Phase n, r t0=z0 →
        (∀ᶠ t in 𝓝 t0, HasDerivAt r (hamiltonianVector H (r t)) t) → q =ᶠ[𝓝 t0] r := by
  obtain ⟨q,eps,hp,hi,hd⟩ := local_solution H z0 t0 regular
  have hq : ∀ᶠ t in 𝓝 t0, HasDerivAt q (hamiltonianVector H (q t)) t :=
    Filter.eventually_of_mem (Ioo_mem_nhds (by linarith) (by linarith)) hd
  refine ⟨q,hi,hq,fun r hr0 hr => ?_⟩
  exact local_uniqueness H q r t0 (by simpa only [hi] using regular) hq hr (hi.trans hr0.symm)

/-- A common neighborhood in initial state and time supports a family of
actual solutions. Smooth dependence is a separate obligation. -/
theorem local_solution_family {n : ℕ} (H : Observable n) (z0 : Phase n) (t0 : ℝ)
    (regular : ContDiffAt ℝ 1 (hamiltonianVector H) z0) :
    ∃ q : Phase n → ℝ → Phase n,
      ∀ᶠ zt in 𝓝 z0 ×ˢ 𝓝 t0,
        q zt.1 t0=zt.1 ∧ HasDerivAt (q zt.1) (hamiltonianVector H (q zt.1 zt.2)) zt.2 :=
  regular.exists_eventually_eq_hasDerivAt t0

end
end PhysHorizon.HamiltonExistence
