/-! Independent refutations of two plausible wrong solutions. Loaded after
Problem.lean and Submission.lean by the local experiment runner. -/

namespace ContestCollision.Counterexamples
noncomputable section
open Matrix PhysHorizon.Newton
open ContestCollision ContestCollision.Ball ContestCollision.Submission

def wrongTime (p : Parameters) : ℝ := rootThree * p.length / (2 * p.speed)

theorem wrong_time_strictly_worse (p : Parameters) :
    separation p (motion p (collision p)) (answerTime p) <
      separation p (motion p (collision p)) (wrongTime p) := by
  have htwice : wrongTime p = 2 * answerTime p := by
    dsimp [wrongTime, answerTime]
    ring
  have hpos := answer_positive p
  have hwrong : 0 ≤ wrongTime p := by rw [htwice]; positivity
  have hne : wrongTime p ≠ answerTime p := by rw [htwice]; linarith
  have hmin := unique_minimum p (motion p (collision p)) (free_flight _ _) _ hwrong
  exact lt_of_le_of_ne hmin.1 (Ne.symm (mt hmin.2.mp hne))

theorem wrong_answer_refuted : ¬ SubmissionSpec wrongTime := by
  intro h
  let p : Parameters := ⟨1, 1, 1, by norm_num, by norm_num, by norm_num⟩
  have grade := (h p).2.2 (collision p) (motion p (collision p))
    (collision_laws p) (free_flight _ _)
  have bad := (grade.2 (answerTime p) (answer_positive p).le).1
  exact (not_lt_of_ge bad) (wrong_time_strictly_worse p)

def velocitySwap (p : Parameters) : ImpactState where
  velocity
    | B => ![0, -p.speed]
    | _ => 0
  contactImpulse := p.mass * p.speed
  abImpulse := 0
  bcImpulse := 0

theorem velocity_swap_refuted (p : Parameters) : ¬ ImpactLaws p (velocitySwap p) := by
  intro h
  have hr := h.bc_nonextension
  have he : bcRate (velocitySwap p) = rootThree * p.speed / 2 := by
    simp [bcRate, velocitySwap, bcDirection, dotProduct, Fin.sum_univ_succ]
    ring
  rw [he] at hr
  have hp : 0 < rootThree * p.speed / 2 :=
    div_pos (mul_pos root_pos p.speed_positive) (by norm_num)
  exact (not_lt_of_ge hr) hp

end
end ContestCollision.Counterexamples
