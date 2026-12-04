module

public import PhysHorizon.ControlVolumes

/-! Compressible conservative momentum, viscous kinetic-energy transport,
planar circulation and material free surfaces, all over actual field jets.
These are identities/laws on their declared domain, not global existence
claims for the compressible or free-boundary Navier--Stokes problem. -/
set_option autoImplicit false
set_option maxHeartbeats 3000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.FluidTransport
noncomputable section
open PhysHorizon.Newton PhysHorizon.Continuum PhysHorizon.Analytical Matrix Finset

def constantField {n : ℕ} (c : ℝ) : ScalarField n where
  value _ := c
  dt _ := 0
  grad _ := 0
  derivative z := by
    convert hasFDerivAt_const c z using 1
    apply ContinuousLinearMap.ext
    intro w
    simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct]

def addField {n : ℕ} (f g : ScalarField n) : ScalarField n where
  value z := f.value z+g.value z
  dt z := f.dt z+g.dt z
  grad z := f.grad z+g.grad z
  derivative z := by
    convert (f.derivative z).add (g.derivative z) using 1
    apply ContinuousLinearMap.ext
    intro w
    simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,
      add_mul,Finset.sum_add_distrib]
    ring

def scaleField {n : ℕ} (c : ℝ) (f : ScalarField n) : ScalarField n := (constantField c).mul f

def sumField {n k : ℕ} (f : Fin k → ScalarField n) : ScalarField n where
  value z := ∑ i, (f i).value z
  dt z := ∑ i, (f i).dt z
  grad z j := ∑ i, (f i).grad z j
  derivative z := by
    convert HasFDerivAt.sum (u := Finset.univ) (fun i _ => (f i).derivative z) using 1
    · funext w
      simp [Finset.sum_apply]
    · apply ContinuousLinearMap.ext
      intro w
      simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,
        Finset.sum_add_distrib,Finset.sum_mul,Finset.mul_sum,Finset.sum_apply]
      rw [Finset.sum_comm]

def kinetic {n : ℕ} (v : VectorField n) : ScalarField n :=
  scaleField (1/2) (sumField (fun i => (v i).mul (v i)))

theorem material_kinetic {n : ℕ} (v : VectorField n) (z : SpaceTime n) :
    material v (kinetic v) z=∑ i, (v i).value z*material v (v i) z := by
  have ht : (kinetic v).dt z=∑ i, (v i).value z*(v i).dt z := by
    simp [kinetic,scaleField,constantField,ScalarField.mul,sumField,Finset.sum_add_distrib]
    ring
  have hg (j : Fin n) : (kinetic v).grad z j=∑ i, (v i).value z*(v i).grad z j := by
    simp [kinetic,scaleField,constantField,ScalarField.mul,sumField,Finset.sum_add_distrib]
    ring
  simp only [material,ht,hg,mul_add,Finset.sum_add_distrib]
  congr 1
  simp_rw [Finset.sum_mul,Finset.mul_sum]
  rw [Finset.sum_comm]
  apply Finset.sum_congr rfl
  intro i _
  apply Finset.sum_congr rfl
  intro j _
  ring

def momentumFlux {n : ℕ} (rho : ScalarField n) (v : VectorField n) (i : Fin n) : VectorField n :=
  fun j => (rho.mul (v i)).mul (v j)

theorem compressible_momentum_identity {n : ℕ} (rho : ScalarField n) (v : VectorField n)
    (z : SpaceTime n) (i : Fin n) :
    (rho.mul (v i)).dt z+divergence (momentumFlux rho v i) z=
      rho.value z*material v (v i) z+
        (v i).value z*(rho.dt z+divergence (massFlux rho v) z) := by
  change (rho.mul (v i)).dt z+divergence (massFlux (rho.mul (v i)) v) z=_
  rw [flux_product,flux_product]
  simp [ScalarField.mul,material,mul_add,add_mul,Finset.mul_sum,
    Finset.sum_add_distrib,mul_comm,mul_left_comm,mul_assoc]
  ring

theorem conservative_momentum_iff {n : ℕ} (rho : ScalarField n) (v : VectorField n)
    (p : ScalarField n) (force : SpaceTime n → Vec n) (D : Set (SpaceTime n))
    (mass : Continuity rho v D) : MomentumLaw rho v p force D ↔
      ∀ z∈D, ∀ i, (rho.mul (v i)).dt z+divergence (momentumFlux rho v i) z=force z i-p.grad z i := by
  simp_rw [compressible_momentum_identity]
  constructor <;> intro h z hz i <;> simpa [mass z hz] using h z hz i

def gradientField {n : ℕ} (v : SmoothVelocity n) (i j : Fin n) : ScalarField n where
  value z := (v.field i).grad z j
  dt z := fderiv ℝ (fun t => (v.field i).grad (t,z.2) j) z.1 1
  grad z k := v.second z i j k
  derivative z := v.derivative z i j

