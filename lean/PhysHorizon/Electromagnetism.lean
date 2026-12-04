module

public import PhysHorizon.Continuum
public import PhysHorizon.Modeling
public import PhysHorizon.MechanicalModels
public import Mathlib.Analysis.Calculus.FDeriv.Symmetric

/-! Smooth Cartesian electrodynamics. Fields, sources, constitutive choices and
Maxwell laws are separate objects. Derivatives are genuine Frechet derivatives;
no differential identity is supplied as an assumed field property. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.Electromagnetism
noncomputable section
open scoped ContDiff
open PhysHorizon.Newton Matrix

abbrev Event := PhysHorizon.Continuum.SpaceTime 3

structure Scalar where
  value : Event → ℝ
  smooth : ContDiff ℝ ∞ value

abbrev Vector := Fin 3 → Scalar

def Scalar.const (a : ℝ) : Scalar := ⟨fun _ => a, contDiff_const⟩
def Scalar.add (f g : Scalar) : Scalar := ⟨fun z => f.value z+g.value z, f.smooth.add g.smooth⟩
def Scalar.neg (f : Scalar) : Scalar := ⟨fun z => -f.value z, f.smooth.neg⟩
def Scalar.sub (f g : Scalar) : Scalar := f.add g.neg
def Scalar.scale (a : ℝ) (f : Scalar) : Scalar := ⟨fun z => a*f.value z, contDiff_const.mul f.smooth⟩
def Scalar.mul (f g : Scalar) : Scalar := ⟨fun z => f.value z*g.value z, f.smooth.mul g.smooth⟩
@[simp] theorem scalar_mul_value (f g : Scalar) (z : Event) : (f.mul g).value z=f.value z*g.value z := rfl
@[simp] theorem scalar_const_value (a : ℝ) (z : Event) : (Scalar.const a).value z=a := rfl

@[simp] theorem scalar_add_value (f g : Scalar) (z : Event) : (f.add g).value z=f.value z+g.value z := rfl
@[simp] theorem scalar_neg_value (f : Scalar) (z : Event) : f.neg.value z= -f.value z := rfl
@[simp] theorem scalar_sub_value (f g : Scalar) (z : Event) : (f.sub g).value z=f.value z-g.value z := rfl
@[simp] theorem scalar_scale_value (a : ℝ) (f : Scalar) (z : Event) : (f.scale a).value z=a*f.value z := rfl

def directional (v : Event) (f : Scalar) : Scalar where
  value z := fderiv ℝ f.value z v
  smooth := (f.smooth.fderiv_right (m := ∞) (by simp)).clm_apply contDiff_const

def dt (f : Scalar) : Scalar := directional (1,0) f
def dx (i : Fin 3) (f : Scalar) : Scalar := directional (0,Pi.single i 1) f
def vectorValue (F : Vector) (z : Event) : Vec 3 := fun i => (F i).value z
def zeroVector : Vector := fun _ => Scalar.const 0
def addVector (F G : Vector) : Vector := fun i => (F i).add (G i)
def scaleVector (a : ℝ) (F : Vector) : Vector := fun i => (F i).scale a
def timeVector (F : Vector) : Vector := fun i => dt (F i)
def grad (f : Scalar) : Vector := fun i => dx i f
def div (F : Vector) : Scalar := ((dx 0 (F 0)).add (dx 1 (F 1))).add (dx 2 (F 2))
def curl (F : Vector) : Vector := fun i =>
  if i=0 then (dx 1 (F 2)).sub (dx 2 (F 1))
  else if i=1 then (dx 2 (F 0)).sub (dx 0 (F 2))
  else (dx 0 (F 1)).sub (dx 1 (F 0))

theorem partial_commute (u v : Event) (f : Scalar) (z : Event) :
    (directional u (directional v f)).value z=(directional v (directional u f)).value z := by
  have hd : DifferentiableAt ℝ (fderiv ℝ f.value) z :=
    (f.smooth.fderiv_right (m := ∞) (by simp)).differentiable (by simp) z
  change fderiv ℝ (fun y => fderiv ℝ f.value y v) z u=
    fderiv ℝ (fun y => fderiv ℝ f.value y u) z v
  simp only [fderiv_clm_apply hd (differentiableAt_const _)]
  simp
  exact f.smooth.contDiffAt.isSymmSndFDerivAt (by norm_num) u v

