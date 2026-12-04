"""Independent concrete dynamics, quantitative links, and rejected candidates.

The same full propositions run in the regression suite and archived experiments.
Example numbers belong to these problems; the reusable results are quantified.
"""

from physhorizon.lean_scalar import HEADER
from physhorizon.mechanics_dynamics_catalog import CATALOGS

H = HEADER + '''open Matrix
open PhysHorizon.Newton PhysHorizon.Canonical
'''

CONTROL_HEADER = HEADER + '''open PhysHorizon.Newton PhysHorizon.Continuum PhysHorizon.ContinuumIntegral
open MeasureTheory Filter
open scoped Topology Interval
def rho : ScalarField 1 := PhysHorizon.MechanicsInstances.affineField 5 (-1) ![1]
def vel : VectorField 1 := fun _ => PhysHorizon.MechanicsInstances.affineField 1 0 0
def regular (t : ℝ) : Domination rho 0 3 t where
  neighborhood := Set.univ
  at_time := Filter.univ_mem
  bound _ := 1
  measurable := by
    apply Eventually.of_forall
    intro s
    have hc : Continuous (fun x : ℝ => rho.value (s,![x])) := by
      simp [rho,PhysHorizon.MechanicsInstances.affineField,dotProduct,Fin.sum_univ_succ]
      fun_prop
    exact hc.aestronglyMeasurable
  initial_integrable := by
    apply Continuous.intervalIntegrable
    simp [rho,PhysHorizon.MechanicsInstances.affineField,dotProduct,Fin.sum_univ_succ]
    fun_prop
  derivative_measurable := by
    simp [rho,PhysHorizon.MechanicsInstances.affineField]
    exact aestronglyMeasurable_const
  derivative_bound := by
    apply Filter.Eventually.of_forall
    intro x hx s hs
    norm_num [rho,PhysHorizon.MechanicsInstances.affineField]
  bound_integrable := intervalIntegrable_const
'''


