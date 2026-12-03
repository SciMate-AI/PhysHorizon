module

public import PhysHorizon.Coordinates
public import Mathlib.Analysis.Calculus.VectorField

/-! Linear-affine velocity constraints and Lagrange--d'Alembert dynamics.
Admissible velocities, virtual displacements and reaction covectors are
separate objects. This law does not replace them by a constrained action
principle: that would give vakonomic dynamics instead. -/

@[expose] public section
namespace PhysHorizon.Nonholonomic
noncomputable section
open PhysHorizon.Newton PhysHorizon.Lagrangian PhysHorizon.Analytical Matrix Finset

structure Constraint (n r : ℕ) where
  coefficients : ℝ → Vec n → Matrix (Fin r) (Fin n) ℝ
  offset : ℝ → Vec n → Vec r

def Constraint.Admissible {n r} (C : Constraint n r) (q : Motion n) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, C.coefficients t (q.position t)*ᵥq.velocity t=C.offset t (q.position t)

def Constraint.Virtual {n r} (C : Constraint n r) (t : ℝ) (x δ : Vec n) : Prop :=
  C.coefficients t x*ᵥδ=0

def Constraint.reaction {n r} (C : Constraint n r) (t : ℝ) (x : Vec n) (multipliers : Vec r) : Vec n :=
  (C.coefficients t x).transpose*ᵥmultipliers

/-- Genuine time/position derivatives of the coefficients and offset.
These regularity assumptions supply acceleration compatibility; they do
not supply any desired equation of motion. -/
structure SmoothConstraint (n r : ℕ) extends Constraint n r where
  timeCoefficients : ℝ → Vec n → Matrix (Fin r) (Fin n) ℝ
  spaceCoefficients : ℝ → Vec n → Fin r → Fin n → Vec n
  timeOffset : ℝ → Vec n → Vec r
  spaceOffset : ℝ → Vec n → Matrix (Fin r) (Fin n) ℝ
  coefficients_derivative : ∀ t x k i, HasFDerivAt
    (fun z : ℝ × Vec n => coefficients z.1 z.2 k i)
    (timeCoefficients t x k i • ContinuousLinearMap.fst ℝ ℝ (Vec n)+
      (potentialDifferential (spaceCoefficients t x k i)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n))) (t,x)
  offset_derivative : ∀ t x k, HasFDerivAt
    (fun z : ℝ × Vec n => offset z.1 z.2 k)
    (timeOffset t x k • ContinuousLinearMap.fst ℝ ℝ (Vec n)+
      (potentialDifferential (spaceOffset t x k)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n))) (t,x)

def SmoothConstraint.accelerationRhs {n r} (C : SmoothConstraint n r)
    (t : ℝ) (x v : Vec n) : Vec r := fun k =>
  C.timeOffset t x k+(C.spaceOffset t x*ᵥv) k-
    ∑ i, (C.timeCoefficients t x k i+C.spaceCoefficients t x k i ⬝ᵥv)*v i

theorem differentiated_constraint {n r} (C : SmoothConstraint n r) (q : Motion n)
    (admissible : C.toConstraint.Admissible q Set.univ) (t : ℝ) :
    C.coefficients t (q.position t)*ᵥq.acceleration t=
      C.accelerationRhs t (q.position t) (q.velocity t) := by
  have hp := (hasDerivAt_id t).prodMk (hasDerivAt_pi.mpr (q.position_derivative t))
  have ha (k : Fin r) (i : Fin n) : HasDerivAt
      (fun s => C.coefficients s (q.position s) k i)
      (C.timeCoefficients t (q.position t) k i+
        C.spaceCoefficients t (q.position t) k i ⬝ᵥq.velocity t) t := by
    convert (C.coefficients_derivative t (q.position t) k i).comp_hasDerivAt t hp using 1
    · rfl
    · simp [potentialDifferential,dotProductBilin,dotProduct]
  have hb (k : Fin r) : HasDerivAt (fun s => C.offset s (q.position s) k)
      (C.timeOffset t (q.position t) k+(C.spaceOffset t (q.position t)*ᵥq.velocity t) k) t := by
    convert (C.offset_derivative t (q.position t) k).comp_hasDerivAt t hp using 1
    · rfl
    · simp [potentialDifferential,dotProductBilin,mulVec,dotProduct]
  ext k
  have hd := HasDerivAt.sum (u := Finset.univ) (fun i _ => (ha k i).mul (q.velocity_derivative t i))
  have he : (∑ i, (fun s => C.coefficients s (q.position s) k i)*
      (fun s => q.velocity s i))=(fun s => C.offset s (q.position s) k) := by
    funext s
    simpa only [mulVec,dotProduct,Finset.sum_apply,Pi.mul_apply] using
      congrFun (admissible s (Set.mem_univ s)) k
  rw [he] at hd
  have hh := hd.unique (hb k)
  simp only [Finset.sum_add_distrib] at hh
  simp only [SmoothConstraint.accelerationRhs,mulVec,dotProduct] at hh ⊢
  linarith

