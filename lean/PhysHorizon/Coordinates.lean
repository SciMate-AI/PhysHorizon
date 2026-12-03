module

public import PhysHorizon.Lagrangian
public import Mathlib.Analysis.Matrix.PosDef
public import Mathlib.Algebra.Order.Star.Real

/-! Actual nonlinear, time-independent coordinate maps in finite dimensions.
The first and second derivatives belong to the map object. No equation of
motion, invertibility, or coordinate covariance is assumed by this object. -/

@[expose] public section
namespace PhysHorizon.Coordinates
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical PhysHorizon.Lagrangian Matrix Finset

structure Map (n r : ℕ) where
  value : Vec n → Vec r
  jacobian : Vec n → Matrix (Fin r) (Fin n) ℝ
  hessian : Vec n → Fin r → Matrix (Fin n) (Fin n) ℝ
  derivative : ∀ x i, HasFDerivAt (fun y => value y i)
    (potentialDifferential (jacobian x i)) x
  jacobian_derivative : ∀ x i j, HasFDerivAt (fun y => jacobian y i j)
    (potentialDifferential (hessian x i j)) x
  hessian_symmetric : ∀ x i, (hessian x i).transpose=hessian x i

def Map.state {n r} (f : Map n r) (z : State n) : State r :=
  (z.1,(f.value z.2.1,f.jacobian z.2.1*ᵥz.2.2))

theorem jacobian_along {n r} (f : Map n r) (q : Motion n) (t : ℝ) (i : Fin r) (j : Fin n) :
    HasDerivAt (fun s => f.jacobian (q.position s) i j)
      (∑ k, f.hessian (q.position t) i j k*q.velocity t k) t := by
  exact (f.jacobian_derivative (q.position t) i j).comp_hasDerivAt t
    (hasDerivAt_pi.mpr (q.position_derivative t))

def Map.motion {n r} (f : Map n r) (q : Motion n) : Motion r where
  position t := f.value (q.position t)
  velocity t := f.jacobian (q.position t)*ᵥq.velocity t
  acceleration t i := (f.jacobian (q.position t)*ᵥq.acceleration t) i+
    ∑ j, (∑ k, f.hessian (q.position t) i j k*q.velocity t k)*q.velocity t j
  position_derivative t i :=
    (f.derivative (q.position t) i).comp_hasDerivAt t
      (hasDerivAt_pi.mpr (q.position_derivative t))
  velocity_derivative t i := by
    have h := HasDerivAt.sum (u := Finset.univ) (fun j _ =>
      (jacobian_along f q t i j).mul (q.velocity_derivative t j))
    convert h using 1
    · funext s; simp [mulVec,dotProduct,Finset.sum_apply]
    · simp only [mulVec,dotProduct,Finset.sum_add_distrib]
      ring

