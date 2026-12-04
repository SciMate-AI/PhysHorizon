"""Actual asymptotic statements and independently rejected wrong candidates."""
from physhorizon.lean_scalar import HEADER

H = HEADER + "open Matrix Filter\nopen scoped Topology\n"
SCATTER = H + """open PhysHorizon.Newton PhysHorizon.Orbits
open PhysHorizon.HyperbolicKepler PhysHorizon.HyperbolicScattering
def orbit : PhysHorizon.HyperbolicKepler.Data where
  a := 2
  e := 5/4
  n := 3
  a_pos := by norm_num
  e_gt_one := by norm_num
  n_pos := by norm_num
"""


def probes():
    return [
        ("physical_kepler_asymptotic_velocities", SCATTER,
         "Tendsto (velocity orbit) atBot (nhds (![24/5,18/5,0]:Vec 3)) ∧ Tendsto (velocity orbit) atTop (nhds (![-24/5,18/5,0]:Vec 3))",
         """by
  have hs : Real.sqrt (9/16:ℝ)=3/4 := (Real.sqrt_eq_iff_mul_self_eq (by norm_num) (by norm_num)).mpr (by norm_num)
  have hm : minor orbit=3/2 := by norm_num [minor,orbit,hs]
  constructor
  · convert velocity_backward orbit using 1
    norm_num [incoming,minor,orbit,hs]
  · convert velocity_forward orbit using 1
    norm_num [outgoing,minor,orbit,hs]""", True),
        ("actual_scattering_angle_not_an_input", SCATTER,
         "Real.sin (deflection orbit/2)=4/5 ∧ radius (hvec (motion orbit) 7)/speed orbit=3/2 ∧ mu orbit/(speed orbit)^2=2",
         """by
  have hs : Real.sqrt (9/16:ℝ)=3/4 := (Real.sqrt_eq_iff_mul_self_eq (by norm_num) (by norm_num)).mpr (by norm_num)
  have hm : minor orbit=3/2 := by norm_num [minor,orbit,hs]
  refine ⟨?_,?_,?_⟩
  · simpa [orbit] using (half_angle orbit).1
  · rw [physical_impact,hm]
  · exact kepler_scattering_scale orbit""", True),
        ("wrong_outgoing_velocity_rejected", SCATTER,
         "Tendsto (velocity orbit) atTop (nhds (![24/5,18/5,0]:Vec 3))",
         "by convert velocity_forward orbit using 1 <;> norm_num [outgoing,orbit]", False),
        ("wrong_deflection_half_sine_rejected", SCATTER,
         "Real.sin (deflection orbit/2)=3/5",
         "by simpa [orbit] using (half_angle orbit).1", False),
        ("korn_three_dimensional_actual_gradients", H+"open PhysHorizon.Korn\n",
         "∀ u : Displacement 3, 2*strainEnergy u=gradientEnergy u+divergenceEnergy u ∧ 7*gradientEnergy u≤elasticEnergy 7 11 u",
         "by intro u; exact ⟨korn_identity u,lame_coercivity 7 11 (by norm_num) (by norm_num) u⟩", True),
        ("negative_lame_moduli_cannot_use_coercivity", H+"open PhysHorizon.Korn\n",
         "∀ u : Displacement 3, 7*gradientEnergy u≤elasticEnergy (-7) (-11) u",
         "by intro u; exact lame_coercivity (-7) (-11) (by norm_num) (by norm_num) u", False),
        ("korn_l2_completion_preserves_identity", H+"open PhysHorizon.Korn\n",
         "∀ G : L2Matrix 3, AdmissibleGradient G → 2*l2StrainEnergy G=l2GradientEnergy G+l2DivergenceEnergy G ∧ 7*l2GradientEnergy G≤2*7*l2StrainEnergy G+11*l2DivergenceEnergy G",
         "by intro G h; exact ⟨korn_l2_identity G h,lame_l2_coercivity 7 11 (by norm_num) (by norm_num) G h⟩", True),
        ("arbitrary_matrix_not_automatically_displacement_gradient", H+"open PhysHorizon.Korn\n",
         "∀ G : L2Matrix 3, l2GradientEnergy G≤2*l2StrainEnergy G",
         "by intro G; exact korn_l2_inequality G", False),
    ]
