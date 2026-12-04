"""Actual nonlinear coordinate and velocity-constraint proofs and counterexamples."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.canonical import digest
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import CATALOGS, build_catalog
sys.path.insert(0, str(ROOT / "tools"))
from mechanics_probes import probes
from physhorizon.mechanics_dynamics_catalog import CATALOGS as DYNAMICS_CATALOGS
from physhorizon.mechanics_completion_catalog import CATALOGS as COMPLETION_CATALOGS


class ActualCoordinateConstraintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = default_registry()
        cls.backend = cls.registry.checkers["lean4.installed_theory"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def assert_proved(self, header, statement, proof, name):
        binding = digest({"experiment":name})
        result = self.backend.check_source(audit(header, statement, proof, binding), binding)
        self.assertEqual(result.verdict, "pass", result.to_dict())
        self.assertTrue(result.details["audit"]["kernel_checked"])
        return binding

    def assert_rejected(self, header, statement, proof, name):
        binding = digest({"experiment":name})
        result = self.backend.check_source(audit(header, statement, proof, binding), binding)
        self.assertEqual(result.execution_state, "completed", result.to_dict())
        self.assertEqual(result.verdict, "inconclusive", result.to_dict())
        self.assertEqual(result.details.get("reason"), "lean_rejected_candidate", result.to_dict())

    def test_coordinate_and_nonholonomic_catalogs_have_actual_proofs_and_replay(self):
        for catalog in ("mechanics.coordinates", "mechanics.nonholonomic",
                        "mechanics.lagrangian", "mechanics.canonical", "mechanics.rigid_dynamics",
                        *DYNAMICS_CATALOGS, *COMPLETION_CATALOGS):
            with self.subTest(catalog=catalog):
                b = build_catalog(catalog)
                a = evaluate(b, self.registry)
                self.assertEqual(a["overall"]["verdict"], "pass", a)
                self.assertEqual(len(a["theorem_certificates"]), len(CATALOGS[catalog][0]))
                self.assertTrue(all(c["result"]["details"]["audit"]["kernel_checked"]
                                    for c in a["theorem_certificates"]))
                self.assertEqual(replay(b, a, self.registry)["verdict"], "pass")
                self.assertIsNone(a["acceptance"])

    def test_canonical_transport_and_boost_have_real_motion_and_counterexamples(self):
        for name, header, statement, proof, should_prove in probes():
            with self.subTest(experiment=name):
                check = self.assert_proved if should_prove else self.assert_rejected
                check(header, statement, proof, name)

    def test_nonlinear_coordinates_keep_hessian_and_metric_cross_terms(self):
        header = HEADER+'''open Matrix
open PhysHorizon.Newton PhysHorizon.Coordinates PhysHorizon.Lagrangian
def line : Motion 2 := constantForce 1 ![0,0] ![1,0] ![0,0]
def curved : Motion 2 := (shear (-1)).motion line
'''
        statement = '''EulerLagrangeOn ((shear 1).pullback (freeJet 2 1)) curved Set.univ ∧
(∀ t, curved.position t=![t,-t^2] ∧ curved.velocity t=![1,-2*t] ∧
  curved.acceleration t=![0,-2]) ∧
(∀ t, ((shear 1).motion curved).acceleration t=0) ∧
(shear 1).kineticMetric 3 (![2,7]:Vec 2)=!![51,12;12,3] ∧
((shear 1).kineticMetric 3 (![2,7]:Vec 2)).PosDef'''
        proof = '''by
  have hc (t : ℝ) : curved.position t=![t,-t^2] ∧
      curved.velocity t=![1,-2*t] ∧ curved.acceleration t=![0,-2] := by
    constructor
    · ext i; fin_cases i <;> simp [curved,line,Map.motion,shear,constantForce] <;> ring
    · constructor <;> ext i <;> fin_cases i <;>
        simp [curved,line,Map.motion,shear,constantForce,mulVec,dotProduct,Fin.sum_univ_succ] <;> ring
  refine ⟨?_,hc,?_,?_,?_⟩
  · rw [shear_free_euler_lagrange 1 1 (by norm_num)]
    intro t _
    simp [(hc t).2.1,(hc t).2.2]
  · intro t
    rw [shear_acceleration]
    ext i
    fin_cases i <;> simp [(hc t).2.1,(hc t).2.2]
  · norm_num [shear_kinetic_metric]
  · exact kinetic_metric_positive _ 3 (by norm_num) _ (shear_rank _ _).1
'''
        self.assert_proved(header, statement, proof, "nonlinear_free_coordinate_motion")
        self.assert_rejected(header, 'curved.acceleration 0=0',
            'by norm_num [curved,line,Map.motion,shear,constantForce,mulVec,dotProduct,Fin.sum_univ_succ]',
            "omitted_hessian_is_false")
        self.assert_proved(header, 'curved.acceleration 0 ≠ 0',
            '''by
  intro h
  have he := congrFun h 1
  norm_num [curved,line,Map.motion,shear,constantForce,mulVec,dotProduct,Fin.sum_univ_succ] at he''',
            "hessian_counterexample")
        self.assert_rejected(header,
            '(shear 1).kineticMetric 3 (![2,7]:Vec 2)=!![51,0;0,3]',
            'by norm_num [shear_kinetic_metric]', "omitted_metric_cross_terms")

    def test_differentiating_actual_nonholonomic_motion_constructs_multiplier(self):
        header = HEADER+'''open Matrix
open PhysHorizon.Newton PhysHorizon.Nonholonomic
def A : Matrix (Fin 1) (Fin 3) ℝ := ![![-2,0,1]]
def Ginv : Matrix (Fin 1) (Fin 1) ℝ := !![1/5]
def force : Vec 3 := ![2,0,0]
def rhs : Vec 1 := ![1]
'''
        statement = '''multiplier A Ginv 1 force rhs=(![1]:Vec 1) ∧
constrainedAcceleration A Ginv 1 force rhs=(![0,0,1]:Vec 3) ∧
A*ᵥconstrainedAcceleration A Ginv 1 force rhs=rhs ∧
contactMotion.velocity 2=(![1,1,2]:Vec 3) ∧
contactMotion.acceleration 2=constrainedAcceleration A Ginv 1 force rhs ∧
(∀ t, PhysHorizon.Lagrangian.energy (contactJet 1) contactMotion t=1) ∧
¬ PhysHorizon.Lagrangian.EulerLagrangeOn (contactJet 1) contactMotion Set.univ'''
        proof = '''by
  have hAT : A.transpose=!![-2;0;1] := by
    ext i j; fin_cases i <;> fin_cases j <;> rfl
  have hg : A*A.transpose=!![5] := by
    rw [hAT]
    ext i j; fin_cases i; fin_cases j
    change (∑ k : Fin 3, A 0 k*(!![-2;0;1]:Matrix (Fin 3) (Fin 1) ℝ) k 0)=5
    norm_num [A,Fin.sum_univ_succ]
  have hl : multiplier A Ginv 1 force rhs=(![1]:Vec 1) := by
    ext i; fin_cases i
    norm_num [multiplier,A,Ginv,force,rhs,mulVec,dotProduct,Fin.sum_univ_succ]
  have ha : constrainedAcceleration A Ginv 1 force rhs=(![0,0,1]:Vec 3) := by
    unfold constrainedAcceleration
    rw [hl,hAT]
    ext i; fin_cases i <;>
      norm_num [force,mulVec,dotProduct,Matrix.vecHead,Matrix.vecTail,Function.comp_def]
  refine ⟨hl,ha,?_,rfl,?_,contact_energy 1,contact_not_unconstrained 1 (by norm_num)⟩
  · apply acceleration_constraint A Ginv 1 (by norm_num)
    rw [hg]
    ext i j; fin_cases i; fin_cases j
    norm_num [Ginv,Matrix.mul_apply,dotProduct]
  · rw [ha]; rfl
'''
        self.assert_proved(header, statement, proof, "contact_multiplier_exact_solution")
        self.assert_rejected(header, 'multiplier A Ginv 1 force rhs=(![-1]:Vec 1)',
            'by ext i; fin_cases i; norm_num [multiplier,A,Ginv,force,rhs,mulVec,dotProduct,Fin.sum_univ_succ]',
            "wrong_constraint_force_sign")
        self.assert_proved(header,
            '¬ contactConstraint.Virtual 0 (0:Vec 3) (VectorField.lieBracket ℝ contactX contactY 0)',
            'contact_noninvolutive 0 0', "contact_bracket_counterexample")

    def test_moving_constraint_power_cannot_be_erased(self):
        header = HEADER+'''open PhysHorizon.Newton PhysHorizon.Nonholonomic
open PhysHorizon.Lagrangian PhysHorizon.Coordinates
'''
        self.assert_proved(header,
            'HasDerivAt (energy (freeJet 1 2) movingMotion) 6 3 ∧ '
            '¬ HasDerivAt (energy (freeJet 1 2) movingMotion) 0 1',
            '''by
  constructor
  · convert moving_energy_derivative 2 3 using 1 <;> norm_num
  · exact moving_nonzero_power 2 (by norm_num)''', "moving_constraint_supplies_power")
        self.assert_rejected(header,
            'HasDerivAt (energy (freeJet 1 2) movingMotion) 0 1',
            'by convert moving_energy_derivative 2 1 using 1 <;> norm_num',
            "false_zero_affine_constraint_power")

    def test_finite_axial_group_and_noether_translation_preserve_actual_momentum(self):
        header = HEADER+'''open Matrix
open PhysHorizon.Newton PhysHorizon.Coordinates PhysHorizon.Lagrangian PhysHorizon.Frames
'''
        statement = '''(∀ s t : ℝ, spinBasis 1 (s+t)=spinBasis 1 s*spinBasis 1 t) ∧
(∀ (q : Motion 3) (a b : ℝ), EulerLagrangeOn (freeJet 3 2) q (Set.Icc a b) →
  ∀ t ∈ Set.Icc a b, PhysHorizon.Mechanics.angular 2 q t 0 1=
    PhysHorizon.Mechanics.angular 2 q a 0 1) ∧
(∀ (q : Motion 2) (a b : ℝ), EulerLagrangeOn (freeJet 2 3) q (Set.Icc a b) →
  ∀ t ∈ Set.Icc a b, ((3 : ℝ) • q.velocity t) ⬝ᵥ(![1,2]:Vec 2)=
    ((3 : ℝ) • q.velocity a) ⬝ᵥ(![1,2]:Vec 2)) ∧
(∀ (q : Motion 2) (a b : ℝ), EulerLagrangeOn (freeJet 2 3) q (Set.Icc a b) →
  ∀ t ∈ Set.Icc a b, energy (freeJet 2 3) q t=energy (freeJet 2 3) q a)'''
        proof = '''by
  refine ⟨axial_rotation_group,?_,?_,?_⟩
  · intro q a b law
    exact axial_rotation_momentum 2 _ _ (zeroGradient 3) q (fun _ _ => rfl) a b law
  · intro q a b law
    exact translation_momentum_conservation 3 _ _ (zeroGradient 2) q ![1,2]
      (fun _ _ => rfl) a b law
  · intro q a b law
    exact finite_time_energy (freeJet 2 3) q a b (fun _ _ _ _ => rfl) law
'''
        self.assert_proved(header, statement, proof, "finite_symmetry_to_conservation")

    def test_required_rank_kinematics_and_energy_premises_cannot_be_erased(self):
        L = "PhysHorizon.Lagrangian"
        cases = [
            ("mechanics.rigid_dynamics", "rotation_cross", "Q.det=1 → "),
            ("mechanics.rigid_dynamics", "euler_rotation_equivalence", "I*Q=Q*J → "),
            ("mechanics.rigid_dynamics", "positive_oriented_principal_axes", "I.PosDef → "),
            ("mechanics.canonical", "canonical_hamiltonian_vector", "(∀ z, K.value (f z)=H.value z) → "),
            ("mechanics.canonical", "canonical_hamiltonian_vector", "PhysHorizon.Canonical.IsCanonical f → "),
            ("mechanics.canonical", "canonical_poisson_covariance", "(∀ z, G.value (f z)=F.value z) → "),
            ("mechanics.lagrangian", "finite_to_infinitesimal", f"(∀ t ∈ D, ∀ e, L.value (F.transformed e t)*F.clockRate e t=L.value ({L}.state q t)+gauge e t) → "),
            ("mechanics.lagrangian", "finite_noether_conservation", f"{L}.EulerLagrangeOn L q (Set.Icc a b) → "),
            ("mechanics.coordinates", "translation_momentum_conservation", "(∀ (x : PhysHorizon.Newton.Vec n) (e : ℝ), U (x+e • direction)=U x) → "),
            ("mechanics.coordinates", "rotation_momentum_conservation", "(∀ e, (R e).transpose*R e=1) → "),
            ("mechanics.coordinates", "euler_lagrange_reflect", "(∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec) → "),
            ("mechanics.coordinates", "kinetic_metric_positive", "0<m → "),
            ("mechanics.coordinates", "kinetic_metric_positive", "Function.Injective (f.jacobian x).mulVec → "),
            ("mechanics.coordinates", "shear_free_euler_lagrange", "m ≠ 0 → "),
            ("mechanics.nonholonomic", "reaction_power", "C.Admissible q D → "),
            ("mechanics.nonholonomic", "differentiated_constraint", "C.toConstraint.Admissible q Set.univ → "),
            ("mechanics.nonholonomic", "homogeneous_energy", "(∀ t ∈ Set.Icc a b, C.offset t (q.position t)=0) → "),
            ("mechanics.nonholonomic", "homogeneous_energy", f"(∀ t ∈ Set.Icc a b, L.dt ({L}.state q t)=0) → "),
            ("mechanics.nonholonomic", "acceleration_constraint", "(A*A.transpose)*Ginv=1 → "),
            ("mechanics.nonholonomic", "multiplier_unique", "Ginv*(A*A.transpose)=1 → "),
        ]
        for catalog, theorem, premise in cases:
            with self.subTest(catalog=catalog, theorem=theorem, premise=premise):
                statement, proof = CATALOGS[catalog][0][theorem]
                self.assertIn(premise, statement)
                self.assert_rejected(HEADER+"open Matrix\n", statement.replace(premise,""), proof,
                                     "missing_premise_"+catalog+theorem+premise)


if __name__ == "__main__":
    unittest.main()
