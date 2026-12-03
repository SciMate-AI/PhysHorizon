/-! Student-owned solution. The problem and grading proposition precede it.
No theorem for this contest problem is installed in the textbook catalogue. -/

namespace ContestCollision.Submission
noncomputable section
open Matrix Finset PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies
open ContestCollision ContestCollision.Ball

theorem root_sq : rootThree ^ 2 = 3 := Real.sq_sqrt (by norm_num)
theorem root_pos : 0 < rootThree := Real.sqrt_pos.mpr (by norm_num)

def collision (p : Parameters) : ImpactState where
  velocity
    | A => ![rootThree * p.speed / 12, 0]
    | B => ![rootThree * p.speed / 12, -3 * p.speed / 4]
    | C => ![-rootThree * p.speed / 6, -p.speed / 2]
    | D => ![0, p.speed / 4]
  contactImpulse := 5 * p.mass * p.speed / 4
  abImpulse := rootThree * p.mass * p.speed / 12
  bcImpulse := rootThree * p.mass * p.speed / 3

theorem geometry (p : Parameters) : Geometry p := by
  refine ⟨?_, ?_, ?_⟩
  · simp [initialPosition, squared, dotProduct, Fin.sum_univ_succ]; ring
  · simp [initialPosition, bcDirection, squared, dotProduct, Fin.sum_univ_succ]
    ring_nf
    rw [root_sq]
    ring
  · simp [bcDirection, rootThree, Real.cos_pi_div_three, Real.sin_pi_div_three]

theorem collision_laws (p : Parameters) : ImpactLaws p (collision p) := by
  have hm := p.mass_positive
  have hv := p.speed_positive
  have hs := root_pos
  constructor
  · intro b
    ext i
    cases b <;> fin_cases i <;>
      simp [collision, appliedImpulse, incomingVelocity, xAxis, yAxis, bcDirection] <;>
      (ring_nf <;> simp only [root_sq] <;> ring)
  · dsimp [collision]; positivity
  · dsimp [collision]; positivity
  · dsimp [collision]; positivity
  · simp [abRate, collision, xAxis, dotProduct, Fin.sum_univ_succ]
  · simp [bcRate, collision, bcDirection, dotProduct, Fin.sum_univ_succ]
    ring_nf; norm_num [root_sq]
  · simp [abRate, collision, xAxis, dotProduct, Fin.sum_univ_succ]
  · simp [bcRate, collision, bcDirection, dotProduct, Fin.sum_univ_succ]
    ring_nf; norm_num [root_sq]
  · simp [collision, yAxis, dotProduct, Fin.sum_univ_succ]
    ring

theorem conservation (p : Parameters) :
    totalMomentum p (collision p) = ![0, -p.mass * p.speed] ∧
      totalKinetic p (collision p) = p.mass * p.speed ^ 2 / 2 := by
  constructor
  · ext i; fin_cases i <;> dsimp [totalMomentum, collision] <;> ring
  · simp [totalKinetic, collision, squared, dotProduct, Fin.sum_univ_succ]
    ring_nf
    rw [root_sq]
    ring

