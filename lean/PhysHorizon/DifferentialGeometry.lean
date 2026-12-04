module

public import PhysHorizon.Canonical
public import Mathlib.Analysis.Calculus.DifferentialForm.Basic
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
public import Mathlib.MeasureTheory.Integral.CurveIntegral.Poincare

/-! Differential forms in a configuration chart. d^2=0 and pullback
naturality use actual alternating continuous multilinear maps. The line
integral of an exact differential is checked by FTC along an actual path.
These chart theorems are not a claimed general manifold Stokes theorem. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.DifferentialGeometry
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical MeasureTheory
open ContinuousAlternatingMap

abbrev Form (E : Type*) [NormedAddCommGroup E] [NormedSpace ℝ E] (k : ℕ) :=
  E → E [⋀^Fin k]→L[ℝ] ℝ

theorem exterior_squared_zero {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    {k : ℕ} (form : Form E k) (regular : ContDiff ℝ 2 form) :
    extDeriv (extDeriv form)=0 :=
  extDeriv_extDeriv regular (by simp)

def pullback {E F : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    [NormedAddCommGroup F] [NormedSpace ℝ F] {k : ℕ}
    (f : E → F) (form : Form F k) : Form E k :=
  fun x => (form (f x)).compContinuousLinearMap (fderiv ℝ f x)

theorem exterior_pullback {E F : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    [NormedAddCommGroup F] [NormedSpace ℝ F] {k : ℕ}
    (f : E → F) (form : Form F k) (x : E)
    (hf : ContDiffAt ℝ 2 f x) (hw : DifferentiableAt ℝ form (f x)) :
    extDeriv (pullback f form) x=pullback f (extDeriv form) x :=
  extDeriv_pullback hw hf (by simp)

theorem exact_line_integral {n : ℕ} (F : Observable n) (q : Curve n) (a b : ℝ)
    (regular : Continuous (fun t => differential (F.dq (q.point t)) (F.dp (q.point t)) (q.tangent t))) :
    (∫ t in a..b, differential (F.dq (q.point t)) (F.dp (q.point t)) (q.tangent t))=
      F.value (q.point b)-F.value (q.point a) :=
  intervalIntegral.integral_eq_sub_of_hasDerivAt
    (fun t _ => (F.derivative (q.point t)).comp_hasDerivAt t (q.derivative t))
    (regular.intervalIntegrable a b)

theorem closed_exact_integral {n : ℕ} (F : Observable n) (q : Curve n) (a b : ℝ)
    (regular : Continuous (fun t => differential (F.dq (q.point t)) (F.dp (q.point t)) (q.tangent t)))
    (closed : q.point b=q.point a) :
    (∫ t in a..b, differential (F.dq (q.point t)) (F.dp (q.point t)) (q.tangent t))=0 := by
  rw [exact_line_integral F q a b regular,closed,sub_self]

/-- The topology of the domain is explicit: a closed differentiable one-form
on an open convex chart admits a scalar potential. -/
theorem closed_one_form_primitive {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    (domain : Set E) (convex : Convex ℝ domain) (open_domain : IsOpen domain)
    (form : E → E →L[ℝ] ℝ) (regular : DifferentiableOn ℝ form domain)
    (closed : ∀ x∈domain, ∀ u v, fderiv ℝ form x u v=fderiv ℝ form x v u) :
    ∃ potential : E → ℝ, ∀ x∈domain, HasFDerivAt potential (form x) x :=
  convex.exists_forall_hasFDerivAt_of_fderiv_symmetric open_domain regular closed

end
end PhysHorizon.DifferentialGeometry
