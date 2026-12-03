module

public import PhysHorizon.Variational
public import PhysHorizon.Oscillations
public import PhysHorizon.RigidDynamics
public import PhysHorizon.Orbits
public import PhysHorizon.HamiltonJacobi
public import PhysHorizon.Nonlinear

/-! Nontrivial witnesses for the textbook interfaces. All are parameterized
models; exact rational instances are instantiated by the installed catalog.
No physics tolerance is needed for their universal identities. -/

@[expose] public section
namespace PhysHorizon.MechanicsInstances
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies Matrix Finset

def massPair (m1 m2 : ℝ) : Mat 2 := Matrix.diagonal ![m1,m2]
def stiffnessPair (k c : ℝ) : Mat 2 := !![k+c,-c;-c,k+c]

theorem pair_modes (k c : ℝ) :
    stiffnessPair k c*ᵥ(![1,1]:Vec 2)=(fun i => k) ∧
    stiffnessPair k c*ᵥ(![1,-1]:Vec 2)=(fun i => (k+2*c)*(![1,-1]:Vec 2) i) := by
  constructor <;> ext i <;> fin_cases i <;>
    simp [stiffnessPair,mulVec,dotProduct,Fin.sum_univ_succ] <;> ring

def pairMotion (w1 w2 A1 B1 A2 B2 : ℝ) : Motion 2 :=
  PhysHorizon.Oscillations.superposition ![
    PhysHorizon.Oscillations.mode ![1,1] w1 A1 B1,
    PhysHorizon.Oscillations.mode ![1,-1] w2 A2 B2]

theorem pair_dynamics (m k c w1 w2 A1 B1 A2 B2 : ℝ)
    (h1 : m*w1^2=k) (h2 : m*w2^2=k+2*c) :
    PhysHorizon.Oscillations.Law (massPair m m) (stiffnessPair k c)
      (pairMotion w1 w2 A1 B1 A2 B2) := by
  apply PhysHorizon.Oscillations.superposition_law
  intro j
  fin_cases j
  all_goals
    apply PhysHorizon.Oscillations.mode_law
    ext i
    fin_cases i <;> simp [massPair,stiffnessPair,mulVec,dotProduct,Fin.sum_univ_succ] <;> nlinarith

def symmetricSpin (a c rate amplitude axial : ℝ) : PhysHorizon.RigidDynamics.Spin where
  omega t := ![amplitude*Real.cos (rate*t),amplitude*Real.sin (rate*t),axial]
  alpha t := ![-amplitude*rate*Real.sin (rate*t),amplitude*rate*Real.cos (rate*t),0]
  derivative t i := by
    fin_cases i
    · convert (((hasDerivAt_id t).const_mul rate).cos.const_mul amplitude) using 1 <;> first | rfl | (simp; ring)
    · convert (((hasDerivAt_id t).const_mul rate).sin.const_mul amplitude) using 1 <;> first | rfl | (simp; ring)
    · exact hasDerivAt_const t axial

theorem symmetric_top (a c rate amplitude axial : ℝ) (frequency : a*rate=(c-a)*axial) :
    PhysHorizon.RigidDynamics.EulerLaw (Matrix.diagonal ![a,a,c])
      (symmetricSpin a c rate amplitude axial) (fun _ => 0) := by
  rw [PhysHorizon.RigidDynamics.diagonal_components]
  intro t
  simp [symmetricSpin,Matrix.vecHead,Matrix.vecTail]
  constructor
  · linear_combination -(amplitude*Real.sin (rate*t))*frequency
  · linear_combination (amplitude*Real.cos (rate*t))*frequency

def circular (R w : ℝ) : Motion 3 := PhysHorizon.Mechanics.harmonic w ![R,0,0] ![0,R,0]

theorem circular_radius (R w t : ℝ) : squared ((circular R w).position t)=R^2 := by
  have h := Real.sin_sq_add_cos_sq (w*t)
  simp [circular,PhysHorizon.Mechanics.harmonic,squared,dotProduct,Fin.sum_univ_succ]
  nlinarith [h]

theorem circular_kepler (R w mu : ℝ) (hR : 0<R) (frequency : mu=R^3*w^2) :
    PhysHorizon.Orbits.KeplerOn mu (circular R w) Set.univ := by
  intro t _
  have hr : PhysHorizon.Orbits.radius ((circular R w).position t)=R := by
    rw [PhysHorizon.Orbits.radius,circular_radius,Real.sqrt_sq (le_of_lt hR)]
  refine ⟨by rw [circular_radius]; positivity,?_⟩
  ext i
  rw [hr,frequency]
  simp only [circular,PhysHorizon.Mechanics.harmonic,Pi.smul_apply,smul_eq_mul]
  field_simp