/-- Solve from unilateral string complementarity. Both positive tensions
are DERIVED, so the flexible strings really are active during impact. -/
theorem collision_unique (p : Parameters) (s : ImpactState) (h : ImpactLaws p s) :
    s = collision p := by
  have hm := p.mass_positive
  have hv := p.speed_positive
  have hs := root_pos
  have mne : p.mass ≠ 0 := ne_of_gt hm
  have a0 := congrFun (h.newton_impulse A) 0
  have a1 := congrFun (h.newton_impulse A) 1
  have b0 := congrFun (h.newton_impulse B) 0
  have b1 := congrFun (h.newton_impulse B) 1
  have c0 := congrFun (h.newton_impulse C) 0
  have c1 := congrFun (h.newton_impulse C) 1
  have d0 := congrFun (h.newton_impulse D) 0
  have d1 := congrFun (h.newton_impulse D) 1
  simp only [incomingVelocity, appliedImpulse, xAxis, yAxis, bcDirection,
    Pi.smul_apply, smul_eq_mul, Pi.sub_apply, Pi.add_apply,
    Matrix.cons_val_zero, Matrix.cons_val_one, neg_mul, mul_one, mul_zero,
    sub_zero, zero_add, sub_neg_eq_add] at a0 a1 b0 b1 c0 c1 d0 d1
  have restitution := h.restitution
  simp [yAxis, dotProduct, Fin.sum_univ_succ] at restitution
  have hab : p.mass * abRate s = -2 * s.abImpulse + s.bcImpulse / 2 := by
    dsimp [abRate, xAxis, dotProduct]
    simp only [Fin.sum_univ_succ]
    dsimp
    nlinarith [a0, b0]
  have hbc : p.mass * bcRate s =
      s.abImpulse / 2 - 2 * s.bcImpulse + rootThree * s.contactImpulse / 2 := by
    dsimp [bcRate, bcDirection, dotProduct]
    simp only [Fin.sum_univ_succ]
    dsimp
    calc
      _ = (p.mass * s.velocity C 0 - p.mass * s.velocity B 0) / 2 +
          rootThree * (p.mass * s.velocity C 1 - p.mass * s.velocity B 1) / 2 := by ring
      _ = _ := by rw [c0, b0, c1, b1]; ring_nf; rw [root_sq]; ring
  have contact : s.contactImpulse = p.mass * p.speed + rootThree * s.bcImpulse / 4 := by
    nlinarith [b1, d1, congrArg (fun x : ℝ => p.mass * x) restitution]
  have bcpos : 0 < s.bcImpulse := by
    by_contra hn
    have hz : s.bcImpulse = 0 := le_antisymm (le_of_not_gt hn) h.bc_nonnegative
    rw [hz] at contact hbc
    have hrate : p.mass * bcRate s ≤ 0 := mul_nonpos_of_nonneg_of_nonpos hm.le h.bc_nonextension
    have hp : 0 < rootThree * (p.mass * p.speed) := mul_pos hs (mul_pos hm hv)
    nlinarith [h.ab_nonnegative]
  have abpos : 0 < s.abImpulse := by
    have hrate : p.mass * abRate s ≤ 0 := mul_nonpos_of_nonneg_of_nonpos hm.le h.ab_nonextension
    nlinarith
  have abr : abRate s = 0 := (mul_eq_zero.mp h.ab_complementarity).resolve_left (ne_of_gt abpos)
  have bcr : bcRate s = 0 := (mul_eq_zero.mp h.bc_complementarity).resolve_left (ne_of_gt bcpos)
  rw [abr] at hab
  rw [bcr, contact] at hbc
  have eqbc : s.bcImpulse = 4 * s.abImpulse := by linarith
  rw [eqbc] at hbc
  have hu : s.abImpulse = rootThree * p.mass * p.speed / 12 := by
    nlinarith [root_sq]
  have ht : s.bcImpulse = rootThree * p.mass * p.speed / 3 := by rw [eqbc, hu]; ring
  have hj : s.contactImpulse = 5 * p.mass * p.speed / 4 := by
    rw [contact, ht]
    ring_nf
    rw [root_sq]
    ring
  have velocities : s.velocity = (collision p).velocity := by
    funext b i
    apply (mul_left_cancel₀ mne)
    cases b <;> fin_cases i <;>
      dsimp [collision] <;>
      first
      | (rw [a0, hu]; ring)
      | (rw [a1]; ring)
      | (rw [b0, hu, ht]; ring)
      | (rw [b1, ht, hj]; ring_nf; rw [root_sq]; ring)
      | (rw [c0, ht]; ring)
      | (rw [c1, ht]; ring_nf; rw [root_sq]; ring)
      | (rw [d0]; ring)
      | (nlinarith [d1, hj])
  cases s
  simp_all [collision]

def motion (p : Parameters) (s : ImpactState) (b : Ball) : Motion 2 :=
  constantForce p.mass (initialPosition p b) (s.velocity b) 0

theorem free_flight (p : Parameters) (s : ImpactState) : FreeFlight p s (motion p s) := by
  refine ⟨?_, ?_, ?_⟩
  · intro b; exact (constant_force_initial _ _ _ _).1
  · intro b; exact (constant_force_initial _ _ _ _).2
  · intro b t _ i; simp [motion, constantForce]

theorem free_position (p : Parameters) (s : ImpactState) (q : Ball → Motion 2)
    (h : FreeFlight p s q) (b : Ball) (t : ℝ) (ht : 0 ≤ t) :
    (q b).position t = initialPosition p b + t • s.velocity b := by
  have hl : intervalLaw p.mass (q b) (fun _ => 0) (Set.Icc 0 t) := by
    intro u hu i
    exact h.2.2 b u hu.1 i
  have he := (local_first_law p.mass p.mass_positive (q b) (fun _ => 0) 0 t hl
    (fun _ _ _ => rfl) t ⟨ht, le_rfl⟩).2
  rw [h.1 b, h.2.1 b] at he
  ext i
  simpa [Pi.add_apply, Pi.smul_apply, smul_eq_mul, mul_comm] using congrFun he i

