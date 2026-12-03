module

public import PhysHorizon.FreeFall
public import PhysHorizon.Syntax

@[expose] public section

namespace PhysHorizon.Bridge

open Syntax FreeFall

noncomputable def env (H R g z v : ℝ) (name : String) : ℝ :=
  if name = "H" then H else if name = "R" then R else if name = "g0" then g else
  if name = "mu" then g * R ^ 2 else if name = "z" then z else if name = "v" then v else 0

def inverseRhs : Expr := .neg (.div (.var "mu") (.pow (.add (.var "R") (.var "z")) 2))
def constantRhs : Expr := .neg (.var "g0")
def deltaRhs : Expr := .mul (.var "g0")
  (.sub (.rat 1 1) (.pow (.div (.var "R") (.add (.var "R") (.var "H"))) 2))
def muRhs : Expr := .mul (.var "g0") (.pow (.var "R") 2)

theorem inverse_rhs_semantics (H R g z v : ℝ) :
    eval (env H R g z v) inverseRhs = -gravity R g z := by
  simp [inverseRhs, eval, env, gravity, div_pow]
  ring

theorem constant_rhs_semantics (H R g z v : ℝ) :
    eval (env H R g z v) constantRhs = -g := by
  simp [constantRhs, eval, env]

theorem delta_rhs_semantics (H R g z v : ℝ) :
    eval (env H R g z v) deltaRhs = deltaGravity H R g := by
  simp [deltaRhs, eval, env, deltaGravity]

theorem mu_rhs_semantics (H R g z v : ℝ) :
    eval (env H R g z v) muRhs = g * R ^ 2 := by
  simp [muRhs, eval, env]

end PhysHorizon.Bridge
