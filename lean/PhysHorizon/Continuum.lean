module

public import PhysHorizon.Analytical
public import Mathlib.Analysis.Calculus.Deriv.Slope

/-! Eulerian fields with genuine space-time differentials, local continuity
and momentum laws, linear strain and isotropic constitutive laws. No existence
or global regularity theorem for Navier--Stokes is asserted. -/

@[expose] public section
namespace PhysHorizon.Continuum
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical Matrix Finset

abbrev SpaceTime (n : ℕ) := ℝ × Vec n

def differential {n} (dt : ℝ) (grad : Vec n) : SpaceTime n →L[ℝ] ℝ :=
  dt • ContinuousLinearMap.fst ℝ ℝ (Vec n)+
  (potentialDifferential grad).comp (ContinuousLinearMap.snd ℝ ℝ (Vec n))

structure ScalarField (n : ℕ) where
  value : SpaceTime n → ℝ
  dt : SpaceTime n → ℝ
  grad : SpaceTime n → Vec n
  derivative : ∀ z, HasFDerivAt value (differential (dt z) (grad z)) z

abbrev VectorField (n : ℕ) := Fin n → ScalarField n
def velocity {n} (v : VectorField n) (z : SpaceTime n) : Vec n := fun i => (v i).value z
def gradient {n} (v : VectorField n) (z : SpaceTime n) : Matrix (Fin n) (Fin n) ℝ :=
  fun i j => (v i).grad z j
def divergence {n} (v : VectorField n) (z : SpaceTime n) := ∑ i, (v i).grad z i
def material {n} (v : VectorField n) (f : ScalarField n) (z : SpaceTime n) :=
  f.dt z+∑ i, f.grad z i*(v i).value z

theorem material_chain {n} (v : VectorField n) (f : ScalarField n)
    (q : Motion n) (t : ℝ) (advection : q.velocity t=velocity v (t,q.position t)) :
    HasDerivAt (fun s => f.value (s,q.position s)) (material v f (t,q.position t)) t := by
  convert (f.derivative (t,q.position t)).comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk (hasDerivAt_pi.mpr (q.position_derivative t))) using 1
  · rfl
  · simp [differential,potentialDifferential,dotProductBilin,material,advection,velocity,dotProduct]

theorem material_acceleration {n} (v : VectorField n) (q : Motion n)
    (advection : ∀ t, q.velocity t=velocity v (t,q.position t)) (t : ℝ) :
    q.acceleration t=fun i => material v (v i) (t,q.position t) := by
  ext i
  have he : (fun s => q.velocity s i)=(fun s => (v i).value (s,q.position s)) := by
    funext s
    exact congrFun (advection s) i
  have hd := q.velocity_derivative t i
  rw [he] at hd
  exact hd.unique (material_chain v (v i) q t (advection t))

theorem steady_material {n} (v : VectorField n) (f : ScalarField n) (z : SpaceTime n)
    (steady : f.dt z=0) : material v f z=∑ i, f.grad z i*(v i).value z := by
  simp only [material,steady,zero_add]

theorem lagrangian_acceleration {n} (q : Motion n) (t : ℝ) :
    HasDerivAt q.velocity (q.acceleration t) t := hasDerivAt_pi.mpr (q.velocity_derivative t)

theorem eulerian_local_derivative {n} (f : ScalarField n) (t : ℝ) (x : Vec n) :
    HasDerivAt (fun s => f.value (s,x)) (f.dt (t,x)) t := by
  convert (f.derivative (t,x)).comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk (hasDerivAt_const t x)) using 1
  · rfl
  · simp [differential,potentialDifferential,dotProductBilin]

theorem eulerian_local_limit {n} (f : ScalarField n) (t : ℝ) (x : Vec n) :
    Filter.Tendsto (fun h : ℝ => h⁻¹*(f.value (t+h,x)-f.value (t,x)))
      (nhdsWithin 0 ({0}ᶜ)) (nhds (f.dt (t,x))) := by
  simpa only [smul_eq_mul] using (eulerian_local_derivative f t x).tendsto_slope_zero

