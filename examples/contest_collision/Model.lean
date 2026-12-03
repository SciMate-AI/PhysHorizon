/-! Explicitly selected instantaneous impact model, loaded after Scenario.lean.
Impulse balance, complementarity and restitution are model premises here. -/
namespace ContestCollision
noncomputable section
open Matrix Finset PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies
open Ball

structure ImpactState where
  velocity : Ball → Plane
  contactImpulse : ℝ
  abImpulse : ℝ
  bcImpulse : ℝ

def appliedImpulse (s : ImpactState) : Ball → Plane
  | A => s.abImpulse • xAxis
  | B => -s.abImpulse • xAxis + s.bcImpulse • bcDirection - s.contactImpulse • yAxis
  | C => -s.bcImpulse • bcDirection
  | D => s.contactImpulse • yAxis

def abRate (s : ImpactState) : ℝ := (s.velocity B - s.velocity A) ⬝ᵥ xAxis
def bcRate (s : ImpactState) : ℝ := (s.velocity C - s.velocity B) ⬝ᵥ bcDirection

/-- Flexible strings may slacken. Nonextension and complementarity do not
silently replace a string with a rigid rod or assume the active set. -/
structure ImpactLaws (p : Parameters) (s : ImpactState) : Prop where
  newton_impulse : ∀ b, p.mass • (s.velocity b - incomingVelocity p b) = appliedImpulse s b
  contact_nonnegative : 0 ≤ s.contactImpulse
  ab_nonnegative : 0 ≤ s.abImpulse
  bc_nonnegative : 0 ≤ s.bcImpulse
  ab_nonextension : abRate s ≤ 0
  bc_nonextension : bcRate s ≤ 0
  ab_complementarity : s.abImpulse * abRate s = 0
  bc_complementarity : s.bcImpulse * bcRate s = 0
  restitution : (s.velocity D - s.velocity B) ⬝ᵥ yAxis = p.speed

def FreeFlight (p : Parameters) (s : ImpactState) (q : Ball → Motion 2) : Prop :=
  (∀ b, (q b).position 0 = initialPosition p b) ∧
  (∀ b, (q b).velocity 0 = s.velocity b) ∧
  (∀ b t, 0 ≤ t → ∀ i, p.mass * (q b).acceleration t i = 0)

def abcMass (p : Parameters) : MassDistribution 2 3 where
  mass _ := p.mass
  positive _ := p.mass_positive
  total := 3 * p.mass
  total_eq := by simp
  total_positive := mul_pos (by norm_num) p.mass_positive

def abcMember : Fin 3 → Ball := ![A, B, C]

def centerMotion (p : Parameters) (q : Ball → Motion 2) : Motion 2 :=
  (abcMass p).motion (fun i => q (abcMember i))

def separationSquared (p : Parameters) (q : Ball → Motion 2) (t : ℝ) : ℝ :=
  squared ((q D).position t - (centerMotion p q).position t)

def separation (p : Parameters) (q : Ball → Motion 2) (t : ℝ) : ℝ :=
  Real.sqrt (separationSquared p q t)

def totalMomentum (p : Parameters) (s : ImpactState) : Plane :=
  p.mass • (s.velocity A + s.velocity B + s.velocity C + s.velocity D)

def totalKinetic (p : Parameters) (s : ImpactState) : ℝ :=
  (p.mass / 2) * (squared (s.velocity A) + squared (s.velocity B) +
    squared (s.velocity C) + squared (s.velocity D))


structure Dynamics where
  impact : Parameters → ImpactState → Prop
  flight : Parameters → ImpactState → (Ball → Motion 2) → Prop

def textbookDynamics : Dynamics := ⟨ImpactLaws, FreeFlight⟩

def Admissible (D : Dynamics) (p : Parameters)
    (s : ImpactState) (q : Ball → Motion 2) : Prop := D.impact p s ∧ D.flight p s q

end
end ContestCollision
