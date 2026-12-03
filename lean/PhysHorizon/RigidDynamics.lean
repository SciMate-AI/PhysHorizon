module

public import PhysHorizon.Bodies
public import PhysHorizon.Oscillations

/-! Body-frame angular dynamics tied to a moving orthogonal frame.
Euler's equation is derived from angular momentum balance in the base frame.
The diagonal-axis component equations, power, and free invariants use actual
derivatives of angular velocity; prescribed spin alone is never a solution. -/

@[expose] public section
namespace PhysHorizon.RigidDynamics
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies Matrix Finset

/-- The spectral theorem gives an O(3) eigenbasis. A diagonal sign correction
turns it into an actual SO(3) principal frame while preserving each eigenvalue. -/
theorem oriented_principal_axes (I : Mat 3) (symmetric : I.transpose=I) :
    ∃ (Q : Mat 3) (moments : Vec 3), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧
      Q.det=1 ∧ I*Q=Q*Matrix.diagonal moments := by
  obtain ⟨P,mu,hleft,hright,heigen⟩ := PhysHorizon.Oscillations.principal_axes I symmetric
  have hs : P.det*P.det=1 := by
    have hh := congrArg Matrix.det hleft
    simpa only [Matrix.det_mul,Matrix.det_transpose,Matrix.det_one] using hh
  let D : Mat 3 := Matrix.diagonal ![P.det,1,1]
  have hDt : D.transpose=D := Matrix.diagonal_transpose _
  have hDD : D*D=1 := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [D,Matrix.mul_apply,Fin.sum_univ_succ,hs]
  have hdet : D.det=P.det := by simp [D,Matrix.det_diagonal,Fin.prod_univ_succ]
  have commute : Matrix.diagonal mu*D=D*Matrix.diagonal mu := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [D,Matrix.mul_apply,Fin.sum_univ_succ,mul_comm]
  refine ⟨P*D,mu,?_,?_,?_,?_⟩
  · rw [Matrix.transpose_mul,hDt,← Matrix.mul_assoc,
      Matrix.mul_assoc D P.transpose P,hleft,Matrix.mul_one,hDD]
  · rw [Matrix.transpose_mul,hDt,Matrix.mul_assoc P D (D*P.transpose),
      ← Matrix.mul_assoc D D P.transpose,hDD,Matrix.one_mul,hright]
  · rw [Matrix.det_mul,hdet,hs]
  · rw [← Matrix.mul_assoc,heigen,Matrix.mul_assoc,commute,← Matrix.mul_assoc]

theorem positive_oriented_principal_axes (I : Mat 3) (positive : I.PosDef) :
    ∃ (Q : Mat 3) (moments : Vec 3), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧
      Q.det=1 ∧ I*Q=Q*Matrix.diagonal moments ∧ (∀ i, 0<moments i) := by
  have symmetric : I.transpose=I := by simpa [Matrix.IsHermitian] using positive.isHermitian
  obtain ⟨Q,mu,hleft,hright,hd,he⟩ := oriented_principal_axes I symmetric
  refine ⟨Q,mu,hleft,hright,hd,he,?_⟩
  intro i
  let e : Vec 3 := fun j => Q j i
  have hn : e ≠ 0 := by
    intro hz
    have hh := congrFun (congrFun hleft i) i
    have hcol (j : Fin 3) : Q j i=0 := congrFun hz j
    simp [Matrix.mul_apply,hcol] at hh
  have eigen : I*ᵥe=mu i • e := by
    ext j
    have hh := congrFun (congrFun he j) i
    rw [Matrix.mul_diagonal] at hh
    simpa [e,Matrix.mul_apply,mulVec,dotProduct,mul_comm] using hh
  have hp := positive.dotProduct_mulVec_pos hn
  rw [eigen,dotProduct_smul,smul_eq_mul] at hp
  have hs : e ⬝ᵥe=1 := by
    simpa [e,Matrix.mul_apply,dotProduct] using congrFun (congrFun hleft i) i
  simpa [hs] using hp