/-- Vanishing local time derivative makes the velocity field autonomous.
Material paths therefore solve the same autonomous spatial equation as
streamlines; this does not assert existence of either path. -/
theorem steady_velocity_time {n} (v : VectorField n)
    (steady : ∀ z i, (v i).dt z=0) (t s : ℝ) (x : Vec n) :
    velocity v (t,x)=velocity v (s,x) := by
  ext i
  have hd (u : ℝ) : HasDerivAt (fun r => (v i).value (r,x)) 0 u := by
    simpa only [steady (u,x) i] using eulerian_local_derivative (v i) u x
  exact is_const_of_deriv_eq_zero (fun u => (hd u).differentiableAt)
    (fun u => (hd u).deriv) t s

theorem steady_streamline {n} (v : VectorField n) (q : Motion n)
    (steady : ∀ z i, (v i).dt z=0) (s : ℝ) :
    (∀ t, q.velocity t=velocity v (t,q.position t)) ↔
      (∀ t, q.velocity t=velocity v (s,q.position t)) := by
  simp_rw [steady_velocity_time v steady _ s]

def ScalarField.mul {n} (f g : ScalarField n) : ScalarField n where
  value z := f.value z*g.value z
  dt z := f.value z*g.dt z+g.value z*f.dt z
  grad z i := f.value z*g.grad z i+g.value z*f.grad z i
  derivative z := by
    convert (f.derivative z).mul (g.derivative z) using 1
    apply ContinuousLinearMap.ext
    intro v
    simp [differential,potentialDifferential,dotProductBilin,dotProduct,
      add_mul,Finset.sum_add_distrib,mul_assoc,← Finset.mul_sum,smul_eq_mul]
    ring

def massFlux {n} (rho : ScalarField n) (v : VectorField n) : VectorField n :=
  fun i => rho.mul (v i)

def Continuity {n} (rho : ScalarField n) (v : VectorField n) (D : Set (SpaceTime n)) : Prop :=
  ∀ z ∈ D, rho.dt z+divergence (massFlux rho v) z=0

theorem flux_product {n} (rho : ScalarField n) (v : VectorField n) (z : SpaceTime n) :
    divergence (massFlux rho v) z=rho.value z*divergence v z+
      ∑ i, rho.grad z i*(v i).value z := by
  simp only [divergence,massFlux,ScalarField.mul,Finset.sum_add_distrib,Finset.mul_sum]
  congr 1
  apply Finset.sum_congr rfl
  intro i _
  ring

theorem continuity_material {n} (rho : ScalarField n) (v : VectorField n)
    (D : Set (SpaceTime n)) : Continuity rho v D ↔
      ∀ z ∈ D, material v rho z+rho.value z*divergence v z=0 := by
  unfold Continuity
  simp_rw [flux_product,material]
  constructor <;> intro h z hz <;> have hh := h z hz <;> linarith

theorem constant_density_incompressible {n} (rho : ScalarField n) (v : VectorField n)
    (D : Set (SpaceTime n)) (positive : ∀ z ∈ D, 0<rho.value z)
    (constant : ∀ z ∈ D, material v rho z=0) :
    Continuity rho v D ↔ ∀ z ∈ D, divergence v z=0 := by
  rw [continuity_material]
  constructor
  · intro h z hz
    have hh := h z hz
    rw [constant z hz,zero_add] at hh
    exact (mul_eq_zero.mp hh).resolve_left (ne_of_gt (positive z hz))
  · intro h z hz
    simp [constant z hz,h z hz]

def strain {n} (G : Matrix (Fin n) (Fin n) ℝ) : Matrix (Fin n) (Fin n) ℝ := fun i j => (G i j+G j i)/2
def spin {n} (G : Matrix (Fin n) (Fin n) ℝ) : Matrix (Fin n) (Fin n) ℝ := fun i j => (G i j-G j i)/2

theorem gradient_split {n} (G : Matrix (Fin n) (Fin n) ℝ) : strain G+spin G=G := by
  ext i j
  change (G i j+G j i)/2+(G i j-G j i)/2=G i j
  ring