theorem reaction_pairing {n r} (C : Constraint n r) (t : ℝ) (x δ : Vec n) (multipliers : Vec r) :
    C.reaction t x multipliers ⬝ᵥδ=multipliers ⬝ᵥ(C.coefficients t x*ᵥδ) := by
  rw [Constraint.reaction,mulVec_transpose,dotProduct_mulVec]

theorem reaction_virtual_work {n r} (C : Constraint n r) (t : ℝ)
    (x δ : Vec n) (multipliers : Vec r) (virtual : C.Virtual t x δ) :
    C.reaction t x multipliers ⬝ᵥδ=0 := by
  rw [reaction_pairing,show C.coefficients t x*ᵥδ=0 from virtual,dotProduct_zero]

/-- Affine constraints can perform work: R·v=multipliers·b. Only the homogeneous
case b=0 has zero reaction power without further conditions. -/
theorem reaction_power {n r} (C : Constraint n r) (q : Motion n) (D : Set ℝ)
    (admissible : C.Admissible q D) (multipliers : ℝ → Vec r) (t : ℝ) (ht : t ∈ D) :
    C.reaction t (q.position t) (multipliers t) ⬝ᵥq.velocity t=
      multipliers t ⬝ᵥC.offset t (q.position t) := by
  rw [reaction_pairing,admissible t ht]

def DalembertOn {n r} (L : Jet n) (C : Constraint n r) (q : Motion n)
    (multipliers : ℝ → Vec r) (D : Set ℝ) : Prop :=
  C.Admissible q D ∧ ∀ t ∈ D, ∀ i, HasDerivAt (fun s => p L q s i)
    (L.dq (state q t) i+C.reaction t (q.position t) (multipliers t) i) t

theorem dalembert_virtual_work {n r} (L : Jet n) (C : Constraint n r) (q : Motion n)
    (multipliers : ℝ → Vec r) (D : Set ℝ) (law : DalembertOn L C q multipliers D)
    (t : ℝ) (ht : t ∈ D) (dp δ : Vec n)
    (derivative : ∀ i, HasDerivAt (fun s => p L q s i) (dp i) t)
    (virtual : C.Virtual t (q.position t) δ) :
    (L.dq (state q t)-dp) ⬝ᵥδ=0 := by
  have hd : dp=L.dq (state q t)+C.reaction t (q.position t) (multipliers t) := by
    ext i
    exact (derivative i).unique (law.2 t ht i)
  rw [hd]
  have he := reaction_virtual_work C t (q.position t) δ (multipliers t) virtual
  simpa using neg_eq_zero.mpr he

