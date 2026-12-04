"""Independent mechanics instances and rejected mathematical candidates.

Expected propositions are separate from candidate proofs. False candidates
must complete with a proof rejection, never merely a timeout or parser error.
"""
from physhorizon.lean_scalar import HEADER

H = HEADER + 'open Matrix\nopen PhysHorizon.Newton PhysHorizon.Canonical\n'
M = H + 'open scoped Manifold\ndef freeSystem : PhysHorizon.ManifoldDynamics.System (𝓘(ℝ, ℝ)) ℝ where\n  field _ := (3 : ℝ)\n'
P = H + 'def parabola : PhysHorizon.ParabolicKepler.Data :=\n  ⟨2,3,by norm_num,by norm_num⟩\n'
Y = H + 'def hyperbola : PhysHorizon.HyperbolicKepler.Data :=\n  ⟨2,2,1,by norm_num,by norm_num,by norm_num⟩\n'
E = H + 'def ellipse : PhysHorizon.KeplerTime.Ellipse :=\n  ⟨2,1/2,3,by norm_num,by norm_num,by norm_num,by norm_num⟩\n'
C = H + 'open PhysHorizon.Continuum PhysHorizon.ControlVolumes\ndef density : ScalarField 1 := PhysHorizon.MechanicsInstances.affineField 2 0 0\ndef primitive : Primitive density where\n  field := PhysHorizon.MechanicsInstances.affineField 0 0 ![2]\n  spatial t x := by norm_num [density,PhysHorizon.MechanicsInstances.affineField]\n  mixed t x := by simpa [density,PhysHorizon.MechanicsInstances.affineField] using hasDerivAt_const x (0:ℝ)\ndef flux : ScalarField 1 := PhysHorizon.MechanicsInstances.affineField 6 0 0\ndef left : Motion 1 := constantForce 1 ![0] ![0] 0\ndef right : Motion 1 := constantForce 1 ![1] ![1] 0\n'
B = H + '''open PhysHorizon.Continuum PhysHorizon.ControlVolumes MeasureTheory
def boxFlux : VectorField 2 := ![
  PhysHorizon.MechanicsInstances.affineField 0 0 (![1,0]:Vec 2),
  PhysHorizon.MechanicsInstances.affineField 0 0 (![0,1]:Vec 2)]
'''
S = H + '''open PhysHorizon.StrainCompatibility
set_option backward.isDefEq.respectTransparency false
def shearDisplacement : Displacement 2 where
  map := PhysHorizon.Coordinates.shear 3
  third _ _ _ _ _ := 0
  derivative x a i j := by
    fin_cases a <;>
      convert hasFDerivAt_const (c := (PhysHorizon.Coordinates.shear 3).hessian x _ i j)
        (x := x) using 1 <;>
      first | rfl | (apply ContinuousLinearMap.ext; intro v; simp [PhysHorizon.Analytical.potentialDifferential])
  last_symmetric _ _ _ _ _ := rfl
  first_symmetric _ _ _ _ _ := rfl
'''
G = H + '''set_option backward.isDefEq.respectTransparency false
def bilinearGenerating : SecondOrder 1 where
  value z := z.1 0*z.2 0
  dq z := fun _ => z.2 0
  dp z := fun _ => z.1 0
  derivative z := by
    have hq := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_fst
    have hp := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_snd
    convert hq.mul hp using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      simp [differential_apply,Fin.sum_univ_succ,dotProduct]
      ring
  qq _ := 0
  qp _ := 1
  pp _ := 0
  q_derivative z i := by
    convert (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_snd using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      simp [differential_apply,Fin.sum_univ_succ,dotProduct]
  p_derivative z i := by
    convert (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_fst using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      simp [differential_apply,Fin.sum_univ_succ,dotProduct]
  qq_symmetric _ _ _ := rfl
  pp_symmetric _ _ _ := rfl
'''


