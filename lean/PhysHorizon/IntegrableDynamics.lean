module

public import PhysHorizon.ActionAngle

/-! Hamiltonians depending on actions alone, in arbitrary finite dimension.
Their global flows and all solutions are constructed for arbitrary initial
data. Angle coordinates are on the universal cover; periodic identification
is explicit when a physical torus is used. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.IntegrableDynamics
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical PhysHorizon.Analytical Matrix

structure ActionEnergy (n : ℕ) where
  value : Vec n → ℝ
  frequency : Vec n → Vec n
  derivative : ∀ J, HasFDerivAt value (potentialDifferential (frequency J)) J

def hamiltonian {n : ℕ} (A : ActionEnergy n) : Observable n where
  value z := A.value z.2
  dq _ := 0
  dp z := A.frequency z.2
  derivative z := by
    convert (A.derivative z.2).comp z hasFDerivAt_snd using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro w
      simp [differential_apply,potentialDifferential,dotProductBilin,dotProduct]

def flow {n : ℕ} (A : ActionEnergy n) (initial : Phase n) : Curve n where
  point t := (initial.1+t • A.frequency initial.2,initial.2)
  tangent _ := (A.frequency initial.2,0)
  derivative t := by
    convert (((hasDerivAt_id t).smul_const (A.frequency initial.2)).const_add initial.1).prodMk
      (hasDerivAt_const t initial.2) using 1 <;> simp

theorem flow_hamilton {n : ℕ} (A : ActionEnergy n) (z : Phase n) :
    HamiltonOn (hamiltonian A) (flow A z) Set.univ := by
  intro _ _
  simp [hamiltonian,flow]

theorem flow_initial {n : ℕ} (A : ActionEnergy n) (z : Phase n) : (flow A z).point 0=z := by
  simp [flow]

theorem flow_group {n : ℕ} (A : ActionEnergy n) (z : Phase n) (s t : ℝ) :
    (flow A z).point (s+t)=(flow A ((flow A z).point s)).point t := by
  simp [flow,add_smul,add_assoc]

theorem actions_constant {n : ℕ} (A : ActionEnergy n) (c : Curve n) (a b : ℝ)
    (law : HamiltonOn (hamiltonian A) c (Set.Icc a b)) :
    ∀ t∈Set.Icc a b, (c.point t).2=(c.point a).2 := by
  intro t ht
  ext i
  have hc := first_integral (momentumObservable i) (hamiltonian A) c a b law
    (fun s _ => by simp [bracket,momentumObservable,hamiltonian]) t ht
  exact hc

theorem all_solutions {n : ℕ} (A : ActionEnergy n) (c : Curve n) (a b : ℝ)
    (law : HamiltonOn (hamiltonian A) c (Set.Icc a b)) :
    ∀ t∈Set.Icc a b, c.point t=(flow A (c.point a)).point (t-a) := by
  have hp := actions_constant A c a b law
  intro t ht
  apply Prod.ext
  · ext i
    have hd (s : ℝ) (hs : s∈Set.Icc a b) :
        HasDerivAt (fun u => (c.point u).1 i-u*A.frequency (c.point a).2 i) 0 s := by
      have hc := (poisson_evolution (positionObservable i) (hamiltonian A) c _ law s hs).sub
        ((hasDerivAt_id s).mul_const (A.frequency (c.point a).2 i))
      convert hc using 1
      · rfl
      · simp [bracket,positionObservable,hamiltonian,hp s hs,Pi.single_apply,ite_mul]
    have he := constant_of_has_deriv_right_zero
      (fun s hs => (hd s hs).continuousAt.continuousWithinAt)
      (fun s hs => (hd s ⟨hs.1,hs.2.le⟩).hasDerivWithinAt) t ht
    dsimp [flow]
    linarith
  · exact hp t ht

end
end PhysHorizon.IntegrableDynamics
