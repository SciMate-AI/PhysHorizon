module

public import PhysHorizon.RigidDynamics
public import Mathlib.Analysis.SpecialFunctions.Sqrt

/-! Collision-free Kepler dynamics in a Cartesian chart. Radius is the actual
Euclidean norm, not a free coordinate. Angular momentum and Runge--Lenz vector
are differentiated from the motion; the conic equation follows algebraically.
This does not assert all scattering quadratures or satellite maneuvers. -/

@[expose] public section
namespace PhysHorizon.Orbits
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies Matrix Finset

def radius (x : Vec 3) := Real.sqrt (squared x)
def hvec (q : Motion 3) (t : ℝ) := cross (q.position t) (q.velocity t)
def lrl (mu : ℝ) (q : Motion 3) (t : ℝ) :=
  cross (q.velocity t) (hvec q t)-(mu/radius (q.position t)) • q.position t

def KeplerOn (mu : ℝ) (q : Motion 3) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, 0<squared (q.position t) ∧
    q.acceleration t= (-mu/(radius (q.position t))^3) • q.position t

theorem radius_positive (x : Vec 3) (hx : 0<squared x) : 0<radius x := Real.sqrt_pos.mpr hx
theorem radius_square (x : Vec 3) : (radius x)^2=squared x := by
  apply Real.sq_sqrt
  simpa [squared,dotProduct] using Finset.sum_nonneg (s := Finset.univ) (fun i _ => mul_self_nonneg (x i))

theorem squared_derivative (q : Motion 3) (t : ℝ) :
    HasDerivAt (fun s => squared (q.position s)) (2*(q.position t ⬝ᵥ q.velocity t)) t := by
  have h := HasDerivAt.sum (u := Finset.univ) (fun i _ => (q.position_derivative t i).pow 2)
  convert h using 1
  · funext s
    simp [squared,dotProduct,Finset.sum_apply,pow_two]
  · simp only [Nat.cast_ofNat,Nat.reduceSub,pow_one,mul_assoc,Finset.mul_sum,dotProduct]

theorem radius_derivative (q : Motion 3) (t : ℝ) (hx : 0<squared (q.position t)) :
    HasDerivAt (fun s => radius (q.position s))
      ((q.position t ⬝ᵥ q.velocity t)/radius (q.position t)) t := by
  have h := (squared_derivative q t).sqrt (ne_of_gt hx)
  convert h using 1
  · rfl
  · dsimp [radius]
    ring

theorem cross_derivative (x dx y dy : ℝ → Vec 3)
    (hx : ∀ t i, HasDerivAt (fun s => x s i) (dx t i) t)
    (hy : ∀ t i, HasDerivAt (fun s => y s i) (dy t i) t) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => cross (x s) (y s) i)
      (cross (dx t) (y t) i+cross (x t) (dy t) i) t := by
  fin_cases i
  all_goals
    simp only [cross,Matrix.cons_val_zero,Matrix.cons_val_one,Matrix.cons_val_two]
    convert ((hx t _).mul (hy t _)).sub ((hx t _).mul (hy t _)) using 1 <;> first | rfl | (simp [cross] <;> ring)

theorem angular_derivative (mu : ℝ) (q : Motion 3) (D : Set ℝ)
    (law : KeplerOn mu q D) (t : ℝ) (ht : t ∈ D) (i : Fin 3) :
    HasDerivAt (fun s => hvec q s i) 0 t := by
  have h := cross_derivative q.position q.velocity q.velocity q.acceleration
    q.position_derivative q.velocity_derivative t i
  convert h using 1
  · rfl
  · rw [(law t ht).2]
    fin_cases i <;> simp [cross] <;> ring

theorem lrl_derivative (mu : ℝ) (q : Motion 3) (D : Set ℝ)
    (law : KeplerOn mu q D) (t : ℝ) (ht : t ∈ D) (i : Fin 3) :
    HasDerivAt (fun s => lrl mu q s i) 0 t := by
  have hr := radius_derivative q t (law t ht).1
  have hcross : HasDerivAt (fun s => cross (q.velocity s) (hvec q s) i)
      (cross (q.acceleration t) (hvec q t) i) t := by
    fin_cases i
    all_goals
      simp only [cross,Matrix.cons_val_zero,Matrix.cons_val_one,Matrix.cons_val_two]
      convert ((q.velocity_derivative t _).mul (angular_derivative mu q D law t ht _)).sub
        ((q.velocity_derivative t _).mul (angular_derivative mu q D law t ht _)) using 1 <;>
        first | rfl | (simp [cross] <;> ring)
  have hterm := ((hasDerivAt_const t mu).div hr (ne_of_gt (radius_positive _ (law t ht).1))).mul (q.position_derivative t i)
  have hh := hcross.sub hterm
  convert hh using 1
  · rfl
  · have hs := radius_square (q.position t)
    have hn := ne_of_gt (radius_positive _ (law t ht).1)
    rw [(law t ht).2]
    fin_cases i <;> simp [cross,hvec,Pi.smul_apply,smul_eq_mul,dotProduct,Fin.sum_univ_succ,squared] at *
    all_goals field_simp
    all_goals ring_nf at *
    all_goals linear_combination mu*q.velocity t _*hs