def Map.pullback {n r} (f : Map n r) (L : Jet r) : Jet n where
  value z := L.value (f.state z)
  dt z := L.dt (f.state z)
  dq z j := ∑ i, (L.dq (f.state z) i*f.jacobian z.2.1 i j+
    L.dv (f.state z) i*∑ k, f.hessian z.2.1 i j k*z.2.2 k)
  dv z := (f.jacobian z.2.1).transpose*ᵥL.dv (f.state z)
  derivative z := by
    let qmap : State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    let vmap : State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    let jq : State n →L[ℝ] Vec r := ContinuousLinearMap.pi (fun i =>
      (potentialDifferential (f.jacobian z.2.1 i)).comp qmap)
    let jv : State n →L[ℝ] Vec r := ContinuousLinearMap.pi (fun i => ∑ j,
      (f.jacobian z.2.1 i j • (ContinuousLinearMap.proj j).comp vmap+
        z.2.2 j • (potentialDifferential (f.hessian z.2.1 i j)).comp qmap))
    have hq := hasFDerivAt_pi.mpr (fun i =>
      (f.derivative z.2.1 i).comp z qmap.hasFDerivAt)
    have hv := hasFDerivAt_pi.mpr (fun i => HasFDerivAt.sum (u := Finset.univ) (fun j _ =>
      ((f.jacobian_derivative z.2.1 i j).comp z qmap.hasFDerivAt).mul
        ((ContinuousLinearMap.proj j).hasFDerivAt.comp z vmap.hasFDerivAt)))
    have hvel : HasFDerivAt (fun x : State n => f.jacobian x.2.1*ᵥx.2.2) jv z := by
      simpa [jv,qmap,vmap,mulVec,dotProduct,Finset.sum_apply] using hv
    have hpos : HasFDerivAt (fun x : State n => f.value x.2.1) jq z := by
      simpa [jq,qmap] using hq
    have hstate0 := (ContinuousLinearMap.fst ℝ ℝ (Vec n × Vec n)).hasFDerivAt.prodMk
      (hpos.prodMk hvel)
    have hh := (L.derivative (f.state z)).comp z hstate0
    convert hh using 1
    · funext x
      simp [Map.state,qmap,vmap,mulVec,dotProduct,Finset.sum_apply]
    · apply ContinuousLinearMap.ext
      rintro ⟨dt,dq,dv⟩
      suffices he :
        L.dt (f.state z)*dt+
        (∑ j, (∑ i, (L.dq (f.state z) i*f.jacobian z.2.1 i j+
          L.dv (f.state z) i*∑ k, f.hessian z.2.1 i j k*z.2.2 k))*dq j)+
        (∑ j, (∑ i, f.jacobian z.2.1 i j*L.dv (f.state z) i)*dv j)=
        L.dt (f.state z)*dt+
        (∑ i, L.dq (f.state z) i*(∑ j, f.jacobian z.2.1 i j*dq j))+
        ∑ i, L.dv (f.state z) i*∑ j,
          (f.jacobian z.2.1 i j*dv j+z.2.2 j*∑ k, f.hessian z.2.1 i j k*dq k) from by
        simpa [differential_apply,ContinuousLinearMap.comp_apply,jq,jv,qmap,vmap,
          potentialDifferential,dotProductBilin,mulVec,dotProduct,Finset.sum_apply,
          Finset.sum_add_distrib] using he
      have hqsum : (∑ j, (∑ i, L.dq (f.state z) i*f.jacobian z.2.1 i j)*dq j)=
          ∑ i, L.dq (f.state z) i*∑ j, f.jacobian z.2.1 i j*dq j := by
        simp only [Finset.sum_mul,Finset.mul_sum]
        rw [Finset.sum_comm]
        congr 1
        ext i
        congr 1
        ext j
        ring
      have hvsum : (∑ j, (∑ i, f.jacobian z.2.1 i j*L.dv (f.state z) i)*dv j)=
          ∑ i, L.dv (f.state z) i*∑ j, f.jacobian z.2.1 i j*dv j := by
        simp only [Finset.sum_mul,Finset.mul_sum]
        rw [Finset.sum_comm]
        congr 1
        ext i
        congr 1
        ext j
        ring
      have hhess : (∑ j, (∑ i, L.dv (f.state z) i*
          ∑ k, f.hessian z.2.1 i j k*z.2.2 k)*dq j)=
          ∑ i, L.dv (f.state z) i*∑ j, z.2.2 j*∑ k, f.hessian z.2.1 i j k*dq k := by
        simp only [Finset.sum_mul,Finset.mul_sum]
        rw [Finset.sum_comm]
        apply Finset.sum_congr rfl
        intro i _
        rw [Finset.sum_comm]
        apply Finset.sum_congr rfl
        intro j _
        apply Finset.sum_congr rfl
        intro k _
        have hs : f.hessian z.2.1 i k j=f.hessian z.2.1 i j k :=
          congrFun (congrFun (f.hessian_symmetric z.2.1 i) j) k
        rw [hs]
        ring
      calc
        _=L.dt (f.state z)*dt+
            ((∑ j, (∑ i, L.dq (f.state z) i*f.jacobian z.2.1 i j)*dq j)+
             (∑ j, (∑ i, L.dv (f.state z) i*∑ k, f.hessian z.2.1 i j k*z.2.2 k)*dq j))+
             ∑ j, (∑ i, f.jacobian z.2.1 i j*L.dv (f.state z) i)*dv j := by
          simp only [Finset.sum_add_distrib,add_mul]
        _=_ := by
          rw [hqsum,hvsum,hhess]
          simp only [Finset.sum_add_distrib,mul_add]
          ring

theorem state_motion {n r} (f : Map n r) (q : Motion n) (t : ℝ) :
    Lagrangian.state (f.motion q) t=f.state (Lagrangian.state q t) := rfl

/-- Momentum is the actual cotangent pullback, not a renamed vector. -/
theorem momentum_pullback {n r} (f : Map n r) (L : Jet r) (q : Motion n) (t : ℝ) :
    p (f.pullback L) q t=(f.jacobian (q.position t)).transpose*ᵥp L (f.motion q) t := rfl

theorem energy_pullback {n r} (f : Map n r) (L : Jet r) (q : Motion n) (t : ℝ) :
    Lagrangian.energy (f.pullback L) q t=Lagrangian.energy L (f.motion q) t := by
  change ((f.jacobian (q.position t)).transpose*ᵥp L (f.motion q) t) ⬝ᵥq.velocity t-
    L.value (Lagrangian.state (f.motion q) t)=
    p L (f.motion q) t ⬝ᵥ(f.jacobian (q.position t)*ᵥq.velocity t)-
      L.value (Lagrangian.state (f.motion q) t)
  rw [mulVec_transpose,dotProduct_mulVec]

