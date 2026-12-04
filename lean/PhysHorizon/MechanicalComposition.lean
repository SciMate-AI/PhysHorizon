module

public import PhysHorizon.MechanicalModels
public import PhysHorizon.ConstraintDomain
public import PhysHorizon.RigidDynamics

/-! Composable observers, ideal constraints, and rigid bodies. Specifications
quantify over motions; candidate states and existence proofs remain separate. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.MechanicalModels
noncomputable section
open PhysHorizon.Newton PhysHorizon.Modeling PhysHorizon.Frames
open PhysHorizon.Bodies PhysHorizon.Nonholonomic Matrix Finset

theorem observe_lift {n : ℕ} (f : Frame n) (q : Motion n) : f.observe (f.lift q)=q :=
  motion_eq_of_position _ _ (f.observe_lift_position q)
theorem lift_observe {n : ℕ} (f : Frame n) (q : Motion n) : f.lift (f.observe q)=q :=
  motion_eq_of_position _ _ (f.lift_observe_position q)

def Context.forgetRestriction {S O : Type*} (c : Context S O) (L P : S → Prop) :
    Refinement ((c.restrict P).withLaws L) (c.withLaws L) where
  map := id
  valid s h := ⟨h.1,h.2.1.1,h.2.2.1,h.2.2.2⟩
  observable _ _ := rfl

def Particle.inFrame {n : ℕ} (p : Particle n) (f : Frame n) : Particle n :=
  ⟨p.mass,p.mass_positive,p.domain,fun q => f.transportForce p.mass q (p.force (f.lift q))⟩

theorem frame_law_iff {n : ℕ} (p : Particle n) (f : Frame n) (q : Motion n) :
    (p.inFrame f).law q ↔ p.law (f.lift q) := by
  constructor
  · intro h t ht i
    have he : (f.basis t).transpose*ᵥ
        (p.force (f.lift q) t-p.mass • (fun j => f.origin.acceleration t j+
          (f.second t*ᵥq.position t) j+2*(f.rate t*ᵥq.velocity t) j))=
        p.mass • q.acceleration t := by
      ext j
      exact (h t ht j).symm
    have hh := congrArg (fun v => f.basis t*ᵥv) he
    simp only [mulVec_mulVec,f.right_orthogonal,one_mulVec,mulVec_smul] at hh
    have hi := congrFun hh i
    change p.mass*(f.origin.acceleration t i+(f.second t*ᵥq.position t) i+
      2*(f.rate t*ᵥq.velocity t) i+(f.basis t*ᵥq.acceleration t) i)=_
    simp only [Pi.sub_apply,Pi.smul_apply,smul_eq_mul] at hi
    linarith
  · intro h
    exact f.second_law_transport p.mass q (p.force (f.lift q)) p.domain h

def frameToBase {n : ℕ} {O : Type*} (p : Particle n) (f : Frame n)
    (c : Context (Motion n) O) :
    Refinement ((p.inFrame f).model (c.pullback f.lift)) (p.model c) where
  map := f.lift
  valid q h := ⟨h.1,h.2.1,h.2.2.1,(frame_law_iff p f q).mp h.2.2.2⟩
  observable _ _ := rfl

def baseToFrame {n : ℕ} {O : Type*} (p : Particle n) (f : Frame n)
    (c : Context (Motion n) O) :
    Refinement (p.model c) ((p.inFrame f).model (c.pullback f.lift)) where
  map := f.observe
  valid q h := by
    have hl : p.law (f.lift (f.observe q)) := by rw [lift_observe]; exact h.2.2.2
    refine ⟨?_,?_,?_,(frame_law_iff p f (f.observe q)).mpr hl⟩
    · simpa only [Context.pullback,Particle.model,Context.withLaws,Function.comp_apply,lift_observe] using h.1
    · simpa only [Context.pullback,Particle.model,Context.withLaws,Function.comp_apply,lift_observe] using h.2.1
    · simpa only [Context.pullback,Particle.model,Context.withLaws,Function.comp_apply,lift_observe] using h.2.2.1
  observable q _ := congrArg c.observe (lift_observe f q)

-- Reaction multipliers belong to the unknown state, never model inputs.
abbrev ConstrainedMotion (n r : ℕ) := Motion n × (ℝ → Vec r)
def constrainedLaw {n r : ℕ} (p : Particle n) (C : Constraint n r)
    (s : ConstrainedMotion n r) : Prop :=
  C.Admissible s.1 p.domain ∧ ∀ t ∈ p.domain, ∀ i,
    p.mass*s.1.acceleration t i=p.force s.1 t i+C.reaction t (s.1.position t) (s.2 t) i

