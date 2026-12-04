"""Concrete solutions and independently rejected mechanics candidates.

These probes exercise actual fields, trajectories, event sequences and
observations, in addition to checking the general library propositions.
"""
from physhorizon.lean_scalar import HEADER

H = HEADER + '''open Matrix
open PhysHorizon.Newton PhysHorizon.Canonical
set_option backward.isDefEq.respectTransparency false
'''
CHANNEL = H + 'open PhysHorizon.ViscousChannel PhysHorizon.Continuum\n'
ROTATING = H + 'open PhysHorizon.RotatingFluid PhysHorizon.Continuum\n'
COLLISIONS = H + '''open PhysHorizon.CollisionHistory
def masses : Vec 3 := ![1,1,1]
def start : Phase 3 := (![0,2,5],![2,0,0])
def afterFirst := collide masses (flight start 1) 0 1 1
def afterSecond := collide masses (flight afterFirst (3/2)) 1 2 1
'''
CONJUGATE = H + '''open PhysHorizon.IntegrableDynamics
open PhysHorizon.ConjugateDynamics
def actionEnergy : ActionEnergy 1 where
  value J := (J 0)^2/2
  frequency J := J
  derivative J := by
    have hd := ((ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt (x := J)).pow 2
    convert hd.mul_const (1/2:ℝ) using 1
    · funext x; simp; ring
    · apply ContinuousLinearMap.ext
      intro v
      simp [PhysHorizon.Analytical.potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
      ring
def generator := PhysHorizon.MechanicsInstances.cubicGenerator 2
def nonlinearMotion := PhysHorizon.ConjugateDynamics.flow actionEnergy generator ((![1],![3]):Phase 1)
'''
GLOBAL = H + '''open scoped Manifold
def translatingSystem : PhysHorizon.ManifoldDynamics.System (𝓘(ℝ, ℝ)) ℝ where
  field _ := (3:ℝ)
theorem translatingRegular :
    ContMDiff (𝓘(ℝ, ℝ)) (𝓘(ℝ, ℝ)).tangent 1
      (fun x => (⟨x,translatingSystem.field x⟩ : TangentBundle (𝓘(ℝ, ℝ)) ℝ)) := by
  apply contMDiff_vectorSpace_iff_contDiff.mpr
  exact contDiff_const
theorem translatingCurve (x : ℝ) : IsMIntegralCurve (fun t : ℝ => x+3*t) translatingSystem.field := by
  intro t
  change HasMFDerivAt (𝓘(ℝ, ℝ)) (𝓘(ℝ, ℝ)) (fun t : ℝ => x+3*t) t _
  have hd : HasDerivAt (fun t : ℝ => x+3*t) (3:ℝ) t := by
    simpa using ((hasDerivAt_id t).const_mul 3).const_add x
  have hm : HasMFDerivAt (𝓘(ℝ, ℝ)) (𝓘(ℝ, ℝ)) (fun t : ℝ => x+3*t) t
      (ContinuousLinearMap.smulRight (1 : ℝ →L[ℝ] ℝ) (3:ℝ)) := by
    rw [hasMFDerivAt_iff_hasFDerivAt]
    convert hd.hasFDerivAt using 1
    all_goals first | rfl | (ext u; simp; ring)
  apply hm.congr_mfderiv
  apply ContinuousLinearMap.ext
  intro u
  simp [translatingSystem,ContinuousLinearMap.smulRight_apply]
'''


