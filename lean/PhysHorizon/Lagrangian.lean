module

public import PhysHorizon.Analytical

/-! Time-dependent Cartesian Lagrangians with an actual joint differential.
The Euler--Lagrange law is separate from differentiability. Infinitesimal
Noether symmetry is the local identity, including time shift and gauge term;
it is not the conservation conclusion used as an assumption. -/

@[expose] public section
namespace PhysHorizon.Lagrangian
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical Finset Matrix

abbrev State (n : ℕ) := ℝ × (Vec n × Vec n)

def differential {n} (lt : ℝ) (lq lv : Vec n) : State n →L[ℝ] ℝ :=
  lt • ContinuousLinearMap.fst ℝ ℝ (Vec n × Vec n) +
  (potentialDifferential lq).comp ((ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).comp
    (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))) +
  (potentialDifferential lv).comp ((ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp
    (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n)))

theorem differential_apply {n} (lt : ℝ) (lq lv : Vec n) (dt : ℝ) (dq dv : Vec n) :
    differential lt lq lv (dt,(dq,dv))=lt*dt+∑ i, lq i*dq i + ∑ i, lv i*dv i := by
  simp [differential,potentialDifferential,dotProductBilin,dotProduct]

structure Jet (n : ℕ) where
  value : State n → ℝ
  dt : State n → ℝ
  dq : State n → Vec n
  dv : State n → Vec n
  derivative : ∀ z, HasFDerivAt value (differential (dt z) (dq z) (dv z)) z

def state {n} (q : Motion n) (t : ℝ) : State n := (t,(q.position t,q.velocity t))
def p {n} (L : Jet n) (q : Motion n) (t : ℝ) := L.dv (state q t)
def energy {n} (L : Jet n) (q : Motion n) (t : ℝ) :=
  (∑ i, p L q t i*q.velocity t i)-L.value (state q t)

def EulerLagrangeOn {n} (L : Jet n) (q : Motion n) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, ∀ i, HasDerivAt (fun s => p L q s i) (L.dq (state q t) i) t

theorem along_derivative {n} (L : Jet n) (q : Motion n) (t : ℝ) :
    HasDerivAt (fun s => L.value (state q s))
      (L.dt (state q t)+∑ i, L.dq (state q t) i*q.velocity t i+
        ∑ i, p L q t i*q.acceleration t i) t := by
  have hpath := (hasDerivAt_id t).prodMk
    ((hasDerivAt_pi.mpr (q.position_derivative t)).prodMk
      (hasDerivAt_pi.mpr (q.velocity_derivative t)))
  convert (L.derivative (state q t)).comp_hasDerivAt t hpath using 1
  · rfl
  · simp only [differential_apply,mul_one,p]

theorem energy_derivative {n} (L : Jet n) (q : Motion n) (D : Set ℝ)
    (law : EulerLagrangeOn L q D) (t : ℝ) (ht : t ∈ D) :
    HasDerivAt (energy L q) (-L.dt (state q t)) t := by
  have h := (HasDerivAt.sum (u := Finset.univ) (fun i _ =>
    (law t ht i).mul (q.velocity_derivative t i))).sub (along_derivative L q t)
  convert h using 1
  · funext s
    simp [energy,Finset.sum_apply]
  · simp only [Finset.sum_add_distrib]
    ring

theorem autonomous_energy {n} (L : Jet n) (q : Motion n) (a b : ℝ)
    (law : EulerLagrangeOn L q (Set.Icc a b))
    (autonomous : ∀ t ∈ Set.Icc a b, L.dt (state q t)=0) :
    ∀ t ∈ Set.Icc a b, energy L q t=energy L q a := by
  apply constant_of_has_deriv_right_zero
  · intro t ht
    exact (energy_derivative L q _ law t ht).continuousAt.continuousWithinAt
  · intro t ht
    have hm : t ∈ Set.Icc a b := ⟨ht.1,ht.2.le⟩
    simpa [autonomous t hm] using (energy_derivative L q _ law t hm).hasDerivWithinAt (s := Set.Ici t)

def noetherCharge {n} (L : Jet n) (q : Motion n) (η : ℝ → Vec n)
    (τ B : ℝ → ℝ) (t : ℝ) := (∑ i, p L q t i*η t i)-energy L q t*τ t-B t

