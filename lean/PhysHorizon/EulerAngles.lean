module

public import PhysHorizon.RigidDynamics
public import PhysHorizon.Lagrangian

/-! The ZXZ convention is fixed by an actual proper rotation. Angular velocity
is derived from its derivative. The poles are explicitly singular; Euler
angles are not asserted to be a global chart on SO(3). -/

set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.EulerAngles
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies PhysHorizon.RigidDynamics Matrix Finset

def rotX (x : ℝ) : Mat 3 :=
  !![1,0,0;0,Real.cos x,-Real.sin x;0,Real.sin x,Real.cos x]

def rotXRate (x : ℝ) : Mat 3 :=
  !![0,0,0;0,-Real.sin x,-Real.cos x;0,Real.cos x,-Real.sin x]

theorem rotX_proper (x : ℝ) :
    (rotX x).transpose*rotX x=1 ∧ rotX x*(rotX x).transpose=1 ∧ (rotX x).det=1 := by
  have ht := Real.sin_sq_add_cos_sq x
  refine ⟨?_,?_,?_⟩
  · ext i j
    fin_cases i <;> fin_cases j <;>
      norm_num [rotX,Matrix.mul_apply,Fin.sum_univ_succ] <;> nlinarith
  · ext i j
    fin_cases i <;> fin_cases j <;>
      norm_num [rotX,Matrix.mul_apply,Fin.sum_univ_succ] <;> nlinarith
  · simp [rotX,Matrix.det_fin_three]
    nlinarith

def orientation (psi theta phi : ℝ) : Mat 3 :=
  spinBasis 1 psi*rotX theta*spinBasis 1 phi

theorem orientation_proper (psi theta phi : ℝ) :
    (orientation psi theta phi).transpose*orientation psi theta phi=1 ∧
    orientation psi theta phi*(orientation psi theta phi).transpose=1 ∧
    (orientation psi theta phi).det=1 := by
  have hx := rotX_proper theta
  constructor
  · simp only [orientation,Matrix.transpose_mul]
    calc
      _ = (spinBasis 1 phi).transpose*
          ((rotX theta).transpose*((spinBasis 1 psi).transpose*spinBasis 1 psi)*rotX theta)*
          spinBasis 1 phi := by noncomm_ring
      _ = 1 := by rw [spin_left]; simp [hx.1,spin_left]
  constructor
  · simp only [orientation,Matrix.transpose_mul]
    calc
      _ = spinBasis 1 psi*
          (rotX theta*(spinBasis 1 phi*(spinBasis 1 phi).transpose)*(rotX theta).transpose)*
          (spinBasis 1 psi).transpose := by noncomm_ring
      _ = 1 := by rw [spin_right]; simp [hx.2.1,spin_right]
  · simp [orientation,Matrix.det_mul,spin_det,hx.2.2]

def bodyOmega (theta phi dpsi dtheta dphi : ℝ) : Vec 3 :=
  ![dpsi*Real.sin theta*Real.sin phi+dtheta*Real.cos phi,
    dpsi*Real.sin theta*Real.cos phi-dtheta*Real.sin phi,
    dpsi*Real.cos theta+dphi]

def orientationRate (psi theta phi dpsi dtheta dphi : ℝ) : Mat 3 :=
  dpsi • (spinRate 1 psi*rotX theta*spinBasis 1 phi)+
    dtheta • (spinBasis 1 psi*rotXRate theta*spinBasis 1 phi)+
    dphi • (spinBasis 1 psi*rotX theta*spinRate 1 phi)