def probes():
    rows = [
        ("hamilton_flow_has_nonzero_momentum_and_preserves_volume", H,
         '''(PhysHorizon.HamiltonFlow.freeFlow 2).point 5
  ((![3]:Vec 1),(![4]:Vec 1))=((![13]:Vec 1),(![4]:Vec 1)) ∧
IsCanonical ((PhysHorizon.HamiltonFlow.freeFlow 2).point 5) ∧
(∀ D : Set (Phase 1), MeasurableSet D →
  ((MeasureTheory.volume : MeasureTheory.Measure (Vec 1)).prod MeasureTheory.volume)
    ((PhysHorizon.HamiltonFlow.freeFlow 2).point 5 '' D)=
  ((MeasureTheory.volume : MeasureTheory.Measure (Vec 1)).prod MeasureTheory.volume) D)''',
         '''by
  refine ⟨?_,?_,PhysHorizon.HamiltonFlow.free_flow_volume 2 5⟩
  · apply Prod.ext <;> ext i <;> fin_cases i <;>
      norm_num [PhysHorizon.HamiltonFlow.freeFlow]
  · exact PhysHorizon.HamiltonFlow.flow_canonical
      (PhysHorizon.HamiltonFlow.freeHamiltonian 2) _
      (PhysHorizon.HamiltonFlow.free_flow_solves 2)
      (PhysHorizon.HamiltonFlow.free_flow_initial 2) 5
''', True),
        ("zxz_velocity_convention_and_chart_poles", H,
         '''PhysHorizon.EulerAngles.bodyOmega (Real.pi/2) 0 2 3 4=(![3,2,4]:Vec 3) ∧
(PhysHorizon.EulerAngles.angleJacobian 0 0).det=0 ∧
(PhysHorizon.EulerAngles.angleJacobian (Real.pi/2) 0).det ≠ 0''',
         '''by
  refine ⟨?_,?_,?_⟩
  · ext i; fin_cases i <;> norm_num [PhysHorizon.EulerAngles.bodyOmega]
  · simp [PhysHorizon.EulerAngles.chart_determinant]
  · simp [PhysHorizon.EulerAngles.chart_determinant]
''', True),
        ("euler_angles_are_not_a_global_regular_chart", H,
         '''∀ theta phi : ℝ, (PhysHorizon.EulerAngles.angleJacobian theta phi).det ≠ 0''',
         '''by
  intro theta phi
  rw [PhysHorizon.EulerAngles.chart_determinant]
  simp
''', False),
        ("wrong_zxz_angular_velocity_sign", H,
         '''PhysHorizon.EulerAngles.bodyOmega (Real.pi/2) 0 2 3 4=(![3,-2,4]:Vec 3)''',
         '''by ext i; fin_cases i <;> norm_num [PhysHorizon.EulerAngles.bodyOmega]''', False),
        ("heavy_top_horizontal_precession_solves_actual_el", H,
         '''PhysHorizon.Lagrangian.EulerLagrangeOn (PhysHorizon.HeavyTop.jet 2 1 6)
  (PhysHorizon.HeavyTop.precession (Real.pi/2) 2 3) Set.univ ∧
(∀ t : ℝ,
  PhysHorizon.HeavyTop.kinetic 2 1
    (PhysHorizon.Lagrangian.state (PhysHorizon.HeavyTop.precession (Real.pi/2) 2 3) t)=17/2)''',
         '''by
  constructor
  · rw [PhysHorizon.HeavyTop.precession_law]
    norm_num
  · intro t
    norm_num [PhysHorizon.HeavyTop.kinetic,PhysHorizon.HeavyTop.axial,
      PhysHorizon.Lagrangian.state,PhysHorizon.HeavyTop.precession,constantForce]
''', True),
        ("heavy_top_wrong_gravity_sign_is_not_an_el_solution", H,
         '''¬ PhysHorizon.Lagrangian.EulerLagrangeOn (PhysHorizon.HeavyTop.jet 2 1 (-6))
  (PhysHorizon.HeavyTop.precession (Real.pi/2) 2 3) Set.univ''',
         '''by unfold Expected; rw [PhysHorizon.HeavyTop.precession_law]; norm_num''', True),
        ("heavy_top_cannot_ignore_precession_balance", H,
         '''PhysHorizon.Lagrangian.EulerLagrangeOn (PhysHorizon.HeavyTop.jet 2 1 6)
  (PhysHorizon.HeavyTop.precession (Real.pi/2) 2 2) Set.univ''',
         '''by unfold Expected; rw [PhysHorizon.HeavyTop.precession_law]; norm_num''', False),
        ("continuity_integrates_to_nonzero_boundary_mass_flux", CONTROL_HEADER,
         '''(∀ t : ℝ, HasDerivAt (mass rho 0 3) (-3) t) ∧
(∀ t ∈ Set.Icc (0:ℝ) 1, ∀ x ∈ Set.Icc (0:ℝ) 3, 0<rho.value (t,![x]))''',
         '''by
  constructor
  · intro t
    convert control_interval_balance rho vel 0 3 t (regular t) ?_ ?_ using 1
    · norm_num [massFlux,ScalarField.mul,rho,vel,PhysHorizon.MechanicsInstances.affineField,dotProduct,Fin.sum_univ_succ]
    · simp [massFlux,ScalarField.mul,rho,vel,PhysHorizon.MechanicsInstances.affineField]
      fun_prop
    · intro x hx
      norm_num [massFlux,ScalarField.mul,rho,vel,PhysHorizon.MechanicsInstances.affineField,divergence,Fin.sum_univ_succ]
  · intro t ht x hx
    norm_num [rho,PhysHorizon.MechanicsInstances.affineField,dotProduct,Fin.sum_univ_succ]
    linarith [ht.2,hx.1]
''', True),
        ("unequal_boundary_flux_cannot_imply_mass_conservation", CONTROL_HEADER,
         '''HasDerivAt (mass rho 0 3) 0 0''',
         '''by
  convert control_interval_balance rho vel 0 3 0 (regular 0) ?_ ?_ using 1
  · norm_num [massFlux,ScalarField.mul,rho,vel,PhysHorizon.MechanicsInstances.affineField,dotProduct,Fin.sum_univ_succ]
  · simp [massFlux,ScalarField.mul,rho,vel,PhysHorizon.MechanicsInstances.affineField]
    fun_prop
  · intro x hx
    norm_num [massFlux,ScalarField.mul,rho,vel,PhysHorizon.MechanicsInstances.affineField,divergence,Fin.sum_univ_succ]
''', False),
        ("elastic_standing_wave_checks_pde_boundary_and_initial_data", H,
         '''PhysHorizon.ContinuumIntegral.WaveLaw 2 8
  (PhysHorizon.ContinuumIntegral.standingWave 3 1 2) ∧
(∀ t, (PhysHorizon.ContinuumIntegral.standingWave 3 1 2).value t 0=0 ∧
  (PhysHorizon.ContinuumIntegral.standingWave 3 1 2).value t Real.pi=0) ∧
(∀ x, (PhysHorizon.ContinuumIntegral.standingWave 3 1 2).value 0 x=3*Real.sin x ∧
  (PhysHorizon.ContinuumIntegral.standingWave 3 1 2).dt 0 x=0)''',
         '''by
  refine ⟨PhysHorizon.ContinuumIntegral.standing_wave_law 2 8 3 1 2 (by norm_num),
    PhysHorizon.ContinuumIntegral.fixed_end_boundary 3 1 2 Real.pi (by ring),?_⟩
  intro x
  norm_num [PhysHorizon.ContinuumIntegral.standingWave]
''', True),
        ("wrong_wave_dispersion_has_actual_residual", H,
         '''¬ PhysHorizon.ContinuumIntegral.WaveLaw 2 8
  (PhysHorizon.ContinuumIntegral.standingWave 3 1 1)''',
         '''by
  intro law
  have h := law 0 (Real.pi/2)
  norm_num [PhysHorizon.ContinuumIntegral.standingWave] at h
''', True),
        ("wrong_fixed_endpoint_does_not_vanish", H,
         '''(PhysHorizon.ContinuumIntegral.standingWave 3 1 2).value 0 (Real.pi/2)=0''',
         '''by norm_num [Expected,PhysHorizon.ContinuumIntegral.standingWave]''', False),
        ("dynamic_micro_macro_link_derives_uniform_position_bound", H,
         '''(∀ j, PhysHorizon.Mechanics.Hooke 1
    (((![2+1/10,2-1/10]:Vec 2) j)^2)
    (PhysHorizon.MomentDynamics.particles 3 2 (1/10) j)) ∧
(PhysHorizon.MomentDynamics.center 3 2 (1/10)).position 0=
  (PhysHorizon.MomentDynamics.macroMotion 3 2).position 0 ∧
(∀ t ∈ Set.Icc (0:ℝ) 4,
  |(PhysHorizon.MomentDynamics.center 3 2 (1/10)).position t 0-
    (PhysHorizon.MomentDynamics.macroMotion 3 2).position t 0|≤6/25)''',
         '''by
  refine ⟨?_,(PhysHorizon.MomentDynamics.initial_alignment 3 2 (1/10)).1,?_⟩
  · simpa using PhysHorizon.MomentDynamics.microscopic_laws 1 3 2 (1/10)
  · intro t ht
    convert PhysHorizon.MomentDynamics.horizon_interval 3 2 (1/10) 4 (by norm_num) t ht using 1 <;> norm_num
''', True),
        ("retaining_hidden_separation_closes_the_dynamics", H,
         '''∀ t : ℝ,
  (PhysHorizon.MomentDynamics.center 3 2 (1/10)).acceleration t 0=
    -(401/100)*(PhysHorizon.MomentDynamics.center 3 2 (1/10)).position t 0-
      (2/5)*PhysHorizon.MomentDynamics.hidden 3 2 (1/10) t ∧
  (PhysHorizon.MomentDynamics.separation 3 2 (1/10)).acceleration t 0=
    -(401/100)*PhysHorizon.MomentDynamics.hidden 3 2 (1/10) t-
      (2/5)*(PhysHorizon.MomentDynamics.center 3 2 (1/10)).position t 0''',
         '''by
  intro t
  constructor
  · convert PhysHorizon.MomentDynamics.extended_closure 3 2 (1/10) t using 1 <;> norm_num
  · convert PhysHorizon.MomentDynamics.hidden_dynamics 3 2 (1/10) t using 1 <;> norm_num
''', True),
        ("micro_macro_link_recovers_exact_limit", H,
         '''∀ t : ℝ,
  (PhysHorizon.MomentDynamics.center 3 2 0).position t=
    (PhysHorizon.MomentDynamics.macroMotion 3 2).position t ∧
  PhysHorizon.CoarseGraining.variance (PhysHorizon.CoarseGraining.equalPair 1 (by norm_num))
    (fun j => (PhysHorizon.MomentDynamics.particles 3 2 0 j).position t 0)=0''',
         '''PhysHorizon.MomentDynamics.exact_limit 3 2''', True),
        ("same_retained_initial_state_does_not_fix_macro_acceleration", H,
         '''(PhysHorizon.MomentDynamics.center 1 1 0).position 0=
  (PhysHorizon.MomentDynamics.center 1 1 1).position 0 ∧
(PhysHorizon.MomentDynamics.center 1 1 0).velocity 0=
  (PhysHorizon.MomentDynamics.center 1 1 1).velocity 0 ∧
(PhysHorizon.MomentDynamics.center 1 1 0).acceleration 0 ≠
  (PhysHorizon.MomentDynamics.center 1 1 1).acceleration 0''',
         '''PhysHorizon.MomentDynamics.unresolved_frequency_changes_acceleration''', True),
        ("discarded_frequency_is_not_an_exact_macro_solution", H,
         '''(PhysHorizon.MomentDynamics.center 1 1 1).acceleration 0=
  (PhysHorizon.MomentDynamics.macroMotion 1 1).acceleration 0''',
         '''by
  norm_num [Expected,PhysHorizon.MomentDynamics.center,PhysHorizon.MomentDynamics.particles,
    PhysHorizon.MomentDynamics.macroMotion,PhysHorizon.Bodies.MassDistribution.motion,
    PhysHorizon.Bodies.MassDistribution.center,PhysHorizon.CoarseGraining.equalPair,
    PhysHorizon.Mechanics.harmonic,Fin.sum_univ_succ]
''', False),
        ("averaging_solution_and_uniform_bound_have_real_derivatives", H,
         '''(∀ t : ℝ, HasDerivAt (PhysHorizon.Perturbation.oscillatorySolution 2 3 (1/100) 5)
  ((1/100)*(2+3*Real.sin t)) t) ∧
(∀ t : ℝ, |PhysHorizon.Perturbation.oscillatorySolution 2 3 (1/100) 5 t-
  (5+(1/100)*2*t)|≤3/50)''',
         '''by
  constructor
  · intro t
    simpa [PhysHorizon.Perturbation.sinusoidalData] using
      PhysHorizon.Perturbation.sinusoidal_solution 2 3 (1/100) 5 t
  · intro t
    convert PhysHorizon.Perturbation.sinusoidal_averaging_bound 2 3 (1/100) 5 t using 1 <;> norm_num
''', True),
        ("oscillatory_corrector_cannot_be_erased", H,
         '''PhysHorizon.Perturbation.oscillatorySolution 2 3 (1/100) 5 Real.pi=
  5+(1/100)*2*Real.pi''',
         '''by norm_num [Expected,PhysHorizon.Perturbation.oscillatorySolution]''', False),
        ("resonance_secular_trajectory_satisfies_forcing_and_zero_initial_state", H,
         '''SecondLaw 2 (PhysHorizon.Resonance.secular (1/4) 3)
  (fun t _ => -18*(PhysHorizon.Resonance.secular (1/4) 3).position t 0+3*Real.cos (3*t)) ∧
(PhysHorizon.Resonance.secular (1/4) 3).position 0=0 ∧
(PhysHorizon.Resonance.secular (1/4) 3).velocity 0=0''',
         '''by
  refine ⟨?_,PhysHorizon.Resonance.resonant_initial (1/4) 3⟩
  convert PhysHorizon.Resonance.resonant_law 2 3 3 (by norm_num) (by norm_num) using 1 <;> norm_num
''', True),
        ("nonresonant_formula_fails_at_a_zero_frequency_gap", H,
         '''¬ PhysHorizon.Resonance.Forced 1 1 1 (PhysHorizon.Resonance.nonresonant 1 1 1)''',
         '''by
  intro law
  have h := law 0
  norm_num [PhysHorizon.Resonance.nonresonant,PhysHorizon.Oscillations.superposition,
    PhysHorizon.Mechanics.harmonic,Fin.sum_univ_succ] at h
''', True),
        ("pitchfork_has_three_actual_equilibria_and_changed_rates", H,
         '''(∀ x : ℝ, PhysHorizon.Bifurcation.pitchfork 4 x=0 ↔ x=0 ∨ x=2 ∨ x= -2) ∧
HasDerivAt (PhysHorizon.Bifurcation.pitchfork 4) 4 0 ∧
HasDerivAt (PhysHorizon.Bifurcation.pitchfork 4) (-8) 2 ∧
HasDerivAt (PhysHorizon.Bifurcation.pitchfork 4) (-8) (-2)''',
         '''by
  have hs : Real.sqrt (4:ℝ)=2 := by rw [Real.sqrt_eq_iff_eq_sq] <;> norm_num
  refine ⟨?_,?_,?_,?_⟩
  · simpa [hs] using PhysHorizon.Bifurcation.positive_equilibria 4 (by norm_num)
  · convert PhysHorizon.Bifurcation.field_derivative 4 0 using 1 <;> norm_num
  · convert PhysHorizon.Bifurcation.field_derivative 4 2 using 1 <;> norm_num
  · convert PhysHorizon.Bifurcation.field_derivative 4 (-2) using 1 <;> norm_num
''', True),
        ("pitchfork_nonzero_equilibria_cannot_be_removed", H,
         '''∀ x : ℝ, PhysHorizon.Bifurcation.pitchfork 4 x=0 ↔ x=0''',
         '''by intro x; exact PhysHorizon.Bifurcation.nonpositive_unique 4 (by norm_num) x''', False),
    ]
    # Each mutation preserves the original conclusion and removes a necessary
    # hypothesis. Reusing the original proof must leave an unsolved obligation.
    missing = [
        ("hamilton_flow", "flow_canonical", "PhysHorizon.HamiltonFlow.Solves H.toObservable F →\n    "),
        ("hamilton_flow", "flow_canonical", "(∀ (z : PhysHorizon.Canonical.Phase n), F.point 0 z = z) → "),
        ("heavy_top", "reduced_energy", "Real.sin (z.2.1 1) ≠ 0 →\n          "),
        ("continuum_integral", "standing_wave_law", "rho * w ^ 2 = stiffness * k ^ 2 →\n    "),
        ("resonance", "nonresonant_law", "w ^ 2 - nu ^ 2 ≠ 0 → "),
        ("bifurcation", "nonpositive_unique", "∀ mu ≤ 0, "),
    ]
    for catalog, name, premise in missing:
        statement, proof = CATALOGS["mechanics." + catalog][0][name]
        assert premise in statement, (name, premise)
        replacement = "∀ (mu : ℝ), " if name == "nonpositive_unique" else ""
        rows.append(("missing_" + catalog + "_" + name + "_" + str(len(rows)), H,
                     statement.replace(premise, replacement, 1), proof, False))
    return rows
