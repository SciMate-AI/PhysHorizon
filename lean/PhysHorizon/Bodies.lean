module

public import PhysHorizon.Frames
public import Mathlib.LinearAlgebra.CrossProduct

/-! Physical identities and model representations are separate. A rigid body
has an arbitrary material index type and an injective reference embedding;
the finite mass model used for dynamics is an explicit additional structure.
No approximation of a continuous mass distribution is silently certified. -/

@[expose] public section
namespace PhysHorizon.Bodies
noncomputable section
open Matrix Finset PhysHorizon.Newton PhysHorizon.Frames

structure Entity where
  identity : String
  deriving DecidableEq

structure System where
  members : Set Entity

structure Scene where
  entities : Set Entity

def Represents (scene : Scene) (original modeled : Entity) : Prop :=
  original ∈ scene.entities ∧ modeled=original

structure PointParticle (n : ℕ) where
  entity : Entity
  frame : Frame n
  mass : ℝ
  mass_positive : 0<mass
  motion : Motion n

structure Interaction (n : ℕ) where
  source : Entity
  target : Entity
  force : ℝ → Vec n

def Interaction.External {n} (f : Interaction n) (s : System) : Prop :=
  f.target ∈ s.members ∧ f.source ∉ s.members

def NoExternalInteraction {n k} (s : System) (fs : Fin k → Interaction n) : Prop :=
  ∀ j, ¬(fs j).External s

def FreeParticle {n k} (p : PointParticle n) (s : System) (fs : Fin k → Interaction n) : Prop :=
  p.entity ∈ s.members ∧ NoExternalInteraction s fs

def netExternal {n k} (s : System) (fs : Fin k → Interaction n) (t : ℝ) : Vec n := by
  classical
  exact fun i => ∑ j, if (fs j).External s then (fs j).force t i else 0

theorem no_interaction_zero {n k} (s : System) (fs : Fin k → Interaction n)
    (h : NoExternalInteraction s fs) : ∀ t, netExternal s fs t=0 := by
  intro t
  funext i
  simp [netExternal,show ∀ j, ¬(fs j).External s from h]

structure RigidBody (n : ℕ) (Material : Type) where
  entity : Entity
  frame : Frame n
  reference : Material → Vec n
  reference_injective : Function.Injective reference
  pose : Frame n
  orientation_preserving : ∀ t, (pose.basis t).det=1

def RigidBody.position {n Material} (b : RigidBody n Material) (t : ℝ) (p : Material) :=
  b.frame.fromBase t (b.pose.toBase t (b.reference p))

theorem RigidBody.rigidity {n Material} (b : RigidBody n Material)
    (t : ℝ) (p q : Material) :
    squared (b.position t p-b.position t q)=squared (b.reference p-b.reference q) := by
  have h := b.frame.distance_preserved t (b.position t p) (b.position t q)
  simp only [position,Frame.to_from] at h
  simpa only [position] using h.symm.trans (b.pose.distance_preserved t (b.reference p) (b.reference q))

structure MassDistribution (n k : ℕ) where
  mass : Fin k → ℝ
  positive : ∀ j, 0<mass j
  total : ℝ
  total_eq : total=∑ j, mass j
  total_positive : 0<total

def MassDistribution.center {n k} (d : MassDistribution n k) (x : Fin k → Vec n) : Vec n :=
  fun i => (∑ j, d.mass j*x j i)/d.total

