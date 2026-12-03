module

public import PhysHorizon.Contracts
public import Mathlib.MeasureTheory.Measure.Real

@[expose] public section

namespace PhysHorizon.Probability

open MeasureTheory Set
noncomputable section

/-- Failure-event union bound on one shared probability space; no independence. -/
theorem union_failure {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (A B : Set Ω) (δ₁ δ₂ : ℝ)
    (h₁ : μ.real A ≤ δ₁) (h₂ : μ.real B ≤ δ₂) :
    μ.real (A ∪ B) ≤ δ₁ + δ₂ :=
  (measureReal_union_le A B).trans (add_le_add h₁ h₂)

theorem simultaneous_success {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (A B : Set Ω) (hA : MeasurableSet A) (hB : MeasurableSet B)
    (δ₁ δ₂ : ℝ) (h₁ : μ.real A ≤ δ₁) (h₂ : μ.real B ≤ δ₂) :
    1 - (δ₁ + δ₂) ≤ μ.real (A ∪ B)ᶜ := by
  rw [probReal_compl_eq_one_sub (hA.union hB)]
  linarith [union_failure μ A B δ₁ δ₂ h₁ h₂]

theorem pointwise_good {Ω : Type*} (f g h : Ω → ℝ) (A B : Set Ω) (e₁ e₂ : ℝ)
    (h₁ : ∀ x, x ∉ A → |f x - g x| ≤ e₁)
    (h₂ : ∀ x, x ∉ B → |g x - h x| ≤ e₂) :
    ∀ x, x ∉ A ∪ B → |f x - h x| ≤ e₁ + e₂ := by
  intro x hx
  exact PhysHorizon.Composition.scalar_triangle _ _ _ _ _ (h₁ x (fun ha => hx (Or.inl ha)))
    (h₂ x (fun hb => hx (Or.inr hb)))

end
end PhysHorizon.Probability