/-- Off-shell first-order invariance of L dt up to dB. η and τ are the
generator along the trajectory, with actual time derivatives supplied below. -/
def InfinitesimalSymmetryOn {n} (L : Jet n) (q : Motion n)
    (η dη : ℝ → Vec n) (τ dτ dB : ℝ → ℝ) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, L.dt (state q t)*τ t +
    (∑ i, L.dq (state q t) i*η t i) +
    (∑ i, p L q t i*(dη t i-q.velocity t i*dτ t))+
    L.value (state q t)*dτ t=dB t

theorem noether_derivative {n} (L : Jet n) (q : Motion n)
    (η dη : ℝ → Vec n) (τ dτ B dB : ℝ → ℝ) (D : Set ℝ)
    (hη : ∀ t i, HasDerivAt (fun s => η s i) (dη t i) t)
    (hτ : ∀ t, HasDerivAt τ (dτ t) t) (hB : ∀ t, HasDerivAt B (dB t) t)
    (law : EulerLagrangeOn L q D)
    (symmetry : InfinitesimalSymmetryOn L q η dη τ dτ dB D)
    (t : ℝ) (ht : t ∈ D) :
    HasDerivAt (noetherCharge L q η τ B) 0 t := by
  have h := ((HasDerivAt.sum (u := Finset.univ) (fun i _ =>
    (law t ht i).mul (hη t i))).sub ((energy_derivative L q D law t ht).mul (hτ t))).sub (hB t)
  convert h using 1
  · funext s
    simp [noetherCharge,Finset.sum_apply]
  · have hs := symmetry t ht
    simp only [mul_sub,Finset.sum_sub_distrib,← mul_assoc,← Finset.sum_mul] at hs
    simp only [Finset.sum_add_distrib,energy]
    linarith

