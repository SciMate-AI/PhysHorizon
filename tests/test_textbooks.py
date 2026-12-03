"""Textbook admission, exact physical symmetries and real-kernel rejections.

Generated invariants use seeded unittest loops, without a new PBT dependency.
The loops are regression checks; the universal results have separate proofs.
"""
from fractions import Fraction as F
import importlib.util
import os
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
_builder_spec = importlib.util.spec_from_file_location("textbook_example_builder", ROOT / "examples/textbook_mechanics/build_bundle.py")
_builder = importlib.util.module_from_spec(_builder_spec)
_builder_spec.loader.exec_module(_builder)
PARAMETERS = _builder.PARAMETERS
from physhorizon.canonical import digest
from physhorizon.engine import check, default_registry, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.ir import Bundle
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.migration import revise_bundle
from physhorizon.textbook_models import MODELS, TextbookModelsLink, build_textbook_model, observables, textbook_source
from physhorizon.theory_catalog import CATALOGS, build_catalog


def edit(bundle, key, fn):
    payload = bundle.get(key).payload
    fn(payload)
    return revise_bundle(bundle, {key:payload})[0]


def changed_parameters(key, **changes):
    return dict(PARAMETERS[key], **changes)


class TextbookProtocolTests(unittest.TestCase):
    def test_every_model_requires_all_explicit_physical_parameters(self):
        for key, parameters in PARAMETERS.items():
            for field in parameters:
                missing = dict(parameters)
                missing.pop(field)
                with self.subTest(model=key, field=field), self.assertRaises(ValidationError):
                    build_textbook_model(key, missing)
        with self.assertRaises(ValidationError):
            build_textbook_model("uninstalled", {})

    def test_roundtrip_context_separation_and_no_default_budget(self):
        for key, parameters in PARAMETERS.items():
            b = build_textbook_model(key, parameters)
            self.assertEqual(Bundle.from_dict(b.to_dict()).to_dict(), b.to_dict())
            self.assertTrue(all(v == dict(kind="Unknown") for v in b.get("scenario").payload["parameter_slots"].values()))
            self.assertEqual(b.get("context").payload["parameters"][next(iter(parameters))]["epistemic_role"], "model_specification")
            self.assertEqual(check(b)["verdict"], "pass")
            a = evaluate(b, default_registry(lean=False))
            self.assertIsNone(a["acceptance"])
            self.assertEqual(a["evaluation_mode"], "guarantees")
            self.assertEqual(a["dimensions"]["model_consistency"]["verdict"], "pass")
            self.assertEqual(a["dimensions"]["derivation"]["execution_state"], "pending")
            self.assertIsNone(a["textbook_model"]["certificate_result"]["verdict"])
            self.assertEqual(replay(b, a, default_registry(lean=False))["verdict"], "pass")

    def test_dictionary_order_does_not_change_source_or_binding(self):
        for key, parameters in PARAMETERS.items():
            b = build_textbook_model(key, parameters)
            reversed_b = build_textbook_model(key, dict(reversed(list(parameters.items()))))
            self.assertEqual(b.to_dict(), reversed_b.to_dict())
            o = TextbookModelsLink("test").validate(b)
            reversed_o = dict(o, parameters=dict(reversed(list(o["parameters"].items()))))
            self.assertEqual(textbook_source(o, o["claim"].digest), textbook_source(reversed_o, o["claim"].digest))

    def test_wrong_physics_is_rejected_before_computation(self):
        cases = [
            ("coupled_pair", dict(omega_symmetric="2")),
            ("coupled_pair", dict(omega_antisymmetric="1")),
            ("coupled_pair", dict(coupling="-1")),
            ("symmetric_top", dict(precession_rate="-1/2")),
            ("symmetric_top", dict(axial_inertia="5")),
            ("circular_kepler", dict(gravitational_parameter="3")),
            ("circular_kepler", dict(radius="0")),
            ("free_hamilton_jacobi", dict(mass="0")),
            ("noether_oscillator", dict(stiffness="9")),
        ]
        for key, changes in cases:
            with self.subTest(model=key, changes=changes), self.assertRaises(ValidationError):
                check(build_textbook_model(key, changed_parameters(key, **changes)))

    def test_semantic_fields_units_and_sources_are_bound(self):
        b = build_textbook_model("coupled_pair", PARAMETERS["coupled_pair"])
        mutations = [
            ("context", lambda p:p.update(reference_structure="rotating_frame")),
            ("context", lambda p:p.update(source_refs=[])),
            ("context", lambda p:p["parameters"]["mass"].update(unit="s")),
            ("scenario", lambda p:p["entities"][0].update(sort="point_particle")),
            ("horizon", lambda p:p["laws"].append("extra_assumed_equation")),
            ("model", lambda p:p.update(time_origin="1")),
            ("package", lambda p:p.update(representation="another_function")),
            ("claim", lambda p:p.update(statement_id="another_proposition")),
            ("domain", lambda p:p["time"].update(upper="-1")),
            ("domain", lambda p:p["time"].update(unit="m")),
        ]
        for key, fn in mutations:
            with self.subTest(artifact=key), self.assertRaises(ValidationError):
                check(edit(b, key, fn))

    def test_generated_amplitude_scaling_energy_and_time_reversal(self):
        rng = random.Random(20261203)
        for _ in range(18):
            amplitudes = {field:str(F(rng.randrange(-8,9),3)) for field in
                          ("cos_symmetric", "sin_symmetric", "cos_antisymmetric", "sin_antisymmetric")}
            p = changed_parameters("coupled_pair", **amplitudes)
            def energy(parameters):
                b = build_textbook_model("coupled_pair", parameters)
                o = TextbookModelsLink("test").validate(b)
                return F(observables(o)["energy"]["value"])
            e = energy(p)
            self.assertGreaterEqual(e, 0)
            factor = F(rng.randrange(-6,7),5)
            scaled = dict(p, **{k:str(F(v)*factor) for k,v in amplitudes.items()})
            self.assertEqual(energy(scaled), factor**2*e)
            reversed_time = dict(p, **{k:str(-F(p[k])) for k in ("sin_symmetric", "sin_antisymmetric")})
            self.assertEqual(energy(reversed_time), e)

    def test_generated_orbit_orientation_and_hj_translation_invariants(self):
        rng = random.Random(20261204)
        for _ in range(16):
            r = F(rng.randrange(1,10),3)
            w = F(rng.randrange(1,9),5)
            def values(key, parameters):
                return observables(TextbookModelsLink("test").validate(build_textbook_model(key, parameters)))
            p = dict(radius=str(r),angular_frequency=str(w),gravitational_parameter=str(r**3*w**2))
            forward = values("circular_kepler", p)
            backward = values("circular_kepler", dict(p,angular_frequency=str(-w)))
            self.assertEqual(F(forward["angular_momentum_per_mass_z"]["value"]), -F(backward["angular_momentum_per_mass_z"]["value"]))
            for name in ("runge_lenz_x","runge_lenz_y","runge_lenz_z"):
                self.assertEqual(forward[name], backward[name])
            initial = values("free_hamilton_jacobi", PARAMETERS["free_hamilton_jacobi"])
            translated = values("free_hamilton_jacobi", changed_parameters("free_hamilton_jacobi",initial_position=str(r)))
            self.assertEqual(initial, translated)


class ActualTextbookProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = default_registry()
        cls.backend = cls.registry.checkers["lean4.textbook_models"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":
                raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def checked(self, bundle):
        a = evaluate(bundle, self.registry)
        self.assertEqual(a["overall"]["verdict"], "pass", a)
        self.assertTrue(a["theorem_certificates"])
        for cert in a["theorem_certificates"]:
            self.assertTrue(cert["result"]["details"]["audit"]["kernel_checked"])
        self.assertEqual(replay(bundle, a, self.registry)["verdict"], "pass")
        self.assertIsNone(a["acceptance"])
        return a

    def rejected(self, source, binding):
        r = self.backend.check_source(source, binding)
        self.assertEqual(r.execution_state, "completed", r)
        self.assertEqual(r.verdict, "inconclusive", r)
        self.assertEqual(r.details.get("reason"), "lean_rejected_candidate", r)

    def test_all_five_models_have_actual_proofs_and_replay(self):
        for key, parameters in PARAMETERS.items():
            with self.subTest(model=key):
                self.checked(build_textbook_model(key, parameters))

    def test_complete_normal_coordinate_catalog_has_actual_proofs(self):
        self.checked(build_catalog("mechanics.coupled_oscillations"))

    def test_mixed_modes_keep_free_drift_and_unstable_sign(self):
        source = HEADER + '''open Matrix
def mixed := PhysHorizon.Oscillations.spectralMotion
  (![4,0,-9] : PhysHorizon.Newton.Vec 3) ![1,2,0] ![0,5,3]
'''
        statement = '''PhysHorizon.Oscillations.Law 1 (Matrix.diagonal ![4,0,-9]) mixed ∧
mixed.position 0=![1,2,0] ∧ mixed.velocity 0=![0,5,3] ∧
(∀ t, mixed.position t 1=2+5*t ∧ mixed.velocity t 1=5) ∧
(∀ t, mixed.position t 2=Real.sinh (3*t) ∧ mixed.acceleration t 2=9*Real.sinh (3*t))'''
        proof = '''by
  refine ⟨PhysHorizon.Oscillations.spectral_motion_law _ _ _,
    (PhysHorizon.Oscillations.spectral_motion_initial _ _ _).1,
    (PhysHorizon.Oscillations.spectral_motion_initial _ _ _).2, ?_, ?_⟩
  · intro t
    norm_num [mixed, PhysHorizon.Oscillations.spectralMotion,
      PhysHorizon.Oscillations.spectralCoordinate, PhysHorizon.Oscillations.affineMotion]
  · intro t
    norm_num [mixed, PhysHorizon.Oscillations.spectralMotion,
      PhysHorizon.Oscillations.spectralCoordinate, PhysHorizon.Oscillations.hyperbolicMotion,
      show Real.sqrt 9=3 from (Real.sqrt_eq_iff_eq_sq (by norm_num) (by norm_num)).mpr (by norm_num)]
'''
        binding = digest({"experiment":"mixed_signed_modes"})
        result = self.backend.check_source(audit(source, statement, proof, binding), binding)
        self.assertEqual(result.verdict, "pass", result.to_dict())
        self.assertTrue(result.details["audit"]["kernel_checked"])
        for changed in (statement.replace("mixed.velocity t 1=5", "mixed.velocity t 1=0"),
                        statement.replace("mixed.acceleration t 2=9*", "mixed.acceleration t 2= -9*")):
            self.rejected(audit(source, changed, proof, binding), binding)

    def test_zero_degeneracies_and_signed_motion_have_actual_proofs(self):
        cases = [
            ("coupled_pair", dict(coupling="0",omega_antisymmetric="1")),
            ("coupled_pair", dict(cos_symmetric="0",sin_symmetric="0",cos_antisymmetric="0",sin_antisymmetric="0")),
            ("symmetric_top", dict(equatorial_inertia="3",axial_inertia="3",precession_rate="0")),
            ("symmetric_top", dict(axial_spin="-1",precession_rate="-1/2")),
            ("circular_kepler", dict(angular_frequency="-1/2")),
            ("free_hamilton_jacobi", dict(momentum="0")),
            ("noether_oscillator", dict(cos_amplitude="0",sin_amplitude="0")),
        ]
        for key, changes in cases:
            with self.subTest(model=key, changes=changes):
                self.checked(build_textbook_model(key, changed_parameters(key, **changes), duration="0"))

    def test_wrong_constants_and_dynamics_rejected_by_kernel(self):
        for key, field, value in (("coupled_pair","omega_antisymmetric",F(1)),
                                  ("symmetric_top","precession_rate",F(-1,2)),
                                  ("circular_kepler","gravitational_parameter",F(3)),
                                  ("noether_oscillator","stiffness",F(9))):
            b = build_textbook_model(key, PARAMETERS[key])
            o = TextbookModelsLink("test").validate(b)
            o["parameters"][field] = value
            with self.subTest(model=key):
                self.rejected(textbook_source(o, o["claim"].digest), o["claim"].digest)

    def test_false_output_constant_cannot_reuse_valid_hj_proof(self):
        b = build_textbook_model("free_hamilton_jacobi", PARAMETERS["free_hamilton_jacobi"])
        o = TextbookModelsLink("test").validate(b)
        source = textbook_source(o, o["claim"].digest)
        false = source.replace("H.value ((PhysHorizon.HamiltonJacobi.lift S path).point t)=((4 : ℝ) / (27 : ℝ))", "H.value ((PhysHorizon.HamiltonJacobi.lift S path).point t)=99")
        self.assertNotEqual(false, source)
        self.rejected(false, o["claim"].digest)

    def test_essential_hypotheses_cannot_be_deleted(self):
        L = "PhysHorizon.Lagrangian"; V = "PhysHorizon.Variational"
        C = "PhysHorizon.Canonical"; J = "PhysHorizon.HamiltonJacobi"; D = "PhysHorizon.Continuum"
        K = "PhysHorizon.Orbits"
        cases = [
            ("mechanics.lagrangian", "noether_conservation", f"{L}.InfinitesimalSymmetryOn L q η dη τ dτ dB (Set.Icc a b) → "),
            ("mechanics.lagrangian", "noether_conservation", f"{L}.EulerLagrangeOn L q (Set.Icc a b) → "),
            ("mechanics.variational_general", "action_derivative", f"{V}.Domination L q η dη a b → "),
            ("mechanics.variational_general", "first_variation_stationary", "(η a=0 ∧ η b=0) → "),
            ("mechanics.hamilton_jacobi", "characteristic_hamilton", f"{J}.HJ H S → "),
            ("mechanics.canonical", "first_integral", f"{C}.HamiltonOn H c (Set.Icc a b) → "),
            ("mechanics.continuum", "constant_density_incompressible", "(∀ z ∈ S, 0<rho.value z) → "),
            ("mechanics.coupled_oscillations", "complete_normal_motion", "K.PosDef → "),
            ("mechanics.coupled_oscillations", "principal_axes", "K.transpose=K → "),
            ("mechanics.coupled_oscillations", "general_normal_motion", "M.PosDef → "),
            ("mechanics.coupled_oscillations", "motion_unique", "q.velocity a=r.velocity a → "),
            ("mechanics.coupled_oscillations", "quadratic_fderivative", "A.transpose=A → "),
            ("mechanics.coupled_oscillations", "simultaneous_diagonalization", "K.PosDef → "),
            ("mechanics.coupled_oscillations", "transformed_law", "S*T=1 → "),
            ("mechanics.coupled_oscillations", "diagonal_lagrangian", "S.transpose*K*S=Matrix.diagonal lambda → "),
            ("mechanics.coupled_oscillations", "diagonal_general_solution", "(∀ i, 0<k i) → "),
            ("mechanics.coupled_oscillations", "general_modal_solution", "M.PosDef → "),
            ("mechanics.coupled_oscillations", "symmetric_simultaneous_diagonalization", "K.transpose=K → "),
            ("mechanics.coupled_oscillations", "semidefinite_diagonalization", "K.PosSemidef → "),
            ("mechanics.coupled_oscillations", "symmetric_normal_motion", "M.PosDef → "),
            ("mechanics.coupled_oscillations", "diagonal_motion_unique", "q.velocity 0=r.velocity 0 → "),
            ("mechanics.coupled_oscillations", "spectral_motion_complete", "PhysHorizon.Oscillations.Law 1 (Matrix.diagonal lambda) q → "),
            ("mechanics.variational_general", "stationary_euler_lagrange", f"{V}.CompactStationary L q a b → "),
            ("mechanics.kepler", "binet_equation", "h ≠ 0 → "),
            ("mechanics.kepler", "binet_equation", f"{K}.KeplerOn mu P.motion Set.univ → "),
            ("mechanics.continuum", "bernoulli_conservation", f"(∀ z ∈ S, force z= -r • potential.grad z) → "),
            ("mechanics.continuum", "bernoulli_conservation", "(∀ z ∈ S, p.dt z=0) → "),
            ("mechanics.continuum", "torricelli", "0≤b.speed → "),
            ("mechanics.continuum", "venturi", f"{D}.SteadyFluxBalance a b → "),
            ("mechanics.continuum", "steady_streamline", "(∀ z i, (v i).dt z=0) → "),
        ]
        for catalog, key, premise in cases:
            statement, proof = CATALOGS[catalog][0][key]
            self.assertIn(premise, statement)
            binding = build_catalog(catalog, [key]).get("claim:"+key).digest
            with self.subTest(catalog=catalog, theorem=key, premise=premise):
                self.rejected(audit(HEADER+"open Matrix\n", statement.replace(premise,""), proof, binding), binding)

    def test_changed_provenance_makes_old_certificate_stale(self):
        b = build_textbook_model("circular_kepler", PARAMETERS["circular_kepler"])
        a = self.checked(b)
        changed = edit(b, "source", lambda p:p.update(note="来源修订"))
        self.assertEqual(replay(changed, a, self.registry)["execution_state"], "stale")


if __name__=="__main__": unittest.main()
