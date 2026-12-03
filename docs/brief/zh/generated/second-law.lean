def SecondLaw {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n) : Prop :=
  ∀ t i, m*q.acceleration t i = force t i