def probes():
    return [
        ('manifold_constructs_a_nonstationary_local_motion', M,
         '''∃ q : ℝ → ℝ, q 0=0 ∧ freeSystem.SolvesAt q 0''',
         '''PhysHorizon.ManifoldDynamics.local_motion freeSystem 0 0 (by
  apply contMDiffAt_vectorSpace_iff_contDiffAt.mpr
  exact contDiffAt_const)''', True),
        ('hamiltonian_local_existence_has_actual_nonzero_initial_state', H,
         '''∃ (q : ℝ → Phase 1) (eps : ℝ), 0<eps ∧ q 0=((![1]:Vec 1),(![2]:Vec 1)) ∧
∀ t∈Set.Ioo (-eps) eps,
  HasDerivAt q (hamiltonianVector (PhysHorizon.HamiltonFlow.freeHamiltonian 2).toObservable (q t)) t''',
         '''by
  unfold Expected
  simpa only [zero_sub,zero_add] using
    PhysHorizon.HamiltonExistence.local_solution (PhysHorizon.HamiltonFlow.freeHamiltonian 2).toObservable
    ((![1]:Vec 1),(![2]:Vec 1)) 0 (by
      change ContDiffAt ℝ 1 (fun z : Phase 1 =>
        ((fun _ : Fin 1 => z.2 0 / 2), (0 : Vec 1))) _
      fun_prop)''', True),
        ('rank_condition_cannot_be_deleted_for_zero_constraint', H,
         '''¬ Function.Injective (fun v : Vec 1 => Matrix.vecMul v (0 : Matrix (Fin 1) (Fin 2) ℝ))''',
         '''by
  intro h
  have he := h (show Matrix.vecMul (0 : Vec 1) (0 : Matrix (Fin 1) (Fin 2) ℝ)=
    Matrix.vecMul (1 : Vec 1) (0 : Matrix (Fin 1) (Fin 2) ℝ) by simp)
  have hi := congrFun he 0
  norm_num at hi''', True),
        ('singular_gram_cannot_be_an_inverse', H,
         '''((0 : Matrix (Fin 1) (Fin 2) ℝ)*(0 : Matrix (Fin 1) (Fin 2) ℝ).transpose)*
PhysHorizon.ConstraintDomain.gramInverse (0 : Matrix (Fin 1) (Fin 2) ℝ)=1''',
         '''by simp [Expected,PhysHorizon.ConstraintDomain.gramInverse]''', False),
        ('floquet_scalar_has_a_periodic_factor_and_secular_exponent', H,
         '''∀ t : ℝ,
(PhysHorizon.SpectralFloquet.scalarPeriodic 2 3).point t=
  !![Real.exp (3*Real.sin t)]*!![Real.exp (2*t)] ∧
Real.exp (3*Real.sin (t+2*Real.pi))=Real.exp (3*Real.sin t)''',
         '''PhysHorizon.SpectralFloquet.scalar_floquet 2 3''', True),
        ('periodic_coefficients_do_not_make_the_solution_periodic', H,
         '''(PhysHorizon.SpectralFloquet.scalarPeriodic 1 2).point (2*Real.pi)≠
(PhysHorizon.SpectralFloquet.scalarPeriodic 1 2).point 0''',
         '''by
  unfold Expected
  intro he
  have h := congrFun (congrFun he 0) 0
  change Real.exp (1*(2*Real.pi)+2*Real.sin (2*Real.pi))=
    Real.exp (1*0+2*Real.sin 0) at h
  norm_num only [Real.sin_two_pi,Real.sin_zero,mul_zero,add_zero,mul_one,
    one_mul,Real.exp_zero] at h
  have hp : 1<Real.exp (2*Real.pi) := Real.one_lt_exp_iff.mpr (by positivity)
  linarith''', True),
        ('heavy_top_cubic_contains_the_actual_conserved_quantities', H,
         '''PhysHorizon.TopQuadrature.polynomial 2 1 6 4 3 (17/2) 0=0 ∧
(∀ t : ℝ, PhysHorizon.TopQuadrature.height (PhysHorizon.HeavyTop.precession (Real.pi/2) 2 3) t=0)''',
         '''by
  unfold Expected
  constructor
  · norm_num [PhysHorizon.TopQuadrature.polynomial]
  · intro t
    norm_num [PhysHorizon.TopQuadrature.height,PhysHorizon.HeavyTop.precession,constantForce]''', True),
        ('nutation_turning_point_is_not_a_regular_positive_branch', H,
         '''0<PhysHorizon.TopQuadrature.polynomial 2 1 6 4 3 (17/2) 0''',
         '''by norm_num [Expected,PhysHorizon.TopQuadrature.polynomial]''', False),
        ('full_nonlinear_middle_axis_escape_for_physical_inertia', H,
         '''∃ distance : ℝ, 0<distance ∧ ∀ eps : ℝ, 0<eps →
∃ (w : PhysHorizon.RigidDynamics.Spin) (T : ℝ), 0<T ∧
PhysHorizon.RigidDynamics.EulerLaw (Matrix.diagonal (![2,3,4]:Vec 3)) w (fun _ => 0) ∧
(∀ i, |w.omega 0 i-PhysHorizon.NonlinearEscape.equilibrium i|<eps) ∧
|w.omega T 0|=distance''',
         '''PhysHorizon.NonlinearEscape.ordered_middle_axis_unstable 2 3 4
  (by norm_num) (by norm_num) (by norm_num)''', True),
        ('ellipse_first_return_is_the_minimum_positive_return', E,
         '''0<PhysHorizon.KeplerTime.period ellipse ∧
(PhysHorizon.KeplerTime.motion ellipse).position (PhysHorizon.KeplerTime.period ellipse)=
  (PhysHorizon.KeplerTime.motion ellipse).position 0 ∧
∀ t : ℝ, 0<t → (PhysHorizon.KeplerTime.motion ellipse).position t=
  (PhysHorizon.KeplerTime.motion ellipse).position 0 → PhysHorizon.KeplerTime.period ellipse≤t''',
         '''PhysHorizon.OrbitPeriod.minimal_period ellipse''', True),
        ('parabola_has_a_global_collision_free_zero_energy_motion', P,
         '''PhysHorizon.Orbits.KeplerOn 144 (PhysHorizon.ParabolicKepler.motion parabola) Set.univ ∧
(∀ t : ℝ, PhysHorizon.Orbits.specificEnergy 144 (PhysHorizon.ParabolicKepler.motion parabola) t=0)''',
         '''by
  unfold Expected
  constructor
  · convert PhysHorizon.ParabolicKepler.parabolic_law parabola using 1 <;>
      norm_num [PhysHorizon.ParabolicKepler.mu,parabola]
  · convert PhysHorizon.ParabolicKepler.zero_energy parabola using 1 <;>
      norm_num [PhysHorizon.ParabolicKepler.mu,parabola]''', True),
        ('hyperbola_has_a_global_positive_energy_motion', Y,
         '''PhysHorizon.Orbits.KeplerOn 8 (PhysHorizon.HyperbolicKepler.motion hyperbola) Set.univ ∧
(∀ t : ℝ, PhysHorizon.Orbits.specificEnergy 8 (PhysHorizon.HyperbolicKepler.motion hyperbola) t=2)''',
         '''by
  unfold Expected
  constructor
  · convert PhysHorizon.HyperbolicKepler.hyperbolic_law hyperbola using 1 <;>
      norm_num [PhysHorizon.HyperbolicKepler.mu,hyperbola]
  · intro t
    convert PhysHorizon.HyperbolicKepler.positive_energy hyperbola t using 1 <;>
      norm_num [PhysHorizon.HyperbolicKepler.mu,hyperbola]''', True),
        ('hyperbola_cannot_be_certified_with_zero_specific_energy', Y,
         '''∀ t : ℝ, PhysHorizon.Orbits.specificEnergy 8 (PhysHorizon.HyperbolicKepler.motion hyperbola) t=0''',
         '''by
  unfold Expected
  intro t
  convert PhysHorizon.HyperbolicKepler.positive_energy hyperbola t using 1 <;>
    norm_num [PhysHorizon.HyperbolicKepler.mu,hyperbola]''', False),
        ('hopf_actual_periodic_motion_and_radius', H,
         '''(∀ t : ℝ, HasDerivAt (PhysHorizon.NonlinearStability.orbit 2 3 0)
  (PhysHorizon.NonlinearStability.hopf 4 3 (PhysHorizon.NonlinearStability.orbit 2 3 0 t)) t) ∧
(∀ t : ℝ, PhysHorizon.NonlinearStability.radiusSquared (PhysHorizon.NonlinearStability.orbit 2 3 0 t)=4) ∧
(∀ t : ℝ, PhysHorizon.NonlinearStability.orbit 2 3 0 (t+2*Real.pi/3)=
  PhysHorizon.NonlinearStability.orbit 2 3 0 t)''',
         '''by
  unfold Expected
  refine ⟨?_,?_,PhysHorizon.NonlinearStability.orbit_period 2 3 0 (by norm_num)⟩
  · convert PhysHorizon.NonlinearStability.hopf_periodic_solution 2 3 0 using 1 <;> norm_num
  · convert PhysHorizon.NonlinearStability.orbit_radius 2 3 0 using 1 <;> norm_num''', True),
        ('growing_boundary_adds_mass_despite_equal_laboratory_flux', C,
         '''∀ t : ℝ, HasDerivAt (fun s => PhysHorizon.ContinuumIntegral.mass density
  (left.position s 0) (right.position s 0) s) 2 t''',
         '''by
  intro t
  convert reynolds_balance density primitive (fun t => by
    simp [density,PhysHorizon.MechanicsInstances.affineField]; fun_prop)
    flux left right t (fun x => by
      norm_num [density,flux,PhysHorizon.MechanicsInstances.affineField]) using 1
  norm_num [density,flux,left,right,constantForce,PhysHorizon.MechanicsInstances.affineField]''', True),
        ('moving_control_volume_cannot_drop_boundary_velocity', C,
         '''HasDerivAt (fun s => PhysHorizon.ContinuumIntegral.mass density
  (left.position s 0) (right.position s 0) s) 0 0''',
         '''by
  unfold Expected
  convert reynolds_balance density primitive (fun t => by
    simp [density,PhysHorizon.MechanicsInstances.affineField]; fun_prop)
    flux left right 0 (fun x => by
      norm_num [density,flux,PhysHorizon.MechanicsInstances.affineField]) using 1
  norm_num [density,flux,left,right,constantForce,PhysHorizon.MechanicsInstances.affineField]''', False),
        ('elastic_rod_checks_endpoints_and_stress_derivative', H,
         '''PhysHorizon.ElasticBoundary.rod 2 4 3 0=0 ∧
PhysHorizon.ElasticBoundary.rod 2 4 3 3=0 ∧
(∀ x : ℝ, HasDerivAt (fun y => 2*PhysHorizon.ElasticBoundary.rodSlope 2 4 3 y) (-4) x) ∧
PhysHorizon.ElasticBoundary.rod 2 4 3 (3/2)=9/4''',
         '''by
  refine ⟨?_,?_,PhysHorizon.ElasticBoundary.rod_strong_equation 2 4 3 (by norm_num),?_⟩ <;>
    norm_num [PhysHorizon.ElasticBoundary.rod]''', True),
        ('wrong_elastic_endpoint_is_not_zero', H,
         '''PhysHorizon.ElasticBoundary.rod 2 4 3 2=0''',
         '''by norm_num [Expected,PhysHorizon.ElasticBoundary.rod]''', False),
        ('memory_elimination_applies_to_actual_particle_projection', H,
         '''∀ t : ℝ,
(PhysHorizon.MomentDynamics.center 3 2 1).acceleration t 0=
  -5*(PhysHorizon.MomentDynamics.center 3 2 1).position t 0-
  4*PhysHorizon.MemoryLink.freeHidden (Real.sqrt 5) (PhysHorizon.MomentDynamics.separation 3 2 1) t+
  16*PhysHorizon.MemoryLink.convolution (Real.sqrt 5) (PhysHorizon.MomentDynamics.center 3 2 1) t''',
         '''by
  unfold Expected
  convert PhysHorizon.MemoryLink.particle_projection_memory 3 2 1 (by norm_num) using 1 <;> norm_num''', True),
        ('cubic_force_requires_skewness_beyond_equal_variance', H,
         '''PhysHorizon.CoarseGraining.average PhysHorizon.MemoryLink.equalTriple
    (fun j => ((![1,1,-2]:Vec 3) j)^3)= -2 ∧
PhysHorizon.CoarseGraining.average PhysHorizon.MemoryLink.equalTriple
    (fun j => ((![-1,-1,2]:Vec 3) j)^3)=2 ∧
PhysHorizon.CoarseGraining.variance PhysHorizon.MemoryLink.equalTriple (![1,1,-2])=
PhysHorizon.CoarseGraining.variance PhysHorizon.MemoryLink.equalTriple (![-1,-1,2])''',
         '''by norm_num [Expected,PhysHorizon.CoarseGraining.average,PhysHorizon.CoarseGraining.variance,
  PhysHorizon.MemoryLink.equalTriple,Fin.sum_univ_succ]''', True),
        ('equal_mean_and_variance_do_not_close_a_cubic_force', H,
         '''PhysHorizon.CoarseGraining.average PhysHorizon.MemoryLink.equalTriple
    (fun j => ((![1,1,-2]:Vec 3) j)^3)=
PhysHorizon.CoarseGraining.average PhysHorizon.MemoryLink.equalTriple
    (fun j => ((![-1,-1,2]:Vec 3) j)^3)''',
         '''by norm_num [Expected,PhysHorizon.CoarseGraining.average,PhysHorizon.MemoryLink.equalTriple,Fin.sum_univ_succ]''', False),
        ('implicit_generating_function_constructs_a_local_canonical_map', G,
         '''∃ inverse : Phase 1 → Phase 1,
inverse (PhysHorizon.GeneratingImplicit.source bilinearGenerating 0)=0 ∧
(∀ᶠ x in nhds (0:Phase 1), inverse (PhysHorizon.GeneratingImplicit.source bilinearGenerating x)=x) ∧
(∀ᶠ x in nhds (PhysHorizon.GeneratingImplicit.source bilinearGenerating 0),
  PhysHorizon.GeneratingImplicit.source bilinearGenerating (inverse x)=x) ∧
DifferentiableAt ℝ (PhysHorizon.GeneratingImplicit.target bilinearGenerating ∘ inverse)
  (PhysHorizon.GeneratingImplicit.source bilinearGenerating 0) ∧
IsSymplectic (fderiv ℝ (PhysHorizon.GeneratingImplicit.target bilinearGenerating ∘ inverse)
  (PhysHorizon.GeneratingImplicit.source bilinearGenerating 0))''',
         '''by
  apply PhysHorizon.GeneratingImplicit.implicit_canonical_local
  · change ContDiffAt ℝ 1 (fun z : Phase 1 => (z.1, fun _ : Fin 1 => z.2 0)) _
    fun_prop
  · intro u v h
    ext i
    fin_cases i
    simpa [bilinearGenerating,Matrix.mulVec,dotProduct,Fin.sum_univ_succ] using congrFun h 0''', True),
        ('saint_venant_applies_to_an_actual_nonlinear_displacement', S,
         '''(∀ x : Vec 2, PhysHorizon.StrainCompatibility.strain shearDisplacement x 0 1=3*x 0) ∧
∀ (x : Vec 2) (i j k l : Fin 2),
PhysHorizon.StrainCompatibility.strainSecond shearDisplacement x i j k l+
PhysHorizon.StrainCompatibility.strainSecond shearDisplacement x k l i j-
PhysHorizon.StrainCompatibility.strainSecond shearDisplacement x i k j l-
PhysHorizon.StrainCompatibility.strainSecond shearDisplacement x j l i k=0''',
         '''by
  constructor
  · intro x
    dsimp [strain,shearDisplacement,PhysHorizon.Coordinates.shear]
    norm_num
    <;> ring
  · exact PhysHorizon.StrainCompatibility.saint_venant shearDisplacement''', True),
        ('box_divergence_checks_the_full_outward_flux', B,
         '''PhysHorizon.ControlVolumes.outwardFlux boxFlux (![0,0]:Vec 2) (![2,3]:Vec 2) 0=12''',
         '''by
  have hi : IntegrableOn (fun x : Vec 2 => divergence boxFlux (0,x))
      (Set.Icc (![0,0]:Vec 2) (![2,3]:Vec 2)) := by
    have hc : Continuous (fun x : Vec 2 => divergence boxFlux (0,x)) := by
      simp [divergence,boxFlux,PhysHorizon.MechanicsInstances.affineField,Fin.sum_univ_succ]
      fun_prop
    exact hc.continuousOn.integrableOn_Icc
  have he := box_divergence boxFlux (![0,0]) (![2,3])
    (by intro i; fin_cases i <;> norm_num) 0 hi
  unfold Expected
  rw [← he]
  norm_num [divergence,boxFlux,PhysHorizon.MechanicsInstances.affineField,
    Fin.sum_univ_succ,Fin.prod_univ_succ,MeasureTheory.integral_const,MeasureTheory.measureReal_def,Real.volume_Icc_pi,
    ENNReal.toReal_mul]''', True),
        ('outward_flux_cannot_be_replaced_by_zero', B,
         '''PhysHorizon.ControlVolumes.outwardFlux boxFlux (![0,0]:Vec 2) (![2,3]:Vec 2) 0=0''',
         '''by
  unfold Expected
  norm_num [outwardFlux,boxFlux,PhysHorizon.MechanicsInstances.affineField,
    Fin.sum_univ_succ,dotProduct,MeasureTheory.integral_const,MeasureTheory.measureReal_def,
    Real.volume_Icc_pi,Fin.succAbove]''', False),
    ]
