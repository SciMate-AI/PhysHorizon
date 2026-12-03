module

public import PhysHorizon.Coordinates
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.TimeCoordinates
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical PhysHorizon.Lagrangian PhysHorizon.Coordinates Matrix Finset

/-- Add the physical clock to a twice differentiable configuration path. -/
def clockLift {n} (q : Motion n) : Motion (n+1) where
  position t := Fin.cons t (q.position t)
  velocity t := Fin.cons 1 (q.velocity t)
  acceleration t := Fin.cons 0 (q.acceleration t)
  position_derivative t i := by
    refine Fin.cases ?_ (fun j => ?_) i
    · exact hasDerivAt_id t
    · exact q.position_derivative t j
  velocity_derivative t i := by
    refine Fin.cases ?_ (fun j => ?_) i
    · exact hasDerivAt_const t 1
    · exact q.velocity_derivative t j

/-- A time-dependent chart is a genuine C2 map on (time,configuration).
No equation of motion or invertibility is included in its definition. -/
abbrev TimeMap (n r : ℕ) := Map (n+1) r

def motion {n r} (f : TimeMap n r) (q : Motion n) := f.motion (clockLift q)
def timeRate {n r} (f : TimeMap n r) (t : ℝ) (x : Vec n) : Vec r :=
  fun i => f.jacobian (Fin.cons t x) i 0
def spatialJacobian {n r} (f : TimeMap n r) (t : ℝ) (x : Vec n) : Matrix (Fin r) (Fin n) ℝ :=
  fun i j => f.jacobian (Fin.cons t x) i j.succ

theorem velocity_formula {n r} (f : TimeMap n r) (q : Motion n) (t : ℝ) (i : Fin r) :
    (motion f q).velocity t i=timeRate f t (q.position t) i+
      (spatialJacobian f t (q.position t)*ᵥq.velocity t) i := by
  simp [motion,Map.motion,clockLift,timeRate,spatialJacobian,mulVec,dotProduct,Fin.sum_univ_succ]

theorem acceleration_formula {n r} (f : TimeMap n r) (q : Motion n) (t : ℝ) (i : Fin r) :
    (motion f q).acceleration t i=
      f.hessian (Fin.cons t (q.position t)) i 0 0+
      2*∑ j, f.hessian (Fin.cons t (q.position t)) i 0 j.succ*q.velocity t j+
      (spatialJacobian f t (q.position t)*ᵥq.acceleration t) i+
      ∑ j, (∑ k, f.hessian (Fin.cons t (q.position t)) i j.succ k.succ*q.velocity t k)*q.velocity t j := by
  have hs (j : Fin n) : f.hessian (Fin.cons t (q.position t)) i j.succ 0=
      f.hessian (Fin.cons t (q.position t)) i 0 j.succ :=
    congrFun (congrFun (f.hessian_symmetric (Fin.cons t (q.position t)) i) 0) j.succ
  simp [motion,Map.motion,clockLift,spatialJacobian,mulVec,dotProduct,Fin.sum_univ_succ,
    add_mul,Finset.sum_add_distrib,hs]
  ring

/-- Restrict a genuine extended Lagrangian to clock position t and clock
velocity 1. Its time derivative includes the clock-position partial. -/
def freezeState {n} (z : State n) : State (n+1) :=
  (z.1,(Fin.cons z.1 z.2.1,Fin.cons 1 z.2.2))