theorem partial_add (v : Event) (f g : Scalar) (z : Event) :
    (directional v (f.add g)).value z=(directional v f).value z+(directional v g).value z := by
  simpa [directional,Scalar.add,Scalar.scale,smul_eq_mul,Pi.add_def] using congrArg (fun L : Event →L[ℝ] ℝ => L v)
    ((f.smooth.differentiable (by simp) z).hasFDerivAt.add
      (g.smooth.differentiable (by simp) z).hasFDerivAt).fderiv

theorem partial_scale (v : Event) (a : ℝ) (f : Scalar) (z : Event) :
    (directional v (f.scale a)).value z=a*(directional v f).value z := by
  simpa [directional,Scalar.add,Scalar.scale,smul_eq_mul,Pi.add_def] using congrArg (fun L : Event →L[ℝ] ℝ => L v)
    ((f.smooth.differentiable (by simp) z).hasFDerivAt.const_mul a).fderiv

theorem partial_neg (v : Event) (f : Scalar) (z : Event) :
    (directional v f.neg).value z= -(directional v f).value z := by
  simpa [directional,Scalar.neg] using congrArg (fun L : Event →L[ℝ] ℝ => L v)
    (f.smooth.differentiable (by simp) z).hasFDerivAt.neg.fderiv

theorem partial_sub (v : Event) (f g : Scalar) (z : Event) :
    (directional v (f.sub g)).value z=(directional v f).value z-(directional v g).value z := by
  simp only [Scalar.sub, partial_add, partial_neg, sub_eq_add_neg]

theorem partial_const (v : Event) (a : ℝ) (z : Event) :
    (directional v (Scalar.const a)).value z=0 := by simp [directional,Scalar.const]

theorem partial_mul (v : Event) (f g : Scalar) (z : Event) :
    (directional v (f.mul g)).value z=
      f.value z*(directional v g).value z+g.value z*(directional v f).value z := by
  simpa [directional,Scalar.mul,smul_eq_mul,Pi.mul_def] using
    congrArg (fun L : Event →L[ℝ] ℝ => L v)
      ((f.smooth.differentiable (by simp) z).hasFDerivAt.mul
        (g.smooth.differentiable (by simp) z).hasFDerivAt).fderiv

theorem div_curl (F : Vector) (z : Event) : (div (curl F)).value z=0 := by
  simp only [div,curl,scalar_add_value,show (0 : Fin 3) ≠ 1 by decide,show (1 : Fin 3) ≠ 0 by decide,show (2 : Fin 3) ≠ 0 by decide,show (2 : Fin 3) ≠ 1 by decide,ite_true,if_false,dx,partial_sub]
  have h0 := partial_commute (0,Pi.single 0 1) (0,Pi.single 1 1) (F 2) z
  have h1 := partial_commute (0,Pi.single 0 1) (0,Pi.single 2 1) (F 1) z
  have h2 := partial_commute (0,Pi.single 1 1) (0,Pi.single 2 1) (F 0) z
  linarith

theorem curl_grad (f : Scalar) (z : Event) : vectorValue (curl (grad f)) z=0 := by
  ext i
  fin_cases i <;> simp [vectorValue,curl,grad,scalar_sub_value,scalar_add_value,scalar_neg_value,dx,partial_commute]

structure Field where
  electric : Vector
  magnetic : Vector

structure Source where
  charge : Scalar
  current : Vector

structure Excitation where
  displacement : Vector
  intensity : Vector

/-- Positive, constant, homogeneous isotropic parameters, in declared SI units. -/
structure Medium where
  epsilon : ℝ
  mu : ℝ
  epsilon_positive : 0<epsilon
  mu_positive : 0<mu

def Medium.excitation (m : Medium) (F : Field) : Excitation :=
  ⟨scaleVector m.epsilon F.electric,scaleVector (1/m.mu) F.magnetic⟩

/-- Each equation is a law predicate, never an ambient axiom. -/
def MaxwellOn (F : Field) (G : Excitation) (S : Source) (D : Set Event) : Prop :=
  ∀ z ∈ D,
    (div G.displacement).value z=S.charge.value z ∧
    (div F.magnetic).value z=0 ∧
    (∀ i, (curl F.electric i).value z= -(dt (F.magnetic i)).value z) ∧
    (∀ i, (curl G.intensity i).value z=
      (S.current i).value z+(dt (G.displacement i)).value z)