theorem circular_return (R w : ℝ) (hw : w ≠ 0) (t : ℝ) :
    (circular R w).position (t+2*Real.pi/w)=(circular R w).position t ∧
      (circular R w).velocity (t+2*Real.pi/w)=(circular R w).velocity t := by
  have he : w*(t+2*Real.pi/w)=w*t+2*Real.pi := by field_simp
  constructor <;> ext i <;>
    simp [circular,PhysHorizon.Mechanics.harmonic,he,Real.cos_add_two_pi,Real.sin_add_two_pi]

theorem circular_third_law (R w mu : ℝ) (hR : 0<R) (hw : 0<w)
    (frequency : mu=R^3*w^2) :
    0<2*Real.pi/w ∧ mu*(2*Real.pi/w)^2=4*Real.pi^2*R^3 := by
  constructor
  · positivity
  · rw [frequency]
    field_simp
    <;> ring

def cubicGenerator (a : ℝ) : PhysHorizon.Canonical.Generator 1 where
  value q := a*(q 0)^3/3
  gradient q := fun _ => a*(q 0)^2
  hessian q := fun _ _ => 2*a*q 0
  derivative q := by
    let coord : Vec 1 →L[ℝ] ℝ := ContinuousLinearMap.proj (0 : Fin 1)
    have hp := coord.hasFDerivAt (x := q)
    have hh := (hp.pow 3).const_mul (a/3)
    convert hh using 1
    · funext x; simp [coord]; ring
    · apply ContinuousLinearMap.ext
      intro v
      simp [coord,PhysHorizon.Analytical.potentialDifferential,dotProductBilin,dotProduct]
      ring
  gradient_derivative q i := by
    let coord : Vec 1 →L[ℝ] ℝ := ContinuousLinearMap.proj (0 : Fin 1)
    have hp := coord.hasFDerivAt (x := q)
    convert (hp.pow 2).const_mul a using 1
    · funext x; simp [coord]
    · apply ContinuousLinearMap.ext
      intro v
      simp [coord,PhysHorizon.Analytical.potentialDifferential,dotProductBilin,dotProduct]
      ring
  symmetric q := by ext i j; rfl

theorem nonlinear_canonical_kick (a : ℝ) :
    PhysHorizon.Canonical.IsCanonical (fun z : PhysHorizon.Canonical.Phase 1 =>
      (z.1,fun i => z.2 i+a*(z.1 0)^2)) := by
  exact PhysHorizon.Canonical.generating_kick_canonical (cubicGenerator a)

def naturalJet1 (m k : ℝ) : PhysHorizon.Lagrangian.Jet 1 where
  value z := m/2*(z.2.2 0)^2-k/2*(z.2.1 0)^2
  dt _ := 0
  dq z := fun _ => -k*z.2.1 0
  dv z := fun _ => m*z.2.2 0
  derivative z := by
    let qmap : PhysHorizon.Lagrangian.State 1 →L[ℝ] ℝ :=
      (ContinuousLinearMap.proj (0:Fin 1)).comp ((ContinuousLinearMap.fst ℝ (Vec 1) (Vec 1)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec 1 × Vec 1)))
    let vmap : PhysHorizon.Lagrangian.State 1 →L[ℝ] ℝ :=
      (ContinuousLinearMap.proj (0:Fin 1)).comp ((ContinuousLinearMap.snd ℝ (Vec 1) (Vec 1)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec 1 × Vec 1)))
    have hh := (((vmap.hasFDerivAt (x := z)).pow 2).const_mul (m/2)).sub
      (((qmap.hasFDerivAt (x := z)).pow 2).const_mul (k/2))
    convert hh using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      rcases v with ⟨vt,vq,vv⟩
      simp [PhysHorizon.Lagrangian.differential_apply,qmap,vmap,
        ContinuousLinearMap.comp_apply,add_apply,smul_apply]
      ring

theorem natural_el (m k : ℝ) (q : Motion 1) (D : Set ℝ) :
    PhysHorizon.Lagrangian.EulerLagrangeOn (naturalJet1 m k) q D ↔
    ∀ t ∈ D, m*q.acceleration t 0= -k*q.position t 0 := by
  constructor
  · intro h t ht
    exact ((q.velocity_derivative t 0).const_mul m).unique (h t ht 0)
  · intro h t ht i
    fin_cases i
    simpa [PhysHorizon.Lagrangian.p,PhysHorizon.Lagrangian.state,naturalJet1,h t ht] using
      (q.velocity_derivative t 0).const_mul m