def diffusionFlux {n : ℕ} (v : SmoothVelocity n) : VectorField n :=
  fun j => sumField (fun i => (v.field i).mul (gradientField v i j))

def gradientSquare {n : ℕ} (v : VectorField n) (z : SpaceTime n) :=
  ∑ i, ∑ j, ((v i).grad z j)^2

theorem diffusion_identity {n : ℕ} (v : SmoothVelocity n) (z : SpaceTime n) :
    divergence (diffusionFlux v) z=
      (∑ i, (v.field i).value z*laplacian v z i)+gradientSquare v.field z := by
  simp [divergence,diffusionFlux,sumField,ScalarField.mul,gradientField,laplacian,
    gradientSquare,Finset.sum_add_distrib,Finset.mul_sum,pow_two]
  rw [Finset.sum_comm,Finset.sum_comm (f := fun i j => (v.field i).grad z j*(v.field i).grad z j)]

theorem navier_stokes_kinetic {n : ℕ} (rho : ScalarField n) (v : SmoothVelocity n)
    (p : ScalarField n) (mu : ℝ) (force : SpaceTime n → Vec n) (D : Set (SpaceTime n))
    (law : NavierStokes rho v p mu force D) (z : SpaceTime n) (hz : z∈D) :
    rho.value z*material v.field (kinetic v.field) z+
        (∑ i, (v.field i).value z*p.grad z i)=
      (∑ i, (v.field i).value z*force z i)+
        mu*divergence (diffusionFlux v) z-mu*gradientSquare v.field z := by
  rw [material_kinetic,diffusion_identity,Finset.mul_sum]
  have he (i : Fin n) := congrArg (fun x : ℝ => (v.field i).value z*x) (law.2.2 z hz i)
  have hh := Finset.sum_congr rfl (fun i (_ : i∈Finset.univ) => he i)
  simp only [mul_sub,mul_add,Finset.sum_sub_distrib,Finset.sum_add_distrib] at hh
  simp_rw [mul_left_comm ((v.field _).value z) mu,
    mul_left_comm ((v.field _).value z) (rho.value z)] at hh
  simp_rw [← Finset.mul_sum] at hh ⊢
  nlinarith [hh]

theorem viscous_dissipation {n : ℕ} (v : VectorField n) (z : SpaceTime n) (mu : ℝ)
    (positive : 0≤mu) : 0≤mu*gradientSquare v z := by
  exact mul_nonneg positive (Finset.sum_nonneg (fun i _ => Finset.sum_nonneg (fun j _ => sq_nonneg _)))

def vorticity (v : VectorField 2) (z : SpaceTime 2) := (v 1).grad z 0-(v 0).grad z 1
def circulationFlux (v : VectorField 2) : VectorField 2 := ![v 1,scaleField (-1) (v 0)]

theorem planar_stokes (v : VectorField 2) (a b : Vec 2) (ordered : a≤b) (t : ℝ)
    (integrable : MeasureTheory.IntegrableOn (fun x => vorticity v (t,x)) (Set.Icc a b)) :
    (∫ x in Set.Icc a b, vorticity v (t,x))=ControlVolumes.outwardFlux (circulationFlux v) a b t := by
  have he (x : Vec 2) : divergence (circulationFlux v) (t,x)=vorticity v (t,x) := by
    simp [divergence,circulationFlux,scaleField,constantField,ScalarField.mul,vorticity,Fin.sum_univ_succ]
    ring
  simpa only [he] using ControlVolumes.box_divergence (circulationFlux v) a b ordered t
    (by simpa only [he] using integrable)

/-- A material surface is a transported level set. Its defining function,
not a guessed later surface, is differentiated along the actual flow. -/
theorem material_surface {n : ℕ} (surface : ScalarField n) (v : VectorField n)
    (q : Motion n) (a b : ℝ)
    (advection : ∀ t∈Set.Icc a b, q.velocity t=Continuum.velocity v (t,q.position t))
    (kinematic : ∀ t∈Set.Icc a b, material v surface (t,q.position t)=0)
    (initial : surface.value (a,q.position a)=0) :
    ∀ t∈Set.Icc a b, surface.value (t,q.position t)=0 := by
  intro t ht
  have hd (s : ℝ) (hs : s∈Set.Icc a b) : HasDerivAt (fun u => surface.value (u,q.position u)) 0 s := by
    simpa [kinematic s hs] using material_chain v surface q s (advection s hs)
  have he := constant_of_has_deriv_right_zero
    (fun s hs => (hd s hs).continuousAt.continuousWithinAt)
    (fun s hs => (hd s ⟨hs.1,hs.2.le⟩).hasDerivWithinAt) t ht
  exact he.trans initial

end
end PhysHorizon.FluidTransport