def constrainedModel {n r : ℕ} {O : Type*} (p : Particle n) (C : Constraint n r)
    (c : Context (Motion n) O) : Model (ConstrainedMotion n r) O :=
  (c.pullback Prod.fst).withLaws (constrainedLaw p C)

def constrainedLagrangeModel {n r : ℕ} {O : Type*} (m : ℝ) (D : Set ℝ)
    (U : Vec n → ℝ) (g : Vec n → Vec n) (gradient : PhysHorizon.Analytical.PotentialGradient U g)
    (C : Constraint n r) (c : Context (Motion n) O) : Model (ConstrainedMotion n r) O :=
  (c.pullback Prod.fst).withLaws (fun s => DalembertOn
    (PhysHorizon.Coordinates.naturalJet m U g gradient) C s.1 s.2 D)

def constrainedNewtonToLagrange {n r : ℕ} {O : Type*} (m : ℝ) (hm : 0<m)
    (D : Set ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PhysHorizon.Analytical.PotentialGradient U g)
    (C : Constraint n r) (c : Context (Motion n) O) :
    Refinement (constrainedModel (naturalParticle m hm D g) C c)
      (constrainedLagrangeModel m D U g gradient C c) :=
  equivalentLaws _ _ _ (fun s => (natural_dalembert m U g gradient C s.1 s.2 D).symm)

def constrainedLagrangeToNewton {n r : ℕ} {O : Type*} (m : ℝ) (hm : 0<m)
    (D : Set ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PhysHorizon.Analytical.PotentialGradient U g)
    (C : Constraint n r) (c : Context (Motion n) O) :
    Refinement (constrainedLagrangeModel m D U g gradient C c)
      (constrainedModel (naturalParticle m hm D g) C c) :=
  equivalentLaws _ _ _ (fun s => natural_dalembert m U g gradient C s.1 s.2 D)

-- Keep the position equation: differentiating it alone loses its constant.
def holonomicModel {n r : ℕ} {O : Type*} (p : Particle n)
    (H : PhysHorizon.Lagrangian.Holonomic n r) (c : Context (Motion n) O) :
    Model (ConstrainedMotion n r) O :=
  constrainedModel p (fromHolonomic H) (c.restrict (fun q => H.Admissible q p.domain))

def constraintInFrame {n r : ℕ} (C : Constraint n r) (f : Frame n) : Constraint n r where
  coefficients t x := C.coefficients t (f.toBase t x)*f.basis t
  offset t x := C.offset t (f.toBase t x)-
    C.coefficients t (f.toBase t x)*ᵥ(f.origin.velocity t+f.rate t*ᵥx)

theorem constraint_frame_iff {n r : ℕ} (C : Constraint n r) (f : Frame n)
    (q : Motion n) (D : Set ℝ) :
    (constraintInFrame C f).Admissible q D ↔ C.Admissible (f.lift q) D := by
  constructor <;> intro h t ht
  · have hh := h t ht
    change C.coefficients t (f.toBase t (q.position t))*ᵥ
      (f.origin.velocity t+f.rate t*ᵥq.position t+f.basis t*ᵥq.velocity t)=_
    change (C.coefficients t (f.toBase t (q.position t))*f.basis t)*ᵥq.velocity t=
      C.offset t (f.toBase t (q.position t))-
        C.coefficients t (f.toBase t (q.position t))*ᵥ(f.origin.velocity t+f.rate t*ᵥq.position t) at hh
    simp only [mulVec_add,mulVec_mulVec] at *
    rw [hh]
    abel
  · have hh := h t ht
    change (C.coefficients t (f.toBase t (q.position t))*f.basis t)*ᵥq.velocity t=_
    change C.coefficients t (f.toBase t (q.position t))*ᵥ
      (f.origin.velocity t+f.rate t*ᵥq.position t+f.basis t*ᵥq.velocity t)=_ at hh
    simp only [mulVec_add,mulVec_mulVec] at *
    change (C.coefficients t (f.toBase t (q.position t))*f.basis t)*ᵥq.velocity t=
      C.offset t (f.toBase t (q.position t))-
        C.coefficients t (f.toBase t (q.position t))*ᵥ(f.origin.velocity t+f.rate t*ᵥq.position t)
    change _ = C.offset t (f.toBase t (q.position t)) at hh
    simp only [mulVec_add,mulVec_mulVec]
    rw [← hh]
    abel

