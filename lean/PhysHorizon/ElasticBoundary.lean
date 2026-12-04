module

public import PhysHorizon.Continuum
public import Mathlib.Analysis.InnerProductSpace.LaxMilgram

/-! A weak elastic boundary problem is posed on its admissible Hilbert space.
Coercivity is an explicit analytic obligation, not an unconditional property
of every constitutive law or every boundary condition. Lax--Milgram supplies
existence as well as uniqueness. A fixed-end rod is an actual strong example. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.ElasticBoundary
noncomputable section
open PhysHorizon.Newton
open scoped RealInnerProductSpace

variable {V : Type*} [NormedAddCommGroup V] [InnerProductSpace ℝ V]

structure WeakProblem (V : Type*) [NormedAddCommGroup V] [InnerProductSpace ℝ V] where
  stiffness : V →L[ℝ] V →L[ℝ] ℝ
  load : V →L[ℝ] ℝ

def WeakProblem.Solves (P : WeakProblem V) (u : V) : Prop :=
  ∀ test : V, P.stiffness u test=P.load test

theorem weak_solution [CompleteSpace V] (P : WeakProblem V)
    (coercive : IsCoercive P.stiffness) : ∃! u : V, P.Solves u := by
  let f := (InnerProductSpace.toDual ℝ V).symm P.load
  let A := coercive.continuousLinearEquivOfBilin
  have hf (v : V) : inner ℝ f v=P.load v := by
    have h := congrArg (fun g : V →L[ℝ] ℝ => g v)
      ((InnerProductSpace.toDual ℝ V).apply_symm_apply P.load)
    exact h
  refine ⟨A.symm f,?_,?_⟩
  · intro v
    rw [← coercive.continuousLinearEquivOfBilin_apply,A.apply_symm_apply,hf]
  · intro u hu
    have he : f=A u := coercive.unique_continuousLinearEquivOfBilin
      (fun v => (hf v).trans (hu v).symm)
    rw [he,A.symm_apply_apply]

theorem weak_residual_bound (P : WeakProblem V) (u candidate : V) (alpha eps : ℝ)
    (positive : 0<alpha) (budget : 0≤eps) (law : P.Solves u)
    (coercive : ∀ v, alpha*‖v‖^2≤P.stiffness v v)
    (residual : ∀ v, |P.load v-P.stiffness candidate v|≤eps*‖v‖) :
    ‖u-candidate‖≤eps/alpha := by
  have h := coercive (u-candidate)
  have he : P.stiffness (u-candidate) (u-candidate)=
      P.load (u-candidate)-P.stiffness candidate (u-candidate) := by
    have hm := congrArg (fun B : V →L[ℝ] ℝ => B (u-candidate))
      (map_sub P.stiffness u candidate)
    simpa only [sub_apply,law (u-candidate)] using hm
  rw [he] at h
  have hb := h.trans ((le_abs_self _).trans (residual (u-candidate)))
  by_cases hz : ‖u-candidate‖=0
  · rw [hz]
    exact div_nonneg budget positive.le
  · apply (le_div_iff₀ positive).mpr
    have hn := lt_of_le_of_ne (norm_nonneg (u-candidate)) (Ne.symm hz)
    nlinarith

def rod (E load L x : ℝ) := load/(2*E)*x*(L-x)
def rodSlope (E load L x : ℝ) := load/(2*E)*(L-2*x)

theorem rod_derivatives (E load L x : ℝ) :
    HasDerivAt (rod E load L) (rodSlope E load L x) x ∧
    HasDerivAt (rodSlope E load L) (-load/E) x := by
  constructor
  · convert (((hasDerivAt_id x).const_mul (load/(2*E))).mul
      ((hasDerivAt_id x).const_sub L)) using 1 <;> first | rfl | (simp [id_eq,rodSlope]; ring)
  · convert (((hasDerivAt_id x).const_mul 2).const_sub L).const_mul (load/(2*E)) using 1
    · rfl
    · ring

theorem fixed_rod (E load L : ℝ) (positive : E≠0) :
    rod E load L 0=0 ∧ rod E load L L=0 ∧ E*(-load/E)+load=0 := by
  refine ⟨by simp [rod],by simp [rod],?_⟩
  field_simp
  <;> ring

/-- Actual force balance for the constructed displacement. -/
theorem rod_strong_equation (E load L : ℝ) (positive : E≠0) (x : ℝ) :
    HasDerivAt (fun y => E*rodSlope E load L y) (-load) x := by
  convert ((rod_derivatives E load L x).2.const_mul E) using 1
  field_simp

/-- The fixed-end strong solution is unique on every nonempty rod.
Neither the proposed displacement nor its slope is prescribed as input. -/
theorem rod_unique (E load L : ℝ) (modulus : E≠0) (length : 0<L)
    (u slope : ℝ → ℝ)
    (du : ∀ x, HasDerivAt u (slope x) x)
    (law : ∀ x, HasDerivAt slope (-load/E) x)
    (left : u 0=0) (right : u L=0) : u=rod E load L := by
  let c := slope 0-rodSlope E load L 0
  have hs (x : ℝ) : slope x-rodSlope E load L x=c := by
    have hd (y : ℝ) : HasDerivAt (fun z => slope z-rodSlope E load L z) 0 y := by
      convert (law y).sub (rod_derivatives E load L y).2 using 1
      ring
    exact is_const_of_deriv_eq_zero (fun y => (hd y).differentiableAt)
      (fun y => (hd y).deriv) x 0
  have hu (x : ℝ) : u x-rod E load L x-c*x=0 := by
    have hd (y : ℝ) : HasDerivAt (fun z => u z-rod E load L z-c*z) 0 y := by
      have hc' : slope y-rodSlope E load L y-c=0 := by linarith [hs y]
      have hd' := ((du y).sub (rod_derivatives E load L y).1).sub
        ((hasDerivAt_id y).const_mul c)
      simp only [mul_one,hc'] at hd'
      convert hd' using 1
      funext z
      rfl
    have he := is_const_of_deriv_eq_zero (fun y => (hd y).differentiableAt)
      (fun y => (hd y).deriv) x 0
    simpa only [left,rod,mul_zero,zero_mul,sub_zero,sub_self] using he
  have hc : c=0 := by
    have h := hu L
    simp only [right,rod,sub_self,mul_zero,zero_mul,zero_sub] at h
    exact (mul_eq_zero.mp (neg_eq_zero.mp h)).resolve_right length.ne'
  funext x
  have h := hu x
  rw [hc,zero_mul,sub_zero] at h
  linarith

end
end PhysHorizon.ElasticBoundary
