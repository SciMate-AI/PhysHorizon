module

public import PhysHorizon.Scenario
public import PhysHorizon.Syntax

@[expose] public section

namespace PhysHorizon.Typed

abbrev Dimension := Fin 7 → Int

inductive Term where
  | var : Nat → Term
  | rat : Int → Nat → Dimension → Term
  | add : Term → Term → Term
  | sub : Term → Term → Term
  | mul : Term → Term → Term
  | neg : Term → Term

def infer (Γ : Nat → Dimension) : Term → Option Dimension
  | .var i => some (Γ i)
  | .rat _ _ d => some d
  | .add a b | .sub a b => do
      let da ← infer Γ a
      let db ← infer Γ b
      if da = db then some da else none
  | .mul a b => do
      let da ← infer Γ a
      let db ← infer Γ b
      some (da+db)
  | .neg a => infer Γ a

inductive HasType (Γ : Nat → Dimension) : Term → Dimension → Prop where
  | var (i) : HasType Γ (.var i) (Γ i)
  | rat (n d u) : HasType Γ (.rat n d u) u
  | add {a b d} : HasType Γ a d → HasType Γ b d → HasType Γ (.add a b) d
  | sub {a b d} : HasType Γ a d → HasType Γ b d → HasType Γ (.sub a b) d
  | mul {a b da db} : HasType Γ a da → HasType Γ b db → HasType Γ (.mul a b) (da+db)
  | neg {a d} : HasType Γ a d → HasType Γ (.neg a) d

theorem infer_sound (Γ : Nat → Dimension) (t : Term) (d : Dimension)
    (h : infer Γ t = some d) : HasType Γ t d := by
  induction t generalizing d with
  | var i => simp only [infer, Option.some.injEq] at h; subst d; exact .var i
  | rat n k u => simp only [infer, Option.some.injEq] at h; subst d; exact .rat n k u
  | neg a ih => exact .neg (ih d h)
  | add a b ia ib =>
      simp only [infer, Option.bind_eq_bind] at h
      cases ha : infer Γ a with
      | none => simp [ha] at h
      | some da =>
          cases hb : infer Γ b with
          | none => simp [ha, hb] at h
          | some db =>
              by_cases he : da = db
              · subst db; simp [ha, hb] at h; subst d; exact .add (ia _ ha) (ib _ hb)
              · simp [ha, hb, he] at h
  | sub a b ia ib =>
      simp only [infer, Option.bind_eq_bind] at h
      cases ha : infer Γ a with
      | none => simp [ha] at h
      | some da =>
          cases hb : infer Γ b with
          | none => simp [ha, hb] at h
          | some db =>
              by_cases he : da = db
              · subst db; simp [ha, hb] at h; subst d; exact .sub (ia _ ha) (ib _ hb)
              · simp [ha, hb, he] at h
  | mul a b ia ib =>
      cases ha : infer Γ a with
      | none => simp [infer, ha] at h
      | some da =>
          cases hb : infer Γ b with
          | none => simp [infer, ha, hb] at h
          | some db =>
              simp [infer, ha, hb] at h
              subst d
              exact .mul (ia _ ha) (ib _ hb)

theorem infer_complete {Γ : Nat → Dimension} {t : Term} {d : Dimension}
    (h : HasType Γ t d) : infer Γ t = some d := by
  induction h <;> simp_all [infer]

noncomputable def eval (env : Nat → ℝ) : Term → ℝ
  | .var i => env i
  | .rat n d _ => (n : ℝ)/(d : ℝ)
  | .add a b => eval env a+eval env b
  | .sub a b => eval env a-eval env b
  | .mul a b => eval env a*eval env b
  | .neg a => -eval env a

end PhysHorizon.Typed