theorem triple_dot (x v : Vec 3) : cross v (cross x v) ⬝ᵥ x=squared (cross x v) := by
  simp [cross,dotProduct,squared,Fin.sum_univ_succ]
  ring

theorem conic_identity (mu : ℝ) (q : Motion 3) (t : ℝ) (hn : radius (q.position t) ≠ 0) :
    lrl mu q t ⬝ᵥ q.position t=squared (hvec q t)-mu*radius (q.position t) := by
  rw [lrl,sub_dotProduct,smul_dotProduct,smul_eq_mul]
  rw [show hvec q t=cross (q.position t) (q.velocity t) from rfl,triple_dot]
  change squared (hvec q t)-mu/radius (q.position t)*squared (q.position t)=_
  rw [← radius_square (q.position t)]
  field_simp
  <;> simp only [hvec] <;> ring

theorem angular_conservation (mu : ℝ) (q : Motion 3) (a b : ℝ)
    (law : KeplerOn mu q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b, hvec q t=hvec q a := by
  intro t ht
  ext i
  exact constant_of_has_deriv_right_zero
    (fun s hs => (angular_derivative mu q _ law s hs i).continuousAt.continuousWithinAt)
    (fun s hs => (angular_derivative mu q _ law s ⟨hs.1,hs.2.le⟩ i).hasDerivWithinAt) t ht

theorem lrl_conservation (mu : ℝ) (q : Motion 3) (a b : ℝ)
    (law : KeplerOn mu q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b, lrl mu q t=lrl mu q a := by
  intro t ht
  ext i
  exact constant_of_has_deriv_right_zero
    (fun s hs => (lrl_derivative mu q _ law s hs i).continuousAt.continuousWithinAt)
    (fun s hs => (lrl_derivative mu q _ law s ⟨hs.1,hs.2.le⟩ i).hasDerivWithinAt) t ht

def specificEnergy (mu : ℝ) (q : Motion 3) (t : ℝ) :=
  squared (q.velocity t)/2-mu/radius (q.position t)

theorem energy_derivative (mu : ℝ) (q : Motion 3) (D : Set ℝ)
    (law : KeplerOn mu q D) (t : ℝ) (ht : t ∈ D) :
    HasDerivAt (specificEnergy mu q) 0 t := by
  have hv := (HasDerivAt.sum (u := Finset.univ)
    (fun i _ => (q.velocity_derivative t i).pow 2)).div_const 2
  have hr := radius_derivative q t (law t ht).1
  have hh := hv.sub ((hasDerivAt_const t mu).div hr (ne_of_gt (radius_positive _ (law t ht).1)))
  convert hh using 1
  · funext s
    simp [specificEnergy,squared,dotProduct,pow_two,Finset.sum_apply]
  · have hn := ne_of_gt (radius_positive _ (law t ht).1)
    rw [(law t ht).2]
    simp only [Nat.cast_ofNat,Nat.reduceSub,pow_one,Pi.smul_apply,smul_eq_mul]
    simp_rw [show ∀ i, 2*q.velocity t i*(-mu/radius (q.position t)^3*q.position t i)=
      (-2*mu/radius (q.position t)^3)*(q.position t i*q.velocity t i) by intro i; ring]
    rw [← Finset.mul_sum]
    change 0=(-2*mu/radius (q.position t)^3)*(q.position t ⬝ᵥ q.velocity t)/2-
      (0*radius (q.position t)-mu*((q.position t ⬝ᵥ q.velocity t)/radius (q.position t)))/radius (q.position t)^2
    field_simp
    <;> ring

theorem energy_conservation (mu : ℝ) (q : Motion 3) (a b : ℝ)
    (law : KeplerOn mu q (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b, specificEnergy mu q t=specificEnergy mu q a := by
  apply constant_of_has_deriv_right_zero
  · intro t ht
    exact (energy_derivative mu q _ law t ht).continuousAt.continuousWithinAt
  · intro t ht
    exact (energy_derivative mu q _ law t ⟨ht.1,ht.2.le⟩).hasDerivWithinAt

theorem lrl_norm_energy (mu : ℝ) (q : Motion 3) (t : ℝ)
    (hn : radius (q.position t) ≠ 0) :
    squared (lrl mu q t)=mu^2+2*specificEnergy mu q t*squared (hvec q t) := by
  have hs := radius_square (q.position t)
  simp only [lrl,specificEnergy,hvec]
  simp [cross,squared,dotProduct,Fin.sum_univ_succ,Pi.sub_apply,Pi.smul_apply,smul_eq_mul] at hs ⊢
  field_simp
  <;> ring_nf at *
  <;> linear_combination -mu^2*hs

/-- Planar polar kinematics with actual radial and angular derivatives. -/
structure PolarPath where
  radial : ℝ → ℝ
  speed : ℝ → ℝ
  radialAcceleration : ℝ → ℝ
  angle : ℝ → ℝ
  angularSpeed : ℝ → ℝ
  angularAcceleration : ℝ → ℝ
  radial_derivative : ∀ t, HasDerivAt radial (speed t) t
  speed_derivative : ∀ t, HasDerivAt speed (radialAcceleration t) t
  angle_derivative : ∀ t, HasDerivAt angle (angularSpeed t) t
  angular_derivative : ∀ t, HasDerivAt angularSpeed (angularAcceleration t) t

def PolarPath.motion (P : PolarPath) : Motion 3 where
  position t := ![P.radial t*Real.cos (P.angle t),P.radial t*Real.sin (P.angle t),0]
  velocity t := ![P.speed t*Real.cos (P.angle t)-P.radial t*P.angularSpeed t*Real.sin (P.angle t),
    P.speed t*Real.sin (P.angle t)+P.radial t*P.angularSpeed t*Real.cos (P.angle t),0]
  acceleration t := ![
    (P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2)*Real.cos (P.angle t)-
      (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.sin (P.angle t),
    (P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2)*Real.sin (P.angle t)+
      (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.cos (P.angle t),0]
  position_derivative t i := by
    fin_cases i
    · change HasDerivAt (fun s => P.radial s*Real.cos (P.angle s))
        (P.speed t*Real.cos (P.angle t)-P.radial t*P.angularSpeed t*Real.sin (P.angle t)) t
      convert (P.radial_derivative t).mul (P.angle_derivative t).cos using 1 <;> first | rfl | ring
    · change HasDerivAt (fun s => P.radial s*Real.sin (P.angle s))
        (P.speed t*Real.sin (P.angle t)+P.radial t*P.angularSpeed t*Real.cos (P.angle t)) t
      convert (P.radial_derivative t).mul (P.angle_derivative t).sin using 1 <;> first | rfl | ring
    · exact hasDerivAt_const t 0
  velocity_derivative t i := by
    have hr := P.radial_derivative t
    have hv := P.speed_derivative t
    have hw := P.angular_derivative t
    have hc := (P.angle_derivative t).cos
    have hs := (P.angle_derivative t).sin
    fin_cases i
    · change HasDerivAt (fun s => P.speed s*Real.cos (P.angle s)-P.radial s*P.angularSpeed s*Real.sin (P.angle s))
        ((P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2)*Real.cos (P.angle t)-
          (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.sin (P.angle t)) t
      convert (hv.mul hc).sub ((hr.mul hw).mul hs) using 1 <;> simp only [Pi.mul_apply] <;> ring
    · change HasDerivAt (fun s => P.speed s*Real.sin (P.angle s)+P.radial s*P.angularSpeed s*Real.cos (P.angle s))
        ((P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2)*Real.sin (P.angle t)+
          (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.cos (P.angle t)) t
      convert (hv.mul hs).add ((hr.mul hw).mul hc) using 1 <;> simp only [Pi.mul_apply] <;> ring
    · exact hasDerivAt_const t 0

theorem polar_radius (P : PolarPath) (t : ℝ) (positive : 0<P.radial t) :
    radius (P.motion.position t)=P.radial t := by
  have hs := Real.sin_sq_add_cos_sq (P.angle t)
  have he : squared (P.motion.position t)=(P.radial t)^2 := by
    simp [PolarPath.motion,squared,dotProduct,Fin.sum_univ_succ]
    nlinarith [hs]
  rw [radius,he,Real.sqrt_sq positive.le]

theorem polar_angular_momentum (P : PolarPath) (t : ℝ) :
    hvec P.motion t=![0,0,(P.radial t)^2*P.angularSpeed t] := by
  have hs := Real.sin_sq_add_cos_sq (P.angle t)
  ext i
  fin_cases i <;> simp [hvec,PolarPath.motion,cross]
  linear_combination (P.radial t)^2*P.angularSpeed t*hs

/-- The central inverse-square law is equivalent to the two actual polar
equations, including the angular momentum equation. -/
theorem polar_kepler_iff (mu : ℝ) (P : PolarPath) (D : Set ℝ)
    (positive : ∀ t ∈ D, 0<P.radial t) : KeplerOn mu P.motion D ↔
    ∀ t ∈ D, P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2= -mu/(P.radial t)^2 ∧
      2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t=0 := by
  constructor
  · intro law t ht
    have h := (law t ht).2
    rw [polar_radius P t (positive t ht)] at h
    have hx := congrFun h 0
    have hy := congrFun h 1
    simp only [PolarPath.motion,Pi.smul_apply,smul_eq_mul,
      Matrix.cons_val_zero,Matrix.cons_val_one] at hx hy
    have hs := Real.sin_sq_add_cos_sq (P.angle t)
    have hsc : (Real.cos (P.angle t))^2+(Real.sin (P.angle t))^2=1 := by linarith
    have hn := ne_of_gt (positive t ht)
    have hr : -mu/(P.radial t)^3*P.radial t= -mu/(P.radial t)^2 := by field_simp
    have hx' : (P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2+mu/(P.radial t)^2)*Real.cos (P.angle t)-
        (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.sin (P.angle t)=0 := by
      calc
        _= -mu/(P.radial t)^3*(P.radial t*Real.cos (P.angle t))+
            mu/(P.radial t)^2*Real.cos (P.angle t) := by linear_combination hx
        _=0 := by rw [← mul_assoc,hr]; ring
    have hy' : (P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2+mu/(P.radial t)^2)*Real.sin (P.angle t)+
        (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.cos (P.angle t)=0 := by
      calc
        _= -mu/(P.radial t)^3*(P.radial t*Real.sin (P.angle t))+
            mu/(P.radial t)^2*Real.sin (P.angle t) := by linear_combination hy
        _=0 := by rw [← mul_assoc,hr]; ring
    constructor
    · have he : (P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2+mu/(P.radial t)^2)*
          ((Real.cos (P.angle t))^2+(Real.sin (P.angle t))^2)=0 := by
        linear_combination Real.cos (P.angle t)*hx'+Real.sin (P.angle t)*hy'
      rw [hsc,mul_one] at he
      linear_combination he
    · have he : (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*
          ((Real.cos (P.angle t))^2+(Real.sin (P.angle t))^2)=0 := by
        linear_combination -Real.sin (P.angle t)*hx'+Real.cos (P.angle t)*hy'
      rw [hsc,mul_one] at he
      exact he
  · intro equations t ht
    have hp := positive t ht
    have hr := polar_radius P t hp
    have he := equations t ht
    refine ⟨?_,?_⟩
    · rw [← radius_square,hr]; positivity
    · ext i
      rw [hr]
      fin_cases i
      · change (P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2)*Real.cos (P.angle t)-
          (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.sin (P.angle t)=
          (-mu/(P.radial t)^3)*(P.radial t*Real.cos (P.angle t))
        rw [he.1,he.2]
        field_simp [ne_of_gt hp]
        <;> ring
      · change (P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2)*Real.sin (P.angle t)+
          (2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t)*Real.cos (P.angle t)=
          (-mu/(P.radial t)^3)*(P.radial t*Real.sin (P.angle t))
        rw [he.1,he.2]
        field_simp [ne_of_gt hp]
        <;> ring
      · change (0:ℝ)=(-mu/(P.radial t)^3)*0
        ring

/-- Binet's inverse-radius identities use d/dtheta values u,u',u''.
The nonzero angular momentum h is the explicit chart condition. -/
theorem binet_identity (mu h u ddu : ℝ) (hh : h ≠ 0) (hu : u ≠ 0) :
    (-h^2*u^2*ddu-(1/u)*(h*u^2)^2= -mu/(1/u)^2) ↔ ddu+u=mu/h^2 := by
  field_simp
  constructor <;> intro he
  · nlinarith [sq_pos_of_ne_zero hh,sq_pos_of_ne_zero hu]
  · nlinarith [he]

structure InverseShape where
  value : ℝ → ℝ
  first : ℝ → ℝ
  second : ℝ → ℝ
  derivative : ∀ theta, HasDerivAt value (first theta) theta
  first_derivative : ∀ theta, HasDerivAt first (second theta) theta

/-- The inverse-radius chart is connected to actual time derivatives before
using Binet's algebraic reduction. Radius is positive and angular momentum
nonzero, so this chart excludes radial/collision orbits explicitly. -/
theorem binet_equation (mu h : ℝ) (hh : h ≠ 0) (P : PolarPath) (S : InverseShape)
    (positive : ∀ t, 0<P.radial t)
    (chart : ∀ t, P.radial t=1/S.value (P.angle t))
    (momentum : ∀ t, P.angularSpeed t=h*(S.value (P.angle t))^2)
    (law : KeplerOn mu P.motion Set.univ) :
    ∀ t, S.second (P.angle t)+S.value (P.angle t)=mu/h^2 := by
  have hn (t) : S.value (P.angle t) ≠ 0 := by
    intro hz
    have hp := positive t
    rw [chart t,hz,div_zero] at hp
    exact lt_irrefl 0 hp
  have hv (t) : P.speed t= -h*S.first (P.angle t) := by
    have hc := ((hasDerivAt_const t (1:ℝ)).div
      ((S.derivative (P.angle t)).comp t (P.angle_derivative t)) (hn t))
    have hc' : HasDerivAt P.radial (-h*S.first (P.angle t)) t := by
      convert hc using 1
      · funext s; exact chart s
      · simp only [Function.comp_apply]
        rw [momentum t]; field_simp [hn t]; ring
    exact (P.radial_derivative t).unique hc'
  have ha (t) : P.radialAcceleration t= -h^2*(S.value (P.angle t))^2*S.second (P.angle t) := by
    have hc := (((S.first_derivative (P.angle t)).comp t (P.angle_derivative t)).const_mul (-h))
    have hc' : HasDerivAt P.speed (-h^2*(S.value (P.angle t))^2*S.second (P.angle t)) t := by
      convert hc using 1
      · funext s; exact hv s
      · rw [momentum t]; ring
    exact (P.speed_derivative t).unique hc'
  intro t
  have he := ((polar_kepler_iff mu P Set.univ (fun t _ => positive t)).mp law t trivial).1
  rw [ha t,chart t,momentum t] at he
  exact (binet_identity mu h (S.value (P.angle t)) (S.second (P.angle t)) hh (hn t)).mp he

def conicShape (mu h A B : ℝ) : InverseShape where
  value theta := mu/h^2+A*Real.cos theta+B*Real.sin theta
  first theta := -A*Real.sin theta+B*Real.cos theta
  second theta := -A*Real.cos theta-B*Real.sin theta
  derivative theta := by
    convert (((Real.hasDerivAt_cos theta).const_mul A).add
      ((Real.hasDerivAt_sin theta).const_mul B)).const_add (mu/h^2) using 1
    · funext x; simp only [Pi.add_apply]; ring
    · ring
  first_derivative theta := by
    convert ((Real.hasDerivAt_sin theta).const_mul (-A)).add
      ((Real.hasDerivAt_cos theta).const_mul B) using 1 <;> first | rfl | ring

theorem conic_binet_solution (mu h A B theta : ℝ) :
    (conicShape mu h A B).second theta+(conicShape mu h A B).value theta=mu/h^2 := by
  simp only [conicShape]
  ring

def eccentricity (mu : ℝ) (q : Motion 3) (t : ℝ) := Real.sqrt (squared (lrl mu q t))/mu

/-- In a nonradial attractive orbit the energy sign classifies e relative to
one. This theorem classifies the conic parameter, not the traversal time. -/
theorem eccentricity_energy_classification (mu : ℝ) (hm : 0<mu) (q : Motion 3)
    (t : ℝ) (hr : radius (q.position t) ≠ 0) (hh : 0<squared (hvec q t)) :
    (eccentricity mu q t<1 ↔ specificEnergy mu q t<0) ∧
    (eccentricity mu q t=1 ↔ specificEnergy mu q t=0) ∧
    (1<eccentricity mu q t ↔ 0<specificEnergy mu q t) := by
  have he := lrl_norm_energy mu q t hr
  have ha : 0≤squared (lrl mu q t) := by
    simp only [squared,dotProduct]
    exact Finset.sum_nonneg (fun i _ => mul_self_nonneg _)
  have hs := Real.sq_sqrt ha
  have hp := Real.sqrt_nonneg (squared (lrl mu q t))
  simp only [eccentricity,div_lt_one hm,div_eq_one_iff_eq (ne_of_gt hm),one_lt_div hm]
  constructor
  · constructor <;> intro h <;> nlinarith
  · constructor
    · constructor <;> intro h <;> nlinarith
    · constructor <;> intro h <;> nlinarith

end
end PhysHorizon.Orbits