theorem center_formula (p : Parameters) (q : Ball → Motion 2)
    (h : FreeFlight p (collision p) q) (t : ℝ) (ht : 0 ≤ t) :
    (centerMotion p q).position t = ![-p.length / 6,
      rootThree * p.length / 6 - 5 * p.speed * t / 12] := by
  have mne := ne_of_gt p.mass_positive
  have hA := free_position p (collision p) q h A t ht
  have hB := free_position p (collision p) q h B t ht
  have hC := free_position p (collision p) q h C t ht
  ext i
  fin_cases i <;>
    simp [centerMotion, MassDistribution.motion, MassDistribution.center,
      abcMass, abcMember, Fin.sum_univ_succ, hA, hB, hC,
      initialPosition, bcDirection, collision] <;> field_simp <;> ring

theorem relative_formula (p : Parameters) (q : Ball → Motion 2)
    (h : FreeFlight p (collision p) q) (t : ℝ) (ht : 0 ≤ t) :
    (q D).position t - (centerMotion p q).position t =
      ![p.length / 6, 2 * p.speed * t / 3 - rootThree * p.length / 6] := by
  rw [free_position p (collision p) q h D t ht, center_formula p q h t ht]
  ext i
  fin_cases i <;> simp [initialPosition, collision] <;> ring

def answerTime (p : Parameters) : ℝ := rootThree * p.length / (4 * p.speed)

theorem answer_positive (p : Parameters) : 0 < answerTime p :=
  div_pos (mul_pos root_pos p.length_positive) (mul_pos (by norm_num) p.speed_positive)

/-- Completion of the square proves a global minimum, not merely a
stationary point. This identity holds for every admissible free motion. -/
theorem distance_identity (p : Parameters) (q : Ball → Motion 2)
    (h : FreeFlight p (collision p) q) (t : ℝ) (ht : 0 ≤ t) :
    separationSquared p q t = (p.length / 6) ^ 2 +
      (2 * p.speed / 3) ^ 2 * (t - answerTime p) ^ 2 := by
  rw [separationSquared, relative_formula p q h t ht]
  simp only [squared, dotProduct, Fin.sum_univ_succ]
  dsimp
  dsimp [answerTime]
  field_simp [ne_of_gt p.speed_positive]
  ring

theorem distance_at_answer (p : Parameters) (q : Ball → Motion 2)
    (h : FreeFlight p (collision p) q) :
    separation p q (answerTime p) = p.length / 6 := by
  unfold separation
  rw [distance_identity p q h _ (answer_positive p).le]
  simp only [sub_self, zero_pow (by norm_num : 2 ≠ 0), mul_zero, add_zero]
  rw [Real.sqrt_sq (by linarith [p.length_positive])]

theorem unique_minimum (p : Parameters) (q : Ball → Motion 2)
    (h : FreeFlight p (collision p) q) (t : ℝ) (ht : 0 ≤ t) :
    separation p q (answerTime p) ≤ separation p q t ∧
      (separation p q t = separation p q (answerTime p) ↔ t = answerTime p) := by
  have hidentity := distance_identity p q h t ht
  have hbase := distance_at_answer p q h
  have sqnonneg : 0 ≤ separationSquared p q t := by
    rw [hidentity]
    positivity
  have rootsq : separation p q t ^ 2 = separationSquared p q t := Real.sq_sqrt sqnonneg
  have distance_nonneg : 0 ≤ separation p q t := Real.sqrt_nonneg _
  have lpos : 0 < p.length / 6 := by linarith [p.length_positive]
  have gainpos : 0 < (2 * p.speed / 3) ^ 2 := sq_pos_of_pos (by linarith [p.speed_positive])
  have extra : 0 ≤ (2 * p.speed / 3) ^ 2 * (t - answerTime p) ^ 2 := mul_nonneg gainpos.le (sq_nonneg _)
  constructor
  · rw [hbase]
    nlinarith
  · constructor
    · intro he
      rw [hbase] at he
      rw [he, hidentity] at rootsq
      have hz : (t - answerTime p) ^ 2 = 0 := by nlinarith
      nlinarith [sq_nonneg (t - answerTime p)]
    · rintro rfl; rfl

theorem correct : SubmissionSpec answerTime := by
  intro p
  refine ⟨geometry p, ?_, ?_⟩
  · exact ⟨collision p, collision_laws p, ⟨motion p (collision p), free_flight _ _⟩,
      fun r hr => collision_unique p r hr⟩
  · intro s q hs hq
    have he := collision_unique p s hs
    subst s
    exact ⟨answer_positive p, unique_minimum p q hq⟩

end
end ContestCollision.Submission