theorem reaction_frame {n r : ℕ} (C : Constraint n r) (f : Frame n)
    (t : ℝ) (x : Vec n) (lambda : Vec r) :
    (constraintInFrame C f).reaction t x lambda=
      (f.basis t).transpose*ᵥC.reaction t (f.toBase t x) lambda := by
  simp only [Constraint.reaction,constraintInFrame,Matrix.transpose_mul,mulVec_mulVec]

def constrainedInFrame {n r : ℕ} {O : Type*} (p : Particle n) (C : Constraint n r)
    (f : Frame n) (c : Context (Motion n) O) : Model (ConstrainedMotion n r) O :=
  constrainedModel (p.inFrame f) (constraintInFrame C f) (c.pullback f.lift)

theorem constrained_frame_law_iff {n r : ℕ} (p : Particle n) (C : Constraint n r)
    (f : Frame n) (s : ConstrainedMotion n r) :
    constrainedLaw (p.inFrame f) (constraintInFrame C f) s ↔
      constrainedLaw p C (f.lift s.1,s.2) := by
  let augmented : Particle n := ⟨p.mass,p.mass_positive,p.domain,fun q t =>
    p.force q t+C.reaction t (q.position t) (s.2 t)⟩
  have he := frame_law_iff augmented f s.1
  have forces (t : ℝ) :
      f.transportForce p.mass s.1 (augmented.force (f.lift s.1)) t=
      f.transportForce p.mass s.1 (p.force (f.lift s.1)) t+
        (constraintInFrame C f).reaction t (s.1.position t) (s.2 t) := by
    rw [reaction_frame]
    simp only [Frame.transportForce,augmented,Frame.lift]
    rw [← mulVec_add]
    congr 1
    ext i
    simp only [Pi.add_apply]
    ring
  constructor
  · rintro ⟨hc,hl⟩
    refine ⟨(constraint_frame_iff C f s.1 p.domain).mp hc,he.mp ?_⟩
    intro t ht i
    change p.mass*s.1.acceleration t i=f.transportForce p.mass s.1 (augmented.force (f.lift s.1)) t i
    rw [forces]
    exact hl t ht i
  · rintro ⟨hc,hl⟩
    refine ⟨(constraint_frame_iff C f s.1 p.domain).mpr hc,?_⟩
    have h := he.mpr hl
    intro t ht i
    have hi := h t ht i
    change p.mass*s.1.acceleration t i=f.transportForce p.mass s.1 (augmented.force (f.lift s.1)) t i at hi
    rw [forces] at hi
    exact hi

def constrainedFrameToBase {n r : ℕ} {O : Type*} (p : Particle n) (C : Constraint n r)
    (f : Frame n) (c : Context (Motion n) O) :
    Refinement (constrainedInFrame p C f c) (constrainedModel p C c) where
  map s := (f.lift s.1,s.2)
  valid s h := ⟨h.1,h.2.1,h.2.2.1,(constrained_frame_law_iff p C f s).mp h.2.2.2⟩
  observable _ _ := rfl

def constrainedBaseToFrame {n r : ℕ} {O : Type*} (p : Particle n) (C : Constraint n r)
    (f : Frame n) (c : Context (Motion n) O) :
    Refinement (constrainedModel p C c) (constrainedInFrame p C f c) where
  map s := (f.observe s.1,s.2)
  valid s h := by
    have hl : constrainedLaw p C (f.lift (f.observe s.1),s.2) := by
      rw [lift_observe]; exact h.2.2.2
    refine ⟨?_,?_,?_,(constrained_frame_law_iff p C f _).mpr hl⟩
    · change PhysHorizon.Scenario.denote (c.scene (f.lift (f.observe s.1))) c.scenario
      rw [lift_observe]; exact h.1
    · change c.assumptions (f.lift (f.observe s.1))
      rw [lift_observe]; exact h.2.1
    · change c.horizon (f.lift (f.observe s.1))
      rw [lift_observe]; exact h.2.2.1
  observable s _ := congrArg c.observe (lift_observe f s.1)

def affineConstraint {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ) (b : Vec r) : Constraint n r :=
  ⟨fun _ _ => A,fun _ _ => b⟩