theorem natural_noether_time (m k : ℝ) (q : Motion 1) (D : Set ℝ) :
    PhysHorizon.Lagrangian.InfinitesimalSymmetryOn (naturalJet1 m k) q
      (fun _ => 0) (fun _ => 0) (fun _ => 1) (fun _ => 0) (fun _ => 0) D := by
  intro t _
  simp [naturalJet1,PhysHorizon.Lagrangian.p]

def freeHamiltonian (m : ℝ) : PhysHorizon.Canonical.Observable 1 where
  value z := (z.2 0)^2/(2*m)
  dq _ := 0
  dp z := fun _ => z.2 0/m
  derivative z := by
    let pmap : PhysHorizon.Canonical.Phase 1 →L[ℝ] ℝ :=
      (ContinuousLinearMap.proj (0:Fin 1)).comp (ContinuousLinearMap.snd ℝ (Vec 1) (Vec 1))
    convert ((pmap.hasFDerivAt (x := z)).pow 2).const_mul (1/(2*m)) using 1
    · funext y
      simp [pmap]
      ring
    · apply ContinuousLinearMap.ext
      intro v
      rcases v with ⟨vq,vp⟩
      simp [PhysHorizon.Canonical.differential_apply,pmap,ContinuousLinearMap.comp_apply,smul_apply]
      ring

def freePrincipal (m P : ℝ) : PhysHorizon.HamiltonJacobi.Principal 1 where
  scalar := {
    value z := P*z.2 0-P^2/(2*m)*z.1
    dt _ := -P^2/(2*m)
    grad _ := fun _ => P
    derivative z := by
      let qmap : PhysHorizon.Continuum.SpaceTime 1 →L[ℝ] ℝ :=
        (ContinuousLinearMap.proj (0:Fin 1)).comp (ContinuousLinearMap.snd ℝ ℝ (Vec 1))
      have hh := (qmap.hasFDerivAt (x := z)).const_mul P |>.sub
        ((ContinuousLinearMap.fst ℝ ℝ (Vec 1)).hasFDerivAt.const_mul (P^2/(2*m)))
      convert hh using 1
      · rfl
      · apply ContinuousLinearMap.ext
        intro v
        simp [PhysHorizon.Continuum.differential,PhysHorizon.Analytical.potentialDifferential,
          qmap,ContinuousLinearMap.comp_apply,dotProductBilin,dotProduct,smul_apply]
        ring }
  secondTime _ := 0
  mixed _ := 0
  hessian _ := 0
  time_derivative z := by
    convert hasFDerivAt_const (-P^2/(2*m)) (x := z) (𝕜 := ℝ) using 1
    apply ContinuousLinearMap.ext
    intro v
    simp [PhysHorizon.Continuum.differential,PhysHorizon.Analytical.potentialDifferential,dotProductBilin,dotProduct]
  space_derivative z i := by
    convert hasFDerivAt_const P (x := z) (𝕜 := ℝ) using 1
    apply ContinuousLinearMap.ext
    intro v
    simp [PhysHorizon.Continuum.differential,PhysHorizon.Analytical.potentialDifferential,dotProductBilin,dotProduct]
  symmetric _ := rfl

theorem free_hj (m P : ℝ) : PhysHorizon.HamiltonJacobi.HJ (freeHamiltonian m) (freePrincipal m P) := by
  intro z
  simp [freeHamiltonian,freePrincipal]
  ring

/-! Actual continuous fields for incompressible planar shear.  This witness
checks that the continuum interfaces have nonzero velocity gradients and a
genuine C2 realization, rather than being inhabited only by formal symbols.
The shear is a whole-space local solution, with no wall boundary claim. -/

def affineField {n} (offset dt : ℝ) (g : Vec n) : PhysHorizon.Continuum.ScalarField n where
  value z := offset+dt*z.1+g ⬝ᵥ z.2
  dt _ := dt
  grad _ := g
  derivative z := by
    have h := (((ContinuousLinearMap.fst ℝ ℝ (Vec n)).hasFDerivAt (x := z)).const_mul dt).add
      ((PhysHorizon.Analytical.potentialDifferential g).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n))).hasFDerivAt (x := z)
    convert h.const_add offset using 1
    · funext y
      simp [PhysHorizon.Analytical.potentialDifferential,dotProductBilin]
      ring
    · apply ContinuousLinearMap.ext
      intro v
      simp [PhysHorizon.Continuum.differential,PhysHorizon.Analytical.potentialDifferential,
        dotProductBilin,ContinuousLinearMap.comp_apply]

