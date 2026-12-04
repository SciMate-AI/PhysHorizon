module

public import PhysHorizon.Modeling
public import PhysHorizon.Behavior
public import PhysHorizon.Coordinates
public import PhysHorizon.Canonical

/-! Reusable mechanics builders. A problem quantifies over motions; constructing
a model never requires a solution, uniqueness or a conservation conclusion.
Physical laws remain predicates, not global axioms. -/
@[expose] public section
namespace PhysHorizon.MechanicalModels
noncomputable section
open PhysHorizon.Newton PhysHorizon.Modeling PhysHorizon.Analytical

structure Context (S O : Type*) where
  scene : S → PhysHorizon.Scenario.World
  scenario : PhysHorizon.Scenario.Formula
  assumptions : S → Prop
  horizon : S → Prop
  observe : S → O

def Context.withLaws {S O} (c : Context S O) (law : S → Prop) : Model S O :=
  ⟨c.scene, c.scenario, c.assumptions, c.horizon, law, c.observe⟩

def Context.pullback {S T O} (c : Context T O) (f : S → T) : Context S O :=
  ⟨c.scene ∘ f, c.scenario, c.assumptions ∘ f, c.horizon ∘ f, c.observe ∘ f⟩

def Context.restrict {S O} (c : Context S O) (P : S → Prop) : Context S O :=
  { c with assumptions := fun s => c.assumptions s ∧ P s }

theorem realizes_withLaws {S O} (c : Context S O) (L : S → Prop) (s : S) :
    (c.withLaws L).realizes s ↔
      PhysHorizon.Scenario.denote (c.scene s) c.scenario ∧
        c.assumptions s ∧ c.horizon s ∧ L s := Iff.rfl

def initial {n} (t0 : ℝ) (x v : Vec n) (q : Motion n) : Prop :=
  q.position t0=x ∧ q.velocity t0=v

structure Particle (n : ℕ) where
  mass : ℝ
  mass_positive : 0<mass
  domain : Set ℝ
  force : Motion n → ℝ → Vec n

def Particle.law {n} (p : Particle n) (q : Motion n) : Prop :=
  ∀ t ∈ p.domain, ∀ i, p.mass*q.acceleration t i=p.force q t i

def Particle.model {n O} (p : Particle n) (c : Context (Motion n) O) :
    Model (Motion n) O := c.withLaws p.law

/-- Reuse the existing physical object type when interpreting a candidate.
The model specification itself does not contain that candidate motion. -/
def Particle.asObject {n} (p : Particle n) (entity : PhysHorizon.Bodies.Entity)
    (frame : PhysHorizon.Frames.Frame n) (q : Motion n) : PhysHorizon.Bodies.PointParticle n :=
  ⟨entity,frame,p.mass,p.mass_positive,q⟩

theorem Particle.realizes {n O} (p : Particle n) (c : Context (Motion n) O) (q : Motion n) :
    (p.model c).realizes q ↔
      PhysHorizon.Scenario.denote (c.scene q) c.scenario ∧
        c.assumptions q ∧ c.horizon q ∧ p.law q := Iff.rfl

/-- Shared context transport for equivalent representations of the same motion. -/
def equivalentLaws {S O} (c : Context S O) (L K : S → Prop)
    (equiv : ∀ s, L s ↔ K s) : Refinement (c.withLaws L) (c.withLaws K) where
  map := id
  valid s hs := ⟨hs.1, hs.2.1, hs.2.2.1, (equiv s).mp hs.2.2.2⟩
  observable _ _ := rfl

def naturalParticle {n} (m : ℝ) (hm : 0<m) (D : Set ℝ) (g : Vec n → Vec n) :
    Particle n := ⟨m,hm,D,fun q t => -g (q.position t)⟩