def Medium.MaxwellOn (m : Medium) (F : Field) (S : Source) (D : Set Event) : Prop :=
  PhysHorizon.Electromagnetism.MaxwellOn F (m.excitation F) S D

def Source.ConservedOn (S : Source) (D : Set Event) : Prop :=
  ∀ z ∈ D, (dt S.charge).value z+(div S.current).value z=0

def model {O : Type*} (scene : Field → PhysHorizon.Scenario.World)
    (scenario : PhysHorizon.Scenario.Formula) (assumptions horizon : Field → Prop)
    (S : Source) (m : Medium) (D : Set Event) (observe : Field → O) :
    PhysHorizon.Modeling.Model Field O :=
  ⟨scene,scenario,assumptions,horizon,fun F => m.MaxwellOn F S D,observe⟩

theorem directional_congr_on {D : Set Event} (openD : IsOpen D)
    (f g : Scalar) (equal : ∀ z ∈ D, f.value z=g.value z)
    (z : Event) (hz : z ∈ D) (v : Event) :
    (directional v f).value z=(directional v g).value z := by
  have he : f.value =ᶠ[nhds z] g.value :=
    Filter.mem_of_superset (openD.mem_nhds hz) (fun x hx => equal x hx)
  exact congrArg (fun L : Event →L[ℝ] ℝ => L v) he.fderiv_eq

theorem div_time (F : Vector) (z : Event) :
    (div (timeVector F)).value z=(dt (div F)).value z := by
  simp only [div,timeVector,dt,dx,scalar_add_value,partial_add]
  rw [partial_commute _ _ (F 0),partial_commute _ _ (F 1),partial_commute _ _ (F 2)]

theorem div_add (F G : Vector) (z : Event) :
    (div (addVector F G)).value z=(div F).value z+(div G).value z := by
  simp only [div,addVector,dx,scalar_add_value,partial_add]
  ring

theorem div_scale (a : ℝ) (F : Vector) (z : Event) :
    (div (scaleVector a F)).value z=a*(div F).value z := by
  simp only [div,scaleVector,dx,scalar_add_value,partial_scale]
  ring

theorem curl_scale (a : ℝ) (F : Vector) (z : Event) :
    vectorValue (curl (scaleVector a F)) z=a • vectorValue (curl F) z := by
  ext i
  fin_cases i <;> simp [vectorValue,curl,scaleVector,dx,partial_scale] <;> ring

def crossField (F G : Vector) : Vector := fun i =>
  if i=0 then ((F 1).mul (G 2)).sub ((F 2).mul (G 1))
  else if i=1 then ((F 2).mul (G 0)).sub ((F 0).mul (G 2))
  else ((F 0).mul (G 1)).sub ((F 1).mul (G 0))

theorem div_cross (F G : Vector) (z : Event) :
    (div (crossField F G)).value z=
      vectorValue G z ⬝ᵥ vectorValue (curl F) z-
      vectorValue F z ⬝ᵥ vectorValue (curl G) z := by
  simp [div,crossField,curl,vectorValue,dx,partial_sub,partial_mul,
    dotProduct,Fin.sum_univ_succ]
  ring

def squaredField (F : Vector) : Scalar :=
  (((F 0).mul (F 0)).add ((F 1).mul (F 1))).add ((F 2).mul (F 2))

def energyDensity (m : Medium) (F : Field) : Scalar :=
  ((squaredField F.electric).scale (m.epsilon/2)).add
    ((squaredField F.magnetic).scale (1/(2*m.mu)))

def poynting (m : Medium) (F : Field) : Vector :=
  crossField F.electric (m.excitation F).intensity

theorem energy_derivative (m : Medium) (F : Field) (z : Event) :
    (dt (energyDensity m F)).value z=
      m.epsilon*(vectorValue F.electric z ⬝ᵥ vectorValue (timeVector F.electric) z)+
      (1/m.mu)*(vectorValue F.magnetic z ⬝ᵥ vectorValue (timeVector F.magnetic) z) := by
  simp [energyDensity,squaredField,dt,timeVector,vectorValue,partial_add,partial_scale,
    partial_mul,dotProduct,Fin.sum_univ_succ]
  ring

