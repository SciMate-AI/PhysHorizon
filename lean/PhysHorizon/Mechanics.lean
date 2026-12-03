module

public import PhysHorizon.Newton
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv

@[expose] public section

namespace PhysHorizon.Mechanics
noncomputable section
open PhysHorizon.Newton

/-- Angular momentum as an antisymmetric tensor. In three dimensions its
independent components are the usual cross-product components. -/
def angular {n} (m : ℝ) (q : Motion n) (t : ℝ) (i j : Fin n) : ℝ :=
  q.position t i * momentum m q t j - q.position t j * momentum m q t i

def torque {n} (q : Motion n) (force : ℝ → Vec n) (t : ℝ) (i j : Fin n) : ℝ :=
  q.position t i*force t j-q.position t j*force t i

def Central {n} (q : Motion n) (force : ℝ → Vec n) : Prop :=
  ∃ c : ℝ → ℝ, ∀ t i, force t i=c t*q.position t i

theorem angular_derivative {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n)
    (law : SecondLaw m q force) (t : ℝ) (i j : Fin n) :
    HasDerivAt (fun s => angular m q s i j) (torque q force t i j) t := by
  have h := ((q.position_derivative t i).mul (momentum_derivative m q force law t j)).sub
    ((q.position_derivative t j).mul (momentum_derivative m q force law t i))
  convert h using 1
  · funext s; rfl
  · simp only [torque,momentum]
    ring

theorem central_torque {n} (q : Motion n) (force : ℝ → Vec n) (hc : Central q force) :
    ∀ t i j, torque q force t i j=0 := by
  obtain ⟨c,hc⟩ := hc
  intro t i j
  simp only [torque,hc]
  ring

theorem angular_conservation {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n)
    (law : SecondLaw m q force) (hc : Central q force) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, ∀ i j, angular m q t i j=angular m q 0 i j := by
  intro t ht i j
  have hd (s : ℝ) : HasDerivAt (fun r => angular m q r i j) 0 s := by
    simpa only [central_torque q force hc] using angular_derivative m q force law s i j
  exact constant_of_has_deriv_right_zero
    (fun s _ => (hd s).continuousAt.continuousWithinAt)
    (fun s _ => (hd s).hasDerivWithinAt) t ht

theorem two_body_conservation {n} (m₁ m₂ : ℝ) (q₁ q₂ : Motion n)
    (F₁ F₂ : ℝ → Vec n) (h₁ : SecondLaw m₁ q₁ F₁) (h₂ : SecondLaw m₂ q₂ F₂)
    (third : ∀ t i, F₁ t i+F₂ t i=0) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, ∀ i,
      momentum m₁ q₁ t i+momentum m₂ q₂ t i=momentum m₁ q₁ 0 i+momentum m₂ q₂ 0 i := by
  intro t ht i
  have hd (s : ℝ) := two_body_momentum m₁ m₂ q₁ q₂ F₁ F₂ h₁ h₂ third s i
  exact constant_of_has_deriv_right_zero
    (fun s _ => (hd s).continuousAt.continuousWithinAt)
    (fun s _ => (hd s).hasDerivWithinAt) t ht

/-- Explicit harmonic motion with cosine/sine amplitudes. This construction
also has well-defined kinematics at frequency zero. Positive frequency is an
explicit hypothesis when interpreting it as a stable spring. -/
def harmonic {n} (ω : ℝ) (A B : Vec n) : Motion n where
  position t i := A i*Real.cos (ω*t)+B i*Real.sin (ω*t)
  velocity t i := -A i*ω*Real.sin (ω*t)+B i*ω*Real.cos (ω*t)
  acceleration t i := -ω^2*(A i*Real.cos (ω*t)+B i*Real.sin (ω*t))
  position_derivative t i := by
    have hc := (Real.hasDerivAt_cos (ω*t)).comp t ((hasDerivAt_id t).const_mul ω)
    have hs := (Real.hasDerivAt_sin (ω*t)).comp t ((hasDerivAt_id t).const_mul ω)
    convert (hc.const_mul (A i)).add (hs.const_mul (B i)) using 1 <;>
      first | (funext s; rfl) | ring
  velocity_derivative t i := by
    have hc := (Real.hasDerivAt_cos (ω*t)).comp t ((hasDerivAt_id t).const_mul ω)
    have hs := (Real.hasDerivAt_sin (ω*t)).comp t ((hasDerivAt_id t).const_mul ω)
    convert (hs.const_mul (-A i*ω)).add (hc.const_mul (B i*ω)) using 1 <;>
      first | (funext s; rfl) | ring

