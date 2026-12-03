"""Real Lean integration checks. Missing toolchains are reported as skips."""

import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "examples/free_fall"))

from build_bundle import build
from physhorizon.canonical import digest
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.lean_backend import LeanBackend, LeanFreeFallChecker, encode_expression
from test_core import revised


class LeanAdapterTests(unittest.TestCase):
    def test_missing_backend_is_pending_and_numeric_results_survive(self):
        backend = LeanBackend(project=ROOT / "not-an-installed-project")
        registry = default_registry(lean=False)
        registry.register_checker(LeanFreeFallChecker(backend))
        output = evaluate(build(observables=("acceleration",)), registry)
        self.assertEqual(output["dimensions"]["derivation"]["execution_state"], "pending")
        self.assertEqual(output["dimensions"]["numeric_enclosure"]["verdict"], "pass")
        self.assertIsNone(output["overall"]["verdict"])

    def test_ast_rejects_source_injection_unknowns_and_nonintegral_powers(self):
        for expression in ({"var": 'z\"; axiom fake : False'}, {"op": "run", "args": []},
                           {"op": "pow", "args": [{"var": "z"}, {"rational": "1/2"}]},
                           {"rational": "1", "extra": True}):
            with self.subTest(expression=expression), self.assertRaises(ValidationError):
                encode_expression(expression)


class LeanKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend = LeanBackend()
        status = cls.backend.status()
        if not status["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(f"Required Lean backend is unavailable: {status}")
            raise unittest.SkipTest(f"Lean backend is unavailable: {status['reason']}")
        cls.registry = default_registry(lean=False)
        cls.registry.register_checker(LeanFreeFallChecker(cls.backend))

    def test_acceleration_request_full_pass_and_replay(self):
        bundle = build(observables=("acceleration",))
        assessment = evaluate(bundle, self.registry)
        self.assertEqual(assessment["overall"]["verdict"], "pass")
        self.assertTrue(all(value["verdict"] == "pass" for value in assessment["dimensions"].values()))
        self.assertEqual(len(assessment["theorem_certificates"]), 1)
        certificate = assessment["theorem_certificates"][0]
        audit = certificate["result"]["details"]["audit"]
        self.assertTrue(audit["kernel_checked"])
        self.assertEqual(audit["binding_digest"], bundle.get("claim:acceleration_comparison").digest)
        self.assertTrue(set(audit["axioms"]) <= {"propext", "Classical.choice", "Quot.sound"})
        self.assertEqual(replay(bundle, assessment, self.registry)["verdict"], "pass")

    def test_model_parameters_reinstantiate_theorem(self):
        original = build(observables=("acceleration",))
        modified = revised(original, "context:vacuum_radial", lambda p: p["parameters"]["H"].update(value="50"))
        assessment = evaluate(modified, self.registry)
        self.assertEqual(assessment["overall"]["verdict"], "pass")
        checked = assessment["theorem_certificates"][0]["result"]["details"]
        self.assertIn("((50 : ℝ) / (1 : ℝ))", checked["wrapper_source"])
        self.assertEqual(checked["audit"]["binding_digest"], modified.get("claim:acceleration_comparison").digest)

    def test_full_trajectory_request_passes_with_existence_and_first_crossing(self):
        bundle = build()
        before = bundle.to_dict()
        assessment = evaluate(bundle, self.registry)
        self.assertEqual(bundle.to_dict(), before)
        self.assertEqual(assessment["overall"]["verdict"], "pass")
        claims = assessment["dimensions"]["derivation"]["details"]["claims"]
        self.assertTrue(all(value["verdict"] == "pass" for value in claims.values()))
        certificates = {item["claim"]["id"]: item for item in assessment["theorem_certificates"]}
        self.assertEqual(len(certificates), 4)
        expected = {"common_preimpact_domain": "CommonPreimpactDomain",
                    "position_comparison": "CertifiedPositionBound",
                    "first_crossing_comparison": "CertifiedFirstCrossingBound"}
        for name, proposition in expected.items():
            certificate = certificates["claim:" + name]
            details = certificate["result"]["details"]
            self.assertIn(proposition, details["wrapper_source"])
            self.assertTrue(details["audit"]["kernel_checked"])
            self.assertEqual(details["audit"]["binding_digest"], bundle.get("claim:" + name).digest)
            self.assertTrue(set(details["audit"]["axioms"]) <= {"propext", "Classical.choice", "Quot.sound"})
        for name in ("position_comparison", "first_crossing_comparison"):
            self.assertIn(certificates["claim:common_preimpact_domain"]["certificate_digest"],
                          certificates["claim:" + name]["premise_evidence_refs"])
        self.assertEqual(replay(bundle, assessment, self.registry)["verdict"], "pass")

    def test_domain_certificate_does_not_assume_height_is_small(self):
        bundle = revised(build(), "context:vacuum_radial", lambda p: p["parameters"]["R"].update(value="1"))
        assessment = evaluate(bundle, self.registry)
        self.assertEqual(assessment["dimensions"]["derivation"]["verdict"], "pass")
        # The model is well defined, but this coarse error bound cannot meet the small tolerance.
        self.assertEqual(assessment["dimensions"]["error_budget"]["verdict"], "inconclusive")
        self.assertEqual(assessment["overall"]["verdict"], "inconclusive")

    def test_conditional_comparison_cannot_replace_existence_certificate(self):
        source = '''import PhysHorizon
open PhysHorizon.FreeFall
def Expected : Prop := CertifiedPositionBound 100 6371000 10
theorem checked : PositionComparison 100 6371000 10 :=
  position_comparison _ _ _ (acceleration_bound _ _ _ (by norm_num) (by norm_num) (by norm_num))
physhorizon_audit checked expected Expected binding "existence-is-required"
'''
        result = self.backend.check_source(source, "existence-is-required")
        self.assertEqual(result.verdict, "inconclusive")
        self.assertIn("does not match", result.details["diagnostic"])

    def test_conditional_analytic_library_theorems_are_kernel_checked(self):
        # This is explicitly about conditional library theorems, not existence.
        source = '''import PhysHorizon
open PhysHorizon.FreeFall
def Expected : Prop := ∀ H R g : ℝ, 0 < H → 0 < R → 0 < g →
  PositionComparison H R g ∧ EventComparison H R g
theorem checked : Expected := by
  intro H R g hH hR hg
  have hp := position_comparison H R g (acceleration_bound H R g hH hR hg)
  exact ⟨hp, event_comparison H R g hH hR hg hp⟩
physhorizon_audit checked expected Expected binding "analytic-library-test"
'''
        self.assertEqual(self.backend.check_source(source, "analytic-library-test").verdict, "pass")

    def test_sorry_and_custom_axiom_rejected(self):
        for name, body in (("sorry", "theorem checked : False := by sorry"),
                           ("custom", "axiom unapproved : False\ntheorem checked : False := unapproved")):
            source = f'''import PhysHorizon
def Expected : Prop := False
{body}
physhorizon_audit checked expected Expected binding "{name}"
'''
            with self.subTest(name=name):
                result = self.backend.check_source(source, name)
                self.assertEqual(result.verdict, "inconclusive")
                self.assertIn("forbidden axiom", result.details["diagnostic"])

    def test_actual_wrong_type_rejected(self):
        source = '''import PhysHorizon
def Expected : Prop := False
theorem checked : True := True.intro
physhorizon_audit checked expected Expected binding "wrong-type"
'''
        result = self.backend.check_source(source, "wrong-type")
        self.assertEqual(result.verdict, "inconclusive")
        self.assertIn("does not match", result.details["diagnostic"])


if __name__ == "__main__":
    unittest.main()
