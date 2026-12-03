module

public import PhysHorizon.Nonholonomic
public import Mathlib.Analysis.ODE.ExistUnique
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.ConstrainedFlow
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical PhysHorizon.Nonholonomic Matrix Finset
abbrev State (n : ℕ) := ℝ × (Vec n × Vec n)

def field {n r} (C : SmoothConstraint n r) (G : ℝ → Vec n → Matrix (Fin r) (Fin r) ℝ)
    (m : ℝ) (F : State n → Vec n) (z : State n) : State n :=
  (1,(z.2.2,constrainedAcceleration (C.coefficients z.1 z.2.1) (G z.1 z.2.1) m
    (F z) (C.accelerationRhs z.1 z.2.1 z.2.2)))

def residual {n r} (C : Constraint n r) (z : State n) : Vec r :=
  C.coefficients z.1 z.2.1*ᵥz.2.2-C.offset z.1 z.2.1

theorem residual_derivative {n r} (C : SmoothConstraint n r)
    (G : ℝ → Vec n → Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (hm : m ≠ 0)
    (F : State n → Vec n) (alpha : ℝ → State n) (t : ℝ)
    (inverse : (C.coefficients (alpha t).1 (alpha t).2.1*
      (C.coefficients (alpha t).1 (alpha t).2.1).transpose)*G (alpha t).1 (alpha t).2.1=1)
    (solution : HasDerivAt alpha (field C G m F (alpha t)) t) (k : Fin r) :
    HasDerivAt (fun s => residual C.toConstraint (alpha s) k) 0 t := by
  let z := alpha t
  let ft : State n →L[ℝ] ℝ := ContinuousLinearMap.fst ℝ ℝ (Vec n × Vec n)
  let fx : State n →L[ℝ] Vec n := (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).comp
    (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
  let fv : State n →L[ℝ] Vec n := (ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp
    (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
  have ht := ft.hasFDerivAt.comp_hasDerivAt t solution
  have hx := fx.hasFDerivAt.comp_hasDerivAt t solution
  have hvv := fv.hasFDerivAt.comp_hasDerivAt t solution
  have hc := ht.prodMk hx
  have ha (i : Fin n) := (C.coefficients_derivative z.1 z.2.1 k i).comp_hasDerivAt t hc
  have hb := (C.offset_derivative z.1 z.2.1 k).comp_hasDerivAt t hc
  have hv (i : Fin n) := (hasDerivAt_pi.mp hvv) i
  have hd := (HasDerivAt.sum (u := Finset.univ) (fun i _ => (ha i).mul (hv i))).sub hb
  have he := congrFun (acceleration_constraint (C.coefficients z.1 z.2.1)
    (G z.1 z.2.1) m hm inverse (F z) (C.accelerationRhs z.1 z.2.1 z.2.2)) k
  convert hd using 1
  · funext s
    simp [residual,mulVec,dotProduct,Finset.sum_apply,Pi.mul_apply,ft,fx,fv]
  · simp [field,potentialDifferential,dotProductBilin,mulVec,dotProduct,Finset.sum_add_distrib,z,ft,fx,fv] at *
    dsimp [SmoothConstraint.accelerationRhs] at he
    simp only [mulVec,dotProduct] at he
    linarith

/-- Invariance is proved from acceleration compatibility and initial velocity
compatibility; it is not supplied as a desired trajectory assumption. -/
theorem constraint_preserved {n r} (C : SmoothConstraint n r)
    (G : ℝ → Vec n → Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (hm : m ≠ 0)
    (F : State n → Vec n) (alpha : ℝ → State n) (a b t0 : ℝ)
    (ht0 : t0 ∈ Set.Ioo a b)
    (inverse : ∀ z : State n, (C.coefficients z.1 z.2.1*
      (C.coefficients z.1 z.2.1).transpose)*G z.1 z.2.1=1)
    (solution : ∀ t ∈ Set.Ioo a b, HasDerivAt alpha (field C G m F (alpha t)) t)
    (initial : residual C.toConstraint (alpha t0)=0) :
    ∀ t ∈ Set.Ioo a b, residual C.toConstraint (alpha t)=0 := by
  intro t ht
  ext k
  have hd (s : ℝ) (hs : s ∈ Set.Ioo a b) :=
    residual_derivative C G m hm F alpha s (inverse (alpha s)) (solution s hs) k
  have he := isOpen_Ioo.is_const_of_deriv_eq_zero (convex_Ioo a b).isPreconnected
    (fun s hs => (hd s hs).differentiableAt.differentiableWithinAt)
    (fun s hs => (hd s hs).deriv) ht ht0
  rw [he,initial]

theorem clock_preserved {n r} (C : SmoothConstraint n r)
    (G : ℝ → Vec n → Matrix (Fin r) (Fin r) ℝ) (m : ℝ)
    (F : State n → Vec n) (alpha : ℝ → State n) (a b t0 : ℝ)
    (ht0 : t0 ∈ Set.Ioo a b)
    (solution : ∀ t ∈ Set.Ioo a b, HasDerivAt alpha (field C G m F (alpha t)) t)
    (initial : (alpha t0).1=t0) : ∀ t ∈ Set.Ioo a b, (alpha t).1=t := by
  intro t ht
  have hd (s : ℝ) (hs : s ∈ Set.Ioo a b) : HasDerivAt (fun u => (alpha u).1-u) 0 s := by
    have hc := (ContinuousLinearMap.fst ℝ ℝ (Vec n × Vec n)).hasFDerivAt.comp_hasDerivAt s (solution s hs)
    convert hc.sub (hasDerivAt_id s) using 1
    · rfl
    · simp [field]
  have he := isOpen_Ioo.is_const_of_deriv_eq_zero (convex_Ioo a b).isPreconnected
    (fun s hs => (hd s hs).differentiableAt.differentiableWithinAt)
    (fun s hs => (hd s hs).deriv) ht ht0
  rw [initial] at he
  linarith

theorem local_solution {n r} (C : SmoothConstraint n r)
    (G : ℝ → Vec n → Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (hm : m ≠ 0)
    (F : State n → Vec n) (t0 : ℝ) (x0 v0 : Vec n)
    (inverse : ∀ z : State n, (C.coefficients z.1 z.2.1*
      (C.coefficients z.1 z.2.1).transpose)*G z.1 z.2.1=1)
    (regular : ContDiffAt ℝ 1 (field C G m F) (t0,(x0,v0)))
    (compatible : C.coefficients t0 x0*ᵥv0=C.offset t0 x0) :
    ∃ (alpha : ℝ → State n) (eps : ℝ), 0<eps ∧ alpha t0=(t0,(x0,v0)) ∧
      ∀ t ∈ Set.Ioo (t0-eps) (t0+eps),
        HasDerivAt alpha (field C G m F (alpha t)) t ∧
        (alpha t).1=t ∧ C.coefficients t (alpha t).2.1*ᵥ(alpha t).2.2=C.offset t (alpha t).2.1 := by
  obtain ⟨alpha,hi,eps,hp,hd⟩ := regular.exists_forall_mem_closedBall_exists_eq_forall_mem_Ioo_hasDerivAt₀ t0
  have ht : t0 ∈ Set.Ioo (t0-eps) (t0+eps) := by constructor <;> linarith
  have hc := clock_preserved C G m F alpha _ _ t0 ht hd (by rw [hi])
  have hr := constraint_preserved C G m hm F alpha _ _ t0 ht inverse hd
    (by rw [hi]; exact sub_eq_zero.mpr compatible)
  refine ⟨alpha,eps,hp,hi,fun t ht => ⟨hd t ht,hc t ht,?_⟩⟩
  have hh := sub_eq_zero.mp (hr t ht)
  simpa [hc t ht] using hh

/-- Local uniqueness is independent from existence. The caller supplies a
Lipschitz certificate on a state tube and inclusion of both actual curves. -/
theorem solution_unique {n r} (C : SmoothConstraint n r)
    (G : ℝ → Vec n → Matrix (Fin r) (Fin r) ℝ) (m : ℝ) (F : State n → Vec n)
    (alpha beta : ℝ → State n) (S : Set (State n)) (K : NNReal) (a b t0 : ℝ)
    (ht0 : t0 ∈ Set.Ioo a b) (lip : LipschitzOnWith K (field C G m F) S)
    (ha : ∀ t ∈ Set.Ioo a b, HasDerivAt alpha (field C G m F (alpha t)) t ∧ alpha t ∈ S)
    (hb : ∀ t ∈ Set.Ioo a b, HasDerivAt beta (field C G m F (beta t)) t ∧ beta t ∈ S)
    (initial : alpha t0=beta t0) : Set.EqOn alpha beta (Set.Ioo a b) :=
  ODE_solution_unique_of_mem_Ioo (fun _ _ => lip) ht0 ha hb initial

/-- A genuinely nonintegrable contact constraint: the Gram inverse and C1
regularity below are proved, so this instance requires only an admissible initial state. -/
def contactInverse (_t : ℝ) (x : Vec 3) : Matrix (Fin 1) (Fin 1) ℝ := ![![1/(1+(x 1)^2)]]

theorem contact_inverse (z : State 3) :
    (((contactSmooth.coefficients z.1 z.2.1 : Matrix (Fin 1) (Fin 3) ℝ)*
      (contactSmooth.coefficients z.1 z.2.1).transpose : Matrix (Fin 1) (Fin 1) ℝ)*
      contactInverse z.1 z.2.1 : Matrix (Fin 1) (Fin 1) ℝ)=(1:Matrix (Fin 1) (Fin 1) ℝ) := by
  ext i j
  simp only [Matrix.mul_apply,Matrix.transpose_apply]
  fin_cases i; fin_cases j
  simp [contactSmooth,contactConstraint,contactInverse,Fin.sum_univ_succ]
  field_simp
  <;> nlinarith [sq_nonneg (z.2.1 1)]

theorem contact_field (z : State 3) :
    field contactSmooth contactInverse 1 (fun _ => 0) z=
      (1,(z.2.2,![-z.2.1 1*(z.2.2 0*z.2.2 1)/(1+(z.2.1 1)^2),0,
        z.2.2 0*z.2.2 1/(1+(z.2.1 1)^2)])) := by
  rw [field,contact_acceleration_rhs]
  apply Prod.ext
  · rfl
  apply Prod.ext
  · rfl
  ext i
  simp only [constrainedAcceleration,div_self (one_ne_zero : (1:ℝ)≠0),one_smul]
  simp only [multiplier]
  change (0+Matrix.mulVec (Matrix.transpose (contactSmooth.coefficients z.1 z.2.1))
    (Matrix.mulVec (contactInverse z.1 z.2.1)
      (1 • (![z.2.2 0*z.2.2 1]:Vec 1)-Matrix.mulVec (contactSmooth.coefficients z.1 z.2.1) 0))) i=_
  rw [Matrix.mulVec_zero,sub_zero,one_smul]
  fin_cases i <;>
    simp [contactSmooth,contactConstraint,contactInverse,Matrix.mulVec,Matrix.transpose,dotProduct,Fin.sum_univ_succ] <;> ring

theorem contact_regular (z : State 3) :
    ContDiffAt ℝ 1 (field contactSmooth contactInverse 1 (fun _ => 0)) z := by
  have he := funext contact_field
  rw [he]
  apply ContDiffAt.prodMk contDiffAt_const
  apply ContDiffAt.prodMk (contDiffAt_snd.snd)
  apply contDiffAt_pi.mpr
  intro i; fin_cases i
  all_goals dsimp
  · apply ContDiffAt.div
    · fun_prop
    · fun_prop
    · nlinarith [sq_nonneg (z.2.1 1)]
  · exact contDiffAt_const
  · apply ContDiffAt.div
    · fun_prop
    · fun_prop
    · nlinarith [sq_nonneg (z.2.1 1)]

theorem contact_local_solution (t0 : ℝ) (x0 v0 : Vec 3)
    (compatible : v0 2=x0 1*v0 0) :
    ∃ (alpha : ℝ → State 3) (eps : ℝ), 0<eps ∧ alpha t0=(t0,(x0,v0)) ∧
      ∀ t ∈ Set.Ioo (t0-eps) (t0+eps),
        HasDerivAt alpha (field contactSmooth contactInverse 1 (fun _ => 0) (alpha t)) t ∧
        (alpha t).1=t ∧ (alpha t).2.2 2=(alpha t).2.1 1*(alpha t).2.2 0 := by
  have hc : contactSmooth.coefficients t0 x0*ᵥv0=contactSmooth.offset t0 x0 := by
    ext i; fin_cases i
    simp [contactSmooth,contactConstraint,mulVec,dotProduct,Fin.sum_univ_succ,compatible]
  obtain ⟨alpha,eps,hp,hi,hs⟩ := local_solution contactSmooth contactInverse 1 (by norm_num)
    (fun _ => 0) t0 x0 v0 contact_inverse (contact_regular _) hc
  refine ⟨alpha,eps,hp,hi,fun t ht => ⟨(hs t ht).1,(hs t ht).2.1,?_⟩⟩
  have he := congrFun (hs t ht).2.2 0
  simp [contactSmooth,contactConstraint,mulVec,dotProduct,Fin.sum_univ_succ] at he
  linarith


end
end PhysHorizon.ConstrainedFlow