def freezeJet {n} (K : Jet (n+1)) : Jet n where
  value z := K.value (freezeState z)
  dt z := K.dt (freezeState z)+K.dq (freezeState z) 0
  dq z j := K.dq (freezeState z) j.succ
  dv z j := K.dv (freezeState z) j.succ
  derivative z := by
    let tm : State n →L[ℝ] ℝ := ContinuousLinearMap.fst ℝ ℝ (Vec n × Vec n)
    let qm : State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    let vm : State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    let qext : State n →L[ℝ] Vec (n+1) := ContinuousLinearMap.pi
      (Fin.cases tm (fun j => (ContinuousLinearMap.proj j).comp qm))
    let vext : State n →L[ℝ] Vec (n+1) := ContinuousLinearMap.pi
      (Fin.cases 0 (fun j => (ContinuousLinearMap.proj j).comp vm))
    have hq : HasFDerivAt (fun x : State n => Fin.cons x.1 x.2.1) qext z := by
      apply hasFDerivAt_pi.mpr
      intro i
      refine Fin.cases ?_ (fun j => ?_) i
      · exact tm.hasFDerivAt
      · exact ((ContinuousLinearMap.proj j).comp qm).hasFDerivAt
    have hv : HasFDerivAt (fun x : State n => Fin.cons 1 x.2.2) vext z := by
      apply hasFDerivAt_pi.mpr
      intro i
      refine Fin.cases ?_ (fun j => ?_) i
      · exact hasFDerivAt_const (1:ℝ) z
      · exact ((ContinuousLinearMap.proj j).comp vm).hasFDerivAt
    have hh := (K.derivative (freezeState z)).comp z (tm.hasFDerivAt.prodMk (hq.prodMk hv))
    convert hh using 1
    · rfl
    · apply ContinuousLinearMap.ext
      rintro ⟨dt,dq,dv⟩
      simp [differential_apply,tm,qm,vm,qext,vext,Fin.sum_univ_succ,Fin.cons]
      ring

def pullback {n r} (f : TimeMap n r) (L : Jet r) := freezeJet (f.pullback L)

theorem state_motion {n r} (f : TimeMap n r) (q : Motion n) (t : ℝ) :
    Lagrangian.state (motion f q) t=f.state (freezeState (Lagrangian.state q t)) := rfl

theorem momentum_pullback {n r} (f : TimeMap n r) (L : Jet r) (q : Motion n) (t : ℝ) :
    p (pullback f L) q t=(spatialJacobian f t (q.position t)).transpose*ᵥp L (motion f q) t := rfl

theorem energy_pullback {n r} (f : TimeMap n r) (L : Jet r) (q : Motion n) (t : ℝ) :
    energy (pullback f L) q t=energy L (motion f q) t-
      p L (motion f q) t ⬝ᵥtimeRate f t (q.position t) := by
  have hv : (motion f q).velocity t=timeRate f t (q.position t)+
      spatialJacobian f t (q.position t)*ᵥq.velocity t := funext (velocity_formula f q t)
  change ((spatialJacobian f t (q.position t)).transpose*ᵥp L (motion f q) t) ⬝ᵥq.velocity t-
    L.value (state (motion f q) t)=_
  rw [mulVec_transpose,← dotProduct_mulVec]
  dsimp [energy]
  rw [hv]
  simp only [Pi.add_apply,mul_add,Finset.sum_add_distrib,dotProduct]
  ring

theorem euler_lagrange_pullback {n r} (f : TimeMap n r) (L : Jet r)
    (q : Motion n) (D : Set ℝ) (law : EulerLagrangeOn L (motion f q) D) :
    EulerLagrangeOn (pullback f L) q D := by
  have hh := PhysHorizon.Coordinates.euler_lagrange_pullback f L (clockLift q) D law
  intro t ht j
  exact hh t ht j.succ