def affineReaction {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ)
    (G : Matrix (Fin r) (Fin r) ℝ) (F : Vec n) : Vec r := -(G*ᵥ(A*ᵥF))

theorem affine_acceleration_zero {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ)
    (b : Vec r) (q : Motion n) (h : (affineConstraint A b).Admissible q Set.univ)
    (t : ℝ) : A*ᵥq.acceleration t=0 := by
  ext j
  have hd : HasDerivAt (fun s => ∑ i, A j i*q.velocity s i)
      (∑ i, A j i*q.acceleration t i) t := by
    convert HasDerivAt.sum (u := Finset.univ)
      (fun i _ => (q.velocity_derivative t i).const_mul (A j i)) using 1
    funext s
    simp [Finset.sum_apply]
  have he : (fun s => ∑ i, A j i*q.velocity s i)=(fun _ => b j) := by
    funext s
    exact congrFun (h s (Set.mem_univ s)) j
  rw [he] at hd
  exact hd.unique (hasDerivAt_const t (b j))

theorem affine_multiplier_unique {n r : ℕ} (m : ℝ) (hm : 0<m)
    (A : Matrix (Fin r) (Fin n) ℝ) (G : Matrix (Fin r) (Fin r) ℝ)
    (inverse : G*(A*A.transpose)=1) (b : Vec r) (F : Vec n)
    (s : ConstrainedMotion n r)
    (h : constrainedLaw (Particle.mk m hm Set.univ (fun _ _ => F)) (affineConstraint A b) s)
    (t : ℝ) : s.2 t=affineReaction A G F := by
  have ha := affine_acceleration_zero A b s.1 h.1 t
  have hl : m • s.1.acceleration t=F+A.transpose*ᵥs.2 t := by
    ext i
    exact h.2 t (Set.mem_univ t) i
  have he := congrArg (fun x => A*ᵥx) hl
  simp only [mulVec_smul,ha,smul_zero,mulVec_add,← mulVec_mulVec] at he
  have hh := congrArg (fun x => G*ᵥx) he
  simp only [mulVec_zero,mulVec_add,mulVec_mulVec,inverse,one_mulVec] at hh
  dsimp [affineReaction]
  rw [← mulVec_mulVec] at hh
  exact eq_neg_of_add_eq_zero_right hh.symm

theorem affine_position {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ) (b : Vec r)
    (q : Motion n) (law : (affineConstraint A b).Admissible q Set.univ) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, A*ᵥq.position t=A*ᵥq.position 0+t • b := by
  intro t ht
  ext j
  have hd (s : ℝ) : HasDerivAt (fun u => (A*ᵥq.position u) j-u*b j) 0 s := by
    have hp : HasDerivAt (fun u => (A*ᵥq.position u) j) ((A*ᵥq.velocity s) j) s := by
      convert HasDerivAt.sum (u := Finset.univ)
        (fun i _ => (q.position_derivative s i).const_mul (A j i)) using 1
      · funext u
        simp [mulVec,dotProduct,Finset.sum_apply]
      · rfl
    have h := hp.sub ((hasDerivAt_id s).mul_const (b j))
    have hv : (A*ᵥq.velocity s) j=b j := congrFun (law s (Set.mem_univ s)) j
    convert h using 1
    · rfl
    · simp [hv]
  have he := constant_of_has_deriv_right_zero
    (fun s _ => (hd s).continuousAt.continuousWithinAt)
    (fun s _ => (hd s).hasDerivWithinAt (s := Set.Ici s)) t ht
  simp only [zero_mul,sub_zero] at he
  change _= _ +t*b j
  linarith

abbrev RigidMotion := Frame 3 × PhysHorizon.RigidDynamics.Spin
structure Rigid (k : ℕ) where
  entity : Entity
  material : MassDistribution 3 k
  reference : Fin k → Vec 3
  reference_injective : Function.Injective reference
  centered : material.center reference=0
  domain : Set ℝ
  force : RigidMotion → ℝ → Vec 3
  torque : RigidMotion → ℝ → Vec 3

def Rigid.law {k : ℕ} (p : Rigid k) (s : RigidMotion) : Prop :=
  (∀ t, (s.1.basis t).det=1) ∧
  (∀ t x, s.1.rate t*ᵥx=s.1.basis t*ᵥcross (s.2.omega t) x) ∧
  (∀ t ∈ p.domain, ∀ i, p.material.total*s.1.origin.acceleration t i=p.force s t i) ∧
  (∀ t ∈ p.domain, inertia p.material p.reference*ᵥs.2.alpha t+
    cross (s.2.omega t) (PhysHorizon.RigidDynamics.angularMomentum (inertia p.material p.reference) s.2 t)=p.torque s t)