theorem natural_dalembert {n r} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (C : Constraint n r) (q : Motion n)
    (multipliers : ℝ → Vec r) (D : Set ℝ) :
    DalembertOn (PhysHorizon.Coordinates.naturalJet m U g gradient) C q multipliers D ↔
      C.Admissible q D ∧ ∀ t ∈ D, ∀ i,
        m*q.acceleration t i= -g (q.position t) i+C.reaction t (q.position t) (multipliers t) i := by
  constructor
  · rintro ⟨hc,hd⟩
    refine ⟨hc,fun t ht i => ?_⟩
    exact ((q.velocity_derivative t i).const_mul m).unique (hd t ht i)
  · rintro ⟨hc,hd⟩
    refine ⟨hc,fun t ht i => ?_⟩
    simpa only [PhysHorizon.Coordinates.naturalJet,p,state,Pi.smul_apply,smul_eq_mul,
      Pi.neg_apply,hd t ht i] using (q.velocity_derivative t i).const_mul m

theorem energy_balance {n r} (L : Jet n) (C : Constraint n r) (q : Motion n)
    (multipliers : ℝ → Vec r) (D : Set ℝ) (law : DalembertOn L C q multipliers D)
    (t : ℝ) (ht : t ∈ D) :
    HasDerivAt (Lagrangian.energy L q)
      (-L.dt (state q t)+multipliers t ⬝ᵥC.offset t (q.position t)) t := by
  have hd := (HasDerivAt.sum (u := Finset.univ) (fun i _ =>
    (law.2 t ht i).mul (q.velocity_derivative t i))).sub (along_derivative L q t)
  convert hd using 1
  · funext s
    simp [Lagrangian.energy,Finset.sum_apply]
  · have hp := reaction_power C q D law.1 multipliers t ht
    simp only [dotProduct] at hp
    simp only [add_mul,Finset.sum_add_distrib,dotProduct]
    linarith

theorem homogeneous_energy {n r} (L : Jet n) (C : Constraint n r) (q : Motion n)
    (multipliers : ℝ → Vec r) (a b : ℝ) (law : DalembertOn L C q multipliers (Set.Icc a b))
    (autonomous : ∀ t ∈ Set.Icc a b, L.dt (state q t)=0)
    (homogeneous : ∀ t ∈ Set.Icc a b, C.offset t (q.position t)=0) :
    ∀ t ∈ Set.Icc a b, Lagrangian.energy L q t=Lagrangian.energy L q a := by
  apply constant_of_has_deriv_right_zero
  · intro t ht
    exact (energy_balance L C q multipliers _ law t ht).continuousAt.continuousWithinAt
  · intro t ht
    have hm : t ∈ Set.Icc a b := ⟨ht.1,ht.2.le⟩
    simpa [autonomous t hm,homogeneous t hm] using
      (energy_balance L C q multipliers _ law t hm).hasDerivWithinAt (s := Set.Ici t)

/-- A holonomic constraint induces an affine velocity constraint via its
actual time and spatial partials. This is an implication, not a claim that
every velocity constraint admits such a potential. -/
def fromHolonomic {n r} (H : Holonomic n r) : Constraint n r where
  coefficients := H.jacobian
  offset t x := -H.timePartial t x

theorem holonomic_velocity {n r} (H : Holonomic n r) (q : Motion n)
    (admissible : H.Admissible q Set.univ) : (fromHolonomic H).Admissible q Set.univ := by
  intro t _
  ext k
  have he : (fun s => H.value (s,q.position s) k)=(fun _ => (0:ℝ)) := by
    funext s
    have hs := congrFun (admissible s (Set.mem_univ s)) k
    exact hs
  have hd := holonomic_chain H q t k
  rw [he] at hd
  have hz := hd.unique (hasDerivAt_const t (0:ℝ))
  change (H.jacobian t (q.position t)*ᵥq.velocity t) k= -H.timePartial t (q.position t) k
  linarith

