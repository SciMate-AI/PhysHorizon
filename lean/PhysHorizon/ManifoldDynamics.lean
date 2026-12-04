module

public import Mathlib.Geometry.Manifold.IntegralCurve.ExistUnique

/-! Configuration manifolds use Mathlib's genuine chart atlas, corners model,
and dependent tangent spaces. No global coordinate vector is substituted for
a manifold. Local C1 regularity gives existence and uniqueness of a motion
germ; this does not promise completeness of the flow. -/
set_option autoImplicit false
@[expose] public section
namespace PhysHorizon.ManifoldDynamics
noncomputable section
open Filter
open scoped Manifold Topology

variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
  {H : Type*} [TopologicalSpace H] (I : ModelWithCorners ℝ E H)
  (M : Type*) [TopologicalSpace M] [ChartedSpace H M]

structure System where
  field : (x : M) → TangentSpace I x

variable {I M}

def System.RegularAt [IsManifold I 1 M] (S : System I M) (x : M) : Prop :=
  CMDiffAt 1 (fun y => (⟨y,S.field y⟩ : TangentBundle I M)) x

def System.SolvesAt (S : System I M) (q : ℝ → M) (t : ℝ) : Prop :=
  IsMIntegralCurveAt q S.field t

theorem local_motion [CompleteSpace E] [IsManifold I 1 M] [BoundarylessManifold I M]
    (S : System I M) (x0 : M) (t0 : ℝ) (regular : S.RegularAt x0) :
    ∃ q : ℝ → M, q t0=x0 ∧ S.SolvesAt q t0 :=
  exists_isMIntegralCurveAt_of_contMDiffAt_boundaryless t0 regular

theorem local_uniqueness [IsManifold I 1 M] [BoundarylessManifold I M]
    (S : System I M) (q r : ℝ → M) (t0 : ℝ) (regular : S.RegularAt (q t0))
    (hq : S.SolvesAt q t0) (hr : S.SolvesAt r t0) (initial : q t0=r t0) :
    q =ᶠ[𝓝 t0] r :=
  isMIntegralCurveAt_eventuallyEq_of_contMDiffAt_boundaryless regular hq hr initial

theorem exists_unique_germ [CompleteSpace E] [IsManifold I 1 M] [BoundarylessManifold I M]
    (S : System I M) (x0 : M) (t0 : ℝ) (regular : S.RegularAt x0) :
    ∃ q : ℝ → M, q t0=x0 ∧ S.SolvesAt q t0 ∧
      ∀ r : ℝ → M, r t0=x0 → S.SolvesAt r t0 → q =ᶠ[𝓝 t0] r := by
  obtain ⟨q,hi,hq⟩ := local_motion S x0 t0 regular
  refine ⟨q,hi,hq,fun r hr0 hr => ?_⟩
  exact local_uniqueness S q r t0 (by simpa only [hi] using regular) hq hr (hi.trans hr0.symm)

theorem interval_uniqueness [T2Space M] [IsManifold I 1 M] [BoundarylessManifold I M]
    (S : System I M) (q r : ℝ → M) (a b t0 : ℝ) (inside : t0∈Set.Ioo a b)
    (regular : CMDiff 1 (fun y => (⟨y,S.field y⟩ : TangentBundle I M)))
    (hq : IsMIntegralCurveOn q S.field (Set.Ioo a b))
    (hr : IsMIntegralCurveOn r S.field (Set.Ioo a b)) (initial : q t0=r t0) :
    Set.EqOn q r (Set.Ioo a b) :=
  isMIntegralCurveOn_Ioo_eqOn_of_contMDiff_boundaryless inside regular hq hr initial

theorem stationary_motion (S : System I M) (x : M) (equilibrium : S.field x=0) :
    IsMIntegralCurve (fun _ => x) S.field := isMIntegralCurve_const equilibrium

end
end PhysHorizon.ManifoldDynamics
