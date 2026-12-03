module

public import Mathlib.Basic.Real.Basic

/-! Deep embedding for the algebraic scalar expressions used by this dialect.
Derivative/equation nodes are decoded at the model level; they are never evaluated
as scalar arithmetic. JSON-to-constructor translation is a small Python adapter.
-/

@[expose] public section

namespace PhysHorizon.Syntax

inductive Expr where
  | var : String → Expr
  | rat : Int → Nat → Expr
  | add : Expr → Expr → Expr
  | sub : Expr → Expr → Expr
  | mul : Expr → Expr → Expr
  | div : Expr → Expr → Expr
  | neg : Expr → Expr
  | pow : Expr → Nat → Expr
  deriving Repr, DecidableEq

noncomputable def eval (env : String → ℝ) : Expr → ℝ
  | .var name => env name
  | .rat numerator denominator => (numerator : ℝ) / (denominator : ℝ)
  | .add left right => eval env left + eval env right
  | .sub left right => eval env left - eval env right
  | .mul left right => eval env left * eval env right
  | .div left right => eval env left / eval env right
  | .neg arg => -eval env arg
  | .pow arg exponent => eval env arg ^ exponent

def substitute (σ : String → Expr) : Expr → Expr
  | .var name => σ name
  | .rat n d => .rat n d
  | .add a b => .add (substitute σ a) (substitute σ b)
  | .sub a b => .sub (substitute σ a) (substitute σ b)
  | .mul a b => .mul (substitute σ a) (substitute σ b)
  | .div a b => .div (substitute σ a) (substitute σ b)
  | .neg a => .neg (substitute σ a)
  | .pow a n => .pow (substitute σ a) n

theorem substitute_semantics (σ : String → Expr) (env : String → ℝ) (a : Expr) :
    eval env (substitute σ a) = eval (fun n => eval env (σ n)) a := by
  induction a <;> simp_all [substitute, eval]

end PhysHorizon.Syntax