theorem cross_self_dot (u v : Vec 3) : u ⬝ᵥ cross u v=0 := by
  simp [cross,dotProduct,Fin.sum_univ_succ]
  ring

theorem cross_right_dot (u v : Vec 3) : v ⬝ᵥ cross u v=0 := by
  simp [cross,dotProduct,Fin.sum_univ_succ]
  ring

structure Spin where
  omega : ℝ → Vec 3
  alpha : ℝ → Vec 3
  derivative : ∀ t i, HasDerivAt (fun s => omega s i) (alpha t i) t

def angularMomentum (I : Mat 3) (w : Spin) (t : ℝ) := I*ᵥw.omega t
def rotationalEnergy (I : Mat 3) (w : Spin) (t : ℝ) := (w.omega t ⬝ᵥ angularMomentum I w t)/2
def EulerLaw (I : Mat 3) (w : Spin) (torque : ℝ → Vec 3) : Prop :=
  ∀ t, I*ᵥw.alpha t+cross (w.omega t) (angularMomentum I w t)=torque t

/-- The determinant in the cross-product transformation cannot be discarded
for an arbitrary orthogonal principal basis. -/
theorem cross_cofactor (Q : Mat 3) (u v : Vec 3) :
    Q.transpose*ᵥcross (Q*ᵥu) (Q*ᵥv)=Q.det • cross u v := by
  ext i
  fin_cases i <;>
    simp [cross,mulVec,dotProduct,Fin.sum_univ_succ,Matrix.det_fin_three]
  all_goals ring

theorem rotation_cross (Q : Mat 3) (right : Q*Q.transpose=1) (orientation : Q.det=1)
    (u v : Vec 3) : cross (Q*ᵥu) (Q*ᵥv)=Q*ᵥcross u v := by
  have he := congrArg Q.mulVec (cross_cofactor Q u v)
  simpa only [mulVec_mulVec,right,one_mulVec,orientation,one_smul] using he

def rotateSpin (Q : Mat 3) (w : Spin) : Spin where
  omega t := Q*ᵥw.omega t
  alpha t := Q*ᵥw.alpha t
  derivative t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (w.derivative t j).const_mul (Q i j)) using 1
    · funext s
      simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl

theorem euler_rotation_equivalence (Q I J : Mat 3)
    (left : Q.transpose*Q=1) (right : Q*Q.transpose=1) (orientation : Q.det=1)
    (inertia : I*Q=Q*J) (w : Spin) (torque : ℝ → Vec 3) :
    EulerLaw I (rotateSpin Q w) (fun t => Q*ᵥtorque t) ↔ EulerLaw J w torque := by
  have hi (x : Vec 3) : I*ᵥ(Q*ᵥx)=Q*ᵥ(J*ᵥx) := by
    simpa only [mulVec_mulVec] using congrArg (fun A : Mat 3 => A*ᵥx) inertia
  have equation (t : ℝ) :
      I*ᵥ(rotateSpin Q w).alpha t+
          cross ((rotateSpin Q w).omega t) (angularMomentum I (rotateSpin Q w) t)=
        Q*ᵥ(J*ᵥw.alpha t+cross (w.omega t) (angularMomentum J w t)) := by
    simp only [rotateSpin,angularMomentum,hi,rotation_cross Q right orientation,mulVec_add]
  constructor
  · intro law t
    have hh := congrArg Q.transpose.mulVec (law t)
    rw [equation] at hh
    simpa only [mulVec_mulVec,left,one_mulVec] using hh
  · intro law t
    rw [equation,law t]