def Rigid.model {k : ℕ} {O : Type*} (p : Rigid k) (c : Context RigidMotion O) :
    Model RigidMotion O := c.withLaws p.law

def Rigid.asObject {k : ℕ} (p : Rigid k) (f : Frame 3) (s : RigidMotion)
    (proper : ∀ t, (s.1.basis t).det=1) : RigidBody 3 (Fin k) :=
  ⟨p.entity,f,p.reference,p.reference_injective,s.1,proper⟩

theorem Rigid.center_motion {k : ℕ} (p : Rigid k) (f : Frame 3) (s : RigidMotion)
    (proper : ∀ t, (s.1.basis t).det=1) :
    ((p.asObject f s proper).asPoint p.material).motion=f.observe s.1.origin :=
  RigidBody.centered_motion _ _ p.centered

def Rigid.centerRefinement {k : ℕ} {O : Type*} (p : Rigid k)
    (F : Motion 3 → ℝ → Vec 3) (c : Context (Motion 3) O)
    (closure : ∀ s, p.law s → ∀ t ∈ p.domain, p.force s t=F s.1.origin t) :
    Refinement (p.model (c.pullback (fun s : RigidMotion => s.1.origin)))
      ((Particle.mk p.material.total p.material.total_positive p.domain F).model c) where
  map s := s.1.origin
  valid s h := ⟨h.1,h.2.1,h.2.2.1,fun t ht i =>
    (h.2.2.2.2.2.1 t ht i).trans (congrFun (closure s h.2.2.2 t ht) i)⟩
  observable _ _ := rfl

def Rigid.baseBalanceLaw {k : ℕ} (p : Rigid k) (s : RigidMotion) : Prop :=
  (∀ t, (s.1.basis t).det=1) ∧
  (∀ t x, s.1.rate t*ᵥx=s.1.basis t*ᵥcross (s.2.omega t) x) ∧
  (∀ t ∈ p.domain, ∀ i, p.material.total*s.1.origin.acceleration t i=p.force s t i) ∧
  (∀ t ∈ p.domain, ∀ i, HasDerivAt
    (fun u => (s.1.basis u*ᵥPhysHorizon.RigidDynamics.angularMomentum (inertia p.material p.reference) s.2 u) i)
    ((s.1.basis t*ᵥp.torque s t) i) t)

theorem Rigid.balance_iff {k : ℕ} (p : Rigid k) (s : RigidMotion) :
    p.law s ↔ p.baseBalanceLaw s := by
  constructor
  · rintro ⟨hp,hk,ht,hr⟩
    refine ⟨hp,hk,ht,fun t hD i => ?_⟩
    simpa only [hr t hD] using
      PhysHorizon.RigidDynamics.base_momentum_derivative s.1 s.2 (inertia p.material p.reference) hk t i
  · rintro ⟨hp,hk,ht,hb⟩
    refine ⟨hp,hk,ht,fun t hD => ?_⟩
    have he : s.1.basis t*ᵥ(inertia p.material p.reference*ᵥs.2.alpha t+
        cross (s.2.omega t) (PhysHorizon.RigidDynamics.angularMomentum (inertia p.material p.reference) s.2 t))=
        s.1.basis t*ᵥp.torque s t := by
      ext i
      exact (PhysHorizon.RigidDynamics.base_momentum_derivative s.1 s.2
        (inertia p.material p.reference) hk t i).unique (hb t hD i)
    have hi := congrArg (fun x => (s.1.basis t).transpose*ᵥx) he
    simpa only [mulVec_mulVec,s.1.left_orthogonal,one_mulVec] using hi

def Rigid.toBaseBalance {k : ℕ} {O : Type*} (p : Rigid k) (c : Context RigidMotion O) :
    Refinement (p.model c) (c.withLaws p.baseBalanceLaw) := equivalentLaws c _ _ p.balance_iff

def Rigid.fromBaseBalance {k : ℕ} {O : Type*} (p : Rigid k) (c : Context RigidMotion O) :
    Refinement (c.withLaws p.baseBalanceLaw) (p.model c) :=
  equivalentLaws c _ _ (fun s => (p.balance_iff s).symm)

end
end PhysHorizon.MechanicalModels