theorem MassDistribution.center_affine {n k} (d : MassDistribution n k)
    (x : Fin k → Vec n) (o : Vec n) (Q : Mat n) :
    d.center (fun j => o+Q*ᵥx j)=o+Q*ᵥd.center x := by
  funext i
  change (∑ j, d.mass j*(o i+∑ l, Q i l*x j l))/d.total =
    o i+∑ l, Q i l*((∑ j, d.mass j*x j l)/d.total)
  simp_rw [mul_add,Finset.mul_sum,Finset.sum_add_distrib]
  have hx : (∑ j, ∑ l, d.mass j*(Q i l*x j l))=
      ∑ l, Q i l*(∑ j, d.mass j*x j l) := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro l _
    rw [Finset.mul_sum]
    exact Finset.sum_congr rfl (fun j _ => by ring)
  rw [hx,← Finset.sum_mul,← d.total_eq,add_div,mul_div_cancel_left₀ _ d.total_positive.ne']
  simp [Finset.sum_div,mul_div_assoc,Finset.mul_sum]

theorem motion_eq_of_position {n} (q r : Motion n) (h : ∀ t, q.position t=r.position t) : q=r := by
  have hv : q.velocity=r.velocity := by
    funext t i
    have hp : (fun s => q.position s i)=(fun s => r.position s i) :=
      funext (fun s => congrFun (h s) i)
    exact ((q.position_derivative t i).congr_of_eventuallyEq (Filter.Eventually.of_forall (fun s => (congrFun hp s).symm))).unique
      (r.position_derivative t i)
  have ha : q.acceleration=r.acceleration := by
    funext t i
    have hq := q.velocity_derivative t i
    rw [hv] at hq
    exact hq.unique (r.velocity_derivative t i)
  cases q
  cases r
  simp_all
  exact funext h

theorem MassDistribution.center_fromBase {n k} (d : MassDistribution n k)
    (f : Frame n) (t : ℝ) (x : Fin k → Vec n) :
    d.center (fun j => f.fromBase t (x j))=f.fromBase t (d.center x) := by
  have h : (fun j => f.fromBase t (x j))=
      (fun j => -((f.basis t).transpose*ᵥf.origin.position t)+(f.basis t).transpose*ᵥx j) := by
    funext j
    simp only [Frame.fromBase,mulVec_sub]
    abel
  rw [h,d.center_affine]
  simp only [Frame.fromBase,mulVec_sub]
  abel

def MassDistribution.motion {n k} (d : MassDistribution n k) (q : Fin k → Motion n) : Motion n where
  position t := d.center (fun j => (q j).position t)
  velocity t := d.center (fun j => (q j).velocity t)
  acceleration t := d.center (fun j => (q j).acceleration t)
  position_derivative t i := by
    convert (HasDerivAt.sum (u := Finset.univ)
      (fun j _ => ((q j).position_derivative t i).const_mul (d.mass j))).div_const d.total using 1
    · funext s
      simp [center,Finset.sum_apply]
    · rfl
  velocity_derivative t i := by
    convert (HasDerivAt.sum (u := Finset.univ)
      (fun j _ => ((q j).velocity_derivative t i).const_mul (d.mass j))).div_const d.total using 1
    · funext s
      simp [center,Finset.sum_apply]
    · rfl

theorem MassDistribution.center_law {n k} (d : MassDistribution n k)
    (q : Fin k → Motion n) (force : Fin k → ℝ → Vec n)
    (h : ∀ j, SecondLaw (d.mass j) (q j) (force j)) :
    SecondLaw d.total (d.motion q) (fun t i => ∑ j, force j t i) := by
  intro t i
  dsimp [motion,center]
  rw [mul_div_cancel₀ _ d.total_positive.ne']
  exact Finset.sum_congr rfl (fun j _ => h j t i)

theorem MassDistribution.internal_cancel {n k} (d : MassDistribution n k)
    (q : Fin k → Motion n) (external : Fin k → ℝ → Vec n)
    (internal : Fin k → Fin k → ℝ → Vec n)
    (third : ∀ j l t i, internal j l t i = -internal l j t i)
    (law : ∀ j, SecondLaw (d.mass j) (q j)
      (fun t i => external j t i+∑ l, internal j l t i)) :
    SecondLaw d.total (d.motion q) (fun t i => ∑ j, external j t i) := by
  intro t i
  have h := d.center_law q _ law t i
  have hc : ∑ j, ∑ l, internal j l t i=0 := by
    have hs : (∑ j, ∑ l, internal j l t i)=-(∑ j, ∑ l, internal j l t i) := by
      calc
        _ = ∑ l, ∑ j, internal j l t i := Finset.sum_comm
        _ = ∑ l, ∑ j, -internal l j t i := by
          apply Finset.sum_congr rfl
          intro l _
          exact Finset.sum_congr rfl (fun j _ => third j l t i)
        _ = _ := by simp
    linarith
  simpa [Finset.sum_add_distrib,hc] using h

def RigidBody.materialMotion {n k} (b : RigidBody n (Fin k)) (j : Fin k) : Motion n :=
  b.frame.observe (b.pose.lift (constantForce 1 (b.reference j) 0 0))

def RigidBody.asPoint {n k} (b : RigidBody n (Fin k)) (d : MassDistribution n k) : PointParticle n where
  entity := b.entity
  frame := b.frame
  mass := d.total
  mass_positive := d.total_positive
  motion := d.motion b.materialMotion

/-- Explicit cross-representation constructor: identity and frame are retained;
only the center-of-mass observable is claimed exact. -/
theorem RigidBody.point_projection {n k} (b : RigidBody n (Fin k)) (d : MassDistribution n k) :
    (b.asPoint d).entity=b.entity ∧ (b.asPoint d).frame=b.frame ∧
    (b.asPoint d).mass=∑ j, d.mass j ∧
    ∀ t, (b.asPoint d).motion.position t=d.center (b.position t) := by
  refine ⟨rfl,rfl,d.total_eq,?_⟩
  intro t
  simp [asPoint,MassDistribution.motion,materialMotion,Frame.observe,Frame.lift,constantForce]
  rfl

theorem RigidBody.represents_projection {n k} (b : RigidBody n (Fin k)) (d : MassDistribution n k)
    (scene : Scene) (original : Entity) (h : Represents scene original b.entity) :
    Represents scene original (b.asPoint d).entity := h

theorem RigidBody.center_position {n k} (b : RigidBody n (Fin k)) (d : MassDistribution n k) (t : ℝ) :
    (b.asPoint d).motion.position t=b.frame.fromBase t (b.pose.toBase t (d.center b.reference)) := by
  rw [(b.point_projection d).2.2.2 t]
  change d.center (fun j => b.frame.fromBase t (b.pose.toBase t (b.reference j)))=_
  rw [d.center_fromBase]
  congr 1
  exact d.center_affine b.reference (b.pose.origin.position t) (b.pose.basis t)

theorem RigidBody.centered_motion {n k} (b : RigidBody n (Fin k)) (d : MassDistribution n k)
    (h : d.center b.reference=0) : (b.asPoint d).motion=b.frame.observe b.pose.origin := by
  apply motion_eq_of_position
  intro t
  rw [b.center_position d t,h]
  simp [Frame.toBase,Frame.observe]

def inertia {k} (d : MassDistribution 3 k) (r : Fin k → Vec 3) : Mat 3 :=
  fun i j => ∑ p, d.mass p*((if i=j then squared (r p) else 0)-r p i*r p j)

theorem inertia_symmetric {k} (d : MassDistribution 3 k) (r : Fin k → Vec 3) :
    (inertia d r).transpose=inertia d r := by
  ext i j
  simp only [Matrix.transpose_apply,inertia]
  apply Finset.sum_congr rfl
  intro p _
  by_cases h : i=j
  · subst j; rfl
  · simp [h,Ne.symm h,mul_comm]

def rotationalEnergy {k} (d : MassDistribution 3 k) (r : Fin k → Vec 3) (Ω : Vec 3) :=
  (1/2:ℝ)*(Ω ⬝ᵥ (inertia d r*ᵥΩ))

def cross (v w : Vec 3) : Vec 3 :=
  ![v 1*w 2-v 2*w 1,v 2*w 0-v 0*w 2,v 0*w 1-v 1*w 0]

theorem cross_norm_identity (v w : Vec 3) :
    squared (cross v w)=squared v*squared w-(v ⬝ᵥ w)^2 := by
  simp [squared,cross,dotProduct,Fin.sum_univ_succ,Matrix.vecHead,Matrix.vecTail]
  ring

theorem inertia_action {k} (d : MassDistribution 3 k) (r : Fin k → Vec 3) (Ω : Vec 3) :
    inertia d r*ᵥΩ=fun i => ∑ p, d.mass p*(squared (r p)*Ω i-(r p ⬝ᵥ Ω)*r p i) := by
  ext i
  simp only [Matrix.mulVec,dotProduct,inertia,Finset.sum_mul]
  rw [Finset.sum_comm]
  apply Finset.sum_congr rfl
  intro p _
  fin_cases i <;> simp [squared,dotProduct,Fin.sum_univ_succ] <;> ring

theorem rotational_energy {k} (d : MassDistribution 3 k) (r : Fin k → Vec 3) (Ω : Vec 3) :
    rotationalEnergy d r Ω=∑ p, d.mass p/2*squared (cross Ω (r p)) := by
  rw [rotationalEnergy,inertia_action]
  simp only [dotProduct,Finset.mul_sum,Finset.sum_mul]
  rw [Finset.sum_comm]
  apply Finset.sum_congr rfl
  intro p _
  rw [cross_norm_identity]
  simp [squared,dotProduct,Fin.sum_univ_succ]
  ring

theorem rotational_energy_nonnegative {k} (d : MassDistribution 3 k)
    (r : Fin k → Vec 3) (Ω : Vec 3) : 0 ≤ rotationalEnergy d r Ω := by
  rw [rotational_energy]
  apply Finset.sum_nonneg
  intro p _
  apply mul_nonneg (div_nonneg (d.positive p).le (by norm_num))
  simpa [squared,dotProduct] using Finset.sum_nonneg (s := Finset.univ)
    (fun i _ => mul_self_nonneg (cross Ω (r p) i))

theorem rotational_angular_momentum {k} (d : MassDistribution 3 k)
    (r : Fin k → Vec 3) (Ω : Vec 3) :
    (fun i => ∑ p, d.mass p*cross (r p) (cross Ω (r p)) i)=inertia d r*ᵥΩ := by
  rw [inertia_action]
  ext i
  apply Finset.sum_congr rfl
  intro p _
  congr 1
  fin_cases i <;> simp [cross,squared,dotProduct,Fin.sum_univ_succ,Matrix.vecHead,Matrix.vecTail] <;> ring

def torque {k} (r force : Fin k → Vec 3) := fun i => ∑ p, cross (r p) (force p) i

end
end PhysHorizon.Bodies