def Hooke {n} (m k : ℝ) (q : Motion n) : Prop :=
  SecondLaw m q (fun t i => -k*q.position t i)

theorem harmonic_law {n} (m k ω : ℝ) (A B : Vec n) (hk : k=m*ω^2) :
    Hooke m k (harmonic ω A B) := by
  intro t i
  simp only [harmonic,hk]
  ring

theorem harmonic_initial {n} (ω : ℝ) (hω : ω ≠ 0) (q0 v0 : Vec n) :
    (harmonic ω q0 (fun i => v0 i/ω)).position 0=q0 ∧
    (harmonic ω q0 (fun i => v0 i/ω)).velocity 0=v0 := by
  constructor <;> funext i <;> simp [harmonic,hω]

def springPotential {n} (k : ℝ) (q : Motion n) (t : ℝ) : ℝ := k/2*∑ i, (q.position t i)^2

theorem spring_potential_derivative {n} (k : ℝ) (q : Motion n) (t : ℝ) :
    HasDerivAt (springPotential k q) (-power q (fun s i => -k*q.position s i) t) t := by
  have h := (HasDerivAt.sum (u := Finset.univ) (fun i _ => (q.position_derivative t i).pow 2)).const_mul (k/2)
  convert h using 1
  · funext s; simp [springPotential,Finset.sum_apply,Pi.pow_apply]
  · simp only [power,Finset.mul_sum,← Finset.sum_neg_distrib]
    apply Finset.sum_congr rfl
    intro i _
    ring

theorem harmonic_energy {n} (m k : ℝ) (q : Motion n) (law : Hooke m k q) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T,
      kinetic m q t+springPotential k q t=kinetic m q 0+springPotential k q 0 :=
  energy_conservation m q _ law _ T (fun t _ => spring_potential_derivative k q t)

