module

public import PhysHorizon.ManifoldDynamics
public import Mathlib.Geometry.Manifold.IntegralCurve.UniformTime

/-! Global continuation on genuine configuration manifolds. The uniform
local lifespan is a checked premise, not an unconditional completeness claim.
Compatible local curves can be glued without guessing a future trajectory. -/
set_option autoImplicit false
@[expose] public section
namespace PhysHorizon.GlobalDynamics
noncomputable section
open PhysHorizon.ManifoldDynamics
open scoped Manifold Topology

variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
  {H : Type*} [TopologicalSpace H] {I : ModelWithCorners ℝ E H}
  {M : Type*} [TopologicalSpace M] [ChartedSpace H M]
  [IsManifold I 1 M] [BoundarylessManifold I M] [T2Space M]

theorem glue_intervals (S : System I M)
    (regular : CMDiff 1 (fun x => (⟨x,S.field x⟩ : TangentBundle I M)))
    (q r : ℝ → M) (a b c d t0 : ℝ)
    (first : IsMIntegralCurveOn q S.field (Set.Ioo a b))
    (second : IsMIntegralCurveOn r S.field (Set.Ioo c d))
    (overlap : t0∈Set.Ioo a b ∩ Set.Ioo c d) (same : q t0=r t0) :
    IsMIntegralCurveOn (Set.piecewise (Set.Ioo a b) q r) S.field
      (Set.Ioo a b ∪ Set.Ioo c d) :=
  isMIntegralCurveOn_piecewise regular first second overlap same

theorem global_exists_unique (S : System I M)
    (regular : CMDiff 1 (fun x => (⟨x,S.field x⟩ : TangentBundle I M)))
    (eps : ℝ) (positive : 0<eps)
    (uniform : ∀ x : M, ∃ q : ℝ → M, q 0=x ∧
      IsMIntegralCurveOn q S.field (Set.Ioo (-eps) eps)) (x : M) :
    ∃! q : ℝ → M, q 0=x ∧ IsMIntegralCurve q S.field := by
  obtain ⟨q,h0,hq⟩ := exists_isMIntegralCurve_of_isMIntegralCurveOn regular positive uniform x
  refine ⟨q,⟨h0,hq⟩,?_⟩
  intro r hr
  exact isMIntegralCurve_Ioo_eq_of_contMDiff_boundaryless regular hr.2 hq (hr.1.trans h0.symm)

theorem extend_local (S : System I M)
    (regular : CMDiff 1 (fun x => (⟨x,S.field x⟩ : TangentBundle I M)))
    (eps : ℝ) (positive : 0<eps)
    (uniform : ∀ x : M, ∃ q : ℝ → M, q 0=x ∧
      IsMIntegralCurveOn q S.field (Set.Ioo (-eps) eps))
    (q : ℝ → M) (a b : ℝ) (inside : (0:ℝ)∈Set.Ioo a b)
    (law : IsMIntegralCurveOn q S.field (Set.Ioo a b)) :
    ∃ r : ℝ → M, IsMIntegralCurve r S.field ∧ Set.EqOn q r (Set.Ioo a b) := by
  obtain ⟨r,hr,_⟩ := global_exists_unique S regular eps positive uniform (q 0)
  exact ⟨r,hr.2,isMIntegralCurveOn_Ioo_eqOn_of_contMDiff_boundaryless inside regular
    law (hr.2.isMIntegralCurveOn _) hr.1.symm⟩

end
end PhysHorizon.GlobalDynamics