theorem strain_symmetric {n} (G : Matrix (Fin n) (Fin n) ℝ) : (strain G).transpose=strain G := by
  ext i j
  simp [strain,add_comm]

theorem spin_skew {n} (G : Matrix (Fin n) (Fin n) ℝ) : (spin G).transpose= -spin G := by
  ext i j
  change (G j i-G i j)/2= -((G i j-G j i)/2)
  ring

def trace {n} (E : Matrix (Fin n) (Fin n) ℝ) := ∑ i, E i i
def stress {n} (lambda mu : ℝ) (E : Matrix (Fin n) (Fin n) ℝ) : Matrix (Fin n) (Fin n) ℝ :=
  fun i j => lambda*trace E*(if i=j then 1 else 0)+2*mu*E i j
def storedEnergy {n} (lambda mu : ℝ) (E : Matrix (Fin n) (Fin n) ℝ) :=
  lambda/2*(trace E)^2+mu*∑ i, ∑ j, (E i j)^2

theorem stress_symmetric {n} (lambda mu : ℝ) (G : Matrix (Fin n) (Fin n) ℝ) :
    (stress lambda mu (strain G)).transpose=stress lambda mu (strain G) := by
  ext i j
  simp only [stress,transpose_apply,strain]
  by_cases h : i=j
  · subst j; rfl
  · simp only [h,Ne.symm h,ite_false,mul_zero,zero_add]
    ring

theorem energy_nonnegative {n} (lambda mu : ℝ) (hl : 0≤lambda) (hm : 0≤mu)
    (E : Matrix (Fin n) (Fin n) ℝ) : 0≤storedEnergy lambda mu E := by
  apply add_nonneg (mul_nonneg (div_nonneg hl (by norm_num)) (sq_nonneg _))
  apply mul_nonneg hm
  exact Finset.sum_nonneg (fun i _ => Finset.sum_nonneg (fun j _ => sq_nonneg (E i j)))

def MomentumLaw {n} (rho : ScalarField n) (v : VectorField n) (p : ScalarField n)
    (force : SpaceTime n → Vec n) (D : Set (SpaceTime n)) : Prop :=
  ∀ z ∈ D, ∀ i, rho.value z*material v (v i) z=force z i-p.grad z i

/-- Newtonian incompressible viscosity: laplacian is accompanied by actual
spatial derivative witnesses in SmoothVelocity below. -/
structure SmoothVelocity (n : ℕ) where
  field : VectorField n
  second : SpaceTime n → Fin n → Fin n → Fin n → ℝ
  derivative : ∀ z i j, HasFDerivAt (fun y => (field i).grad y j)
    (differential (fderiv ℝ (fun t => (field i).grad (t,z.2) j) z.1 1)
      (fun k => second z i j k)) z

def laplacian {n} (v : SmoothVelocity n) (z : SpaceTime n) : Vec n := fun i => ∑ j, v.second z i j j

def NavierStokes {n} (rho : ScalarField n) (v : SmoothVelocity n) (p : ScalarField n)
    (mu : ℝ) (force : SpaceTime n → Vec n) (D : Set (SpaceTime n)) : Prop :=
  Continuity rho v.field D ∧ (∀ z ∈ D, divergence v.field z=0) ∧
  ∀ z ∈ D, ∀ i, rho.value z*material v.field (v.field i) z=
    force z i-p.grad z i+mu*laplacian v z i

theorem inviscid_reduction {n} (rho : ScalarField n) (v : SmoothVelocity n) (p : ScalarField n)
    (force : SpaceTime n → Vec n) (D : Set (SpaceTime n))
    (law : NavierStokes rho v p 0 force D) : MomentumLaw rho v.field p force D := by
  intro z hz i
  simpa using law.2.2 z hz i

def bernoulliHead {n} (r : ℝ) (v : VectorField n) (p potential : ScalarField n)
    (z : SpaceTime n) := (∑ i, ((v i).value z)^2)/2+p.value z/r+potential.value z