/-- A symmetric inertia has a proper principal frame in which the actual
Euler motion law, including its torque, is equivalent to the diagonal law. -/
theorem principal_euler_equivalence (I : Mat 3) (symmetric : I.transpose=I) :
    ∃ (Q : Mat 3) (moments : Vec 3), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧ Q.det=1 ∧
      I*Q=Q*Matrix.diagonal moments ∧ ∀ (w : Spin) (torque : ℝ → Vec 3),
      EulerLaw I (rotateSpin Q w) (fun t => Q*ᵥtorque t) ↔
        EulerLaw (Matrix.diagonal moments) w torque := by
  obtain ⟨Q,mu,hl,hr,hd,he⟩ := oriented_principal_axes I symmetric
  exact ⟨Q,mu,hl,hr,hd,he,fun w torque => euler_rotation_equivalence Q I _ hl hr hd he w torque⟩

theorem momentum_derivative (I : Mat 3) (w : Spin) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => angularMomentum I w s i) ((I*ᵥw.alpha t) i) t := by
  convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (w.derivative t j).const_mul (I i j)) using 1
  · funext s
    simp [angularMomentum,mulVec,dotProduct,Finset.sum_apply]
  · rfl

theorem base_momentum_derivative (f : Frame 3) (w : Spin) (I : Mat 3)
    (kinematics : ∀ t x, f.rate t*ᵥx=f.basis t*ᵥcross (w.omega t) x)
    (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => (f.basis s*ᵥangularMomentum I w s) i)
      ((f.basis t*ᵥ(I*ᵥw.alpha t+cross (w.omega t) (angularMomentum I w t))) i) t := by
  have hh := HasDerivAt.sum (u := Finset.univ) (fun j _ =>
    (f.basis_derivative t i j).mul (momentum_derivative I w t j))
  convert hh using 1
  · funext s
    simp [mulVec,dotProduct,Finset.sum_apply]
  · simp only [Finset.sum_add_distrib]
    change (f.basis t*ᵥ(I*ᵥw.alpha t+cross (w.omega t) (angularMomentum I w t))) i=
      (f.rate t*ᵥangularMomentum I w t) i+(f.basis t*ᵥ(I*ᵥw.alpha t)) i
    rw [kinematics,mulVec_add]
    simp only [Pi.add_apply]
    ring

theorem euler_iff_base_balance (f : Frame 3) (w : Spin) (I : Mat 3)
    (torque : ℝ → Vec 3)
    (kinematics : ∀ t x, f.rate t*ᵥx=f.basis t*ᵥcross (w.omega t) x) :
    EulerLaw I w torque ↔ ∀ t i,
      HasDerivAt (fun s => (f.basis s*ᵥangularMomentum I w s) i)
        ((f.basis t*ᵥtorque t) i) t := by
  constructor
  · intro h t i
    simpa [h t] using base_momentum_derivative f w I kinematics t i
  · intro h t
    have he : f.basis t*ᵥ(I*ᵥw.alpha t+cross (w.omega t) (angularMomentum I w t))=
        f.basis t*ᵥtorque t := by
      ext i
      exact (base_momentum_derivative f w I kinematics t i).unique (h t i)
    have hi := congrArg (fun x => (f.basis t).transpose*ᵥx) he
    simpa only [mulVec_mulVec,f.left_orthogonal,one_mulVec] using hi

theorem diagonal_components (I1 I2 I3 : ℝ) (w : Spin) (torque : ℝ → Vec 3) :
    EulerLaw (Matrix.diagonal ![I1,I2,I3]) w torque ↔
    ∀ t, I1*w.alpha t 0+(I3-I2)*w.omega t 1*w.omega t 2=torque t 0 ∧
      I2*w.alpha t 1+(I1-I3)*w.omega t 2*w.omega t 0=torque t 1 ∧
      I3*w.alpha t 2+(I2-I1)*w.omega t 0*w.omega t 1=torque t 2 := by
  simp only [EulerLaw,angularMomentum]
  constructor
  · intro h t
    have h0 := congrFun (h t) 0
    have h1 := congrFun (h t) 1
    have h2 := congrFun (h t) 2
    simp [cross,mulVec,diagonal,dotProduct] at h0 h1 h2
    exact ⟨by nlinarith,by nlinarith,by nlinarith⟩
  · intro h t
    have ht := h t
    ext i
    fin_cases i <;> simp [cross,mulVec,diagonal,dotProduct] <;> nlinarith [ht.1,ht.2.1,ht.2.2]