/-- Full natural Lagrangian with an arbitrary genuinely differentiable
potential, rather than a quadratic-potential-only coordinate example. -/
def naturalJet {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) : Jet n where
  value z := naturalL m U z.2.1 z.2.2
  dt _ := 0
  dq z := -g z.2.1
  dv z := m • z.2.2
  derivative z := by
    let qmap : State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    let vmap : State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    have hkin := (HasFDerivAt.sum (u := Finset.univ) (fun i _ =>
      (((ContinuousLinearMap.proj i).hasFDerivAt.comp z vmap.hasFDerivAt).pow 2))).const_mul (m/2)
    have hpot := (gradient z.2.1).comp z qmap.hasFDerivAt
    convert hkin.sub hpot using 1
    · funext w
      simp [qmap,vmap,naturalL,Finset.sum_apply]
    · apply ContinuousLinearMap.ext
      rintro ⟨dt,dq,dv⟩
      simp [differential_apply,qmap,vmap,potentialDifferential,dotProductBilin,dotProduct,
        Finset.sum_apply,Finset.mul_sum,Finset.sum_sub_distrib,Finset.sum_add_distrib]
      have hs : (∑ i, m*z.2.2 i*dv i)=∑ i, m/2*(2*z.2.2 i*dv i) := by
        exact Finset.sum_congr rfl (fun i _ => by ring)
      rw [hs]
      ring

