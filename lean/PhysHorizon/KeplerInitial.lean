module

public import PhysHorizon.Orbits
public import PhysHorizon.HamiltonExistence

/-! Arbitrary Cartesian Kepler initial data. Local motions are constructed
before any eccentricity or orbit is computed. Invariants classify conics;
the collision-free domain is retained in both existence and uniqueness. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.KeplerInitial
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies PhysHorizon.Orbits PhysHorizon.Canonical Matrix Filter
open scoped Topology

def field (mu : ℝ) (z : Phase 3) : Phase 3 :=
  (z.2,(-mu/(radius z.1)^3) • z.1)

theorem field_regular (mu : ℝ) (z : Phase 3) (positive : 0<squared z.1) :
    ContDiffAt ℝ 1 (field mu) z := by
  have hs : ContDiff ℝ 1 (fun y : Phase 3 => squared y.1) := by
    unfold squared dotProduct
    fun_prop
  have hr : ContDiffAt ℝ 1 (fun y : Phase 3 => radius y.1) z :=
    hs.contDiffAt.sqrt positive.ne'
  apply ContDiffAt.prodMk (by fun_prop)
  exact ((contDiffAt_const.div (hr.pow 3)
    (pow_ne_zero 3 (radius_positive z.1 positive).ne')).smul (by fun_prop))

theorem local_cartesian_solution (mu : ℝ) (x v : Vec 3) (positive : 0<squared x) (t0 : ℝ) :
    ∃ q : ℝ → Phase 3, q t0=(x,v) ∧
      ∀ᶠ t in 𝓝 t0, 0<squared (q t).1 ∧
        HasDerivAt (fun s => (q s).1) (q t).2 t ∧
        HasDerivAt (fun s => (q s).2) ((-mu/(radius (q t).1)^3) • (q t).1) t := by
  have hreg := field_regular mu (x,v) positive
  obtain ⟨q,hi,eps,hp,hd⟩ := hreg.exists_forall_mem_closedBall_exists_eq_forall_mem_Ioo_hasDerivAt₀ t0
  have he : ∀ᶠ t in 𝓝 t0, HasDerivAt q (field mu (q t)) t :=
    eventually_of_mem (Ioo_mem_nhds (by linarith) (by linarith)) hd
  have hcont : ContinuousAt q t0 := he.self_of_nhds.continuousAt
  have hscont : ContinuousAt (fun t => squared (q t).1) t0 := by
    unfold squared dotProduct
    fun_prop
  have hpos : ∀ᶠ t in 𝓝 t0, 0<squared (q t).1 :=
    hscont.eventually (lt_mem_nhds (by simpa [hi] using positive))
  refine ⟨q,hi,?_⟩
  filter_upwards [he,hpos] with t ht hpt
  exact ⟨hpt,ht.fst,ht.snd⟩

theorem local_unique (mu : ℝ) (q r : ℝ → Phase 3) (t0 : ℝ)
    (positive : 0<squared (q t0).1)
    (hq : ∀ᶠ t in 𝓝 t0, HasDerivAt q (field mu (q t)) t)
    (hr : ∀ᶠ t in 𝓝 t0, HasDerivAt r (field mu (r t)) t)
    (initial : q t0=r t0) : q =ᶠ[𝓝 t0] r := by
  obtain ⟨K,S,hs,hlip⟩ := (field_regular mu (q t0) positive).exists_lipschitzOnWith
  have hqm := hq.self_of_nhds.continuousAt.preimage_mem_nhds hs
  have hrm := hr.self_of_nhds.continuousAt.preimage_mem_nhds (by simpa only [← initial] using hs)
  exact ODE_solution_unique_of_eventually (Eventually.of_forall (fun _ => hlip))
    (hq.and hqm) (hr.and hrm) initial

def energy (mu : ℝ) (x v : Vec 3) := squared v/2-mu/radius x
def eccentricVector (mu : ℝ) (x v : Vec 3) := cross v (cross x v)-(mu/radius x) • x
def eccentricitySquare (mu : ℝ) (x v : Vec 3) := squared (eccentricVector mu x v)/mu^2

theorem invariant_identity (mu : ℝ) (x v : Vec 3) (hn : radius x≠0) :
    squared (eccentricVector mu x v)=mu^2+2*energy mu x v*squared (cross x v) := by
  let q := constantForce 1 x v 0
  have hi := constant_force_initial 1 x v 0
  have hh := lrl_norm_energy mu q 0 (by simpa only [q,hi.1] using hn)
  simpa only [lrl,specificEnergy,hvec,q,hi.1,hi.2,energy,eccentricVector] using hh

theorem conic_classification (mu : ℝ) (hmu : 0<mu) (x v : Vec 3)
    (positive : 0<squared x) (angular : 0<squared (cross x v)) :
    (eccentricitySquare mu x v<1 ↔ energy mu x v<0) ∧
    (eccentricitySquare mu x v=1 ↔ energy mu x v=0) ∧
    (1<eccentricitySquare mu x v ↔ 0<energy mu x v) := by
  have h := invariant_identity mu x v (radius_positive x positive).ne'
  have hm : 0<mu^2 := sq_pos_of_pos hmu
  dsimp [eccentricitySquare]
  rw [div_lt_iff₀ hm,div_eq_iff hm.ne',lt_div_iff₀ hm]
  constructor
  · constructor <;> intro he <;> nlinarith
  · constructor <;> constructor <;> intro he <;> nlinarith

theorem orbital_plane (x v : Vec 3) : x ⬝ᵥ cross x v=0 ∧ v ⬝ᵥ cross x v=0 := by
  constructor <;> simp [cross,dotProduct,Fin.sum_univ_succ] <;> ring

end
end PhysHorizon.KeplerInitial