theorem energy_derivative (I : Mat 3) (symmetric : I.transpose=I)
    (w : Spin) (torque : ℝ → Vec 3) (law : EulerLaw I w torque) (t : ℝ) :
    HasDerivAt (rotationalEnergy I w) (w.omega t ⬝ᵥ torque t) t := by
  have hh := (HasDerivAt.sum (u := Finset.univ) (fun i _ =>
    (w.derivative t i).mul (momentum_derivative I w t i))).div_const 2
  convert hh using 1
  · funext s
    simp [rotationalEnergy,dotProduct,Finset.sum_apply]
  · simp only [Finset.sum_add_distrib]
    change w.omega t ⬝ᵥ torque t=(w.alpha t ⬝ᵥ (I*ᵥw.omega t)+w.omega t ⬝ᵥ (I*ᵥw.alpha t))/2
    have hs : w.alpha t ⬝ᵥ (I*ᵥw.omega t)=w.omega t ⬝ᵥ (I*ᵥw.alpha t) := by
      rw [dotProduct_mulVec,← mulVec_transpose,symmetric,dotProduct_comm]
    rw [hs,← law t,dotProduct_add,cross_self_dot]
    ring

theorem momentum_square_derivative (I : Mat 3) (w : Spin) (torque : ℝ → Vec 3)
    (law : EulerLaw I w torque) (t : ℝ) :
    HasDerivAt (fun s => squared (angularMomentum I w s))
      (2*(angularMomentum I w t ⬝ᵥ torque t)) t := by
  have hh := HasDerivAt.sum (u := Finset.univ) (fun i _ => (momentum_derivative I w t i).pow 2)
  convert hh using 1
  · funext s
    simp [squared,dotProduct,Finset.sum_apply,pow_two]
  · have hl : I*ᵥw.alpha t=torque t-cross (w.omega t) (angularMomentum I w t) := by
      ext i
      have hi := congrFun (law t) i
      simp only [Pi.add_apply,Pi.sub_apply] at *
      linarith
    simp only [Nat.cast_ofNat,Nat.reduceSub,pow_one]
    simp_rw [mul_assoc]
    rw [← Finset.mul_sum]
    change 2*(angularMomentum I w t ⬝ᵥ torque t)=2*(angularMomentum I w t ⬝ᵥ (I*ᵥw.alpha t))
    rw [hl,dotProduct_sub,cross_right_dot,sub_zero]

theorem free_energy (I : Mat 3) (symmetric : I.transpose=I) (w : Spin)
    (law : EulerLaw I w (fun _ => 0)) (a b : ℝ) :
    ∀ t ∈ Set.Icc a b, rotationalEnergy I w t=rotationalEnergy I w a := by
  apply constant_of_has_deriv_right_zero
  · intro t _
    exact (energy_derivative I symmetric w _ law t).continuousAt.continuousWithinAt
  · intro t _
    simpa using (energy_derivative I symmetric w _ law t).hasDerivWithinAt (s := Set.Ici t)

theorem free_momentum_norm (I : Mat 3) (w : Spin)
    (law : EulerLaw I w (fun _ => 0)) (a b : ℝ) :
    ∀ t ∈ Set.Icc a b, squared (angularMomentum I w t)=squared (angularMomentum I w a) := by
  apply constant_of_has_deriv_right_zero
  · intro t _
    exact (momentum_square_derivative I w _ law t).continuousAt.continuousWithinAt
  · intro t _
    simpa using (momentum_square_derivative I w _ law t).hasDerivWithinAt (s := Set.Ici t)

end
end PhysHorizon.RigidDynamics
