module

public import PhysHorizon.Nonholonomic
public import PhysHorizon.Oscillations

/-! Global rolling-disk trajectories in (x,y,heading,spin) coordinates.
Position-dependent nonholonomic constraints, their rank, ideal reactions,
and d'Alembert dynamics are checked using the existing mechanics objects. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.RollingDisk
noncomputable section
open PhysHorizon.Newton PhysHorizon.Lagrangian PhysHorizon.Nonholonomic Matrix

def constraint (R : ℝ) : Constraint 4 2 where
  coefficients _ q := !![1,0,0,-R*Real.cos (q 2);0,1,0,-R*Real.sin (q 2)]
  offset _ _ := 0

def massMatrix (m J K : ℝ) : Matrix (Fin 4) (Fin 4) ℝ := Matrix.diagonal ![m,m,J,K]
def lagrangian (m J K : ℝ) := PhysHorizon.Oscillations.quadraticJet (massMatrix m J K) 0 (by simp [massMatrix]) (by simp)

def motion (R nu omega theta x0 y0 phi : ℝ) : Motion 4 where
  position t := ![x0+R*nu/omega*(Real.sin (theta+omega*t)-Real.sin theta),
    y0-R*nu/omega*(Real.cos (theta+omega*t)-Real.cos theta),theta+omega*t,phi+nu*t]
  velocity t := ![R*nu/omega*(Real.cos (theta+omega*t)*omega),
    R*nu/omega*(Real.sin (theta+omega*t)*omega),omega,nu]
  acceleration t := ![-R*nu/omega*(Real.sin (theta+omega*t)*omega^2),
    R*nu/omega*(Real.cos (theta+omega*t)*omega^2),0,0]
  position_derivative t i := by
    have ht : HasDerivAt (fun s : ℝ => theta+omega*s) omega t := by
      simpa only [id_eq,mul_one,mul_comm] using ((hasDerivAt_id t).const_mul omega).const_add theta
    fin_cases i
    · convert ((ht.sin.sub_const (Real.sin theta)).const_mul (R*nu/omega)).const_add x0 using 1 <;> simp
    · convert ((ht.cos.sub_const (Real.cos theta)).const_mul (R*nu/omega)).const_sub y0 using 1 <;> simp <;> ring
    · exact ht
    · convert ((hasDerivAt_id t).const_mul nu).const_add phi using 1 <;> simp
  velocity_derivative t i := by
    have ht : HasDerivAt (fun s : ℝ => theta+omega*s) omega t := by
      simpa only [id_eq,mul_one,mul_comm] using ((hasDerivAt_id t).const_mul omega).const_add theta
    fin_cases i
    · convert (ht.cos.mul_const omega).const_mul (R*nu/omega) using 1 <;> simp <;> ring
    · convert (ht.sin.mul_const omega).const_mul (R*nu/omega) using 1 <;> dsimp <;> ring
    · exact hasDerivAt_const t omega
    · exact hasDerivAt_const t nu

def reactions (m R nu omega theta t : ℝ) : Vec 2 :=
  ![-m*R*nu*omega*Real.sin (theta+omega*t),m*R*nu*omega*Real.cos (theta+omega*t)]

theorem global_rank (R t : ℝ) (x : Vec 4) :
    Function.Injective (fun v : Vec 2 => Matrix.vecMul v ((constraint R).coefficients t x)) := by
  intro u v he
  ext i
  fin_cases i
  · have h := congrFun he 0
    simpa [constraint,Matrix.vecMul,dotProduct,Fin.sum_univ_succ] using h
  · have h := congrFun he 1
    simpa [constraint,Matrix.vecMul,dotProduct,Fin.sum_univ_succ] using h

theorem admissible (R nu omega theta x0 y0 phi : ℝ) (hw : omega≠0) :
    (constraint R).Admissible (motion R nu omega theta x0 y0 phi) Set.univ := by
  intro t _
  ext i
  fin_cases i <;> simp [constraint,motion,mulVec,dotProduct,Fin.sum_univ_succ] <;>
    field_simp [hw] <;> ring

theorem global_dalembert (m J K R nu omega theta x0 y0 phi : ℝ) (hw : omega≠0) :
    DalembertOn (lagrangian m J K) (constraint R) (motion R nu omega theta x0 y0 phi)
      (reactions m R nu omega theta) Set.univ := by
  refine ⟨admissible R nu omega theta x0 y0 phi hw,?_⟩
  intro t _ i
  let q := motion R nu omega theta x0 y0 phi
  have hv := q.velocity_derivative t i
  convert hv.const_mul ((![m,m,J,K]:Vec 4) i) using 1
  · funext s
    fin_cases i <;> simp [q,p,lagrangian,PhysHorizon.Oscillations.quadraticJet,massMatrix,state,mulVec,dotProduct,Fin.sum_univ_succ]
  · fin_cases i <;> simp [q,motion,lagrangian,PhysHorizon.Oscillations.quadraticJet,Constraint.reaction,constraint,reactions,
      mulVec,dotProduct,Fin.sum_univ_succ] <;> field_simp [hw] <;> ring

theorem reaction_no_work (m R nu omega theta x0 y0 phi t : ℝ) (hw : omega≠0) :
    (constraint R).reaction t ((motion R nu omega theta x0 y0 phi).position t)
      (reactions m R nu omega theta t) ⬝ᵥ (motion R nu omega theta x0 y0 phi).velocity t=0 := by
  simpa [constraint] using Nonholonomic.reaction_power (constraint R)
    (motion R nu omega theta x0 y0 phi) Set.univ (admissible _ _ _ _ _ _ _ hw)
    (reactions m R nu omega theta) t (Set.mem_univ t)

/-- Zero yaw is straight rolling; it does not divide by a vanishing rate. -/
def straightMotion (R nu theta x0 y0 phi : ℝ) : Motion 4 :=
  constantForce 1 ![x0,y0,theta,phi] ![R*nu*Real.cos theta,R*nu*Real.sin theta,0,nu] 0

theorem straight_admissible (R nu theta x0 y0 phi : ℝ) :
    (constraint R).Admissible (straightMotion R nu theta x0 y0 phi) Set.univ := by
  intro t _
  ext i
  fin_cases i <;> simp [constraint,straightMotion,constantForce,mulVec,dotProduct,Fin.sum_univ_succ]
  all_goals ring

theorem straight_dalembert (m J K R nu theta x0 y0 phi : ℝ) :
    DalembertOn (lagrangian m J K) (constraint R) (straightMotion R nu theta x0 y0 phi)
      (fun _ => 0) Set.univ := by
  refine ⟨straight_admissible R nu theta x0 y0 phi,?_⟩
  intro t _ i
  have hv := (straightMotion R nu theta x0 y0 phi).velocity_derivative t i
  convert hv.const_mul ((![m,m,J,K]:Vec 4) i) using 1
  · funext s
    fin_cases i <;> simp [p,lagrangian,PhysHorizon.Oscillations.quadraticJet,massMatrix,
      state,straightMotion,constantForce,mulVec,dotProduct,Fin.sum_univ_succ]
  · fin_cases i <;> simp [straightMotion,constantForce,Constraint.reaction,lagrangian,PhysHorizon.Oscillations.quadraticJet]

end
end PhysHorizon.RollingDisk