def probes():
    from mechanics_completion_probes import S as strain_header
    return [
        ('uniform_lifespan_constructs_unique_global_manifold_motion', GLOBAL,
         '''∀ x : ℝ, ∃! q : ℝ → ℝ, q 0=x ∧ IsMIntegralCurve q translatingSystem.field''',
         '''by
  intro x
  apply PhysHorizon.GlobalDynamics.global_exists_unique translatingSystem translatingRegular 1 (by norm_num)
  intro y
  exact ⟨fun t => y+3*t,by norm_num,(translatingCurve y).isMIntegralCurveOn _⟩''', True),
        ('nonlinear_conjugate_constructs_global_motion', CONJUGATE,
         '''HamiltonOn (kickHamiltonian (hamiltonian actionEnergy) generator) nonlinearMotion Set.univ ∧
  (∀ t, nonlinearMotion.point t=(![1+t],![1+2*(1+t)^2])) ∧
  (kickHamiltonian (hamiltonian actionEnergy) generator).value (nonlinearMotion.point 3)=1/2''',
         '''by
  have hp (t : ℝ) : nonlinearMotion.point t=(![1+t],![1+2*(1+t)^2]) := by
    apply Prod.ext <;> ext i <;> fin_cases i <;>
      norm_num [nonlinearMotion,PhysHorizon.ConjugateDynamics.flow,mapCurve,
        PhysHorizon.IntegrableDynamics.flow,generatingKick,inverseGeneratingKick,
        actionEnergy,generator,PhysHorizon.MechanicsInstances.cubicGenerator] <;> ring
  refine ⟨actual_hamilton actionEnergy generator _,hp,?_⟩
  rw [hp]
  norm_num [kickHamiltonian,hamiltonian,actionEnergy,inverseGeneratingKick,
    generator,PhysHorizon.MechanicsInstances.cubicGenerator]''', True),
        ('nonlinear_conjugate_cannot_drop_transformed_momentum', CONJUGATE,
         'nonlinearMotion.point 1=(![2],![3])',
         '''by
  apply Prod.ext <;> ext i <;> fin_cases i <;>
    norm_num [nonlinearMotion,PhysHorizon.ConjugateDynamics.flow,mapCurve,
      PhysHorizon.IntegrableDynamics.flow,generatingKick,inverseGeneratingKick,
      actionEnergy,generator,PhysHorizon.MechanicsInstances.cubicGenerator]''', False),
        ('compatible_nonconstant_strain_constructs_displacement', strain_header+'''
open PhysHorizon.CompatibleStrain
''',
         '''∃ (u : Vec 2 → Vec 2) (J : Vec 2 → Matrix (Fin 2) (Fin 2) ℝ),
  (∀ x : Vec 2, HasFDerivAt u (J x).mulVecLin.toContinuousLinearMap x) ∧
  ∀ x i j, (J x i j+J x j i)/2=(ofDisplacement shearDisplacement).value x i j''',
         '''by
  obtain ⟨u,J,hd,he⟩ := displacement_exists (ofDisplacement shearDisplacement)
    Set.univ (convex_univ) isOpen_univ (displacement_compatible shearDisplacement Set.univ)
  exact ⟨u,J,fun x => hd x (Set.mem_univ x),fun x => he x (Set.mem_univ x)⟩''', True),
        ('straight_rolling_zero_yaw_has_actual_dynamics', H+'open PhysHorizon.RollingDisk\n',
         '''PhysHorizon.Nonholonomic.DalembertOn (lagrangian 5 7 11) (constraint 2)
  (straightMotion 2 3 0 1 4 0) (fun _ => 0) Set.univ ∧
  (straightMotion 2 3 0 1 4 0).position 2=![13,4,0,6]''',
         '''by
  refine ⟨straight_dalembert 5 7 11 2 3 0 1 4 0,?_⟩
  ext i; fin_cases i <;> norm_num [straightMotion,constantForce]''', True),
        ('viscous_channel_fields_walls_and_flux', CHANNEL,
         '''NavierStokes (PhysHorizon.FluidTransport.constantField 5)
  (flow 2 3 1 4 (-2)) (pressure 7 (-2)) 2 (fun _ => 0) Set.univ ∧
  profile 2 3 1 4 (-2) 0=1 ∧ profile 2 3 1 4 (-2) 3=4 ∧
  (∫ y in (0:ℝ)..3, profile 2 3 1 4 (-2) y)=39/4''',
         '''by
  refine ⟨actual_navier_stokes 5 2 3 1 4 (-2) 7 (by norm_num),?_,?_,?_⟩
  · norm_num [profile]
  · norm_num [profile]
  · rw [flux 2 3 1 4 (-2) (by norm_num)]; norm_num''', True),
        ('viscous_channel_pressure_sign_counterexample', CHANNEL,
         'profile 2 3 1 4 (-2) (3/2) ≠ profile 2 3 1 4 2 (3/2)',
         'by norm_num [Expected,profile]', True),
        ('viscous_channel_wrong_flux_rejected', CHANNEL,
         '(∫ y in (0:ℝ)..3, profile 2 3 1 4 (-2) y)=21/4',
         'by rw [flux 2 3 1 4 (-2) (by norm_num)]; norm_num', False),
        ('rotating_liquid_material_dynamic_and_vorticity', ROTATING,
         '''NavierStokes (PhysHorizon.FluidTransport.constantField 5) (flow 2)
  (pressure 5 2 10 150) 3 (fun _ => ![0,0,-50]) Set.univ ∧
  (level 2 10 3).value (0,![1,2,4])=0 ∧
  (pressure 5 2 10 150).value (0,![1,2,4])=0 ∧
  ((flow 2).field 1).grad (0,![1,2,4]) 0-
    ((flow 2).field 0).grad (0,![1,2,4]) 1=4''',
         '''by
  refine ⟨by convert navier_stokes 5 2 10 150 3 using 1 <;> norm_num,?_,?_,?_⟩
  · convert surface_height 2 10 3 1 2 (by norm_num) using 1 <;> norm_num
  · have hh := dynamic_surface 5 2 10 3 (by norm_num) (0,![1,2,4])
    norm_num at hh
    exact hh (by convert surface_height 2 10 3 1 2 (by norm_num) using 1 <;> norm_num)
  · convert vertical_vorticity 2 (0,![1,2,4]) using 1 <;> norm_num''', True),
        ('rotating_liquid_flat_surface_rejected', ROTATING,
         '(level 2 10 3).value (0,![1,2,3])=0',
         '''by norm_num [level,radialSquare,PhysHorizon.FluidTransport.addField,
  PhysHorizon.FluidTransport.scaleField,PhysHorizon.FluidTransport.constantField,
  ScalarField.mul,coord,PhysHorizon.MechanicsInstances.affineField,dotProduct,Fin.sum_univ_succ]''', False),
        ('three_particles_two_computed_collisions', COLLISIONS,
         '''Step masses start afterFirst ∧ Step masses afterFirst afterSecond ∧
  afterFirst=(![2,2,5],![0,2,0]) ∧
  afterSecond=(![2,5,5],![0,0,2]) ∧
  PhysHorizon.CollisionHistory.momentum masses afterSecond=2 ∧ energy masses afterSecond=2''',
         '''by
  have ha : afterFirst=(![2,2,5],![0,2,0]) := by
    apply Prod.ext <;> ext i <;> fin_cases i <;>
      norm_num [afterFirst,collide,flight,replacePair,start,masses,
        PhysHorizon.Impacts.outgoingA,PhysHorizon.Impacts.outgoingB]
  have hb : afterSecond=(![2,5,5],![0,0,2]) := by
    apply Prod.ext <;> ext i <;> fin_cases i <;>
      norm_num [afterSecond,ha,collide,flight,replacePair,masses,
        PhysHorizon.Impacts.outgoingA,PhysHorizon.Impacts.outgoingB]
  refine ⟨?_,?_,ha,hb,?_,?_⟩
  · apply Step.event start 1 1 0 1
    · apply safe_of_endpoints start 1 (by norm_num) <;>
        intro i j hij <;> fin_cases i <;> fin_cases j <;>
        norm_num [start,flight] at *
    · norm_num [Contact,start,flight]
    · norm_num
  · apply Step.event afterFirst (3/2) 1 1 2
    · apply safe_of_endpoints afterFirst (3/2) (by norm_num) <;>
        intro i j hij <;> fin_cases i <;> fin_cases j <;>
        norm_num [ha,flight] at *
    · norm_num [Contact,ha,flight]
    · norm_num
  · norm_num [hb,PhysHorizon.CollisionHistory.momentum,masses,Fin.sum_univ_succ]
  · norm_num [hb,energy,masses,Fin.sum_univ_succ]''', True),
        ('three_particles_hidden_earlier_collision_rejected', COLLISIONS,
         'SafeFlight start 2',
         '''by
  constructor
  · norm_num
  · intro t ht i j hij
    norm_num [start,flight] at *''', False),
        ('three_particles_earlier_collision_counterexample', COLLISIONS,
         '¬ SafeFlight start 2',
         '''by
  intro h
  have hh := h.2 (3/2) (by norm_num) 0 1 (by norm_num)
  norm_num [start,flight] at hh''', True),
        ('rolling_disk_nonzero_spin_actual_motion', H+'open PhysHorizon.RollingDisk\n',
         '''PhysHorizon.Nonholonomic.DalembertOn (lagrangian 5 7 11) (constraint 2)
  (motion 2 3 2 0 1 4 0) (reactions 5 2 3 2 0) Set.univ ∧
  (motion 2 3 2 0 1 4 0).position 0=![1,4,0,0] ∧
  (motion 2 3 2 0 1 4 0).velocity 0=![6,0,2,3] ∧
  (motion 2 3 2 0 1 4 0).acceleration 0=![0,12,0,0]''',
         '''by
  refine ⟨global_dalembert 5 7 11 2 3 2 0 1 4 0 (by norm_num),?_,?_,?_⟩
  all_goals ext i; fin_cases i <;> norm_num [motion]''', True),
        ('rolling_disk_omitted_reaction_rejected', H+'open PhysHorizon.RollingDisk\n',
         '(motion 2 3 2 0 1 4 0).acceleration 0=0',
         'by ext i; fin_cases i <;> norm_num [motion]', False),
        ('cartesian_kepler_three_conic_types', H+'''open PhysHorizon.KeplerInitial
open PhysHorizon.Frames PhysHorizon.Bodies PhysHorizon.Orbits
''',
         '''eccentricitySquare 1 ![1,0,0] ![0,1,0]=0 ∧
  eccentricitySquare 1 ![1,0,0] ![0,Real.sqrt 2,0]=1 ∧
  eccentricitySquare 1 ![1,0,0] ![0,2,0]=9''',
         '''by
  have hs : (Real.sqrt 2)^2=(2:ℝ) := Real.sq_sqrt (by norm_num)
  norm_num [Expected,eccentricitySquare,eccentricVector,squared,cross,radius,dotProduct,
    Fin.sum_univ_succ, pow_two] <;> nlinarith [hs]''', True),
        ('cartesian_kepler_wrong_circular_eccentricity', H+'''open PhysHorizon.KeplerInitial
open PhysHorizon.Frames PhysHorizon.Bodies PhysHorizon.Orbits
''', 'eccentricitySquare 1 ![1,0,0] ![0,1,0]=1',
         '''by norm_num [eccentricitySquare,eccentricVector,squared,cross,radius,dotProduct,
    Fin.sum_univ_succ]''', False),
        ('expanding_three_dimensional_body_preserves_physical_mass', H+'''open PhysHorizon.DilationTransport
open PhysHorizon.Continuum PhysHorizon.MaterialTransport MeasureTheory
''',
         '''Continuity (density 5 1) (velocityField 1) Set.univ ∧
  (∀ t X, pulledDensity (density 5 1) (body 1) t X=5) ∧
  ∀ t (D : Set (Vec 3)), MeasurableSet D →
    (∫ x in (body 1).point t '' D, (density 5 1).value (t,x))=∫ _ in D, (5:ℝ)''',
         '⟨continuity 5 1,pulled_density 5 1,physical_mass 5 1⟩', True),
        ('expanding_body_without_jacobian_changes_density', H+'''open PhysHorizon.DilationTransport
''', '(density 5 1).value (1,0) ≠ 5',
         '''by
  intro h
  have he : Real.exp (-3)=(1:ℝ) := by
    have hh : 5*Real.exp (-3)=(5:ℝ) := by simpa [density] using h
    linarith
  have hh := Real.exp_injective (he.trans Real.exp_zero.symm)
  norm_num at hh''', True),
        ('free_hj_complete_family_is_regular', H+'open PhysHorizon.HJComplete\n',
         '''(∀ a, PhysHorizon.HamiltonJacobi.HJ (PhysHorizon.MechanicsInstances.freeHamiltonian 3)
  ((freeFamily 3).principal a)) ∧
  ∀ a z, Function.Injective (mixed (freeFamily 3) a z).mulVec''',
         '⟨free_family_hj 3,free_family_regular 3⟩', True),
        ('free_hj_complete_integral_reconstructs_the_motion', H+'''open PhysHorizon.HJComplete
def hjPath : Motion 1 := constantForce 1 ![2] ![5/3] 0
''',
         '''HamiltonOn (PhysHorizon.MechanicsInstances.freeHamiltonian 3)
  (PhysHorizon.HamiltonJacobi.lift ((freeFamily 3).principal ![5]) hjPath) Set.univ ∧
  ∀ t, ((freeFamily 3).beta ![5] 0).value (t,hjPath.position t)=2''',
         '''by
  constructor
  · apply complete_integral_hamilton _ _ (free_family_hj 3) ![5] hjPath Set.univ
    · intro t _; exact free_family_regular 3 _ _
    · intro t _ j
      have he : (fun s => ((freeFamily 3).beta ![5] j).value (s,hjPath.position s))=
          fun _ => (2:ℝ) := by
        funext s
        simp [freeFamily,hjPath,constantForce,PhysHorizon.MechanicsInstances.affineField,
          dotProduct,Fin.sum_univ_succ]
        ring
      rw [he]; exact hasDerivAt_const t 2
  · intro t
    simp [freeFamily,hjPath,constantForce,PhysHorizon.MechanicsInstances.affineField,
      dotProduct,Fin.sum_univ_succ]
    ring''', True),
        ('finite_fourier_equation_keeps_small_divisors', H+'open PhysHorizon.InvariantTorus\n',
         '''∀ t, HasDerivAt
  (fun s => corrector 3 4 (![1,2]:Vec 2) ![2,3] (angle ![0,0] ![2,3] s))
  (mode 3 4 ![1,2] (angle ![0,0] ![2,3] t)) t ∧
  |corrector 3 4 (![1,2]:Vec 2) ![2,3] (angle ![0,0] ![2,3] t)|≤7/8''',
         '''by
  intro t
  constructor
  · exact mode_primitive 3 4 _ _ _ (by norm_num [dotProduct,Fin.sum_univ_succ]) t
  · convert corrector_bound 3 4 (![1,2]:Vec 2) ![2,3] _ using 1 <;>
      norm_num [dotProduct,Fin.sum_univ_succ]''', True),
        ('resonant_mode_has_a_proved_obstruction', H+'open PhysHorizon.InvariantTorus\n',
         '''¬ HasDerivAt (fun t : ℝ => corrector 3 0 (0:Vec 2) 0 (angle 0 0 t)) 3 0''',
         'resonance_obstruction 3 (by norm_num)', True),
        ('resonant_mode_cannot_use_nonresonant_solution', H+'open PhysHorizon.InvariantTorus\n',
         '''HasDerivAt (fun t : ℝ => corrector 3 0 (0:Vec 2) 0 (angle 0 0 t)) 3 0''',
         'mode_primitive 3 0 0 0 0 (by norm_num) 0', False),
        ('contact_lift_preserves_actual_one_form', H+'''open PhysHorizon.ContactGeometry
def generator := PhysHorizon.MechanicsInstances.cubicGenerator 2
''',
         '''liftKick generator (((![2],![3]),5):Space 1)=((![2],![11]),31/3) ∧
  ∀ z u : Space 1, alpha (liftKick generator z) (liftKickDifferential generator z u)=alpha z u''',
         '''by
  constructor
  · apply Prod.ext
    · apply Prod.ext <;> ext i <;> fin_cases i <;>
        norm_num [liftKick,generator,PhysHorizon.MechanicsInstances.cubicGenerator,
          generatingKick]
    · norm_num [liftKick,generator,PhysHorizon.MechanicsInstances.cubicGenerator]
  · exact strict_contact_lift generator''', True),
        ('contact_lift_cannot_omit_longitudinal_shift', H+'''open PhysHorizon.ContactGeometry
def generator := PhysHorizon.MechanicsInstances.cubicGenerator 2
''',
         '(liftKick generator (((![2],![3]),5):Space 1)).2=5',
         'by norm_num [liftKick,generator,PhysHorizon.MechanicsInstances.cubicGenerator]', False),
        ('logistic_arbitrarily_close_initial_data_separate', H+'open PhysHorizon.NonlinearOrbits\n',
         '''∃ (x : ℝ) (n : ℕ), 0≤x ∧ x≤1 ∧ |x|<(1/1000000) ∧
  |(PhysHorizon.Nonlinear.logistic 4)^[n] x-(PhysHorizon.Nonlinear.logistic 4)^[n] 0|=1''',
         'logistic_sensitivity_at_zero _ (by norm_num)', True),
        ('duffing_actual_nonlinear_separatrix', H+'open PhysHorizon.NonlinearOrbits\n',
         '''∀ t, (homoclinic 2 3).acceleration t 0=
  9*(homoclinic 2 3).position t 0-(9/2)*((homoclinic 2 3).position t 0)^3 ∧
  (pulseRate 2 3 t)^2/2-9*(pulse 2 3 t)^2/2+(9/8)*(pulse 2 3 t)^4=0''',
         '''by
  intro t
  constructor
  · convert homoclinic_duffing 2 3 (by norm_num) t using 1 <;> norm_num
  · convert homoclinic_zero_energy 2 3 (by norm_num) t using 1 <;> norm_num''', True),
        ('duffing_phase_returns_at_both_infinities', H+'''open PhysHorizon.NonlinearOrbits Filter
open scoped Topology
''',
         '''Tendsto (fun t => (pulse 2 3 t,pulseRate 2 3 t)) atTop (𝓝 (0,0)) ∧
  Tendsto (fun t => (pulse 2 3 t,pulseRate 2 3 t)) atBot (𝓝 (0,0))''',
         '''⟨(pulse_limit_forward 2 3 (by norm_num)).prodMk_nhds
    (rate_limit_forward 2 3 (by norm_num)),
  (pulse_limit_backward 2 3 (by norm_num)).prodMk_nhds
    (rate_limit_backward 2 3 (by norm_num))⟩''', True),
    ]
