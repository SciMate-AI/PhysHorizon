module

public import PhysHorizon.Bodies
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.Impacts
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames Matrix Finset

/-- A velocity jump is separate from smooth motion through physical time. -/
structure Jump (n : ℕ) where
  before : Vec n
  after : Vec n

def ImpulseLaw {n} (mass : ℝ) (jump : Jump n) (impulse : Vec n) : Prop :=
  mass • (jump.after-jump.before)=impulse

theorem impulse_integral {n} (mass : ℝ) (q : Motion n) (F : ℝ → Vec n)
    (law : SecondLaw mass q F) (a b : ℝ) (i : Fin n)
    (integrable : IntervalIntegrable (fun t => F t i) MeasureTheory.volume a b) :
    (∫ t in a..b, F t i)=mass*(q.velocity b i-q.velocity a i) := by
  have h := intervalIntegral.integral_eq_sub_of_hasDerivAt
    (fun t _ => momentum_derivative mass q F law t i) integrable
  simpa [momentum,mul_sub] using h

/-- For a taut flexible cable at an impact: tension-only impulse,
nonextension, and complementarity. Geometry and the tautness event are
separate premises; this law must not be applied to a slack cable. -/
def TautCableLaw {n} (direction : Vec n) (a b : Jump n) (tension : ℝ) : Prop :=
  0≤tension ∧ (b.after-a.after) ⬝ᵥdirection≤0 ∧
    tension*((b.after-a.after) ⬝ᵥdirection)=0

theorem positive_cable_impulse_active {n} (direction : Vec n) (a b : Jump n) (T : ℝ)
    (law : TautCableLaw direction a b T) (positive : 0<T) :
    (b.after-a.after) ⬝ᵥdirection=0 :=
  (mul_eq_zero.mp law.2.2).resolve_left (ne_of_gt positive)

theorem contracting_cable_impulse_zero {n} (direction : Vec n) (a b : Jump n) (T : ℝ)
    (law : TautCableLaw direction a b T) (contracting : (b.after-a.after) ⬝ᵥdirection<0) :
    T=0 := (mul_eq_zero.mp law.2.2).resolve_right (ne_of_lt contracting)

/-- Normal restitution and pair momentum are explicitly chosen impact laws.
Only the normal component is constrained; tangential friction needs its own law. -/
def Restitution {n} (direction : Vec n) (a b : Jump n) (e : ℝ) : Prop :=
  (b.after-a.after) ⬝ᵥdirection= -e*((b.before-a.before) ⬝ᵥdirection)

/-- Exact one-dimensional frictionless pair result. No default coefficient. -/
def outgoingA (m1 m2 u1 u2 e : ℝ) := (m1*u1+m2*u2-m2*e*(u1-u2))/(m1+m2)
def outgoingB (m1 m2 u1 u2 e : ℝ) := (m1*u1+m2*u2+m1*e*(u1-u2))/(m1+m2)

theorem pair_solution (m1 m2 u1 u2 e : ℝ) (positive1 : 0<m1) (positive2 : 0<m2) :
    m1*outgoingA m1 m2 u1 u2 e+m2*outgoingB m1 m2 u1 u2 e=m1*u1+m2*u2 ∧
    outgoingB m1 m2 u1 u2 e-outgoingA m1 m2 u1 u2 e=e*(u1-u2) := by
  have hn : m1+m2 ≠ 0 := ne_of_gt (by linarith)
  constructor <;> dsimp [outgoingA,outgoingB] <;> field_simp [hn] <;> ring

theorem pair_unique (m1 m2 u1 u2 e v1 v2 : ℝ) (positive1 : 0<m1) (positive2 : 0<m2)
    (momentum : m1*v1+m2*v2=m1*u1+m2*u2) (restitution : v2-v1=e*(u1-u2)) :
    v1=outgoingA m1 m2 u1 u2 e ∧ v2=outgoingB m1 m2 u1 u2 e := by
  have hn : m1+m2 ≠ 0 := ne_of_gt (by linarith)
  constructor <;> dsimp [outgoingA,outgoingB] <;> apply (eq_div_iff hn).mpr <;> nlinarith