theorem noether_conservation {n} (L : Jet n) (q : Motion n)
    (η dη : ℝ → Vec n) (τ dτ B dB : ℝ → ℝ) (a b : ℝ)
    (hη : ∀ t i, HasDerivAt (fun s => η s i) (dη t i) t)
    (hτ : ∀ t, HasDerivAt τ (dτ t) t) (hB : ∀ t, HasDerivAt B (dB t) t)
    (law : EulerLagrangeOn L q (Set.Icc a b))
    (symmetry : InfinitesimalSymmetryOn L q η dη τ dτ dB (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b, noetherCharge L q η τ B t=noetherCharge L q η τ B a := by
  apply constant_of_has_deriv_right_zero
  · intro t ht
    exact (noether_derivative L q η dη τ dτ B dB _ hη hτ hB law symmetry t ht).continuousAt.continuousWithinAt
  · intro t ht
    exact (noether_derivative L q η dη τ dτ B dB _ hη hτ hB law symmetry t
      ⟨ht.1,ht.2.le⟩).hasDerivWithinAt

/-- A finite one-parameter deformation of a trajectory, including time
change. Its two sorts of derivatives are actual derivatives. The family
need not satisfy a group law: finite invariance along the family suffices
for the infinitesimal Noether theorem. -/
structure FiniteVariation {n} (q : Motion n) where
  time : ℝ → ℝ → ℝ
  position : ℝ → ℝ → Vec n
  clockRate : ℝ → ℝ → ℝ
  positionRate : ℝ → ℝ → Vec n
  tau : ℝ → ℝ
  dtau : ℝ → ℝ
  eta : ℝ → Vec n
  deta : ℝ → Vec n
  identity_time : ∀ t, time 0 t=t
  identity_position : ∀ t, position 0 t=q.position t
  time_derivative : ∀ e t, HasDerivAt (time e) (clockRate e t) t
  position_derivative : ∀ e t i, HasDerivAt (fun s => position e s i) (positionRate e t i) t
  parameter_time : ∀ t, HasDerivAt (fun e => time e t) (tau t) 0
  parameter_position : ∀ t i, HasDerivAt (fun e => position e t i) (eta t i) 0
  parameter_clock : ∀ t, HasDerivAt (fun e => clockRate e t) (dtau t) 0
  parameter_velocity : ∀ t i, HasDerivAt (fun e => positionRate e t i) (deta t i) 0
  generator_time : ∀ t, HasDerivAt tau (dtau t) t
  generator_position : ∀ t i, HasDerivAt (fun s => eta s i) (deta t i) t

theorem FiniteVariation.identity_rates {n} {q : Motion n} (F : FiniteVariation q) (t : ℝ) :
    F.clockRate 0 t=1 ∧ F.positionRate 0 t=q.velocity t := by
  constructor
  · have he : F.time 0=id := funext F.identity_time
    have hd := F.time_derivative 0 t
    rw [he] at hd
    exact hd.unique (hasDerivAt_id t)
  · ext i
    have he : (fun s => F.position 0 s i)=(fun s => q.position s i) :=
      funext (fun s => congrFun (F.identity_position s) i)
    have hd := F.position_derivative 0 t i
    rw [he] at hd
    exact hd.unique (q.position_derivative t i)

def FiniteVariation.transformed {n} {q : Motion n} (F : FiniteVariation q) (e t : ℝ) : State n :=
  (F.time e t,(F.position e t,fun i => F.positionRate e t i/F.clockRate e t))

theorem FiniteVariation.velocity_derivative {n} {q : Motion n}
    (F : FiniteVariation q) (t : ℝ) (i : Fin n) :
    HasDerivAt (fun e => (F.transformed e t).2.2 i)
      (F.deta t i-q.velocity t i*F.dtau t) 0 := by
  have hr := F.identity_rates t
  convert (F.parameter_velocity t i).div (F.parameter_clock t) (by rw [hr.1]; norm_num) using 1
  · rfl
  · simp [hr.1,hr.2]

/-- Differentiating the finite transformed L dt density. The velocity
correction and clock Jacobian are derived explicitly. -/
theorem finite_density_derivative {n} (L : Jet n) (q : Motion n)
    (F : FiniteVariation q) (t : ℝ) :
    HasDerivAt (fun e => L.value (F.transformed e t)*F.clockRate e t)
      (L.dt (state q t)*F.tau t+∑ i, L.dq (state q t) i*F.eta t i+
        ∑ i, p L q t i*(F.deta t i-q.velocity t i*F.dtau t)+
          L.value (state q t)*F.dtau t) 0 := by
  have hr := F.identity_rates t
  have hs : F.transformed 0 t=state q t := by
    simp [FiniteVariation.transformed,state,F.identity_time,F.identity_position,hr.1,hr.2]
  have hpath := (F.parameter_time t).prodMk
    ((hasDerivAt_pi.mpr (F.parameter_position t)).prodMk
      (hasDerivAt_pi.mpr (F.velocity_derivative t)))
  have hd := ((L.derivative (state q t)).comp_hasDerivAt_of_eq 0 hpath hs.symm).mul
    (F.parameter_clock t)
  convert hd using 1
  · rfl
  · simp [differential_apply,hr.1,F.identity_time,F.identity_position,hr.2,
      FiniteVariation.transformed,state,p]

/-- Finite quasi-invariance up to an actual gauge-density variation implies
the infinitesimal identity; the latter is not an input premise. -/
theorem finite_to_infinitesimal {n} (L : Jet n) (q : Motion n)
    (F : FiniteVariation q) (gauge : ℝ → ℝ → ℝ) (dB : ℝ → ℝ) (D : Set ℝ)
    (gauge_derivative : ∀ t ∈ D, HasDerivAt (fun e => gauge e t) (dB t) 0)
    (invariant : ∀ t ∈ D, ∀ e,
      L.value (F.transformed e t)*F.clockRate e t=L.value (state q t)+gauge e t) :
    InfinitesimalSymmetryOn L q F.eta F.deta F.tau F.dtau dB D := by
  intro t ht
  have he : (fun e => L.value (F.transformed e t)*F.clockRate e t)=
      (fun e => L.value (state q t)+gauge e t) := funext (invariant t ht)
  have hd := finite_density_derivative L q F t
  rw [he] at hd
  exact hd.unique ((gauge_derivative t ht).const_add (L.value (state q t)))

theorem finite_noether_conservation {n} (L : Jet n) (q : Motion n)
    (F : FiniteVariation q) (gauge : ℝ → ℝ → ℝ) (B dB : ℝ → ℝ) (a b : ℝ)
    (gauge_derivative : ∀ t ∈ Set.Icc a b, HasDerivAt (fun e => gauge e t) (dB t) 0)
    (hB : ∀ t, HasDerivAt B (dB t) t)
    (invariant : ∀ t ∈ Set.Icc a b, ∀ e,
      L.value (F.transformed e t)*F.clockRate e t=L.value (state q t)+gauge e t)
    (law : EulerLagrangeOn L q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b, noetherCharge L q F.eta F.tau B t=
      noetherCharge L q F.eta F.tau B a := by
  exact noether_conservation L q F.eta F.deta F.tau F.dtau B dB a b
    F.generator_position F.generator_time hB law
    (finite_to_infinitesimal L q F gauge dB _ gauge_derivative invariant)

def timeShiftVariation {n} (q : Motion n) : FiniteVariation q where
  time e t := t+e
  position _ := q.position
  clockRate _ _ := 1
  positionRate _ := q.velocity
  tau _ := 1
  dtau _ := 0
  eta _ := 0
  deta _ := 0
  identity_time _ := by simp
  identity_position _ := rfl
  time_derivative e t := (hasDerivAt_id t).add_const e
  position_derivative _ := q.position_derivative
  parameter_time t := (hasDerivAt_id 0).const_add t
  parameter_position t i := hasDerivAt_const 0 (q.position t i)
  parameter_clock _ := hasDerivAt_const 0 1
  parameter_velocity t i := hasDerivAt_const 0 (q.velocity t i)
  generator_time t := hasDerivAt_const t 1
  generator_position t i := hasDerivAt_const t 0

theorem finite_time_energy {n} (L : Jet n) (q : Motion n) (a b : ℝ)
    (invariant : ∀ t e x v, L.value (t+e,(x,v))=L.value (t,(x,v)))
    (law : EulerLagrangeOn L q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b, energy L q t=energy L q a := by
  have he := finite_noether_conservation L q (timeShiftVariation q)
    (fun _ _ => 0) (fun _ => 0) (fun _ => 0) a b
    (fun t _ => hasDerivAt_const 0 0) (fun t => hasDerivAt_const t 0)
    (fun t _ e => by
      simpa [timeShiftVariation,FiniteVariation.transformed,state] using
        invariant t e (q.position t) (q.velocity t)) law
  simpa [noetherCharge,timeShiftVariation] using he

/-- Nonlinear holonomic constraints use an actual joint differential of the
constraint value. Virtual displacement freezes time; multipliers produce the
dual pullback reaction, including nonlinear/time-dependent surfaces. -/
structure Holonomic (n r : ℕ) where
  value : ℝ × Vec n → Vec r
  timePartial : ℝ → Vec n → Vec r
  jacobian : ℝ → Vec n → Matrix (Fin r) (Fin n) ℝ
  derivative : ∀ t x k, HasFDerivAt (fun z => value z k)
    (timePartial t x k • ContinuousLinearMap.fst ℝ ℝ (Vec n) +
      (potentialDifferential (jacobian t x k)).comp (ContinuousLinearMap.snd ℝ ℝ (Vec n))) (t,x)

def Holonomic.Admissible {n r} (C : Holonomic n r) (q : Motion n) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, C.value (t,q.position t)=0

def Holonomic.Virtual {n r} (C : Holonomic n r) (t : ℝ) (x δ : Vec n) : Prop :=
  C.jacobian t x*ᵥδ=0

def Holonomic.reaction {n r} (C : Holonomic n r) (t : ℝ) (x : Vec n) (multipliers : Vec r) :=
  (C.jacobian t x).transpose*ᵥmultipliers

theorem holonomic_chain {n r} (C : Holonomic n r) (q : Motion n) (t : ℝ) (k : Fin r) :
    HasDerivAt (fun s => C.value (s,q.position s) k)
      (C.timePartial t (q.position t) k +
        (C.jacobian t (q.position t)*ᵥq.velocity t) k) t := by
  convert (C.derivative t (q.position t) k).comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk (hasDerivAt_pi.mpr (q.position_derivative t))) using 1
  · rfl
  · simp [potentialDifferential,dotProductBilin,mulVec,dotProduct]

theorem holonomic_zero_work {n r} (C : Holonomic n r) (t : ℝ) (x δ : Vec n)
    (multipliers : Vec r) (h : C.Virtual t x δ) : C.reaction t x multipliers ⬝ᵥ δ=0 :=
  ideal_reaction (C.jacobian t x) multipliers δ h

end
end PhysHorizon.Lagrangian
