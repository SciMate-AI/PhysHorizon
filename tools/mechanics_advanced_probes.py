"""Real dynamics and explicit incorrect approximations for advanced mechanics."""
from physhorizon.lean_scalar import HEADER
H=HEADER+'''open Matrix
open PhysHorizon.Newton PhysHorizon.Bodies PhysHorizon.CoarseGraining
open PhysHorizon.KeplerTime PhysHorizon.TimeCoordinates PhysHorizon.Impacts
open PhysHorizon.ActionAngle PhysHorizon.PhaseGeometry PhysHorizon.Canonical
'''
def probes():
 return [
  ('kepler_ellipse_has_real_motion_and_area',H+'''def ellipse : PhysHorizon.KeplerTime.Ellipse := ⟨2,1/2,1,by norm_num,by norm_num,by norm_num,by norm_num⟩
''','''PhysHorizon.Orbits.KeplerOn (PhysHorizon.KeplerTime.mu ellipse) (PhysHorizon.KeplerTime.motion ellipse) Set.univ ∧
(∀ t, (PhysHorizon.KeplerTime.motion ellipse).position (t+PhysHorizon.KeplerTime.period ellipse)=
  (PhysHorizon.KeplerTime.motion ellipse).position t) ∧
(∀ t u, |u-PhysHorizon.KeplerTime.eccentricAnomaly ellipse t|≤
  2*|PhysHorizon.KeplerTime.mean ellipse u-t|)''', '''by
  refine ⟨kepler_law ellipse,fun t => (orbital_return ellipse t).1,?_⟩
  intro t u
  convert inverse_residual ellipse t u using 1 <;> simp [ellipse] <;> ring
''',True),
 ('nonlinear_time_coordinates_have_mixed_acceleration',H+'''def line : Motion 1 := constantForce 1 ![0] ![1] ![0]
''','''(PhysHorizon.TimeCoordinates.motion (nonlinear 1) line).position 2 0=10 ∧
(PhysHorizon.TimeCoordinates.motion (nonlinear 1) line).velocity 2 0=13 ∧
(PhysHorizon.TimeCoordinates.motion (nonlinear 1) line).acceleration 2 0=12''','''by
  have h := nonlinear_kinematics 1 line 2
  have hpos : (PhysHorizon.TimeCoordinates.motion (nonlinear 1) line).position 2 0=10 := by
    norm_num [PhysHorizon.TimeCoordinates.motion,PhysHorizon.Coordinates.Map.motion,nonlinear,clockLift,line,constantForce]
  refine ⟨hpos,?_,?_⟩
  · convert h.1 using 1 <;> norm_num [line,constantForce]
  · convert h.2 using 1 <;> norm_num [line,constantForce]
''',True),
 ('omitted_time_hessian_is_rejected',H+'''def line : Motion 1 := constantForce 1 ![0] ![1] ![0]
''','''(PhysHorizon.TimeCoordinates.motion (nonlinear 1) line).acceleration 2 0=0''','''by
  have h := (nonlinear_kinematics 1 line 2).2
  norm_num [line,constantForce] at h
  exact h''',False),
 ('unequal_mass_elastic_and_inelastic_collision',H,'''outgoingA 1 3 2 0 1= -1 ∧ outgoingB 1 3 2 0 1=1 ∧
outgoingA 1 3 2 0 (1/2)= -1/4 ∧ outgoingB 1 3 2 0 (1/2)=3/4 ∧
(1:ℝ)*2^2/2-(1*(outgoingA 1 3 2 0 (1/2))^2/2+3*(outgoingB 1 3 2 0 (1/2))^2/2)=9/8''',
 '''by norm_num [Expected,outgoingA,outgoingB]''',True),
 ('superelastic_collision_is_not_passive',H,'''¬ ((1:ℝ)*(outgoingA 1 3 2 0 2)^2/2+3*(outgoingB 1 3 2 0 2)^2/2≤1*2^2/2)''',
 '''by norm_num [Expected,outgoingA,outgoingB]''',True),
 ('missing_restitution_range_is_rejected',H,'''(1:ℝ)*(outgoingA 1 3 2 0 2)^2/2+3*(outgoingB 1 3 2 0 2)^2/2≤1*2^2/2''',
 '''by norm_num [Expected,outgoingA,outgoingB]''',False),
 ('harmonic_action_is_real_contour_integral',H,'''(PhysHorizon.ActionAngle.oscillator 2 2).value (chart 2 ((![0]:Vec 1),(![3]:Vec 1)))=6 ∧
(∫ theta in (0:ℝ)..2*Real.pi,
  (chart 2 (![theta],![3])).2 0*(Real.sqrt (2*3)/2*Real.cos theta))=6*Real.pi ∧
HamiltonOn (PhysHorizon.ActionAngle.oscillator 2 2) (PhysHorizon.ActionAngle.path 2 2 3 0) Set.univ''',
 '''by
  refine ⟨?_,?_,path_hamilton 2 2 3 0 (by norm_num) (by norm_num)⟩
  · convert energy_action 2 2 (by norm_num) (by norm_num) ((![0]:Vec 1),(![3]:Vec 1)) (by norm_num) using 1 <;> norm_num [show Real.sqrt (4:ℝ)=2 by rw [Real.sqrt_eq_iff_eq_sq] <;> norm_num]
  · convert contour_action 2 3 (by norm_num) (by norm_num) using 1 <;> ring
''',True),
 ('prediction_bands_certify_paradigm_conflict',H,'''(¬∃ observed : ℝ, |(1:ℝ)-observed|≤1/10 ∧ |(2:ℝ)-observed|≤1/10) ∧
(∃ observed : ℝ, |(1:ℝ)-observed|≤1 ∧ |(2:ℝ)-observed|≤1)''',
 '''by
  constructor
  · exact incompatible_predictions 1 2 (1/10) (1/10) (by norm_num)
  · exact ⟨3/2,by norm_num,by norm_num⟩''',True),
 ('overlapping_bands_are_not_a_conflict',H,'''¬∃ observed : ℝ, |(1:ℝ)-observed|≤1 ∧ |(2:ℝ)-observed|≤1''',
 '''by exact incompatible_predictions 1 2 1 1 (by norm_num)''',False),
 ('all_time_micro_law_refutes_uncorrected_macro_law',H,'''(∀ j, SecondLaw 1 (equilibriumCloud j)
  (fun t _ => ((equilibriumCloud j).position t 0)^2-1)) ∧
(∀ t, ((equalPair 1 (by norm_num)).motion equilibriumCloud).position t 0=0 ∧
  variance (equalPair 1 (by norm_num)) (fun j => (equilibriumCloud j).position t 0)=1) ∧
¬SecondLaw 2 ((equalPair 1 (by norm_num)).motion equilibriumCloud)
  (fun t _ => 2*((((equalPair 1 (by norm_num)).motion equilibriumCloud).position t 0)^2-1))''',
 '''by
  refine ⟨equilibrium_cloud_laws.1,?_,equilibrium_cloud_laws.2⟩
  intro t
  norm_num [MassDistribution.motion,MassDistribution.center,equalPair,equilibriumCloud,
    constantForce,variance,average,Fin.sum_univ_succ]
''',True),
 ('coupled_particles_have_exact_center_oscillator',H+'''def pair : Motion 2 :=
  PhysHorizon.MechanicsInstances.pairMotion 1 2 3 4 5 6
def mass : MassDistribution 1 2 := equalPair 1 (by norm_num)
def center : Motion 1 := mass.motion (coordinateParticle pair)
''','''SecondLaw 2 center (fun t _ => -2*center.position t 0) ∧
(∀ t, center.position t 0=3*Real.cos t+4*Real.sin t)''',
 '''by
  constructor
  · simpa [center,mass] using coupled_center_exact 1 1 (3/2) (by norm_num) pair
      (PhysHorizon.MechanicsInstances.pair_dynamics 1 1 (3/2) 1 2 3 4 5 6
        (by norm_num) (by norm_num))
  · intro t
    simp [center,mass,pair,MassDistribution.motion,MassDistribution.center,equalPair,
      coordinateParticle,PhysHorizon.MechanicsInstances.pairMotion,
      PhysHorizon.Oscillations.superposition,PhysHorizon.Oscillations.mode,
      Fin.sum_univ_succ]
    <;> ring
''',True),
 ('separated_predictions_cannot_both_have_95_percent_coverage',H,
 '''∀ (Ω : Type) [MeasurableSpace Ω] (mu : MeasureTheory.Measure Ω)
  [MeasureTheory.IsProbabilityMeasure mu] (observed : Ω → ℝ),
  ¬∃ A B : Set Ω, MeasurableSet A ∧ MeasurableSet B ∧
    (∀ w, w∉A → |(1:ℝ)-observed w|≤1/10) ∧
    (∀ w, w∉B → |(2:ℝ)-observed w|≤1/10) ∧
    mu.real A≤1/20 ∧ mu.real B≤1/20''',
 '''by
  intro O _ mu _ observed
  rintro ⟨A,B,ma,mb,hp,hq,pa,pb⟩
  have h := incompatible_coverage mu observed 1 2 (1/10) (1/10) (1/20) (1/20)
    A B ma mb hp hq pa pb (by norm_num)
  norm_num at h
''',True),
 ]
