module

public import PhysHorizon.Scenario
public import Mathlib.Topology.MetricSpace.Basic

@[expose] public section

namespace PhysHorizon.Modeling

/-- State, assumptions, horizon, laws and observables stay theory-parametric. -/
structure Model (State Observable : Type*) where
  scene : State → Scenario.World
  scenario : Scenario.Formula
  assumptions : State → Prop
  horizon : State → Prop
  laws : State → Prop
  observe : State → Observable

def Model.realizes {S O : Type*} (m : Model S O) (s : S) : Prop :=
  Scenario.denote (m.scene s) m.scenario ∧ m.assumptions s ∧ m.horizon s ∧ m.laws s

def Model.behavior {S O : Type*} (m : Model S O) : Set O :=
  {o | ∃ s, m.realizes s ∧ m.observe s = o}

/-- Compile only the entity interpretation. Context assumptions stay independent. -/
def build {S O : Type*} (a : Scenario.Formula) (ρ : Nat → Nat)
    (world : S → Scenario.World) (A H L : S → Prop) (observe : S → O) : Model S O :=
  ⟨world, Scenario.compile ρ a, A, H, L, observe⟩

theorem builder_correct {S O : Type*} (a : Scenario.Formula) (ρ : Nat → Nat)
    (world : S → Scenario.World) (A H L : S → Prop) (obs : S → O) (s : S) :
    (build a ρ world A H L obs).realizes s ↔
      Scenario.denote (Scenario.pullback ρ (world s)) a ∧ A s ∧ H s ∧ L s := by
  simp only [Model.realizes, build, Scenario.compile_semantics]

/-- A refinement must preserve realization and the declared observable. -/
structure Refinement {S T O : Type*} (m : Model S O) (n : Model T O) where
  map : S → T
  valid : ∀ s, m.realizes s → n.realizes (map s)
  observable : ∀ s, m.realizes s → n.observe (map s) = m.observe s

theorem refinement_sound {S T O : Type*} {m : Model S O} {n : Model T O}
    (f : Refinement m n) : m.behavior ⊆ n.behavior := by
  rintro o ⟨s, hs, ho⟩
  exact ⟨f.map s, f.valid s hs, (f.observable s hs).trans ho⟩

def Refinement.comp {S T U O : Type*} {m : Model S O} {n : Model T O} {p : Model U O}
    (f : Refinement m n) (g : Refinement n p) : Refinement m p where
  map := g.map ∘ f.map
  valid s hs := g.valid _ (f.valid s hs)
  observable s hs := (g.observable _ (f.valid s hs)).trans (f.observable s hs)

/-- Approximate simulation permits different state spaces and nonunique matches. -/
structure Approximation {S T O : Type*} [PseudoMetricSpace O]
    (m : Model S O) (n : Model T O) (ε : ℝ) where
  relation : S → T → Prop
  total : ∀ s, m.realizes s → ∃ t, n.realizes t ∧ relation s t
  bound : ∀ s t, m.realizes s → n.realizes t → relation s t →
    dist (m.observe s) (n.observe t) ≤ ε

theorem approximation_sound {S T O : Type*} [PseudoMetricSpace O]
    {m : Model S O} {n : Model T O} {ε : ℝ} (f : Approximation m n ε) :
    ∀ o ∈ m.behavior, ∃ p ∈ n.behavior, dist o p ≤ ε := by
  rintro o ⟨s, hs, rfl⟩
  obtain ⟨t, ht, hst⟩ := f.total s hs
  exact ⟨n.observe t, ⟨t, ht, rfl⟩, f.bound s t hs ht hst⟩

def Approximation.comp {S T U O : Type*} [PseudoMetricSpace O]
    {m : Model S O} {n : Model T O} {p : Model U O} {ε δ : ℝ}
    (f : Approximation m n ε) (g : Approximation n p δ) : Approximation m p (ε+δ) where
  relation s u := ∃ t, n.realizes t ∧ f.relation s t ∧ g.relation t u
  total s hs := by
    obtain ⟨t, ht, hst⟩ := f.total s hs
    obtain ⟨u, hu, htu⟩ := g.total t ht
    exact ⟨u, hu, t, ht, hst, htu⟩
  bound s u hs hu h := by
    obtain ⟨t, ht, hst, htu⟩ := h
    exact (dist_triangle _ (n.observe t) _).trans
      (add_le_add (f.bound s t hs ht hst) (g.bound t u ht hu htu))

end PhysHorizon.Modeling