/-- Local energy balance for a constant isotropic medium, derived from actual
derivatives and Maxwell, with work density J dot E. -/
theorem poynting_balance (m : Medium) (F : Field) (S : Source)
    (D : Set Event) (law : m.MaxwellOn F S D) (z : Event) (hz : z ∈ D) :
    (dt (energyDensity m F)).value z+(div (poynting m F)).value z+
      vectorValue S.current z ⬝ᵥ vectorValue F.electric z=0 := by
  obtain ⟨_,_,faraday,ampere⟩ := law z hz
  rw [energy_derivative,poynting,div_cross]
  have hf : vectorValue (curl F.electric) z= -vectorValue (timeVector F.magnetic) z := by
    ext i; exact faraday i
  have ha : vectorValue (curl (m.excitation F).intensity) z=
      vectorValue S.current z+m.epsilon • vectorValue (timeVector F.electric) z := by
    ext i
    simpa only [Medium.excitation,scaleVector,dt,partial_scale,vectorValue,timeVector,
      Pi.add_apply,Pi.smul_apply,smul_eq_mul] using ampere i
  rw [hf,ha]
  simp [Medium.excitation,scaleVector,vectorValue,scalar_scale_value,timeVector,
    dotProduct,Fin.sum_univ_succ]
  ring

theorem div_congr_on {D : Set Event} (openD : IsOpen D)
    (F G : Vector) (equal : ∀ z ∈ D, vectorValue F z=vectorValue G z)
    (z : Event) (hz : z ∈ D) : (div F).value z=(div G).value z := by
  have hi (i : Fin 3) := directional_congr_on openD (F i) (G i)
    (fun x hx => congrFun (equal x hx) i) z hz (0,Pi.single i 1)
  change (dx 0 (F 0)).value z+(dx 1 (F 1)).value z+(dx 2 (F 2)).value z=
    (dx 0 (G 0)).value z+(dx 1 (G 1)).value z+(dx 2 (G 2)).value z
  rw [show (dx 0 (F 0)).value z=(dx 0 (G 0)).value z from hi 0,
    show (dx 1 (F 1)).value z=(dx 1 (G 1)).value z from hi 1,
    show (dx 2 (F 2)).value z=(dx 2 (G 2)).value z from hi 2]

/-- Continuity follows from Maxwell on an open domain; the displacement term
is retained. No charge-conservation premise is assumed. -/
theorem maxwell_charge_conservation (F : Field) (G : Excitation) (S : Source)
    (D : Set Event) (openD : IsOpen D) (law : MaxwellOn F G S D) :
    S.ConservedOn D := by
  intro z hz
  have hg := directional_congr_on openD (div G.displacement) S.charge
    (fun x hx => (law x hx).1) z hz (1,0)
  have ha := div_congr_on openD (curl G.intensity)
    (addVector S.current (timeVector G.displacement))
    (fun x hx => by ext i; exact (law x hx).2.2.2 i) z hz
  rw [div_curl,div_add,div_time] at ha
  change (dt (div G.displacement)).value z=(dt S.charge).value z at hg
  linarith

structure Potential where
  scalar : Scalar
  vector : Vector

def Potential.field (P : Potential) : Field where
  electric i := ((dx i P.scalar).add (dt (P.vector i))).neg
  magnetic := curl P.vector

def Potential.gauge (P : Potential) (chi : Scalar) : Potential where
  scalar := P.scalar.sub (dt chi)
  vector := addVector P.vector (grad chi)

theorem curl_time (F : Vector) (z : Event) :
    vectorValue (curl (timeVector F)) z=vectorValue (timeVector (curl F)) z := by
  ext i
  fin_cases i <;> simp [vectorValue,curl,timeVector,dt,dx,partial_sub,partial_commute]

theorem potential_no_monopoles (P : Potential) (z : Event) :
    (div P.field.magnetic).value z=0 := div_curl P.vector z

theorem potential_faraday (P : Potential) (z : Event) :
    ∀ i, (curl P.field.electric i).value z= -(dt (P.field.magnetic i)).value z := by
  intro i
  have h := congrFun (curl_time P.vector z) i
  have hc := congrFun (curl_grad P.scalar z) i
  fin_cases i <;> simp [vectorValue,curl,timeVector,grad,Potential.field,dt,dx,
    partial_add,partial_neg,partial_sub,scalar_sub_value,scalar_add_value,scalar_neg_value] at h hc ⊢ <;> linarith

