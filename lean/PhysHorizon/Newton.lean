module

public import PhysHorizon.Geometry
public import PhysHorizon.FreeFall

/-! First textbook package: fixed-mass point particles in an explicitly chosen
inertial Cartesian frame. Physical laws are predicates/hypotheses, never axioms. -/

@[expose] public section

namespace PhysHorizon.Newton
noncomputable section
open Finset

abbrev Vec (n : ℕ) := Fin n → ℝ

structure Motion (n : ℕ) where
  position : ℝ → Vec n
  velocity : ℝ → Vec n
  acceleration : ℝ → Vec n
  position_derivative : ∀ t i, HasDerivAt (fun s => position s i) (velocity t i) t
  velocity_derivative : ∀ t i, HasDerivAt (fun s => velocity s i) (acceleration t i) t

def SecondLaw {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n) : Prop :=
  ∀ t i, m*q.acceleration t i = force t i

def momentum {n} (m : ℝ) (q : Motion n) (t : ℝ) : Vec n := fun i => m*q.velocity t i
def kinetic {n} (m : ℝ) (q : Motion n) (t : ℝ) : ℝ := (m/2)*∑ i, (q.velocity t i)^2
def power {n} (q : Motion n) (force : ℝ → Vec n) (t : ℝ) := ∑ i, force t i*q.velocity t i

theorem momentum_derivative {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n)
    (law : SecondLaw m q force) (t : ℝ) (i : Fin n) :
    HasDerivAt (fun s => momentum m q s i) (force t i) t := by
  have h := (q.velocity_derivative t i).const_mul m
  simpa only [momentum,law t i] using h

theorem kinetic_derivative {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n)
    (law : SecondLaw m q force) (t : ℝ) : HasDerivAt (kinetic m q) (power q force t) t := by
  have h := (HasDerivAt.sum (u := Finset.univ) (fun i _ => (q.velocity_derivative t i).pow 2)).const_mul (m/2)
  convert h using 1
  · funext s
    simp [kinetic,Finset.sum_apply,Pi.pow_apply]
  · simp only [power,Finset.mul_sum]
    apply Finset.sum_congr rfl
    intro i _
    rw [← law t i]
    ring

theorem total_energy_derivative {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n)
    (law : SecondLaw m q force) (U : ℝ → ℝ) (t : ℝ)
    (conservative : HasDerivAt U (-power q force t) t) :
    HasDerivAt (fun s => kinetic m q s+U s) 0 t := by
  have h := (kinetic_derivative m q force law t).add conservative
  convert h using 1
  simp

theorem energy_conservation {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n)
    (law : SecondLaw m q force) (U : ℝ → ℝ) (T : ℝ)
    (conservative : ∀ t ∈ Set.Icc (0 : ℝ) T, HasDerivAt U (-power q force t) t) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, kinetic m q t+U t = kinetic m q 0+U 0 := by
  apply constant_of_has_deriv_right_zero
  · intro t ht
    exact (total_energy_derivative m q force law U t (conservative t ht)).continuousAt.continuousWithinAt
  · intro t ht
    exact (total_energy_derivative m q force law U t (conservative t ⟨ht.1,ht.2.le⟩)).hasDerivWithinAt

theorem first_law {n} (m : ℝ) (hm : 0 < m) (q : Motion n) (force : ℝ → Vec n)
    (law : SecondLaw m q force) (zero : ∀ t i, force t i=0) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, q.velocity t = q.velocity 0 := by
  intro t ht
  funext i
  have ha (s : ℝ) : q.acceleration s i=0 := by
    have h := law s i
    rw [zero s i] at h
    exact (mul_eq_zero.mp h).resolve_left (ne_of_gt hm)
  have hd (s : ℝ) : HasDerivAt (fun r => q.velocity r i) 0 s := by
    simpa only [ha] using q.velocity_derivative s i
  exact constant_of_has_deriv_right_zero
    (fun s _ => (hd s).continuousAt.continuousWithinAt)
    (fun s _ => (hd s).hasDerivWithinAt) t ht

def galilean {n} (q : Motion n) (origin boost : Vec n) : Motion n where
  position t i := q.position t i-origin i-boost i*t
  velocity t i := q.velocity t i-boost i
  acceleration := q.acceleration
  position_derivative t i := by
    convert ((q.position_derivative t i).sub_const (origin i)).sub ((hasDerivAt_id t).const_mul (boost i)) using 1
    · funext s
      simp only [Pi.sub_apply,id_eq]
    · ring
  velocity_derivative t i := (q.velocity_derivative t i).sub_const (boost i)

theorem galilean_invariance {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n) (origin boost : Vec n) :
    SecondLaw m (galilean q origin boost) force ↔ SecondLaw m q force := Iff.rfl

def constantForce {n} (m : ℝ) (q0 v0 force : Vec n) : Motion n where
  position t i := q0 i+v0 i*t+(force i/(2*m))*t^2
  velocity t i := v0 i+(force i/m)*t
  acceleration _ i := force i/m
  position_derivative t i := by
    convert (((hasDerivAt_id t).const_mul (v0 i)).const_add (q0 i)).add
      (((hasDerivAt_id t).pow 2).const_mul (force i/(2*m))) using 1
    · funext s
      simp only [Pi.add_apply,Pi.pow_apply,id_eq]
    · simp only [id_eq]
      ring
  velocity_derivative t i := by
    simpa using ((hasDerivAt_id t).const_mul (force i/m)).const_add (v0 i)

theorem constant_force_law {n} (m : ℝ) (hm : 0 < m) (q0 v0 force : Vec n) :
    SecondLaw m (constantForce m q0 v0 force) (fun _ => force) := by
  intro t i
  dsimp [constantForce]
  field_simp

theorem constant_force_initial {n} (m : ℝ) (q0 v0 force : Vec n) :
    (constantForce m q0 v0 force).position 0=q0 ∧ (constantForce m q0 v0 force).velocity 0=v0 := by
  constructor <;> funext i <;> simp [constantForce]

theorem two_body_momentum {n} (m₁ m₂ : ℝ) (q₁ q₂ : Motion n)
    (F₁ F₂ : ℝ → Vec n) (law₁ : SecondLaw m₁ q₁ F₁) (law₂ : SecondLaw m₂ q₂ F₂)
    (third : ∀ t i, F₁ t i+F₂ t i=0) (t : ℝ) (i : Fin n) :
    HasDerivAt (fun s => momentum m₁ q₁ s i+momentum m₂ q₂ s i) 0 t := by
  have h := (momentum_derivative m₁ q₁ F₁ law₁ t i).add (momentum_derivative m₂ q₂ F₂ law₂ t i)
  convert h using 1
  simp [third t i]

end
end PhysHorizon.Newton