/-- Algebraic acceleration and multiplier construction for a compatible
acceleration constraint A a=c. Actual kinematic differentiation must supply
c; this theorem does not assert an ODE solution exists. -/
def multiplier {n r} (A : Matrix (Fin r) (Fin n) ℝ)
    (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (force : Vec n) (c : Vec r) :=
  Ginv*ᵥ(m • c-A*ᵥforce)

def constrainedAcceleration {n r} (A : Matrix (Fin r) (Fin n) ℝ)
    (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (force : Vec n) (c : Vec r) :=
  (1/m) • (force+A.transpose*ᵥmultiplier A Ginv m force c)

theorem acceleration_constraint {n r} (A : Matrix (Fin r) (Fin n) ℝ)
    (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (hm : m ≠ 0)
    (inverse : (A*A.transpose)*Ginv=1) (force : Vec n) (c : Vec r) :
    A*ᵥconstrainedAcceleration A Ginv m force c=c := by
  have hh : A*ᵥ(A.transpose*ᵥmultiplier A Ginv m force c)=m • c-A*ᵥforce := by
    simp only [multiplier,mulVec_mulVec,← Matrix.mul_assoc,inverse,one_mulVec]
  simp only [constrainedAcceleration,mulVec_smul,mulVec_add,hh]
  ext i
  simp only [Pi.smul_apply,smul_eq_mul,Pi.add_apply,Pi.sub_apply]
  field_simp
  ring

theorem constrained_newton {n r} (A : Matrix (Fin r) (Fin n) ℝ)
    (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (hm : m ≠ 0)
    (force : Vec n) (c : Vec r) :
    m • constrainedAcceleration A Ginv m force c=
      force+A.transpose*ᵥmultiplier A Ginv m force c := by
  simp [constrainedAcceleration,smul_smul,hm]

theorem multiplier_unique {n r} (A : Matrix (Fin r) (Fin n) ℝ)
    (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ)
    (inverse : Ginv*(A*A.transpose)=1) (force : Vec n) (c : Vec r)
    (acc : Vec n) (multipliers : Vec r)
    (law : m • acc=force+A.transpose*ᵥmultipliers) (compatible : A*ᵥacc=c) :
    multipliers=multiplier A Ginv m force c := by
  have he := congrArg A.mulVec law
  simp only [mulVec_smul,mulVec_add,compatible] at he
  have hg : (A*A.transpose)*ᵥmultipliers=m • c-A*ᵥforce := by
    rw [← mulVec_mulVec]
    exact eq_sub_of_add_eq (by simpa only [add_comm] using he.symm)
  have hi := congrArg Ginv.mulVec hg
  simpa only [mulVec_mulVec,inverse,one_mulVec,multiplier] using hi

/-- The contact velocity constraint dz-y dx=0 supplies a genuine
noninvolutive example. Its generating fields and Lie bracket are computed
from actual derivatives. No Frobenius converse is asserted here. -/
def contactConstraint : Constraint 3 1 where
  coefficients _ x := ![![-x 1,0,1]]
  offset _ _ := 0

def contactSmooth : SmoothConstraint 3 1 where
  toConstraint := contactConstraint
  timeCoefficients _ _ := 0
  spaceCoefficients _ _ _ i := if i=0 then ![0,-1,0] else 0
  timeOffset _ _ := 0
  spaceOffset _ _ := 0
  coefficients_derivative t x k i := by
    fin_cases k
    fin_cases i
    · let ymap : (ℝ × Vec 3) →L[ℝ] ℝ :=
        (ContinuousLinearMap.proj (1 : Fin 3)).comp (ContinuousLinearMap.snd ℝ ℝ (Vec 3))
      convert (ymap.hasFDerivAt (x := (t,x))).neg using 1
      · funext z
        simp [contactConstraint,ymap]
      · apply ContinuousLinearMap.ext
        rintro ⟨dt,v⟩
        simp [ymap,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · convert hasFDerivAt_const (0:ℝ) (t,x) using 1
      · funext z; simp [contactConstraint]
      · apply ContinuousLinearMap.ext
        rintro ⟨dt,v⟩
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · convert hasFDerivAt_const (1:ℝ) (t,x) using 1
      · funext z; simp [contactConstraint]
      · apply ContinuousLinearMap.ext
        rintro ⟨dt,v⟩
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
  offset_derivative t x k := by
    fin_cases k
    convert hasFDerivAt_const (0:ℝ) (t,x) using 1
    · funext z; simp [contactConstraint]
    · apply ContinuousLinearMap.ext
      rintro ⟨dt,v⟩
      simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]

theorem contact_acceleration_rhs (t : ℝ) (x v : Vec 3) :
    contactSmooth.accelerationRhs t x v=(![v 0*v 1]:Vec 1) := by
  ext i
  fin_cases i
  simp [SmoothConstraint.accelerationRhs,contactSmooth,mulVec,dotProduct,Fin.sum_univ_succ]
  ring

def contactX (x : Vec 3) : Vec 3 := ![1,0,x 1]
def contactY (_ : Vec 3) : Vec 3 := ![0,1,0]

theorem contact_generators (t : ℝ) (x : Vec 3) :
    contactConstraint.Virtual t x (contactX x) ∧
      contactConstraint.Virtual t x (contactY x) := by
  constructor <;> ext i <;> fin_cases i <;>
    simp [Constraint.Virtual,contactConstraint,contactX,contactY,mulVec,dotProduct,
      Fin.sum_univ_succ]

theorem contact_bracket (x : Vec 3) :
    VectorField.lieBracket ℝ contactX contactY x=(![0,0,-1]:Vec 3) := by
  let dx : Vec 3 →L[ℝ] Vec 3 := ContinuousLinearMap.pi (fun i =>
    if i=2 then ContinuousLinearMap.proj (1 : Fin 3) else 0)
  have hx : HasFDerivAt contactX dx x := by
    apply hasFDerivAt_pi.mpr
    intro i
    fin_cases i
    · simpa [contactX,dx] using hasFDerivAt_const (1:ℝ) x
    · simpa [contactX,dx] using hasFDerivAt_const (0:ℝ) x
    · convert (ContinuousLinearMap.proj (1 : Fin 3) : Vec 3 →L[ℝ] ℝ).hasFDerivAt (x := x) using 1
      · funext y
        simp [contactX]
      · simp [dx]
  have hy : HasFDerivAt contactY (0 : Vec 3 →L[ℝ] Vec 3) x :=
    hasFDerivAt_const (![0,1,0]:Vec 3) x
  rw [VectorField.lieBracket,hx.fderiv,hy.fderiv]
  ext i
  fin_cases i <;> simp [dx,contactY]

theorem contact_noninvolutive (t : ℝ) (x : Vec 3) :
    ¬ contactConstraint.Virtual t x (VectorField.lieBracket ℝ contactX contactY x) := by
  rw [contact_bracket]
  intro h
  have he := congrFun h 0
  norm_num [contactConstraint,mulVec,dotProduct,Fin.sum_univ_succ] at he

def contactMotion : Motion 3 where
  position t := ![t,t,t^2/2]
  velocity t := ![1,1,t]
  acceleration _ := ![0,0,1]
  position_derivative t i := by
    fin_cases i
    · exact hasDerivAt_id t
    · exact hasDerivAt_id t
    · convert ((hasDerivAt_id t).pow 2).div_const 2 using 1 <;> simp <;> ring
  velocity_derivative t i := by
    fin_cases i
    · exact hasDerivAt_const t 1
    · exact hasDerivAt_const t 1
    · exact hasDerivAt_id t

theorem contact_motion_admissible : contactConstraint.Admissible contactMotion Set.univ := by
  intro t _
  ext i
  fin_cases i
  simp [contactConstraint,contactMotion,mulVec,dotProduct,Fin.sum_univ_succ]

theorem contact_motion_acceleration (t : ℝ) :
    contactConstraint.coefficients t (contactMotion.position t)*ᵥcontactMotion.acceleration t=
      (![1]:Vec 1) := by
  have he := differentiated_constraint contactSmooth contactMotion contact_motion_admissible t
  rw [contact_acceleration_rhs] at he
  simpa [contactSmooth,contactMotion] using he

theorem contact_newton (m : ℝ) :
    SecondLaw m contactMotion (fun t =>
      (![m*t,0,0]:Vec 3)+contactConstraint.reaction t (contactMotion.position t) (fun _ => m)) := by
  intro t i
  fin_cases i <;>
    simp [contactConstraint,contactMotion,Constraint.reaction,mulVec,dotProduct,
      Matrix.transpose,Fin.sum_univ_succ] <;> ring

def contactPotential (m : ℝ) (x : Vec 3) := -(m/2)*(x 0)^2
def contactGradient (m : ℝ) (x : Vec 3) : Vec 3 := ![-m*x 0,0,0]

theorem contact_gradient (m : ℝ) : PotentialGradient (contactPotential m) (contactGradient m) := by
  intro x
  have hd := (((ContinuousLinearMap.proj (0 : Fin 3) : Vec 3 →L[ℝ] ℝ).hasFDerivAt
    (x := x)).pow 2).const_mul (-(m/2))
  convert hd using 1
  · funext y
    rfl
  · apply ContinuousLinearMap.ext
    intro v
    simp [contactGradient,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    ring

def contactJet (m : ℝ) := PhysHorizon.Coordinates.naturalJet m
  (contactPotential m) (contactGradient m) (contact_gradient m)

theorem contact_dalembert (m : ℝ) :
    DalembertOn (contactJet m) contactConstraint contactMotion (fun _ _ => m) Set.univ := by
  rw [contactJet,natural_dalembert]
  refine ⟨contact_motion_admissible,?_⟩
  intro t _ i
  have he := contact_newton m t i
  fin_cases i <;> simpa [contactGradient,contactMotion] using he

theorem contact_energy (m t : ℝ) : Lagrangian.energy (contactJet m) contactMotion t=m := by
  simp [Lagrangian.energy,contactJet,PhysHorizon.Coordinates.naturalJet,state,p,
    contactPotential,contactMotion,naturalL,Fin.sum_univ_succ]
  ring

theorem contact_not_unconstrained (m : ℝ) (hm : m ≠ 0) :
    ¬ EulerLagrangeOn (contactJet m) contactMotion Set.univ := by
  intro h
  have he := (PhysHorizon.Coordinates.natural_euler_lagrange m
    (contactPotential m) (contactGradient m) (contact_gradient m) contactMotion Set.univ).mp h
  have hf := he 0 (Set.mem_univ 0) 2
  simp [contactMotion,contactGradient] at hf
  exact hm hf

/-- A moving affine constraint supplies power even for a free Lagrangian.
All constants remain universally quantified physical model parameters. -/
def movingConstraint : Constraint 1 1 where
  coefficients _ _ := 1
  offset t _ := ![t]

def movingMotion : Motion 1 := constantForce 1 ![0] ![0] ![1]

theorem moving_dalembert (m : ℝ) :
    DalembertOn (PhysHorizon.Coordinates.freeJet 1 m) movingConstraint movingMotion
      (fun _ _ => m) Set.univ := by
  rw [PhysHorizon.Coordinates.freeJet,natural_dalembert]
  constructor
  · intro t _
    ext i
    fin_cases i
    simp [movingConstraint,movingMotion,constantForce,mulVec,dotProduct]
  · intro t _ i
    fin_cases i
    simp [movingConstraint,movingMotion,constantForce,Constraint.reaction,mulVec,dotProduct,
      transpose_apply]

theorem moving_energy_derivative (m t : ℝ) :
    HasDerivAt (Lagrangian.energy (PhysHorizon.Coordinates.freeJet 1 m) movingMotion) (m*t) t := by
  simpa [movingConstraint,PhysHorizon.Coordinates.freeJet,PhysHorizon.Coordinates.naturalJet,state,
    dotProduct] using energy_balance _ _ _ _ _ (moving_dalembert m) t (Set.mem_univ t)

theorem moving_nonzero_power (m : ℝ) (hm : m ≠ 0) :
    ¬ HasDerivAt (Lagrangian.energy (PhysHorizon.Coordinates.freeJet 1 m) movingMotion) 0 1 := by
  intro h
  have he := (moving_energy_derivative m 1).unique h
  exact hm (by simpa using he)

end
end PhysHorizon.Nonholonomic