def shearVelocity (rate : ℝ) : PhysHorizon.Continuum.SmoothVelocity 2 where
  field i := if i=0 then affineField 0 0 ![0,rate] else affineField 0 0 0
  second _ _ _ _ := 0
  derivative z i j := by
    have h : (fun y => ((if i=0 then affineField 0 0 ![0,rate] else affineField 0 0 (0:Vec 2))).grad y j)=
        (fun _ => (if i=0 then (![0,rate]:Vec 2) j else 0)) := by
      funext y
      split_ifs <;> rfl
    rw [h]
    convert hasFDerivAt_const (if i=0 then (![0,rate]:Vec 2) j else 0) (x := z) (𝕜 := ℝ) using 1
    apply ContinuousLinearMap.ext
    intro v
    by_cases hi : i=0 <;>
      simp [hi,affineField,PhysHorizon.Continuum.differential,PhysHorizon.Analytical.potentialDifferential,
        dotProductBilin,ContinuousLinearMap.comp_apply]

theorem planar_shear (rho pressure viscosity rate : ℝ) :
    PhysHorizon.Continuum.NavierStokes (affineField rho 0 (0:Vec 2)) (shearVelocity rate)
      (affineField pressure 0 (0:Vec 2)) viscosity (fun _ => 0) Set.univ := by
  refine ⟨?_,?_,?_⟩
  · intro z hz
    simp [PhysHorizon.Continuum.divergence,PhysHorizon.Continuum.massFlux,
      PhysHorizon.Continuum.ScalarField.mul,shearVelocity,affineField,Fin.sum_univ_succ]
  · intro z hz
    simp [PhysHorizon.Continuum.divergence,shearVelocity,affineField,Fin.sum_univ_succ]
  · intro z hz i
    fin_cases i <;>
      simp [PhysHorizon.Continuum.material,PhysHorizon.Continuum.laplacian,
        shearVelocity,affineField,Fin.sum_univ_succ]

theorem shear_gradient (rate : ℝ) (z : PhysHorizon.Continuum.SpaceTime 2) :
    PhysHorizon.Continuum.gradient (shearVelocity rate).field z=!![0,rate;0,0] := by
  ext i j
  fin_cases i <;> fin_cases j <;> simp [PhysHorizon.Continuum.gradient,shearVelocity,affineField]

theorem shear_kinematics (rate : ℝ) (z : PhysHorizon.Continuum.SpaceTime 2) :
    PhysHorizon.Continuum.strain (PhysHorizon.Continuum.gradient (shearVelocity rate).field z)=
      !![0,rate/2;rate/2,0] ∧
    PhysHorizon.Continuum.spin (PhysHorizon.Continuum.gradient (shearVelocity rate).field z)=
      !![0,rate/2;-rate/2,0] := by
  rw [shear_gradient]
  constructor <;> ext i j <;> fin_cases i <;> fin_cases j <;>
    simp [PhysHorizon.Continuum.strain,PhysHorizon.Continuum.spin] <;> ring

/-! A steady velocity field can accelerate a material particle. The field
below has genuine spatial derivatives and circular material trajectories. -/

def rotationVelocity (w : ℝ) : PhysHorizon.Continuum.VectorField 3 :=
  ![affineField 0 0 ![0,-w,0],affineField 0 0 ![w,0,0],affineField 0 0 0]

theorem steady_rotation (R w : ℝ) (hR : 0<R) (hw : w ≠ 0) :
    (∀ z i, (rotationVelocity w i).dt z=0) ∧
    (∀ t, (circular R w).velocity t=
      PhysHorizon.Continuum.velocity (rotationVelocity w) (t,(circular R w).position t)) ∧
    (circular R w).acceleration 0 ≠ 0 := by
  refine ⟨?_,?_,?_⟩
  · intro z i
    fin_cases i <;> rfl
  · intro t
    ext i
    fin_cases i <;>
      simp [rotationVelocity,affineField,PhysHorizon.Continuum.velocity,
        circular,PhysHorizon.Mechanics.harmonic,dotProduct,Fin.sum_univ_succ] <;> ring
  · intro he
    have hc := congrFun he (0 : Fin 3)
    simp [circular,PhysHorizon.Mechanics.harmonic] at hc
    exact hc.elim hw (ne_of_gt hR)

end
end PhysHorizon.MechanicsInstances
