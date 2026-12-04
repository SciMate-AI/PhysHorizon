module

public import PhysHorizon.KeplerTime

/-! The ellipse period is the first positive return of the actual position.
This excludes smaller returns, including the circular limit e=0. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.OrbitPeriod
noncomputable section
open PhysHorizon.Newton PhysHorizon.KeplerTime

theorem anomaly_monotone (p : Ellipse) : StrictMono (eccentricAnomaly p) :=
  (meanIso p).symm.strictMono.comp (strictMono_id.const_mul p.n_pos)

theorem anomaly_before_return (p : Ellipse) (t : ℝ) (positive : 0<t) (before : t<period p) :
    0<eccentricAnomaly p t ∧ eccentricAnomaly p t<2*Real.pi := by
  have hz := (periapsis p).1
  have hp := anomaly_return p 0
  simp only [zero_add,hz] at hp
  exact ⟨by simpa only [hz] using anomaly_monotone p positive,
    by simpa only [hp] using anomaly_monotone p before⟩

theorem no_earlier_return (p : Ellipse) (t : ℝ) (positive : 0<t) (before : t<period p) :
    (motion p).position t≠(motion p).position 0 := by
  intro he
  have hx := congrFun he 0
  have hz := (periapsis p).1
  simp only [motion,position,Matrix.cons_val_zero,hz,Real.cos_zero] at hx
  have hc : Real.cos (eccentricAnomaly p t)=1 := by nlinarith [p.a_pos]
  obtain ⟨hl,hu⟩ := anomaly_before_return p t positive before
  have hn := (Real.cos_eq_one_iff_of_lt_of_lt (by linarith [Real.pi_pos]) hu).mp hc
  linarith

theorem minimal_period (p : Ellipse) :
    0<period p ∧ (motion p).position (period p)=(motion p).position 0 ∧
      ∀ t : ℝ, 0<t → (motion p).position t=(motion p).position 0 → period p≤t := by
  refine ⟨(third_law p).1,?_,fun t ht he => ?_⟩
  · simpa only [zero_add] using (orbital_return p 0).1
  · by_contra hn
    exact no_earlier_return p t ht (lt_of_not_ge hn) he

end
end PhysHorizon.OrbitPeriod