theorem natural_euler_lagrange {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (q : Motion n) (D : Set ℝ) :
    EulerLagrangeOn (naturalJet m U g gradient) q D ↔
      ∀ t ∈ D, ∀ i, m*q.acceleration t i= -g (q.position t) i := by
  constructor
  · intro h t ht i
    exact ((q.velocity_derivative t i).const_mul m).unique (h t ht i)
  · intro h t ht i
    simpa only [naturalJet,p,state,Pi.smul_apply,smul_eq_mul,Pi.neg_apply,h t ht i] using
      (q.velocity_derivative t i).const_mul m

/-- Euler--Lagrange is derived in the new coordinates by differentiating
Jᵀp; the Hessian terms cancel against the actual position partials. -/
theorem euler_lagrange_pullback {n r} (f : Map n r) (L : Jet r)
    (q : Motion n) (D : Set ℝ) (law : EulerLagrangeOn L (f.motion q) D) :
    EulerLagrangeOn (f.pullback L) q D := by
  intro t ht j
  have hd := HasDerivAt.sum (u := Finset.univ) (fun i _ =>
    (jacobian_along f q t i j).mul (law t ht i))
  convert hd using 1
  · funext s
    simp [p,Map.pullback,Map.motion,Lagrangian.state,Map.state,mulVec,transpose_apply,dotProduct,Finset.sum_apply]
  · simp only [Map.pullback,Lagrangian.state,Map.state,Map.motion,p]
    apply Finset.sum_congr rfl
    intro i _
    ring

/-- The reverse direction needs a full-rank coordinate map. A prescribed
embedding or singular Jacobian only gives the forward constrained equation. -/
theorem euler_lagrange_reflect {n r} (f : Map n r) (L : Jet r)
    (q : Motion n) (D : Set ℝ)
    (pdot : ℝ → Vec r)
    (hp : ∀ t i, HasDerivAt (fun s => p L (f.motion q) s i) (pdot t i) t)
    (injective : ∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec)
    (law : EulerLagrangeOn (f.pullback L) q D) :
    EulerLagrangeOn L (f.motion q) D := by
  intro t ht
  have he : pdot t=L.dq (Lagrangian.state (f.motion q) t) := by
    apply injective t ht
    ext j
    have hd := HasDerivAt.sum (u := Finset.univ) (fun i _ =>
      (jacobian_along f q t i j).mul (hp t i))
    have hfun : (∑ i, (fun u => f.jacobian (q.position u) i j)*
        (fun u => p L (f.motion q) u i))=
        (fun s => p (f.pullback L) q s j) := by
      funext s
      simp [momentum_pullback,mulVec,transpose_apply,dotProduct,Finset.sum_apply]
    rw [hfun] at hd
    have hh := hd.unique (law t ht j)
    change (∑ i, f.jacobian (q.position t) i j*pdot t i)=
      ∑ i, f.jacobian (q.position t) i j*L.dq (Lagrangian.state (f.motion q) t) i
    simp only [Map.pullback,Lagrangian.state,Map.state,Map.motion,p] at hh ⊢
    simp only [Finset.sum_add_distrib] at hh
    have hs : (∑ i, (∑ k, f.hessian (q.position t) i j k*q.velocity t k)*
        L.dv (t,(f.value (q.position t)),f.jacobian (q.position t)*ᵥq.velocity t) i)=
        ∑ i, L.dv (t,(f.value (q.position t)),f.jacobian (q.position t)*ᵥq.velocity t) i*
          ∑ k, f.hessian (q.position t) i j k*q.velocity t k := by
      exact Finset.sum_congr rfl (fun _ _ => mul_comm _ _)
    have hs2 : (∑ i, L.dq (t,(f.value (q.position t)),f.jacobian (q.position t)*ᵥq.velocity t) i*
        f.jacobian (q.position t) i j)=
        ∑ i, f.jacobian (q.position t) i j*
          L.dq (t,(f.value (q.position t)),f.jacobian (q.position t)*ᵥq.velocity t) i := by
      exact Finset.sum_congr rfl (fun _ _ => mul_comm _ _)
    rw [hs,hs2] at hh
    linarith
  intro i
  simpa only [he] using hp t i

theorem euler_lagrange_iff {n r} (f : Map n r) (L : Jet r)
    (q : Motion n) (D : Set ℝ) (pdot : ℝ → Vec r)
    (hp : ∀ t i, HasDerivAt (fun s => p L (f.motion q) s i) (pdot t i) t)
    (injective : ∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec) :
    EulerLagrangeOn (f.pullback L) q D ↔ EulerLagrangeOn L (f.motion q) D :=
  ⟨euler_lagrange_reflect f L q D pdot hp injective,euler_lagrange_pullback f L q D⟩

theorem natural_coordinate_euler_lagrange {n r} (f : Map n r)
    (m : ℝ) (U : Vec r → ℝ) (g : Vec r → Vec r) (gradient : PotentialGradient U g)
    (q : Motion n) (D : Set ℝ)
    (rank : ∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec) :
    EulerLagrangeOn (f.pullback (naturalJet m U g gradient)) q D ↔
      ∀ t ∈ D, ∀ i, m*(f.motion q).acceleration t i= -g ((f.motion q).position t) i := by
  have hp : ∀ t i, HasDerivAt
      (fun s => p (naturalJet m U g gradient) (f.motion q) s i)
      (m*(f.motion q).acceleration t i) t := by
    intro t i
    exact ((f.motion q).velocity_derivative t i).const_mul m
  exact (euler_lagrange_iff f _ q D _ hp rank).trans
    (natural_euler_lagrange m U g gradient (f.motion q) D)

/-- The kinetic metric is constructed by pulling back the Euclidean mass
quadratic form. Without full column rank it need not be positive definite. -/
def Map.kineticMetric {n r} (f : Map n r) (m : ℝ) (x : Vec n) :=
  m • ((f.jacobian x).transpose*f.jacobian x)

theorem kinetic_metric_value {n r} (f : Map n r) (m : ℝ) (x v : Vec n) :
    (m/2)*∑ i, ((f.jacobian x*ᵥv) i)^2=
      (v ⬝ᵥ(f.kineticMetric m x*ᵥv))/2 := by
  simp only [Map.kineticMetric,smul_mulVec,← Matrix.mulVec_mulVec,
    dotProduct_smul,smul_eq_mul]
  rw [dotProduct_transpose_mulVec]
  simp only [dotProduct,pow_two]
  ring

theorem kinetic_metric_positive {n r} (f : Map n r) (m : ℝ) (hm : 0<m)
    (x : Vec n) (injective : Function.Injective (f.jacobian x).mulVec) :
    (f.kineticMetric m x).PosDef := by
  have hi : (1 : Matrix (Fin r) (Fin r) ℝ).PosDef := Matrix.PosDef.one
  have hp := hi.conjTranspose_mul_mul_same injective
  have h : ((f.jacobian x).transpose*f.jacobian x).PosDef := by simpa using hp
  simpa only [Map.kineticMetric] using h.smul hm

theorem natural_pullback_metric {n r} (f : Map n r) (m : ℝ)
    (U : Vec r → ℝ) (g : Vec r → Vec r) (gradient : PotentialGradient U g)
    (t : ℝ) (x v : Vec n) :
    (f.pullback (naturalJet m U g gradient)).value (t,(x,v))=
      (v ⬝ᵥ(f.kineticMetric m x*ᵥv))/2-U (f.value x) := by
  change naturalL m U (f.value x) (f.jacobian x*ᵥv)=_
  rw [naturalL,kinetic_metric_value]

def zeroGradient (n : ℕ) : PotentialGradient (fun _ : Vec n => (0:ℝ)) (fun _ => 0) := by
  intro x
  convert hasFDerivAt_const (0:ℝ) x using 1
  apply ContinuousLinearMap.ext
  intro v
  simp [potentialDifferential,dotProductBilin,dotProduct]

def freeJet (n : ℕ) (m : ℝ) : Jet n :=
  naturalJet m (fun _ => 0) (fun _ => 0) (zeroGradient n)

/-- Spatial translations supply a complete finite deformation object.
The group law holds by vector addition, but the Noether proof only needs
finite invariance and actual parameter/time derivatives. -/
def translationVariation {n} (q : Motion n) (direction : Vec n) : FiniteVariation q where
  time _ t := t
  position e t := q.position t+e • direction
  clockRate _ _ := 1
  positionRate _ t := q.velocity t
  tau _ := 0
  dtau _ := 0
  eta _ := direction
  deta _ := 0
  identity_time _ := rfl
  identity_position _ := by simp
  time_derivative _ t := hasDerivAt_id t
  position_derivative e t i := (q.position_derivative t i).add_const (e*direction i)
  parameter_time t := hasDerivAt_const 0 t
  parameter_position t i := by
    simpa using ((hasDerivAt_id (0:ℝ)).mul_const (direction i)).const_add (q.position t i)
  parameter_clock _ := hasDerivAt_const 0 1
  parameter_velocity t i := hasDerivAt_const 0 (q.velocity t i)
  generator_time t := hasDerivAt_const t 0
  generator_position t i := hasDerivAt_const t (direction i)

theorem natural_finite_translation {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (q : Motion n) (direction : Vec n)
    (invariant : ∀ (x : Vec n) (e : ℝ), U (x+e • direction)=U x) (e t : ℝ) :
    (naturalJet m U g gradient).value ((translationVariation q direction).transformed e t)*
        (translationVariation q direction).clockRate e t=
      (naturalJet m U g gradient).value (state q t) := by
  simp [naturalJet,translationVariation,FiniteVariation.transformed,state,naturalL,invariant]

theorem translation_momentum_conservation {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (q : Motion n) (direction : Vec n)
    (invariant : ∀ (x : Vec n) (e : ℝ), U (x+e • direction)=U x) (a b : ℝ)
    (law : EulerLagrangeOn (naturalJet m U g gradient) q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b,
      (m • q.velocity t) ⬝ᵥdirection=(m • q.velocity a) ⬝ᵥdirection := by
  have he := finite_noether_conservation (naturalJet m U g gradient) q
    (translationVariation q direction) (fun _ _ => 0) (fun _ => 0) (fun _ => 0) a b
    (fun t _ => hasDerivAt_const 0 0) (fun t => hasDerivAt_const t 0)
    (fun t _ e => by simpa using natural_finite_translation m U g gradient q direction invariant e t) law
  simpa [noetherCharge,translationVariation,naturalJet,p,state,dotProduct] using he

/-- A finite Galilean boost has a nonzero boundary term even for the free
Lagrangian. Its time-dependent spatial generator is part of the object. -/
def boostVariation {n} (q : Motion n) (u : Vec n) : FiniteVariation q where
  time _ t := t
  position e t := q.position t+(e*t) • u
  clockRate _ _ := 1
  positionRate e t := q.velocity t+e • u
  tau _ := 0
  dtau _ := 0
  eta t := t • u
  deta _ := u
  identity_time _ := rfl
  identity_position _ := by simp
  time_derivative _ t := hasDerivAt_id t
  position_derivative e t i := by
    convert (q.position_derivative t i).add
      (((hasDerivAt_id t).const_mul e).mul_const (u i)) using 1
    · funext s
      simp [mul_assoc]
    · simp
  parameter_time t := hasDerivAt_const 0 t
  parameter_position t i := by
    simpa [mul_assoc] using (((hasDerivAt_id (0:ℝ)).mul_const t).mul_const (u i)).const_add
      (q.position t i)
  parameter_clock _ := hasDerivAt_const 0 1
  parameter_velocity t i := by
    simpa using ((hasDerivAt_id (0:ℝ)).mul_const (u i)).const_add (q.velocity t i)
  generator_time t := hasDerivAt_const t 0
  generator_position t i := by simpa using (hasDerivAt_id t).mul_const (u i)

def boostGauge {n} (m : ℝ) (q : Motion n) (u : Vec n) (e t : ℝ) :=
  e*((m • q.velocity t) ⬝ᵥu)+(m/2)*e^2*(u ⬝ᵥu)

def boostBoundary {n} (m : ℝ) (q : Motion n) (u : Vec n) (e t : ℝ) :=
  e*((m • q.position t) ⬝ᵥu)+(m/2)*e^2*t*(u ⬝ᵥu)

theorem boost_boundary_derivative {n} (m : ℝ) (q : Motion n) (u : Vec n) (e t : ℝ) :
    HasDerivAt (boostBoundary m q u e) (boostGauge m q u e t) t := by
  have hp : HasDerivAt (fun s => (m • q.position s) ⬝ᵥu)
      ((m • q.velocity t) ⬝ᵥu) t := by
    convert HasDerivAt.sum (u := Finset.univ) (fun i _ =>
      ((q.position_derivative t i).const_mul m).mul_const (u i)) using 1
    · funext s
      simp [dotProduct,Finset.sum_apply]
    · simp [dotProduct]
  convert (hp.const_mul e).add (((hasDerivAt_id t).const_mul ((m/2)*e^2)).mul_const
    (u ⬝ᵥu)) using 1
  · funext s
    simp [boostBoundary]
  · simp [boostGauge]

theorem free_finite_boost {n} (m : ℝ) (q : Motion n) (u : Vec n) (e t : ℝ) :
    (freeJet n m).value ((boostVariation q u).transformed e t)*
        (boostVariation q u).clockRate e t=
      (freeJet n m).value (state q t)+boostGauge m q u e t := by
  simp only [freeJet,naturalJet,naturalL,boostVariation,FiniteVariation.transformed,
    state,div_one,mul_one,sub_zero,Pi.add_apply,Pi.smul_apply,smul_eq_mul,boostGauge]
  have he : ∑ i, (q.velocity t i+e*u i)^2=
      (∑ i, (q.velocity t i)^2)+2*e*(q.velocity t ⬝ᵥu)+e^2*(u ⬝ᵥu) := by
    simp only [dotProduct,Finset.mul_sum,← Finset.sum_add_distrib]
    apply Finset.sum_congr rfl
    intro i _
    ring
  rw [he]
  simp only [smul_dotProduct,smul_eq_mul]
  ring

theorem boost_gauge_derivative {n} (m : ℝ) (q : Motion n) (u : Vec n) (t : ℝ) :
    HasDerivAt (fun e => boostGauge m q u e t) ((m • q.velocity t) ⬝ᵥu) 0 := by
  convert ((hasDerivAt_id (0:ℝ)).mul_const ((m • q.velocity t) ⬝ᵥu)).add
    ((((hasDerivAt_id (0:ℝ)).pow 2).const_mul (m/2)).mul_const (u ⬝ᵥu)) using 1
  · funext e
    simp [boostGauge]
  · simp

theorem boost_noether_conservation {n} (m : ℝ) (q : Motion n) (u : Vec n) (a b : ℝ)
    (law : EulerLagrangeOn (freeJet n m) q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b,
      (m • q.velocity t) ⬝ᵥ(t • u)-(m • q.position t) ⬝ᵥu=
        (m • q.velocity a) ⬝ᵥ(a • u)-(m • q.position a) ⬝ᵥu := by
  have hb (t : ℝ) : HasDerivAt (fun s => (m • q.position s) ⬝ᵥu)
      ((m • q.velocity t) ⬝ᵥu) t := by
    convert HasDerivAt.sum (u := Finset.univ) (fun i _ =>
      ((q.position_derivative t i).const_mul m).mul_const (u i)) using 1
    · funext s
      simp [dotProduct,Finset.sum_apply]
    · simp [dotProduct]
  have he := finite_noether_conservation (freeJet n m) q (boostVariation q u)
    (boostGauge m q u) (fun t => (m • q.position t) ⬝ᵥu)
    (fun t => (m • q.velocity t) ⬝ᵥu) a b
    (fun t _ => boost_gauge_derivative m q u t) hb
    (fun t _ e => free_finite_boost m q u e t) law
  simpa [noetherCharge,boostVariation,freeJet,naturalJet,p,state,dotProduct] using he

/-- Linear spatial deformations parameterized by their actual derivative
at the identity. Rotation families are instances, not free symmetry tags. -/
def linearVariation {n} (q : Motion n) (R : ℝ → PhysHorizon.Frames.Mat n)
    (A : PhysHorizon.Frames.Mat n) (identity : R 0=1)
    (derivative : ∀ i j, HasDerivAt (fun e => R e i j) (A i j) 0) : FiniteVariation q where
  time _ t := t
  position e t := R e*ᵥq.position t
  clockRate _ _ := 1
  positionRate e t := R e*ᵥq.velocity t
  tau _ := 0
  dtau _ := 0
  eta t := A*ᵥq.position t
  deta t := A*ᵥq.velocity t
  identity_time _ := rfl
  identity_position _ := by simp [identity]
  time_derivative _ t := hasDerivAt_id t
  position_derivative e t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ =>
      (q.position_derivative t j).const_mul (R e i j)) using 1
    · funext s
      simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl
  parameter_time t := hasDerivAt_const 0 t
  parameter_position t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ =>
      (derivative i j).mul_const (q.position t j)) using 1
    · funext e
      simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl
  parameter_clock _ := hasDerivAt_const 0 1
  parameter_velocity t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ =>
      (derivative i j).mul_const (q.velocity t j)) using 1
    · funext e
      simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl
  generator_time t := hasDerivAt_const t 0
  generator_position t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ =>
      (q.position_derivative t j).const_mul (A i j)) using 1
    · funext s
      simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl

theorem natural_finite_rotation {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (q : Motion n)
    (R : ℝ → PhysHorizon.Frames.Mat n) (A : PhysHorizon.Frames.Mat n)
    (identity : R 0=1) (derivative : ∀ i j, HasDerivAt (fun e => R e i j) (A i j) 0)
    (orthogonal : ∀ e, (R e).transpose*R e=1)
    (invariant : ∀ x e, U (R e*ᵥx)=U x) (e t : ℝ) :
    (naturalJet m U g gradient).value ((linearVariation q R A identity derivative).transformed e t)*
        (linearVariation q R A identity derivative).clockRate e t=
      (naturalJet m U g gradient).value (state q t) := by
  have he := PhysHorizon.Frames.orthogonal_dot (R e) (orthogonal e) (q.velocity t) (q.velocity t)
  have hs : (∑ i, ((R e*ᵥq.velocity t) i)^2)=∑ i, (q.velocity t i)^2 := by
    simpa only [dotProduct,pow_two] using he
  simpa [naturalJet,linearVariation,FiniteVariation.transformed,state,naturalL,hs,invariant]

theorem rotation_momentum_conservation {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (gradient : PotentialGradient U g) (q : Motion n)
    (R : ℝ → PhysHorizon.Frames.Mat n) (A : PhysHorizon.Frames.Mat n)
    (identity : R 0=1) (derivative : ∀ i j, HasDerivAt (fun e => R e i j) (A i j) 0)
    (orthogonal : ∀ e, (R e).transpose*R e=1)
    (invariant : ∀ x e, U (R e*ᵥx)=U x) (a b : ℝ)
    (law : EulerLagrangeOn (naturalJet m U g gradient) q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b,
      (m • q.velocity t) ⬝ᵥ(A*ᵥq.position t)=
        (m • q.velocity a) ⬝ᵥ(A*ᵥq.position a) := by
  have he := finite_noether_conservation (naturalJet m U g gradient) q
    (linearVariation q R A identity derivative) (fun _ _ => 0) (fun _ => 0) (fun _ => 0) a b
    (fun t _ => hasDerivAt_const 0 0) (fun t => hasDerivAt_const t 0)
    (fun t _ e => by simpa using
      natural_finite_rotation m U g gradient q R A identity derivative orthogonal invariant e t) law
  simpa [noetherCharge,linearVariation,naturalJet,p,state,dotProduct] using he

theorem axial_rotation_group (s t : ℝ) :
    PhysHorizon.Frames.spinBasis 1 (s+t)=
      PhysHorizon.Frames.spinBasis 1 s*PhysHorizon.Frames.spinBasis 1 t := by
  ext i j
  simp only [Matrix.mul_apply]
  fin_cases i <;> fin_cases j <;>
    simp [PhysHorizon.Frames.spinBasis,Fin.sum_univ_succ,
      Real.cos_add,Real.sin_add] <;> ring

theorem axial_rotation_momentum (m : ℝ) (U : Vec 3 → ℝ) (g : Vec 3 → Vec 3)
    (gradient : PotentialGradient U g) (q : Motion 3)
    (invariant : ∀ x e, U (PhysHorizon.Frames.spinBasis 1 e*ᵥx)=U x) (a b : ℝ)
    (law : EulerLagrangeOn (naturalJet m U g gradient) q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b,
      PhysHorizon.Mechanics.angular m q t 0 1=PhysHorizon.Mechanics.angular m q a 0 1 := by
  have hid : PhysHorizon.Frames.spinBasis 1 0=1 := by
    ext i j
    fin_cases i <;> fin_cases j <;> simp [PhysHorizon.Frames.spinBasis]
  have he := rotation_momentum_conservation m U g gradient q (PhysHorizon.Frames.spinBasis 1)
    (PhysHorizon.Frames.spinRate 1 0) hid (PhysHorizon.Frames.spin_derivative 1 0)
    (PhysHorizon.Frames.spin_left 1) invariant a b law
  have hc (t : ℝ) : (m • q.velocity t) ⬝ᵥ(PhysHorizon.Frames.spinRate 1 0*ᵥq.position t)=
      PhysHorizon.Mechanics.angular m q t 0 1 := by
    simp [PhysHorizon.Frames.spinRate,PhysHorizon.Mechanics.angular,
      momentum,mulVec,dotProduct,Fin.sum_univ_succ]
    ring
  simpa only [hc] using he

/-- A nonlinear global chart f(x,y)=(x,y+a*x²); its Hessian is nonzero.
This witness prevents affine-only derivative rules from passing as general
coordinate transport. -/
def shear (a : ℝ) : Map 2 2 where
  value x := ![x 0,x 1+a*(x 0)^2]
  jacobian x := !![1,0;2*a*x 0,1]
  hessian _ i := if i=0 then 0 else !![2*a,0;0,0]
  derivative x i := by
    fin_cases i
    · convert (ContinuousLinearMap.proj (0 : Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := x) using 1
      · funext y; simp
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · have hh := ((ContinuousLinearMap.proj (1 : Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := x)).add
        ((((ContinuousLinearMap.proj (0 : Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := x)).pow 2).const_mul a)
      convert hh using 1
      · funext y; simp
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
        ring
  jacobian_derivative x i j := by
    fin_cases i <;> fin_cases j
    · convert hasFDerivAt_const (1:ℝ) x using 1
      · funext y; simp
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · convert hasFDerivAt_const (0:ℝ) x using 1
      · funext y; simp
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · convert ((ContinuousLinearMap.proj (0 : Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := x)).const_mul (2*a) using 1
      · funext y; simp
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
    · convert hasFDerivAt_const (1:ℝ) x using 1
      · funext y; simp
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
  hessian_symmetric x i := by
    fin_cases i <;> ext j k <;> fin_cases j <;> fin_cases k <;> simp

theorem shear_inverse (a : ℝ) (x : Vec 2) :
    (shear (-a)).value ((shear a).value x)=x ∧ (shear a).value ((shear (-a)).value x)=x := by
  constructor <;> ext i <;> fin_cases i <;> simp [shear] <;> ring

theorem shear_jacobian_inverse (a : ℝ) (x : Vec 2) :
    (shear (-a)).jacobian ((shear a).value x)*(shear a).jacobian x=1 ∧
      (shear a).jacobian x*(shear (-a)).jacobian ((shear a).value x)=1 := by
  constructor <;> ext i j <;> fin_cases i <;> fin_cases j <;>
    simp [shear,Matrix.mul_apply,Fin.sum_univ_succ] <;> ring

theorem shear_acceleration (a : ℝ) (q : Motion 2) (t : ℝ) :
    ((shear a).motion q).acceleration t=
      ![q.acceleration t 0,
        q.acceleration t 1+2*a*q.position t 0*q.acceleration t 0+
          2*a*(q.velocity t 0)^2] := by
  ext i
  fin_cases i <;> simp [Map.motion,shear,mulVec,dotProduct,Fin.sum_univ_succ] <;> ring

theorem shear_kinetic_metric (a m : ℝ) (x : Vec 2) :
    (shear a).kineticMetric m x=
      !![m*(1+4*a^2*(x 0)^2),2*m*a*x 0;2*m*a*x 0,m] := by
  ext i j
  fin_cases i <;> fin_cases j <;>
    simp [Map.kineticMetric,shear,Matrix.mul_apply,Fin.sum_univ_succ] <;> ring_nf <;> simp

theorem shear_rank (a : ℝ) (x : Vec 2) :
    Function.Injective ((shear a).jacobian x).mulVec ∧
      Function.Injective ((shear a).jacobian x).transpose.mulVec := by
  have hh := shear_jacobian_inverse a x
  constructor
  · intro v w h
    have he := congrArg (((shear (-a)).jacobian ((shear a).value x)).mulVec) h
    simpa only [mulVec_mulVec,hh.1,one_mulVec] using he
  · intro v w h
    have hi : (((shear (-a)).jacobian ((shear a).value x)).transpose)*
        ((shear a).jacobian x).transpose=1 := by
      rw [← transpose_mul,hh.2,transpose_one]
    have he := congrArg (((shear (-a)).jacobian ((shear a).value x)).transpose.mulVec) h
    simpa only [mulVec_mulVec,hi,one_mulVec] using he

/-- Free Cartesian motion becomes a genuinely nonlinear generalized
coordinate equation. The quadratic velocity term is derived, not assumed. -/
theorem shear_free_euler_lagrange (a m : ℝ) (hm : m ≠ 0)
    (q : Motion 2) (D : Set ℝ) :
    EulerLagrangeOn ((shear a).pullback (freeJet 2 m)) q D ↔
      ∀ t ∈ D, q.acceleration t 0=0 ∧
        q.acceleration t 1+2*a*(q.velocity t 0)^2=0 := by
  rw [freeJet,natural_coordinate_euler_lagrange (shear a) m _ _ (zeroGradient 2) q D
    (fun t _ => (shear_rank a (q.position t)).2)]
  constructor
  · intro h t ht
    have h0 := h t ht 0
    have h1 := h t ht 1
    simp only [shear_acceleration,Matrix.cons_val_zero,Matrix.cons_val_one,
      Pi.zero_apply,neg_zero,mul_eq_zero,hm,false_or] at h0 h1
    exact ⟨h0,by simpa only [h0,mul_zero,add_zero] using h1⟩
  · intro h t ht i
    have hh := h t ht
    fin_cases i <;> simp [shear_acceleration,hh.1,hh.2]

/-- A singular coordinate map cannot reflect unconstrained dynamics. The
rejected case is exhibited by a zero Jacobian, not a missing rank assertion. -/
theorem zero_jacobian_not_injective :
    ¬ Function.Injective (0 : Matrix (Fin 1) (Fin 1) ℝ).transpose.mulVec := by
  intro h
  have he : (0 : Vec 1)=(fun _ => (1:ℝ)) := h (by simp)
  have hf := congrFun he 0
  norm_num at hf

end
end PhysHorizon.Coordinates