/-- Bernoulli along material trajectories. Constant positive density,
time-independent pressure/potential and a conservative force are explicit.
The proof differentiates the actual fields and uses Euler momentum. -/
theorem bernoulli_derivative {n} (r : ℝ) (hr : 0<r) (rho : ScalarField n)
    (v : VectorField n) (p potential : ScalarField n) (q : Motion n)
    (force : SpaceTime n → Vec n) (D : Set (SpaceTime n))
    (law : MomentumLaw rho v p force D) (t : ℝ) (ht : (t,q.position t) ∈ D)
    (advection : q.velocity t=velocity v (t,q.position t))
    (density : rho.value (t,q.position t)=r)
    (conservative : force (t,q.position t)= -r • potential.grad (t,q.position t))
    (steady_p : p.dt (t,q.position t)=0)
    (steady_potential : potential.dt (t,q.position t)=0) :
    HasDerivAt (fun s => bernoulliHead r v p potential (s,q.position s)) 0 t := by
  have hkin := (HasDerivAt.sum (u := Finset.univ)
    (fun i _ => (material_chain v (v i) q t advection).pow 2)).div_const 2
  have hh := (hkin.add ((material_chain v p q t advection).div_const r)).add
    (material_chain v potential q t advection)
  convert hh using 1
  · funext s
    simp [bernoulliHead,Finset.sum_apply]
  · have hm (i : Fin n) := law (t,q.position t) ht i
    rw [density,conservative] at hm
    simp only [Pi.smul_apply,smul_eq_mul] at hm
    have hz : ∑ i, (v i).value (t,q.position t)*
        (r*material v (v i) (t,q.position t)+p.grad (t,q.position t) i+
          r*potential.grad (t,q.position t) i)=0 := by
      apply Finset.sum_eq_zero
      intro i _
      have hmi := hm i
      have he : r*material v (v i) (t,q.position t)+p.grad (t,q.position t) i+
          r*potential.grad (t,q.position t) i=0 := by linarith
      rw [he,mul_zero]
    simp only [Nat.cast_ofNat,Nat.reduceSub,pow_one]
    simp_rw [show ∀ i, 2*(v i).value (t,q.position t)*material v (v i) (t,q.position t)=
      2*((v i).value (t,q.position t)*material v (v i) (t,q.position t)) by intro i; ring]
    rw [← Finset.mul_sum]
    simp only [material,steady_p,steady_potential,zero_add]
    simp_rw [mul_add] at hz
    simp_rw [show ∀ i, (v i).value (t,q.position t)*(r*material v (v i) (t,q.position t))=
      r*((v i).value (t,q.position t)*material v (v i) (t,q.position t)) by intro i; ring,
      show ∀ i, (v i).value (t,q.position t)*p.grad (t,q.position t) i=
        p.grad (t,q.position t) i*(v i).value (t,q.position t) by intro i; ring,
      show ∀ i, (v i).value (t,q.position t)*(r*potential.grad (t,q.position t) i)=
        r*(potential.grad (t,q.position t) i*(v i).value (t,q.position t)) by intro i; ring] at hz
    rw [Finset.sum_add_distrib,Finset.sum_add_distrib,← Finset.mul_sum,← Finset.mul_sum] at hz
    dsimp only [material] at hz
    field_simp
    nlinarith

theorem bernoulli_conservation {n} (r : ℝ) (hr : 0<r) (rho : ScalarField n)
    (v : VectorField n) (p potential : ScalarField n) (q : Motion n)
    (force : SpaceTime n → Vec n) (D : Set (SpaceTime n)) (a b : ℝ)
    (law : MomentumLaw rho v p force D)
    (path_in : ∀ t ∈ Set.Icc a b, (t,q.position t) ∈ D)
    (advection : ∀ t ∈ Set.Icc a b, q.velocity t=velocity v (t,q.position t))
    (density : ∀ z ∈ D, rho.value z=r)
    (conservative : ∀ z ∈ D, force z= -r • potential.grad z)
    (steady_p : ∀ z ∈ D, p.dt z=0)
    (steady_potential : ∀ z ∈ D, potential.dt z=0) :
    ∀ t ∈ Set.Icc a b, bernoulliHead r v p potential (t,q.position t)=
      bernoulliHead r v p potential (a,q.position a) := by
  have hd (t : ℝ) (ht : t ∈ Set.Icc a b) := bernoulli_derivative r hr rho v p potential q force D
    law t (path_in t ht) (advection t ht) (density _ (path_in t ht))
    (conservative _ (path_in t ht)) (steady_p _ (path_in t ht)) (steady_potential _ (path_in t ht))
  apply constant_of_has_deriv_right_zero
  · intro t ht; exact (hd t ht).continuousAt.continuousWithinAt
  · intro t ht; exact (hd t ⟨ht.1,ht.2.le⟩).hasDerivWithinAt