theorem pair_energy_loss (m1 m2 u1 u2 e : ℝ) (positive1 : 0<m1) (positive2 : 0<m2) :
    (m1*u1^2+m2*u2^2)/2-
      (m1*(outgoingA m1 m2 u1 u2 e)^2+m2*(outgoingB m1 m2 u1 u2 e)^2)/2=
      (m1*m2/(2*(m1+m2)))*(1-e^2)*(u1-u2)^2 := by
  have hn : m1+m2 ≠ 0 := ne_of_gt (by linarith)
  dsimp [outgoingA,outgoingB]
  field_simp [hn]
  <;> ring

theorem pair_passive (m1 m2 u1 u2 e : ℝ) (positive1 : 0<m1) (positive2 : 0<m2)
    (range : 0≤e ∧ e≤1) :
    (m1*(outgoingA m1 m2 u1 u2 e)^2+m2*(outgoingB m1 m2 u1 u2 e)^2)/2≤
      (m1*u1^2+m2*u2^2)/2 := by
  have he := pair_energy_loss m1 m2 u1 u2 e positive1 positive2
  have hp : 0≤(m1*m2/(2*(m1+m2)))*(1-e^2)*(u1-u2)^2 := by
    apply mul_nonneg (mul_nonneg (div_nonneg (mul_nonneg positive1.le positive2.le)
      (by positivity)) (by nlinarith [range.1,range.2])) (sq_nonneg _)
  linarith

theorem elastic_energy (m1 m2 u1 u2 : ℝ) (positive1 : 0<m1) (positive2 : 0<m2) :
    m1*(outgoingA m1 m2 u1 u2 1)^2+m2*(outgoingB m1 m2 u1 u2 1)^2=
      m1*u1^2+m2*u2^2 := by
  have h := pair_energy_loss m1 m2 u1 u2 1 positive1 positive2
  norm_num at h
  linarith

/-- A finite interaction network stores equal-and-opposite impulses at
actual endpoint indices. External impulse is kept independently. -/
structure Edge (n k : ℕ) where
  left : Fin k
  right : Fin k
  distinct : left ≠ right
  impulse : Vec n

def edgeImpulse {n k} (edge : Edge n k) (body : Fin k) : Vec n := by
  classical
  exact (if body=edge.left then edge.impulse else 0)-
    (if body=edge.right then edge.impulse else 0)

theorem internal_impulse_sum {n k} (edge : Edge n k) :
    ∑ b, edgeImpulse edge b=0 := by
  classical
  simp [edgeImpulse,Finset.sum_sub_distrib]

theorem network_momentum {n k c} (m : Fin k → ℝ) (jump : Fin k → Jump n)
    (edges : Fin c → Edge n k) (external : Fin k → Vec n)
    (law : ∀ b, m b • ((jump b).after-(jump b).before)=
      external b+∑ j, edgeImpulse (edges j) b) :
    ∑ b, m b • (jump b).after-∑ b, m b • (jump b).before=∑ b, external b := by
  classical
  simp_rw [← Finset.sum_sub_distrib,← smul_sub,law,Finset.sum_add_distrib]
  rw [Finset.sum_comm]
  simp [internal_impulse_sum]

/-- Each smooth phase starts with an explicit velocity supplied by a jump;
no differentiability through an instantaneous jump is asserted. -/
def freeFlight {n} (origin : Vec n) (jump : Jump n) : Motion n :=
  constantForce 1 origin jump.after 0

theorem free_flight_initial {n} (origin : Vec n) (jump : Jump n) :
    (freeFlight origin jump).position 0=origin ∧
    (freeFlight origin jump).velocity 0=jump.after := constant_force_initial _ _ _ _

theorem free_flight_law {n} (mass : ℝ) (origin : Vec n) (jump : Jump n) :
    SecondLaw mass (freeFlight origin jump) (fun _ => 0) := by
  intro t i
  simp [freeFlight,constantForce]

end
end PhysHorizon.Impacts
