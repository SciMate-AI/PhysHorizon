import PhysHorizon.Bodies
import PhysHorizon.Audit

/-! Source entities, symbolic parameters and explicit coordinate representation.
No impact law, future velocity or solved trajectory is defined here.
Dynamics are explicitly selected in Model.lean. -/

set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000

namespace ContestCollision
noncomputable section
open Matrix Finset PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies

abbrev Plane := Vec 2

inductive Ball where
  | A | B | C | D
  deriving DecidableEq

open Ball

structure Parameters where
  mass : ℝ
  length : ℝ
  speed : ℝ
  mass_positive : 0 < mass
  length_positive : 0 < length
  speed_positive : 0 < speed

def rootThree : ℝ := Real.sqrt 3
def xAxis : Plane := ![1, 0]
def yAxis : Plane := ![0, 1]
def bcDirection : Plane := ![1 / 2, rootThree / 2]

def initialPosition (p : Parameters) : Ball → Plane
  | A => ![-p.length, 0]
  | B => 0
  | C => p.length • bcDirection
  | D => 0

def incomingVelocity (p : Parameters) : Ball → Plane
  | D => ![0, -p.speed]
  | _ => 0

def Geometry (p : Parameters) : Prop :=
  squared (initialPosition p B - initialPosition p A) = p.length ^ 2 ∧
  squared (initialPosition p C - initialPosition p B) = p.length ^ 2 ∧
  bcDirection = ![Real.cos (Real.pi / 3), Real.sin (Real.pi / 3)]


end
end ContestCollision
