module

public import PhysHorizon.Contracts

@[expose] public section

namespace PhysHorizon.Scenario

/-- A grounded, many-sorted language. Signatures belong to theory packages. -/
structure Signature where
  entitySort : Nat → Nat
  predicateSorts : Nat → List Nat

inductive Formula where
  | atom : Nat → List Nat → Formula
  | equal : Nat → Nat → Formula
  | neg : Formula → Formula
  | conj : Formula → Formula → Formula
  | disj : Formula → Formula → Formula
  | truth : Formula
  deriving DecidableEq, Repr

def wellTyped (σ : Signature) : Formula → Bool
  | .atom p xs => xs.map σ.entitySort == σ.predicateSorts p
  | .equal x y => σ.entitySort x == σ.entitySort y
  | .neg a => wellTyped σ a
  | .conj a b => wellTyped σ a && wellTyped σ b
  | .disj a b => wellTyped σ a && wellTyped σ b
  | .truth => true

inductive HasType (σ : Signature) : Formula → Prop where
  | atom {p xs} : xs.map σ.entitySort = σ.predicateSorts p → HasType σ (.atom p xs)
  | equal {x y} : σ.entitySort x = σ.entitySort y → HasType σ (.equal x y)
  | neg {a} : HasType σ a → HasType σ (.neg a)
  | conj {a b} : HasType σ a → HasType σ b → HasType σ (.conj a b)
  | disj {a b} : HasType σ a → HasType σ b → HasType σ (.disj a b)
  | truth : HasType σ .truth

theorem typecheck_correct (σ : Signature) (a : Formula) :
    wellTyped σ a = true ↔ HasType σ a := by
  induction a with
  | atom p xs => simp only [wellTyped, beq_iff_eq]; exact ⟨HasType.atom, fun h => by cases h; assumption⟩
  | equal x y => simp only [wellTyped, beq_iff_eq]; exact ⟨HasType.equal, fun h => by cases h; assumption⟩
  | neg a ih =>
      simp only [wellTyped, ih]
      exact ⟨HasType.neg, fun h => by cases h; assumption⟩
  | conj a b ia ib =>
      simp only [wellTyped, Bool.and_eq_true, ia, ib]
      exact ⟨fun h => HasType.conj h.1 h.2, fun h => by cases h; constructor <;> assumption⟩
  | disj a b ia ib =>
      simp only [wellTyped, Bool.and_eq_true, ia, ib]
      exact ⟨fun h => HasType.disj h.1 h.2, fun h => by cases h; constructor <;> assumption⟩
  | truth => exact ⟨fun _ => .truth, fun _ => rfl⟩

/-- Predicates are interpreted relations, never assumed true from their names. -/
structure World where
  entity : Nat → Nat
  relation : Nat → List Nat → Prop

def denote (w : World) : Formula → Prop
  | .atom p xs => w.relation p (xs.map w.entity)
  | .equal x y => w.entity x = w.entity y
  | .neg a => ¬denote w a
  | .conj a b => denote w a ∧ denote w b
  | .disj a b => denote w a ∨ denote w b
  | .truth => True

def compile (ρ : Nat → Nat) : Formula → Formula
  | .atom p xs => .atom p (xs.map ρ)
  | .equal x y => .equal (ρ x) (ρ y)
  | .neg a => .neg (compile ρ a)
  | .conj a b => .conj (compile ρ a) (compile ρ b)
  | .disj a b => .disj (compile ρ a) (compile ρ b)
  | .truth => .truth

def pullback (ρ : Nat → Nat) (w : World) : World :=
  ⟨fun x => w.entity (ρ x), w.relation⟩

theorem compile_semantics (ρ : Nat → Nat) (w : World) (a : Formula) :
    denote w (compile ρ a) ↔ denote (pullback ρ w) a := by
  induction a with
  | atom p xs => simp [compile, denote, pullback, List.map_map, Function.comp_def]
  | equal x y => rfl
  | neg a ih => simpa only [compile, denote] using not_congr ih
  | conj a b ia ib => simp only [compile, denote, ia, ib]
  | disj a b ia ib => simp only [compile, denote, ia, ib]
  | truth => rfl

theorem compile_typed (σ τ : Signature) (ρ : Nat → Nat)
    (hentity : ∀ x, τ.entitySort (ρ x) = σ.entitySort x)
    (hpred : τ.predicateSorts = σ.predicateSorts) (a : Formula) :
    HasType σ a → HasType τ (compile ρ a) := by
  intro ha
  induction ha with
  | atom h =>
      apply HasType.atom
      simpa [List.map_map, Function.comp_def, hentity, hpred] using h
  | equal h => exact .equal (by simpa [hentity] using h)
  | neg _ ih => exact .neg ih
  | conj _ _ ia ib => exact .conj ia ib
  | disj _ _ ia ib => exact .disj ia ib
  | truth => exact .truth

/-- Elaboration returns a proof-carrying well-typed term, or rejects it. -/
def elaborate (σ : Signature) (a : Formula) : Option {b : Formula // HasType σ b} :=
  if h : wellTyped σ a = true then some ⟨a, (typecheck_correct σ a).mp h⟩ else none

theorem elaborate_sound (σ : Signature) (a : Formula)
    (b : {b : Formula // HasType σ b}) (h : elaborate σ a = some b) :
    b.val = a ∧ HasType σ a := by
  unfold elaborate at h
  split at h
  · cases h
    exact ⟨rfl, (typecheck_correct σ a).mp (by assumption)⟩
  · contradiction

end PhysHorizon.Scenario
