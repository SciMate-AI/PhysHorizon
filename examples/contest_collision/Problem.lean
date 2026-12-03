/-! General observation goal and compatible selected-model contest goal.
A real solution witness is required; full-state uniqueness is optional. -/
namespace ContestCollision
noncomputable section
open Matrix Finset PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies
open Ball

def ObservationSpec (D : Dynamics) (answerTime : Parameters → ℝ) : Prop :=
  ∀ p : Parameters,
    (∃ (s : ImpactState) (q : Ball → Motion 2), Admissible D p s q) ∧
    (∀ (s : ImpactState) (q : Ball → Motion 2), Admissible D p s q →
      0 < answerTime p ∧ ∀ t : ℝ, 0 ≤ t →
        separation p q (answerTime p) ≤ separation p q t ∧
        (separation p q t = separation p q (answerTime p) ↔ t = answerTime p))

/-- The grader asks for existence, determination from the impact laws,
Newtonian post-impact motion, and the unique GLOBAL minimum for every such
motion. It contains no preset formula for the answer. -/
def SubmissionSpec (answerTime : Parameters → ℝ) : Prop :=
  ∀ p : Parameters, Geometry p ∧
    (∃ s : ImpactState, ImpactLaws p s ∧
      (∃ q : Ball → Motion 2, FreeFlight p s q) ∧
      (∀ r : ImpactState, ImpactLaws p r → r = s)) ∧
    (∀ (s : ImpactState) (q : Ball → Motion 2), ImpactLaws p s → FreeFlight p s q →
      0 < answerTime p ∧
      ∀ t : ℝ, 0 ≤ t →
        separation p q (answerTime p) ≤ separation p q t ∧
        (separation p q t = separation p q (answerTime p) ↔ t = answerTime p))


theorem observation_of_submission (answer : Parameters → ℝ)
    (h : SubmissionSpec answer) : ObservationSpec textbookDynamics answer := by
  intro p
  obtain ⟨s,hs,⟨q,hq⟩,_⟩ := (h p).2.1
  exact ⟨⟨s,q,hs,hq⟩,fun s q hsq => (h p).2.2 s q hsq.1 hsq.2⟩

end
end ContestCollision
