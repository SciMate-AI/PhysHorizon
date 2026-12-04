"""Fixed real-kernel experiments for finite symmetry and canonical transport.

These are explicit mathematical instances, not input-supplied proof programs.
The experiment runner and regression suite both audit their full propositions.
"""

from physhorizon.lean_scalar import HEADER


CANONICAL_HEADER = HEADER + '''open Matrix
open PhysHorizon.Newton PhysHorizon.Canonical PhysHorizon.MechanicsInstances
def S : Generator 1 := cubicGenerator 3
def H : Observable 1 := freeHamiltonian 1
def K : Observable 1 := kickHamiltonian H S
def line : Motion 1 := constantForce 1 ![1] ![2] ![0]
def path : Curve 1 where
  point t := (line.position t,line.velocity t)
  tangent t := (line.velocity t,line.acceleration t)
  derivative t := (hasDerivAt_pi.mpr (line.position_derivative t)).prodMk
    (hasDerivAt_pi.mpr (line.velocity_derivative t))
def moved : Curve 1 := mapCurve (generatingKick S)
  (fun z => (generating_kick_canonical S z).1) path
theorem path_law : HamiltonOn H path Set.univ := by
  intro t _
  apply Prod.ext <;> ext i <;> fin_cases i <;>
    simp [H,freeHamiltonian,path,line,constantForce]
'''

BOOST_HEADER = HEADER + '''open Matrix
open PhysHorizon.Newton PhysHorizon.Coordinates PhysHorizon.Lagrangian
def drift : Motion 1 := constantForce 2 ![3] ![4] ![0]
'''

RIGID_HEADER = HEADER + '''open Matrix
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies PhysHorizon.RigidDynamics
def reflectX : Mat 3 := Matrix.diagonal ![-1,1,1]
def quarterTurn : Mat 3 := !![0,-1,0;1,0,0;0,0,1]
def skewInertia : Mat 3 := !![3,-1,0;-1,3,0;0,0,5]
'''


