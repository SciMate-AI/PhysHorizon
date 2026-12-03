module

public import PhysHorizon.RigidDynamics
public import Mathlib.Analysis.SpecialFunctions.ExpDeriv
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.RigidStability
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies PhysHorizon.RigidDynamics Matrix Finset

def principalSpin (axis : Fin 3) (speed : ℝ) : Spin where
  omega _ := Pi.single axis speed
  alpha _ := 0
  derivative t i := hasDerivAt_const t _

theorem principal_equilibrium (moments : Vec 3) (axis : Fin 3) (speed : ℝ) :
    EulerLaw (Matrix.diagonal moments) (principalSpin axis speed) (fun _ => 0) := by
  intro t
  ext i
  fin_cases axis <;> fin_cases i <;>
    simp [principalSpin,cross,angularMomentum,mulVec,diagonal,dotProduct,Pi.single_apply]

def lowerDefect (I1 I2 I3 : ℝ) (w : Spin) (t : ℝ) :=
  squared (angularMomentum (Matrix.diagonal ![I1,I2,I3]) w t)-
    2*I1*PhysHorizon.RigidDynamics.rotationalEnergy (Matrix.diagonal ![I1,I2,I3]) w t

def upperDefect (I1 I2 I3 : ℝ) (w : Spin) (t : ℝ) :=
  2*I3*PhysHorizon.RigidDynamics.rotationalEnergy (Matrix.diagonal ![I1,I2,I3]) w t-
    squared (angularMomentum (Matrix.diagonal ![I1,I2,I3]) w t)

theorem lower_identity (I1 I2 I3 : ℝ) (w : Spin) (t : ℝ) :
    lowerDefect I1 I2 I3 w t=
      I2*(I2-I1)*(w.omega t 1)^2+I3*(I3-I1)*(w.omega t 2)^2 := by
  simp [lowerDefect,PhysHorizon.RigidDynamics.rotationalEnergy,angularMomentum,squared,mulVec,diagonal,dotProduct,Fin.sum_univ_succ]
  ring

theorem upper_identity (I1 I2 I3 : ℝ) (w : Spin) (t : ℝ) :
    upperDefect I1 I2 I3 w t=
      I1*(I3-I1)*(w.omega t 0)^2+I2*(I3-I2)*(w.omega t 1)^2 := by
  simp [upperDefect,PhysHorizon.RigidDynamics.rotationalEnergy,angularMomentum,squared,mulVec,diagonal,dotProduct,Fin.sum_univ_succ]
  ring

theorem defect_conservation (I1 I2 I3 : ℝ) (w : Spin)
    (law : EulerLaw (Matrix.diagonal ![I1,I2,I3]) w (fun _ => 0)) (a b : ℝ) :
    ∀ t ∈ Set.Icc a b, lowerDefect I1 I2 I3 w t=lowerDefect I1 I2 I3 w a ∧
      upperDefect I1 I2 I3 w t=upperDefect I1 I2 I3 w a := by
  have he := free_energy (Matrix.diagonal ![I1,I2,I3]) (Matrix.diagonal_transpose _) w law a b
  have hh := free_momentum_norm _ w law a b
  intro t ht
  simp [lowerDefect,upperDefect,he t ht,hh t ht]

/-- A quantitative nonlinear bound, uniform for every actual free Euler
solution. It controls distance to the smallest-inertia axis. -/
theorem lower_axis_bound (I1 I2 I3 : ℝ) (positive : 0<I1)
    (order12 : I1<I2) (order23 : I2<I3) (w : Spin)
    (law : EulerLaw (Matrix.diagonal ![I1,I2,I3]) w (fun _ => 0)) (a b : ℝ) :
    ∀ t ∈ Set.Icc a b,
      (I2*(I2-I1))*((w.omega t 1)^2+(w.omega t 2)^2)≤lowerDefect I1 I2 I3 w a := by
  intro t ht
  have hc := (defect_conservation I1 I2 I3 w law a b t ht).1
  rw [lower_identity] at hc
  have hdiff : 0≤I3*(I3-I1)-I2*(I2-I1) := by nlinarith
  nlinarith [mul_nonneg hdiff (sq_nonneg (w.omega t 2))]

/-- The analogous exact bound for the largest-inertia axis. -/
theorem upper_axis_bound (I1 I2 I3 : ℝ) (positive : 0<I1)
    (order12 : I1<I2) (order23 : I2<I3) (w : Spin)
    (law : EulerLaw (Matrix.diagonal ![I1,I2,I3]) w (fun _ => 0)) (a b : ℝ) :
    ∀ t ∈ Set.Icc a b,
      min (I1*(I3-I1)) (I2*(I3-I2))*((w.omega t 0)^2+(w.omega t 1)^2)≤
        upperDefect I1 I2 I3 w a := by
  intro t ht
  have hc := (defect_conservation I1 I2 I3 w law a b t ht).2
  rw [upper_identity] at hc
  have h1 := mul_le_mul_of_nonneg_right (min_le_left (I1*(I3-I1)) (I2*(I3-I2))) (sq_nonneg (w.omega t 0))
  have h2 := mul_le_mul_of_nonneg_right (min_le_right (I1*(I3-I1)) (I2*(I3-I2))) (sq_nonneg (w.omega t 1))
  nlinarith