/-- Gauge changes preserve actual E and B observations, not just equation names. -/
theorem gauge_invariant (P : Potential) (chi : Scalar) (z : Event) :
    vectorValue (P.gauge chi).field.electric z=vectorValue P.field.electric z ∧
    vectorValue (P.gauge chi).field.magnetic z=vectorValue P.field.magnetic z := by
  constructor
  · ext i
    simp only [vectorValue,Potential.field,Potential.gauge,addVector,grad,
      scalar_neg_value,scalar_add_value,dx,dt,partial_sub,partial_add]
    rw [partial_commute _ _ chi]
    ring
  · ext i
    have hc := congrFun (curl_grad chi z) i
    fin_cases i <;> simp [vectorValue,Potential.field,Potential.gauge,addVector,grad,
      curl,dx,partial_add,scalar_sub_value,scalar_add_value,scalar_neg_value] at hc ⊢ <;> linarith

def electrostaticField (phi : Scalar) : Field :=
  ⟨scaleVector (-1) (grad phi),zeroVector⟩

def laplacian (phi : Scalar) : Scalar := div (grad phi)

def PoissonOn (m : Medium) (phi rho : Scalar) (D : Set Event) : Prop :=
  ∀ z ∈ D, -m.epsilon*(laplacian phi).value z=rho.value z

theorem electrostatic_gauss_iff (m : Medium) (phi rho : Scalar) (D : Set Event) :
    (∀ z ∈ D, (div (m.excitation (electrostaticField phi)).displacement).value z=
      rho.value z) ↔ PoissonOn m phi rho D := by
  simp only [Medium.excitation,electrostaticField,div_scale,laplacian,PoissonOn]
  constructor <;> intro law z hz <;> have h := law z hz <;> nlinarith

/-- The exact observable cost of dropping the induced electric term. -/
theorem induction_error (P : Potential) (z : Event) (i : Fin 3) :
    |(P.field.electric i).value z-((electrostaticField P.scalar).electric i).value z|=
      |(dt (P.vector i)).value z| := by
  simp only [Potential.field,electrostaticField,scaleVector,grad,scalar_neg_value,scalar_add_value,scalar_scale_value]
  have he (a b : ℝ) : -(a+b)- -1*a= -b := by ring
  rw [he,abs_neg]

theorem induction_bound (P : Potential) (z : Event) (i : Fin 3) (eps : ℝ)
    (budget : |(dt (P.vector i)).value z|≤eps) :
    |(P.field.electric i).value z-((electrostaticField P.scalar).electric i).value z|≤eps := by
  rw [induction_error]
  exact budget

/-- Two observations of the same potential state in a fixed representation.
The target is an electric-field approximation, not an assertion that it solves
the full static Maxwell system. The explicit induction bound is the Horizon. -/
def inductionView (base : PhysHorizon.Modeling.Model Potential ℝ)
    (z : Event) (i : Fin 3) (eps : ℝ) (retainInduction : Bool) :
    PhysHorizon.Modeling.Model Potential ℝ :=
  { base with
    horizon := fun P => base.horizon P ∧ |(dt (P.vector i)).value z|≤eps
    observe := fun P => if retainInduction then (P.field.electric i).value z
      else ((electrostaticField P.scalar).electric i).value z }

def inductionApproximation (base : PhysHorizon.Modeling.Model Potential ℝ)
    (z : Event) (i : Fin 3) (eps : ℝ) :
    PhysHorizon.Modeling.Approximation (inductionView base z i eps true)
      (inductionView base z i eps false) eps where
  relation P Q := P=Q
  total P h := ⟨P,h,rfl⟩
  bound P Q h _ equal := by
    subst Q
    simpa [inductionView,Real.dist_eq] using
      induction_bound P z i eps h.2.2.1.2

def StaticOn (F : Field) (G : Excitation) (S : Source) (D : Set Event) : Prop :=
  ∀ z ∈ D, (div G.displacement).value z=S.charge.value z ∧
    (div F.magnetic).value z=0 ∧
    (∀ i, (curl F.electric i).value z=0) ∧
    (∀ i, (curl G.intensity i).value z=(S.current i).value z)