theorem orientation_derivative (q : Motion 3) (t : ℝ) (i j : Fin 3) :
    HasDerivAt (fun s => orientation (q.position s 0) (q.position s 1) (q.position s 2) i j)
      (orientationRate (q.position t 0) (q.position t 1) (q.position t 2)
        (q.velocity t 0) (q.velocity t 1) (q.velocity t 2) i j) t := by
  have dz (k : Fin 3) (a b : Fin 3) :
      HasDerivAt (fun s => spinBasis 1 (q.position s k) a b)
        (q.velocity t k*spinRate 1 (q.position t k) a b) t := by
    simpa only [Function.comp_def,smul_eq_mul,mul_comm] using
      (spin_derivative 1 (q.position t k) a b).comp t (q.position_derivative t k)
  have dx (a b : Fin 3) : HasDerivAt (fun s => rotX (q.position s 1) a b)
      (q.velocity t 1*rotXRate (q.position t 1) a b) t := by
    fin_cases a <;> fin_cases b <;>
      norm_num [rotX,rotXRate,Matrix.vecHead,Matrix.vecTail]
    all_goals solve | exact hasDerivAt_const t _ |
      (convert (q.position_derivative t 1).cos using 1 <;> first | rfl | ring) |
      (convert (q.position_derivative t 1).sin using 1 <;> first | rfl | ring) |
      (convert (q.position_derivative t 1).sin.neg using 1 <;> first | rfl | ring)
  have hd := HasDerivAt.sum (u := Finset.univ) (fun b _ =>
    (HasDerivAt.sum (u := Finset.univ) (fun a _ => (dz 0 i a).mul (dx a b))).mul (dz 2 b j))
  convert hd using 1
  · funext s
    simp [orientation,Matrix.mul_apply,Finset.sum_apply]
  · simp [orientationRate,Matrix.mul_apply,Fin.sum_univ_succ]
    ring

theorem angular_velocity (psi theta phi dpsi dtheta dphi : ℝ) (x : Vec 3) :
    orientationRate psi theta phi dpsi dtheta dphi*ᵥx=
      orientation psi theta phi*ᵥcross (bodyOmega theta phi dpsi dtheta dphi) x := by
  have ht := Real.sin_sq_add_cos_sq theta
  have hp := Real.sin_sq_add_cos_sq phi
  ext i
  fin_cases i <;>
    simp [orientationRate,orientation,bodyOmega,rotX,rotXRate,spinBasis,spinRate,
      cross,Matrix.mul_apply,mulVec,dotProduct,Fin.sum_univ_succ]
  all_goals
    ring_nf
    simp only [show Real.cos phi^2=1-Real.sin phi^2 by nlinarith,
      show Real.cos theta^2=1-Real.sin theta^2 by nlinarith]
    ring

theorem omega_square (theta phi dpsi dtheta dphi : ℝ) :
    squared (bodyOmega theta phi dpsi dtheta dphi)=
      dtheta^2+dpsi^2*(Real.sin theta)^2+(dphi+dpsi*Real.cos theta)^2 := by
  have hp := Real.sin_sq_add_cos_sq phi
  simp [squared,bodyOmega,dotProduct,Fin.sum_univ_succ]
  ring_nf
  rw [show Real.cos phi^2=1-Real.sin phi^2 by nlinarith]
  ring

def angleJacobian (theta phi : ℝ) : Mat 3 :=
  !![Real.sin theta*Real.sin phi,Real.cos phi,0;
     Real.sin theta*Real.cos phi,-Real.sin phi,0;
     Real.cos theta,0,1]

theorem velocity_jacobian (theta phi : ℝ) (v : Vec 3) :
    angleJacobian theta phi*ᵥv=bodyOmega theta phi (v 0) (v 1) (v 2) := by
  ext i
  fin_cases i <;> simp [angleJacobian,bodyOmega,mulVec,dotProduct,Fin.sum_univ_succ] <;> ring

theorem chart_determinant (theta phi : ℝ) :
    (angleJacobian theta phi).det= -Real.sin theta := by
  have hp := Real.sin_sq_add_cos_sq phi
  simp [angleJacobian,Matrix.det_fin_three]
  linear_combination -Real.sin theta*hp

theorem chart_regular (theta phi : ℝ) :
    (angleJacobian theta phi).det ≠ 0 ↔ Real.sin theta ≠ 0 := by
  rw [chart_determinant,neg_ne_zero]

end
end PhysHorizon.EulerAngles