def lagrangeModel {n O} (m : ℝ) (D : Set ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (c : Context (Motion n) O) : Model (Motion n) O :=
  c.withLaws (fun q => PhysHorizon.Lagrangian.EulerLagrangeOn
    (PhysHorizon.Coordinates.naturalJet m U g gradient) q D)

theorem natural_lagrange_laws {n} (m : ℝ) (hm : 0<m) (D : Set ℝ)
    (U : Vec n → ℝ) (g : Vec n → Vec n) (gradient : PotentialGradient U g) (q : Motion n) :
    (naturalParticle m hm D g).law q ↔
      PhysHorizon.Lagrangian.EulerLagrangeOn
        (PhysHorizon.Coordinates.naturalJet m U g gradient) q D :=
  (PhysHorizon.Coordinates.natural_euler_lagrange m U g gradient q D).symm

def newtonToLagrange {n O} (m : ℝ) (hm : 0<m) (D : Set ℝ)
    (U : Vec n → ℝ) (g : Vec n → Vec n) (gradient : PotentialGradient U g)
    (c : Context (Motion n) O) :
    Refinement ((naturalParticle m hm D g).model c) (lagrangeModel m D U g gradient c) :=
  equivalentLaws c _ _ (natural_lagrange_laws m hm D U g gradient)

def lagrangeToNewton {n O} (m : ℝ) (hm : 0<m) (D : Set ℝ)
    (U : Vec n → ℝ) (g : Vec n → Vec n) (gradient : PotentialGradient U g)
    (c : Context (Motion n) O) :
    Refinement (lagrangeModel m D U g gradient c) ((naturalParticle m hm D g).model c) :=
  equivalentLaws c _ _ (fun q => (natural_lagrange_laws m hm D U g gradient q).symm)

def naturalHamiltonian {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) : PhysHorizon.Canonical.Observable n where
  value z := naturalH m U z.1 z.2
  dq z := g z.1
  dp z := fun i => z.2 i/m
  derivative z := by
    let qmap : PhysHorizon.Canonical.Phase n →L[ℝ] Vec n := ContinuousLinearMap.fst ℝ _ _
    let pmap : PhysHorizon.Canonical.Phase n →L[ℝ] Vec n := ContinuousLinearMap.snd ℝ _ _
    have hkin := (HasFDerivAt.sum (u := Finset.univ) (fun i _ =>
      (((ContinuousLinearMap.proj i).hasFDerivAt.comp z pmap.hasFDerivAt).pow 2))).const_mul (1/(2*m))
    have hpot := (gradient z.1).comp z qmap.hasFDerivAt
    convert hkin.add hpot using 1
    · funext w
      simp [naturalH,pmap,Finset.sum_apply]
    · apply ContinuousLinearMap.ext
      rintro ⟨dx,dp⟩
      simp [qmap,pmap,PhysHorizon.Canonical.differential_apply,Finset.sum_apply,
        potentialDifferential,dotProductBilin,dotProduct,
        Finset.sum_add_distrib,Finset.mul_sum]
      rw [add_comm]
      congr 1
      apply Finset.sum_congr rfl
      intro i _
      ring

def uniformPotential {n} (F : Vec n) (x : Vec n) : ℝ := -(∑ i, F i*x i)
def uniformGradient {n} (F : Vec n) (_x : Vec n) : Vec n := -F

theorem uniform_gradient {n} (F : Vec n) :
    PotentialGradient (uniformPotential F) (uniformGradient F) := by
  intro x
  convert (potentialDifferential F).hasFDerivAt.neg using 1
  · rfl
  · apply ContinuousLinearMap.ext
    intro y
    simp [potentialDifferential,uniformGradient,dotProductBilin,dotProduct,Finset.sum_neg_distrib]

def hookePotential {n} (k : ℝ) (x : Vec n) : ℝ := k/2*∑ i, (x i)^2
def hookeGradient {n} (k : ℝ) (x : Vec n) : Vec n := fun i => k*x i

theorem hooke_gradient {n} (k : ℝ) :
    PotentialGradient (hookePotential (n := n) k) (hookeGradient k) := by
  intro x
  have hd := (HasFDerivAt.sum (u := Finset.univ) (fun i _ =>
    ((ContinuousLinearMap.proj i : Vec n →L[ℝ] ℝ).hasFDerivAt (x := x)).pow 2)).const_mul (k/2)
  convert hd using 1
  · funext y
    simp [hookePotential,Finset.sum_apply]
  · apply ContinuousLinearMap.ext
    intro y
    simp [hookeGradient,potentialDifferential,dotProductBilin,dotProduct,
      Finset.sum_apply,Finset.mul_sum]
    apply Finset.sum_congr rfl
    intro i _
    ring

/-- A sourced identity interpretation can be supplied in a general Context.
This convenience context has no extra relational assertions. -/
def initialContext {n} (x v : Vec n) : Context (Motion n) (Motion n) where
  scene _ := ⟨id,fun _ _ => False⟩
  scenario := .truth
  assumptions := initial 0 x v
  horizon _ := True
  observe := id

theorem constant_unique {n} (m : ℝ) (hm : 0<m) (q r : Motion n)
    {F : ℝ → Vec n} (hq : SecondLaw m q F)
    (hr : SecondLaw m r F)
    (x0 : q.position 0=r.position 0) (v0 : q.velocity 0=r.velocity 0) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, q.position t=r.position t ∧ q.velocity t=r.velocity t := by
  have hd := PhysHorizon.Frames.local_first_law m hm
    (PhysHorizon.Frames.relativeDifference q r) (fun _ => 0) 0 T
    (fun t _ i => by
      change m*(q.acceleration t i-r.acceleration t i)=0
      have h1 := hq t i
      have h2 := hr t i
      nlinarith)
    (fun _ _ _ => rfl)
  intro t ht
  have h := hd t ht
  constructor <;> ext i
  · have he := congrFun h.2 i
    simp [PhysHorizon.Frames.relativeDifference,x0,v0] at he
    linarith
  · have he := congrFun h.1 i
    simp [PhysHorizon.Frames.relativeDifference,v0] at he
    linarith

def phase {n} (m : ℝ) (q : Motion n) : PhysHorizon.Canonical.Curve n where
  point t := (q.position t,fun i => m*q.velocity t i)
  tangent t := (q.velocity t,fun i => m*q.acceleration t i)
  derivative t := (hasDerivAt_pi.mpr (q.position_derivative t)).prodMk
    (hasDerivAt_pi.mpr (fun i => (q.velocity_derivative t i).const_mul m))

def hamiltonModel {n O} (m : ℝ) (D : Set ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (c : Context (Motion n) O) : Model (Motion n) O :=
  c.withLaws (fun q => PhysHorizon.Canonical.HamiltonOn
    (naturalHamiltonian m U g gradient) (phase m q) D)

theorem natural_hamilton_laws {n} (m : ℝ) (hm : 0<m) (D : Set ℝ)
    (U : Vec n → ℝ) (g : Vec n → Vec n) (gradient : PotentialGradient U g) (q : Motion n) :
    (naturalParticle m hm D g).law q ↔ PhysHorizon.Canonical.HamiltonOn
      (naturalHamiltonian m U g gradient) (phase m q) D := by
  constructor
  · intro h t ht
    apply Prod.ext
    · ext i
      simp [phase,naturalHamiltonian,hm.ne']
    · ext i
      exact h t ht i
  · intro h t ht i
    exact congrFun (congrArg Prod.snd (h t ht)) i

def newtonToHamilton {n O} (m : ℝ) (hm : 0<m) (D : Set ℝ)
    (U : Vec n → ℝ) (g : Vec n → Vec n) (gradient : PotentialGradient U g)
    (c : Context (Motion n) O) :
    Refinement ((naturalParticle m hm D g).model c) (hamiltonModel m D U g gradient c) :=
  equivalentLaws c _ _ (natural_hamilton_laws m hm D U g gradient)

def hamiltonToNewton {n O} (m : ℝ) (hm : 0<m) (D : Set ℝ)
    (U : Vec n → ℝ) (g : Vec n → Vec n) (gradient : PotentialGradient U g)
    (c : Context (Motion n) O) :
    Refinement (hamiltonModel m D U g gradient c) ((naturalParticle m hm D g).model c) :=
  equivalentLaws c _ _ (fun q => (natural_hamilton_laws m hm D U g gradient q).symm)

structure ParticleSystem (n k : ℕ) where
  material : PhysHorizon.Bodies.MassDistribution n k
  domain : Set ℝ
  force : (Fin k → Motion n) → Fin k → ℝ → Vec n

def ParticleSystem.law {n k} (p : ParticleSystem n k) (qs : Fin k → Motion n) : Prop :=
  ∀ j t, t ∈ p.domain → ∀ i,
    p.material.mass j*(qs j).acceleration t i=p.force qs j t i

def ParticleSystem.model {n k O} (p : ParticleSystem n k)
    (c : Context (Fin k → Motion n) O) : Model (Fin k → Motion n) O := c.withLaws p.law

theorem center_law_on {n k} (p : ParticleSystem n k) (qs : Fin k → Motion n)
    (law : p.law qs) : ∀ t ∈ p.domain, ∀ i,
    p.material.total*(p.material.motion qs).acceleration t i=∑ j, p.force qs j t i := by
  intro t ht i
  dsimp [PhysHorizon.Bodies.MassDistribution.motion,PhysHorizon.Bodies.MassDistribution.center]
  rw [mul_div_cancel₀ _ p.material.total_positive.ne']
  exact Finset.sum_congr rfl (fun j _ => law j t ht i)

/-- A coarse force needs an actual closure theorem. Projection alone cannot
assert that a center-of-mass law is autonomous. Microscopic restrictions stay. -/
def centerRefinement {n k O} (p : ParticleSystem n k)
    (F : Motion n → ℝ → Vec n) (c : Context (Motion n) O)
    (micro : (Fin k → Motion n) → Prop)
    (closure : ∀ qs, micro qs → p.law qs → ∀ t ∈ p.domain, ∀ i,
      (∑ j, p.force qs j t i)=F (p.material.motion qs) t i) :
    Refinement (p.model ((c.pullback p.material.motion).restrict micro))
      ((Particle.mk p.material.total p.material.total_positive p.domain F).model c) where
  map := p.material.motion
  valid qs hs := ⟨hs.1,hs.2.1.1,hs.2.2.1,fun t ht i =>
    (center_law_on p qs hs.2.2.2 t ht i).trans (closure qs hs.2.1.2 hs.2.2.2 t ht i)⟩
  observable _ _ := rfl

/-- Existence is separate from model definition, and prevents empty-model
certification when a universal observation is requested. -/
theorem certify {S O} (m : Model S O) (obs : O → Prop)
    (exists_state : ∃ s, m.realizes s)
    (guarantee : ∀ s, m.realizes s → obs (m.observe s)) :
    PhysHorizon.Behavior.CertifiedObservation m.realizes m.observe obs :=
  ⟨exists_state,guarantee⟩

end
end PhysHorizon.MechanicalModels
