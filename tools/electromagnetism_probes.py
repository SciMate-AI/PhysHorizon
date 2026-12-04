"""Exact positive candidates, mathematical refutations, and invalid submissions.

These are developer-side Lean submissions, never arbitrary executable bundle
data. Candidate answers and laws are independently specified.
"""

HEADER = """import PhysHorizon
set_option autoImplicit false
set_option maxHeartbeats 2000000
noncomputable section
open Matrix PhysHorizon.Newton PhysHorizon.Electromagnetism
open PhysHorizon.ElectromagneticExamples
def medium : Medium := ⟨2, 1/2, by norm_num, by norm_num⟩
"""


def probes():
    cases = [
        ("nonzero_plane_wave", HEADER,
         "medium.MaxwellOn (planeWave 3 2 1) noSource Set.univ ∧ ((planeWave 3 2 1).electric 0).value (0,0)=3",
         "by exact ⟨plane_wave_maxwell medium 3 2 1 (by norm_num) (by norm_num [medium]) Set.univ, (plane_wave_origin 3 2 1).1⟩", True),
        ("induction_exact_difference", HEADER,
         "|((rampPotential (1/7)).field.electric 0).value (0,0)-((electrostaticField (rampPotential (1/7)).scalar).electric 0).value (0,0)|=1/7",
         "by simpa using (ramp_induction (1/7) (0,0)).2.2", True),
        ("electric_force_error_propagation", HEADER,
         "|(3:ℝ)*((rampPotential (1/7)).field.electric 0).value (0,0)-3*((electrostaticField (rampPotential (1/7)).scalar).electric 0).value (0,0)|=3/7",
         "by rw [electric_force_error]; norm_num [rampPotential, dt, partial_scale, directional_clock]", True),
        ("induction_cannot_be_omitted_exactly", HEADER,
         "((rampPotential 1).field.electric 0).value (0,0)≠((electrostaticField (rampPotential 1).scalar).electric 0).value (0,0)",
         "by rw [(ramp_induction 1 (0,0)).1, (ramp_induction 1 (0,0)).2.1]; norm_num", True),
        ("false_static_replacement", HEADER,
         "((rampPotential 1).field.electric 0).value (0,0)=((electrostaticField (rampPotential 1).scalar).electric 0).value (0,0)",
         "by rw [(ramp_induction 1 (0,0)).1, (ramp_induction 1 (0,0)).2.1]; norm_num", False),
        ("false_zero_wave_field", HEADER,
         "((planeWave 3 2 1).electric 0).value (0,0)=0",
         "by rw [(plane_wave_origin 3 2 1).1]; norm_num", False),
        ("wrong_wave_speed_rejected", HEADER,
         "medium.MaxwellOn (planeWave 3 2 2) noSource Set.univ",
         "by exact plane_wave_maxwell medium 3 2 2 (by norm_num) (by norm_num [medium]) Set.univ", False),
        ("exact_charge_plane", HEADER,
         "(chargedPlane medium 1 3).BoundaryOn (uniformField ![0,0,1] 0) (uniformField ![0,0,3] 0) (medium.excitation (uniformField ![0,0,1] 0)) (medium.excitation (uniformField ![0,0,3] 0)) Set.univ",
         "charged_plane_boundary medium 1 3 Set.univ", True),
        ("charged_newton_motion", HEADER,
         "lorentzLaw 2 3 (uniformField ![4,0,0] 0) (constantForce 2 0 0 ((3:ℝ) • ![4,0,0])) Set.univ ∧ (constantForce 2 0 0 ((3:ℝ) • ![4,0,0])).position 1=![3,0,0]",
         "by constructor; exact uniform_electric_particle 2 (by norm_num) 3 ![4,0,0] 0 0; ext i; fin_cases i <;> norm_num [constantForce]", True),
        ("static_preserves_original_laws", HEADER,
         "∀ (base : PhysHorizon.Modeling.Model Field ℝ) (response : Field → Excitation) (S : Source) (D : Set Event) (F : Field), (staticModel base response S D).realizes F → base.laws F",
         "fun base response S D F h => h.2.2.2.1", True),
        ("steady_preserves_original_laws", HEADER,
         "∀ (base : PhysHorizon.Modeling.Model Field ℝ) (response : Field → Excitation) (S : Source) (D : Set Event) (F : Field), (steadyModel base response S D).realizes F → base.laws F",
         "fun base response S D F h => h.2.2.2.1", True),
    ]
    return [(name, header, statement, "show " + statement + " from " + proof, positive)
            for name, header, statement, proof, positive in cases]