def SteadyOn (F : Field) (G : Excitation) (D : Set Event) : Prop :=
  ∀ z ∈ D, ∀ i, (dt (F.electric i)).value z=0 ∧
    (dt (F.magnetic i)).value z=0 ∧ (dt (G.displacement i)).value z=0 ∧
    (dt (G.intensity i)).value z=0

theorem static_maxwell_iff (F : Field) (G : Excitation) (S : Source)
    (D : Set Event) (steady : SteadyOn F G D) :
    MaxwellOn F G S D ↔ StaticOn F G S D := by
  constructor <;> intro law z hz
  · obtain ⟨hd,hb,hf,ha⟩ := law z hz
    exact ⟨hd,hb,fun i => by simpa [(steady z hz i).2.1] using hf i,
      fun i => by simpa [(steady z hz i).2.2.1] using ha i⟩

  · obtain ⟨hd,hb,hf,ha⟩ := law z hz
    exact ⟨hd,hb,fun i => by simpa [(steady z hz i).2.1] using hf i,
      fun i => by simpa [(steady z hz i).2.2.1] using ha i⟩

/-- Reuse the same scene, field state, context and observer. Only the law
presentation changes, under an explicit steady-Horizon premise. -/
def steadyModel {O : Type*} (base : PhysHorizon.Modeling.Model Field O)
    (response : Field → Excitation) (S : Source) (D : Set Event) :
    PhysHorizon.Modeling.Model Field O :=
  { base with laws := fun F => base.laws F ∧ SteadyOn F (response F) D ∧ MaxwellOn F (response F) S D }

def staticModel {O : Type*} (base : PhysHorizon.Modeling.Model Field O)
    (response : Field → Excitation) (S : Source) (D : Set Event) :
    PhysHorizon.Modeling.Model Field O :=
  { base with laws := fun F => base.laws F ∧ SteadyOn F (response F) D ∧ StaticOn F (response F) S D }

def steadyToStatic {O : Type*} (base : PhysHorizon.Modeling.Model Field O)
    (response : Field → Excitation) (S : Source) (D : Set Event) :
    PhysHorizon.Modeling.Refinement (steadyModel base response S D)
      (staticModel base response S D) where
  map := id
  valid F h := ⟨h.1,h.2.1,h.2.2.1,h.2.2.2.1,h.2.2.2.2.1,
    (static_maxwell_iff F (response F) S D h.2.2.2.2.1).mp h.2.2.2.2.2⟩
  observable _ _ := rfl

def staticToSteady {O : Type*} (base : PhysHorizon.Modeling.Model Field O)
    (response : Field → Excitation) (S : Source) (D : Set Event) :
    PhysHorizon.Modeling.Refinement (staticModel base response S D)
      (steadyModel base response S D) where
  map := id
  valid F h := ⟨h.1,h.2.1,h.2.2.1,h.2.2.2.1,h.2.2.2.2.1,
    (static_maxwell_iff F (response F) S D h.2.2.2.2.1).mpr h.2.2.2.2.2⟩
  observable _ _ := rfl

def lorentz (charge : ℝ) (F : Field) (z : Event) (v : Vec 3) : Vec 3 :=
  fun i => charge*((F.electric i).value z+
    PhysHorizon.Bodies.cross v (vectorValue F.magnetic z) i)

/-- Charge decorates an already-defined particle; no trajectory is solved
or smuggled into the model specification. -/
structure ChargedParticle where
  particle : PhysHorizon.Bodies.PointParticle 3
  charge : ℝ

def lorentzLaw (mass charge : ℝ) (F : Field) (q : Motion 3) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, ∀ i, mass*q.acceleration t i=
    lorentz charge F (t,q.position t) (q.velocity t) i

def lorentzParticle (mass : ℝ) (positive : 0<mass) (charge : ℝ)
    (F : Field) (D : Set ℝ) : PhysHorizon.MechanicalModels.Particle 3 :=
  ⟨mass,positive,D,fun q t => lorentz charge F (t,q.position t) (q.velocity t)⟩

theorem lorentz_particle_law (mass : ℝ) (positive : 0<mass) (charge : ℝ)
    (F : Field) (D : Set ℝ) (q : Motion 3) :
    (lorentzParticle mass positive charge F D).law q ↔ lorentzLaw mass charge F q D := Iff.rfl