def _core_probes():
    """Return (name, header, proposition, proof, should_prove) records."""
    return [
        ("cubic_kick_transports_actual_hamilton_motion", CANONICAL_HEADER,
         '''HamiltonOn K moved Set.univ ∧
(∀ z : Phase 1, K.value z=(z.2 0-3*(z.1 0)^2)^2/2 ∧
  K.dq z 0= -6*z.1 0*(z.2 0-3*(z.1 0)^2) ∧
  K.dp z 0=z.2 0-3*(z.1 0)^2) ∧
(∀ t, (moved.point t).1 0=1+2*t ∧
  (moved.point t).2 0=2+3*(1+2*t)^2 ∧ K.value (moved.point t)=2)''',
         '''by
  refine ⟨(kick_hamilton_equivalence H S path Set.univ).2 path_law,?_,?_⟩
  · intro z
    constructor
    · norm_num [K,H,S,kickHamiltonian,inverseGeneratingKick,freeHamiltonian,cubicGenerator]
    · constructor
      · simp only [K,H,S,kickHamiltonian,inverseGeneratingKick,freeHamiltonian,cubicGenerator,
          Pi.sub_apply,mulVec,dotProduct,Fin.sum_univ_succ]
        simp <;> ring_nf <;> simp
      · norm_num [K,H,S,kickHamiltonian,inverseGeneratingKick,freeHamiltonian,cubicGenerator]
  · intro t
    refine ⟨?_,?_,?_⟩
    · simp [moved,mapCurve,path,line,constantForce,generatingKick]
    · simp [moved,mapCurve,path,line,constantForce,generatingKick,S,cubicGenerator]
    · change (kickHamiltonian H S).value (generatingKick S (path.point t))=2
      rw [kick_hamiltonian_value]
      norm_num [H,freeHamiltonian,path,line,constantForce]
''', True),
        ("cubic_kick_keeps_poisson_brackets", CANONICAL_HEADER,
         '''(∀ z : Phase 1, bracket (kickHamiltonian (positionObservable 0) S)
  (kickHamiltonian (momentumObservable 0) S) (generatingKick S z)=1) ∧
IsCanonical (inverseGeneratingKick S)''',
         '''by
  constructor
  · intro z
    rw [← kick_poisson_covariance,canonical_position_momentum]
    rfl
  · exact inverse_generating_kick_canonical S
''', True),
        ("wrong_transformed_hamiltonian_loses_hessian_term", CANONICAL_HEADER,
         'K.dq ((![2]:Vec 1),(![13]:Vec 1)) 0=0',
         '''by norm_num [Expected,K,H,S,kickHamiltonian,inverseGeneratingKick,
  freeHamiltonian,cubicGenerator,mulVec,dotProduct,Fin.sum_univ_succ]''', False),
        ("hessian_term_has_explicit_nonzero_witness", CANONICAL_HEADER,
         'K.dq ((![2]:Vec 1),(![13]:Vec 1)) 0= -12 ∧ K.dp ((![2]:Vec 1),(![13]:Vec 1)) 0=1',
         '''by norm_num [Expected,K,H,S,kickHamiltonian,inverseGeneratingKick,
  freeHamiltonian,cubicGenerator,mulVec,dotProduct,Fin.sum_univ_succ]''', True),
        ("kick_cannot_reuse_untransformed_hamiltonian", CANONICAL_HEADER,
         '¬ HamiltonOn H moved Set.univ',
         '''by
  intro law
  have he := congrFun (congrArg Prod.fst (law 0 (Set.mem_univ 0))) 0
  have hd := generating_kick_derivative S (path.point 0)
  rw [show moved.tangent 0=fderiv ℝ (generatingKick S) (path.point 0) (path.tangent 0) from rfl,
    hd.fderiv] at he
  norm_num [H,freeHamiltonian,moved,mapCurve,path,line,constantForce,
    S,cubicGenerator,generatingKick,kickDifferential,
    PhysHorizon.Analytical.potentialDifferential,dotProductBilin] at he
''', True),
        ("false_hamiltonian_transport_is_rejected", CANONICAL_HEADER,
         'HamiltonOn H moved Set.univ',
         'by exact (kick_hamilton_equivalence H S path Set.univ).2 path_law', False),
        ("boost_requires_actual_gauge_and_conserves_charge", BOOST_HEADER,
         '''(freeJet 1 2).value ((boostVariation drift (![5]:Vec 1)).transformed 1 0)*
  (boostVariation drift (![5]:Vec 1)).clockRate 1 0=
    (freeJet 1 2).value (state drift 0)+65 ∧
(∀ t, noetherCharge (freeJet 1 2) drift (fun s => s • (![5]:Vec 1))
  (fun _ => 0) (fun s => ((2:ℝ) • drift.position s) ⬝ᵥ(![5]:Vec 1)) t= -30) ∧
(∀ a b, ∀ t ∈ Set.Icc a b,
  ((2:ℝ) • drift.velocity t) ⬝ᵥ(t • (![5]:Vec 1))-
    ((2:ℝ) • drift.position t) ⬝ᵥ(![5]:Vec 1)=
  ((2:ℝ) • drift.velocity a) ⬝ᵥ(a • (![5]:Vec 1))-
    ((2:ℝ) • drift.position a) ⬝ᵥ(![5]:Vec 1))''',
         '''by
  refine ⟨?_,?_,?_⟩
  · convert free_finite_boost 2 drift (![5]:Vec 1) 1 0 using 1
    norm_num [boostGauge,drift,constantForce,dotProduct,Fin.sum_univ_succ]
  · intro t
    simp [noetherCharge,freeJet,naturalJet,p,state,drift,constantForce,
      dotProduct,Fin.sum_univ_succ]
    ring
  · intro a b
    apply boost_noether_conservation
    rw [freeJet,natural_euler_lagrange]
    intro t ht i
    simp [drift,constantForce]
''', True),
        ("false_boost_strict_invariance_is_rejected", BOOST_HEADER,
         '''(freeJet 1 2).value ((boostVariation drift (![5]:Vec 1)).transformed 1 0)=
  (freeJet 1 2).value (state drift 0)''',
         '''by norm_num [Expected,freeJet,naturalJet,PhysHorizon.Analytical.naturalL,
  boostVariation,FiniteVariation.transformed,state,drift,constantForce,Fin.sum_univ_succ]''', False),
        ("boost_boundary_is_a_real_total_derivative", BOOST_HEADER,
         '''(∀ e t : ℝ, HasDerivAt (boostBoundary 2 drift (![5]:Vec 1) e)
  (boostGauge 2 drift (![5]:Vec 1) e t) t) ∧
(freeJet 1 2).value ((boostVariation drift (![5]:Vec 1)).transformed 1 0) ≠
  (freeJet 1 2).value (state drift 0)''',
         '''by
  constructor
  · exact boost_boundary_derivative 2 drift (![5]:Vec 1)
  · norm_num [freeJet,naturalJet,PhysHorizon.Analytical.naturalL,
      boostVariation,FiniteVariation.transformed,state,drift,constantForce,Fin.sum_univ_succ]
''', True),
        ("symmetric_inertia_constructs_proper_principal_frame", RIGID_HEADER,
         '''∃ (Q : Mat 3) (mu : Vec 3), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧
Q.det=1 ∧ skewInertia*Q=Q*Matrix.diagonal mu ∧
(∀ (w : Spin) (torque : ℝ → Vec 3),
  EulerLaw skewInertia (rotateSpin Q w) (fun t => Q*ᵥtorque t) ↔
  EulerLaw (Matrix.diagonal mu) w torque)''',
         '''by
  apply principal_euler_equivalence
  ext i j
  fin_cases i <;> fin_cases j <;> norm_num [skewInertia]
''', True),
        ("proper_rotation_transports_euler_law", RIGID_HEADER,
         '''∀ (w : Spin) (torque : ℝ → Vec 3),
  EulerLaw (Matrix.diagonal ![2,3,4]) (rotateSpin quarterTurn w)
    (fun t => quarterTurn*ᵥtorque t) ↔
  EulerLaw (Matrix.diagonal ![3,2,4]) w torque''',
         '''by
  apply euler_rotation_equivalence
  all_goals
    first
    | (ext i j; fin_cases i <;> fin_cases j <;>
        norm_num [quarterTurn,Matrix.mul_apply,Fin.sum_univ_succ])
    | norm_num [quarterTurn,Matrix.det_fin_three]
''', True),
        ("reflection_reverses_cross_product_orientation", RIGID_HEADER,
         '''reflectX.transpose*reflectX=1 ∧ reflectX.det= -1 ∧
cross (reflectX*ᵥ(![0,1,0]:Vec 3)) (reflectX*ᵥ(![0,0,1]:Vec 3)) ≠
  reflectX*ᵥcross (![0,1,0]:Vec 3) (![0,0,1]:Vec 3)''',
         '''by
  refine ⟨?_,?_,?_⟩
  · ext i j
    fin_cases i <;> fin_cases j <;>
      norm_num [reflectX,Matrix.mul_apply,Fin.sum_univ_succ]
  · norm_num [reflectX,Matrix.det_diagonal,Fin.prod_univ_succ]
  · intro h
    have he := congrFun h 0
    norm_num [reflectX,cross,mulVec,dotProduct,Fin.sum_univ_succ] at he
''', True),
        ("orthogonality_alone_cannot_preserve_cross_product", RIGID_HEADER,
         '''cross (reflectX*ᵥ(![0,1,0]:Vec 3)) (reflectX*ᵥ(![0,0,1]:Vec 3))=
  reflectX*ᵥcross (![0,1,0]:Vec 3) (![0,0,1]:Vec 3)''',
         '''by norm_num [Expected,reflectX,cross,mulVec,dotProduct,Fin.sum_univ_succ]''', False),
    ]


def probes():
    from mechanics_advanced_probes import probes as advanced_probes
    from mechanics_dynamics_probes import probes as dynamics_probes
    from mechanics_completion_probes import probes as completion_probes
    from mechanics_transport_probes import probes as transport_probes
    from mechanics_analysis_probes import probes as analysis_probes
    return _core_probes()+advanced_probes()+dynamics_probes()+completion_probes()+transport_probes()+analysis_probes()