/-- Full-rank spatial Jacobian suffices; no clock equation is added to the
physical Euler--Lagrange equations. -/
theorem euler_lagrange_reflect {n r} (f : TimeMap n r) (L : Jet r)
    (q : Motion n) (D : Set ℝ) (pdot : ℝ → Vec r)
    (hp : ∀ t i, HasDerivAt (fun s => p L (motion f q) s i) (pdot t i) t)
    (injective : ∀ t ∈ D, Function.Injective (spatialJacobian f t (q.position t)).transpose.mulVec)
    (law : EulerLagrangeOn (pullback f L) q D) :
    EulerLagrangeOn L (motion f q) D := by
  intro t ht
  have he : pdot t=L.dq (state (motion f q) t) := by
    apply injective t ht
    ext j
    have hd := HasDerivAt.sum (u := Finset.univ) (fun i _ =>
      (jacobian_along f (clockLift q) t i j.succ).mul (hp t i))
    have hfun : (∑ i, (fun u => f.jacobian ((clockLift q).position u) i j.succ)*
        (fun u => p L (motion f q) u i))=(fun u => p (pullback f L) q u j) := by
      funext u
      simp [momentum_pullback,spatialJacobian,clockLift,mulVec,transpose_apply,dotProduct,Finset.sum_apply]
    rw [hfun] at hd
    have hh := hd.unique (law t ht j)
    change (∑ i, f.jacobian (Fin.cons t (q.position t)) i j.succ*pdot t i)=
      ∑ i, f.jacobian (Fin.cons t (q.position t)) i j.succ*L.dq (state (motion f q) t) i
    simp only [pullback,freezeJet,freezeState,Map.pullback,state,Map.state,Map.motion,
      motion,clockLift,p] at hh ⊢
    simp only [Finset.sum_add_distrib] at hh
    have hcancel : (∑ i, (∑ k, f.hessian (Fin.cons t (q.position t)) i j.succ k*
        (Fin.cons (1:ℝ) (q.velocity t) : Vec (n+1)) k)*
        L.dv (t,f.value (Fin.cons t (q.position t)),f.jacobian (Fin.cons t (q.position t))*ᵥFin.cons 1 (q.velocity t)) i)=
      ∑ i, L.dv (t,f.value (Fin.cons t (q.position t)),f.jacobian (Fin.cons t (q.position t))*ᵥFin.cons 1 (q.velocity t)) i*
        ∑ k, f.hessian (Fin.cons t (q.position t)) i j.succ k*(Fin.cons (1:ℝ) (q.velocity t) : Vec (n+1)) k := by
      exact Finset.sum_congr rfl (fun _ _ => mul_comm _ _)
    rw [hcancel] at hh
    have hcomm : (∑ i, L.dq (t,f.value (Fin.cons t (q.position t)),f.jacobian (Fin.cons t (q.position t))*ᵥFin.cons 1 (q.velocity t)) i*
        f.jacobian (Fin.cons t (q.position t)) i j.succ)=
      ∑ i, f.jacobian (Fin.cons t (q.position t)) i j.succ*
        L.dq (t,f.value (Fin.cons t (q.position t)),f.jacobian (Fin.cons t (q.position t))*ᵥFin.cons 1 (q.velocity t)) i :=
      Finset.sum_congr rfl (fun _ _ => mul_comm _ _)
    rw [hcomm] at hh
    linarith
  intro i
  simpa only [he] using hp t i

def nonlinear (a : ℝ) : TimeMap 1 1 where
  value z := ![z 1+a*z 0*(z 1)^2]
  jacobian z := ![![a*(z 1)^2,1+2*a*z 0*z 1]]
  hessian z _ := !![0,2*a*z 1;2*a*z 1,2*a*z 0]
  derivative z i := by
    fin_cases i
    have ht := (ContinuousLinearMap.proj (0:Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := z)
    have hq := (ContinuousLinearMap.proj (1:Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := z)
    convert hq.add ((ht.mul (hq.pow 2)).const_mul a) using 1
    · funext w; simp; ring
    · apply ContinuousLinearMap.ext
      intro v
      simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
      ring
  jacobian_derivative z i j := by
    fin_cases i
    fin_cases j
    · convert (((ContinuousLinearMap.proj (1:Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := z)).pow 2).const_mul a using 1
      · rfl
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
        ring
    · have hh := (((ContinuousLinearMap.proj (0:Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := z)).mul
        ((ContinuousLinearMap.proj (1:Fin 2) : Vec 2 →L[ℝ] ℝ).hasFDerivAt (x := z))).const_mul (2*a)
      convert hh.const_add 1 using 1
      · funext w; simp; ring
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
        ring
  hessian_symmetric z i := by
    ext j k
    fin_cases j <;> fin_cases k <;> simp

theorem nonlinear_kinematics (a : ℝ) (q : Motion 1) (t : ℝ) :
    (motion (nonlinear a) q).velocity t 0=
      a*(q.position t 0)^2+(1+2*a*t*q.position t 0)*q.velocity t 0 ∧
    (motion (nonlinear a) q).acceleration t 0=
      (1+2*a*t*q.position t 0)*q.acceleration t 0+
      4*a*q.position t 0*q.velocity t 0+2*a*t*(q.velocity t 0)^2 := by
  constructor
  · rw [velocity_formula]
    simp [nonlinear,timeRate,spatialJacobian,mulVec,dotProduct,Fin.sum_univ_succ]
  · rw [acceleration_formula]
    simp [nonlinear,spatialJacobian,mulVec,dotProduct,Fin.sum_univ_succ]
    ring

end
end PhysHorizon.TimeCoordinates