theorem lorentz_power (charge : ℝ) (F : Field) (z : Event) (v : Vec 3) :
    lorentz charge F z v ⬝ᵥ v=charge*(vectorValue F.electric z ⬝ᵥ v) := by
  simp [lorentz,PhysHorizon.Bodies.cross,vectorValue,dotProduct,Fin.sum_univ_succ]
  ring

theorem charged_kinetic_power (mass charge : ℝ) (F : Field) (q : Motion 3)
    (law : lorentzLaw mass charge F q Set.univ) (t : ℝ) :
    HasDerivAt (kinetic mass q)
      (charge*(vectorValue F.electric (t,q.position t) ⬝ᵥ q.velocity t)) t := by
  have h := kinetic_derivative mass q
    (fun s => lorentz charge F (s,q.position s) (q.velocity s))
    (fun s i => law s (Set.mem_univ s) i) t
  change HasDerivAt (kinetic mass q)
    (lorentz charge F (t,q.position t) (q.velocity t) ⬝ᵥ q.velocity t) t at h
  rw [lorentz_power] at h
  exact h

theorem electric_force_error (charge : ℝ) (P : Potential)
    (z : Event) (i : Fin 3) :
    |charge*(P.field.electric i).value z-
      charge*((electrostaticField P.scalar).electric i).value z|=
      |charge| * |(dt (P.vector i)).value z| := by
  rw [← mul_sub,abs_mul,induction_error]

theorem electric_force_bound (charge : ℝ) (P : Potential)
    (z : Event) (i : Fin 3) (eps : ℝ)
    (bound : |(dt (P.vector i)).value z|≤eps) :
    |charge*(P.field.electric i).value z-
      charge*((electrostaticField P.scalar).electric i).value z|≤|charge| * eps := by
  rw [electric_force_error]
  exact mul_le_mul_of_nonneg_left bound (abs_nonneg _)

def uniformField (E B : Vec 3) : Field :=
  ⟨fun i => Scalar.const (E i),fun i => Scalar.const (B i)⟩
def noSource : Source := ⟨Scalar.const 0,zeroVector⟩

theorem uniform_maxwell (m : Medium) (E B : Vec 3) (D : Set Event) :
    m.MaxwellOn (uniformField E B) noSource D := by
  intro z hz
  constructor
  · simp [Medium.excitation,uniformField,div,scaleVector,dx,partial_scale,partial_const,noSource]
  constructor
  · simp [uniformField,div,dx,partial_const]
  constructor
  · intro i
    fin_cases i <;> simp [uniformField,curl,dt,dx,partial_sub,partial_const]
  · intro i
    fin_cases i <;> simp [Medium.excitation,uniformField,curl,scaleVector,dt,dx,
      partial_sub,partial_scale,partial_const,noSource,zeroVector]

/-- Explicit nonempty behavior for an actual field model, independent of any
claim that arbitrary initial and boundary data admit a global solution. -/
theorem uniform_exists (m : Medium) (D : Set Event) :
    ∃ F : Field, m.MaxwellOn F noSource D :=
  ⟨uniformField 0 0,uniform_maxwell m 0 0 D⟩

/-- Classical stationary interface, normal pointing from minus to plus.
Fields are the supplied one-sided smooth traces; no trace-existence claim is
hidden in this object. Surface currents and charges remain independent data. -/
structure Interface where
  normal : Vec 3
  normal_unit : normal ⬝ᵥ normal=1
  surfaceCharge : Scalar
  surfaceCurrent : Vector

def Interface.BoundaryOn (I : Interface) (minus plus : Field)
    (minusResponse plusResponse : Excitation) (surface : Set Event) : Prop :=
  ∀ z ∈ surface,
    I.normal ⬝ᵥ (vectorValue plusResponse.displacement z-
      vectorValue minusResponse.displacement z)=I.surfaceCharge.value z ∧
    I.normal ⬝ᵥ (vectorValue plus.magnetic z-vectorValue minus.magnetic z)=0 ∧
    PhysHorizon.Bodies.cross I.normal
      (vectorValue plus.electric z-vectorValue minus.electric z)=0 ∧
    PhysHorizon.Bodies.cross I.normal
      (vectorValue plusResponse.intensity z-vectorValue minusResponse.intensity z)=
        vectorValue I.surfaceCurrent z

end
end PhysHorizon.Electromagnetism