theorem lower_axis_budget (I1 I2 I3 eps : ℝ) (positive : 0<I1)
    (order12 : I1<I2) (order23 : I2<I3) (w : Spin)
    (law : EulerLaw (Matrix.diagonal ![I1,I2,I3]) w (fun _ => 0)) (a b : ℝ)
    (initial : lowerDefect I1 I2 I3 w a≤I2*(I2-I1)*eps^2) :
    ∀ t ∈ Set.Icc a b, (w.omega t 1)^2+(w.omega t 2)^2≤eps^2 := by
  intro t ht
  have hb := lower_axis_bound I1 I2 I3 positive order12 order23 w law a b t ht
  have hp : 0<I2*(I2-I1) := mul_pos (by linarith) (by linarith)
  exact (mul_le_mul_iff_right₀ hp).mp (hb.trans initial)

/-- Actual first-order Euler vector field in a diagonal body frame. -/
def vectorField (I1 I2 I3 : ℝ) (x : Vec 3) : Vec 3 :=
  ![(I2-I3)/I1*x 1*x 2,(I3-I1)/I2*x 2*x 0,(I1-I2)/I3*x 0*x 1]

theorem middle_linearization (I1 I2 I3 speed : ℝ) (d : Vec 3) :
    HasDerivAt (fun e : ℝ => vectorField I1 I2 I3 ((![0,speed,0]:Vec 3)+e • d))
      (![(I2-I3)/I1*speed*d 2,0,(I1-I2)/I3*speed*d 0]:Vec 3) 0 := by
  have h0 : HasDerivAt (fun e : ℝ => (0:ℝ)+e*d 0) (d 0) 0 := by simpa using (hasDerivAt_id (0:ℝ)).mul_const (d 0)
  have h1 : HasDerivAt (fun e : ℝ => speed+e*d 1) (d 1) 0 := by simpa using ((hasDerivAt_id (0:ℝ)).mul_const (d 1)).const_add speed
  have h2 : HasDerivAt (fun e : ℝ => (0:ℝ)+e*d 2) (d 2) 0 := by simpa using (hasDerivAt_id (0:ℝ)).mul_const (d 2)
  apply hasDerivAt_pi.mpr
  intro i
  fin_cases i
  · convert (h1.mul h2).const_mul ((I2-I3)/I1) using 1
    · funext e; simp [vectorField]; ring
    · simp; ring
  · convert (h2.mul h0).const_mul ((I3-I1)/I2) using 1
    · funext e; simp [vectorField]; ring
    · simp
  · convert (h0.mul h1).const_mul ((I1-I2)/I3) using 1
    · funext e; simp [vectorField]; ring
    · simp; ring

/-- Positive squared growth rate of the actual middle-axis linearization.
This statement is linear instability, not a nonlinear instability theorem. -/
theorem middle_growth_positive (I1 I2 I3 speed : ℝ) (positive : 0<I1)
    (order12 : I1<I2) (order23 : I2<I3) (nonzero : speed ≠ 0) :
    0<((I2-I3)/I1*speed)*((I1-I2)/I3*speed) := by
  have he : ((I2-I3)/I1*speed)*((I1-I2)/I3*speed)=
      ((I3-I2)*(I2-I1)/(I1*I3))*speed^2 := by ring
  rw [he]
  exact mul_pos (div_pos (mul_pos (by linarith) (by linarith)) (mul_pos positive (by linarith))) (sq_pos_of_ne_zero nonzero)


/-- An actual exponential solution of the transverse linear system, with
positive growth supplied by its own checked rate relation. -/
def linearMode (A rate : ℝ) (t : ℝ) : Vec 2 :=
  ![A*Real.exp (rate*t),rate*Real.exp (rate*t)]

theorem linear_mode_derivative (A B rate : ℝ) (relation : rate^2=A*B) (t : ℝ) :
    HasDerivAt (linearMode A rate)
      (![(A*(linearMode A rate t) 1),(B*(linearMode A rate t) 0)]:Vec 2) t := by
  apply hasDerivAt_pi.mpr
  intro i
  fin_cases i
  · convert (((hasDerivAt_id t).const_mul rate).exp.const_mul A) using 1
    · rfl
    · dsimp [linearMode]; ring
  · convert (((hasDerivAt_id t).const_mul rate).exp.const_mul rate) using 1
    · rfl
    · simp [linearMode]
      linear_combination -Real.exp (rate*t)*relation

end
end PhysHorizon.RigidStability