/-- Uniqueness is proved from the energy of the difference, not assumed by the
closed-form constructor. Both initial position and velocity are required. -/
theorem harmonic_unique {n} (m k : ℝ) (hm : 0<m) (hk : 0<k) (q r : Motion n)
    (hq : Hooke m k q) (hr : Hooke m k r)
    (initial_q : q.position 0=r.position 0) (initial_v : q.velocity 0=r.velocity 0) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, q.position t=r.position t ∧ q.velocity t=r.velocity t := by
  intro t ht
  have component (i : Fin n) : q.position t i=r.position t i ∧ q.velocity t i=r.velocity t i := by
    let E : ℝ → ℝ := fun s => m*(q.velocity s i-r.velocity s i)^2+k*(q.position s i-r.position s i)^2
    have hd (s : ℝ) : HasDerivAt E 0 s := by
      have h := (((q.velocity_derivative s i).sub (r.velocity_derivative s i)).pow 2).const_mul m
      have g := (((q.position_derivative s i).sub (r.position_derivative s i)).pow 2).const_mul k
      have hs : m*q.acceleration s i= -k*q.position s i := hq s i
      have hs' : m*r.acceleration s i= -k*r.position s i := hr s i
      convert h.add g using 1
      simp only [Pi.sub_apply,Nat.cast_ofNat]
      calc
        0 = 2*(q.velocity s i-r.velocity s i)*(m*(q.acceleration s i-r.acceleration s i)+k*(q.position s i-r.position s i)) := by
          have hz : m*(q.acceleration s i-r.acceleration s i)+k*(q.position s i-r.position s i)=0 := by linarith
          rw [hz]; ring
        _ = _ := by ring
    have he := constant_of_has_deriv_right_zero
      (fun s _ => (hd s).continuousAt.continuousWithinAt)
      (fun s _ => (hd s).hasDerivWithinAt) t ht
    have he0 : E 0=0 := by simp [E,initial_q,initial_v]
    rw [he0] at he
    dsimp [E] at he
    have ha := sq_nonneg (q.position t i-r.position t i)
    have hb := sq_nonneg (q.velocity t i-r.velocity t i)
    have hv0 : m*(q.velocity t i-r.velocity t i)^2=0 :=
      le_antisymm (by nlinarith [mul_nonneg hk.le ha]) (mul_nonneg hm.le hb)
    have hx0 : k*(q.position t i-r.position t i)^2=0 := by linarith
    constructor
    · exact sub_eq_zero.mp (sq_eq_zero_iff.mp ((mul_eq_zero.mp hx0).resolve_left hk.ne'))
    · exact sub_eq_zero.mp (sq_eq_zero_iff.mp ((mul_eq_zero.mp hv0).resolve_left hm.ne'))
  constructor <;> funext i
  · exact (component i).1
  · exact (component i).2

/-- One-dimensional natural analytical mechanics. Partials below are proved
for these actual scalar functions, not merely named as gradients. -/
def lagrangian (m : ℝ) (U : ℝ → ℝ) (x v : ℝ) := m/2*v^2-U x
def hamiltonian (m : ℝ) (U : ℝ → ℝ) (x p : ℝ) := p^2/(2*m)+U x

theorem lagrangian_partials (m : ℝ) (U dU : ℝ → ℝ)
    (hU : ∀ x, HasDerivAt U (dU x) x) (x v : ℝ) :
    HasDerivAt (fun z => lagrangian m U x z) (m*v) v ∧
    HasDerivAt (fun z => lagrangian m U z v) (-dU x) x := by
  constructor
  · convert (((hasDerivAt_id v).pow 2).const_mul (m/2)).sub_const (U x) using 1 <;>
      first | (funext s; rfl) | (simp only [id_eq]; ring)
  · convert (hU x).const_sub (m/2*v^2) using 1
    funext s
    rfl

theorem hamiltonian_partials (m : ℝ) (hm : m ≠ 0) (U dU : ℝ → ℝ)
    (hU : ∀ x, HasDerivAt U (dU x) x) (x p : ℝ) :
    HasDerivAt (fun z => hamiltonian m U z p) (dU x) x ∧
    HasDerivAt (fun z => hamiltonian m U x z) (p/m) p := by
  constructor
  · exact (hU x).const_add _
  · convert (((hasDerivAt_id p).pow 2).div_const (2*m)).add_const (U x) using 1 <;>
      first | (funext s; rfl) | (simp only [id_eq]; field_simp; ring)

def EulerLagrange (m : ℝ) (q : Motion 1) (dU : ℝ → ℝ) : Prop :=
  ∀ t, HasDerivAt (fun s => m*q.velocity s 0) (-dU (q.position t 0)) t

def HamiltonEquations (m : ℝ) (q : Motion 1) (dU : ℝ → ℝ) : Prop :=
  (∀ t, HasDerivAt (fun s => q.position s 0) (momentum m q t 0/m) t) ∧
  (∀ t, HasDerivAt (fun s => momentum m q s 0) (-dU (q.position t 0)) t)

theorem newton_euler_lagrange (m : ℝ) (q : Motion 1) (dU : ℝ → ℝ) :
    SecondLaw m q (fun t _ => -dU (q.position t 0)) ↔ EulerLagrange m q dU := by
  constructor
  · intro law t
    exact momentum_derivative m q _ law t 0
  · intro el t i
    have h := ((q.velocity_derivative t 0).const_mul m).unique (el t)
    fin_cases i
    exact h

theorem newton_hamilton (m : ℝ) (hm : m ≠ 0) (q : Motion 1) (dU : ℝ → ℝ) :
    SecondLaw m q (fun t _ => -dU (q.position t 0)) ↔ HamiltonEquations m q dU := by
  constructor
  · intro law
    constructor
    · intro t
      convert q.position_derivative t 0 using 1
      simp [momentum,hm]
    · exact (newton_euler_lagrange m q dU).mp law
  · intro h
    exact (newton_euler_lagrange m q dU).mpr h.2

theorem legendre_energy (m : ℝ) (_hm : m ≠ 0) (U : ℝ → ℝ) (x v : ℝ) :
    (m*v)*v-lagrangian m U x v=hamiltonian m U x (m*v) := by
  dsimp [lagrangian,hamiltonian]
  field_simp [_hm]
  ring

theorem potential_along_derivative (q : Motion 1) (U dU : ℝ → ℝ)
    (hU : ∀ x, HasDerivAt U (dU x) x) (t : ℝ) :
    HasDerivAt (fun s => U (q.position s 0))
      (-power q (fun s _ => -dU (q.position s 0)) t) t := by
  have h := (hU (q.position t 0)).comp t (q.position_derivative t 0)
  convert h using 1 <;> first | (funext s; rfl) | simp [power]

theorem conservative_energy (m : ℝ) (q : Motion 1) (U dU : ℝ → ℝ)
    (hU : ∀ x, HasDerivAt U (dU x) x)
    (law : SecondLaw m q (fun t _ => -dU (q.position t 0))) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T,
      kinetic m q t+U (q.position t 0)=kinetic m q 0+U (q.position 0 0) :=
  energy_conservation m q _ law _ T (fun t _ => potential_along_derivative q U dU hU t)

end
end PhysHorizon.Mechanics