structure FlowSection where
  speed : ℝ
  pressure : ℝ
  height : ℝ
  area : ℝ

def BernoulliBalance (rho g : ℝ) (a b : FlowSection) : Prop :=
  a.speed^2/2+g*a.height+a.pressure/rho=
    b.speed^2/2+g*b.height+b.pressure/rho
def SteadyFluxBalance (a b : FlowSection) : Prop := a.area*a.speed=b.area*b.speed

/-- A narrower section has higher speed when the common directed flux is
positive. This conclusion requires the stated signs and flux balance. -/
theorem flux_speed_strict (a b : FlowSection) (ha : 0<a.area)
    (hab : a.area<b.area) (hb : 0<b.speed) (flux : SteadyFluxBalance a b) :
    b.speed<a.speed := by
  have he : a.area*a.speed=b.area*b.speed := flux
  nlinarith [mul_pos (sub_pos.mpr hab) hb]

theorem equal_area_velocity (a b : FlowSection) (ha : a.area ≠ 0)
    (areas : a.area=b.area) (continuity : SteadyFluxBalance a b) : a.speed=b.speed := by
  unfold SteadyFluxBalance at continuity
  rw [← areas] at continuity
  exact mul_left_cancel₀ ha continuity

/-- Torricelli follows from Bernoulli, a stationary reservoir surface, equal
pressures and the nonnegative outlet-speed convention. -/
theorem torricelli (rho g : ℝ) (a b : FlowSection)
    (balance : BernoulliBalance rho g a b) (reservoir : a.speed=0)
    (equal_pressure : a.pressure=b.pressure) (speed_nonnegative : 0≤b.speed) :
    b.speed=Real.sqrt (2*g*(a.height-b.height)) := by
  have he : b.speed^2=2*g*(a.height-b.height) := by
    unfold BernoulliBalance at balance
    rw [reservoir,equal_pressure] at balance
    nlinarith
  rw [← he,Real.sqrt_sq speed_nonnegative]

/-- Same-height Venturi relation, with cross sections and mass density
explicit. This derives velocity squared without choosing a square-root sign. -/
theorem venturi (rho : ℝ) (hr : rho ≠ 0) (a b : FlowSection)
    (ha : a.area ≠ 0) (different : a.area^2-b.area^2 ≠ 0)
    (balance : BernoulliBalance rho 0 a b) (continuity : SteadyFluxBalance a b) :
    a.speed^2=2*(a.pressure-b.pressure)*b.area^2/(rho*(a.area^2-b.area^2)) ∧
    b.speed^2=2*(a.pressure-b.pressure)*a.area^2/(rho*(a.area^2-b.area^2)) := by
  have hflux := continuity
  unfold SteadyFluxBalance at hflux
  have hsq := congrArg (fun x : ℝ => x^2) hflux
  have hb := balance
  unfold BernoulliBalance at hb
  have he : rho*(b.speed^2-a.speed^2)=2*(a.pressure-b.pressure) := by
    field_simp [hr] at hb
    nlinarith [hb]
  constructor
  · apply (eq_div_iff (mul_ne_zero hr different)).mpr
    linear_combination (b.area^2)*he+(rho)*hsq
  · apply (eq_div_iff (mul_ne_zero hr different)).mpr
    linear_combination (a.area^2)*he+(rho)*hsq

end
end PhysHorizon.Continuum
