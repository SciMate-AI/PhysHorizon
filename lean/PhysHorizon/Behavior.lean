module

public import PhysHorizon.Modeling
public import Mathlib.Topology.MetricSpace.Basic

@[expose] public section
namespace PhysHorizon.Behavior

/-- An observation claim ranges over admissible solutions, without requiring
a unique state. Existence is separate, so an empty model is never a witness. -/
structure CertifiedObservation {S O : Type*} (admissible : S → Prop)
    (observe : S → O) (claim : O → Prop) : Prop where
  nonempty : ∃ s, admissible s
  valid : ∀ s, admissible s → claim (observe s)

def Identifies {S O : Type*} (admissible : S → Prop)
    (observe : S → O) (answer : O) : Prop :=
  CertifiedObservation admissible observe (fun o => o=answer)

theorem from_state_unique {S O : Type*} (A : S → Prop) (obs : S → O) (s : S)
    (exists_state : A s) (unique : ∀ t, A t → t=s) : Identifies A obs (obs s) := by
  exact ⟨⟨s,exists_state⟩,fun t ht => congrArg obs (unique t ht)⟩

/-- Unknown law choices stay quantified. Each candidate must have a witness;
no law is silently selected to make the observation identifiable. -/
theorem across_candidate_laws {L S O : Type*} (allowed : L → Prop)
    (A : L → S → Prop) (obs : S → O) (P : O → Prop)
    (law_exists : ∃ l, allowed l)
    (per_law : ∀ l, allowed l → CertifiedObservation (A l) obs P) :
    CertifiedObservation (fun s => ∃ l, allowed l ∧ A l s) obs P := by
  constructor
  · obtain ⟨l,hl⟩ := law_exists
    obtain ⟨s,hs⟩ := (per_law l hl).nonempty
    exact ⟨s,l,hl,hs⟩
  · rintro s ⟨l,hl,hs⟩
    exact (per_law l hl).valid s hs

theorem identification_unique {S O : Type*} {A : S → Prop} {obs : S → O} {a b : O}
    (ha : Identifies A obs a) (hb : Identifies A obs b) : a=b := by
  obtain ⟨s,hs⟩ := ha.nonempty
  exact (ha.valid s hs).symm.trans (hb.valid s hs)

theorem distinguishable_not_identified {S O : Type*} {A : S → Prop}
    {obs : S → O} (s t : S) (hs : A s) (ht : A t) (different : obs s ≠ obs t) :
    ¬∃ answer, Identifies A obs answer := by
  rintro ⟨a,h⟩
  exact different ((h.valid s hs).trans (h.valid t ht).symm)

/-- Residual hidden freedom can coexist with an exact observable. -/
theorem hidden_state_not_required (x : ℝ) :
    (∃ s t : ℝ × ℝ, s≠t ∧ s.1=x ∧ t.1=x) ∧
    Identifies (fun s : ℝ × ℝ => s.1=x) Prod.fst x := by
  constructor
  · exact ⟨(x,0),(x,1),by intro h; have h' := congrArg Prod.snd h; norm_num at h',rfl,rfl⟩
  · exact ⟨⟨(x,0),rfl⟩,fun _ h => h⟩

theorem certified_interval {S : Type*} (A : S → Prop) (obs : S → ℝ)
    (lo hi : ℝ) (exists_state : ∃ s, A s)
    (bounds : ∀ s, A s → lo≤obs s ∧ obs s≤hi) :
    CertifiedObservation A obs (fun o => o ∈ Set.Icc lo hi) :=
  ⟨exists_state,bounds⟩

end PhysHorizon.Behavior
