"""Actual complete-type proofs and concrete transport/dynamics regressions."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

from physhorizon.canonical import digest
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.lean_scalar import audit
from physhorizon.mechanics_analysis_catalog import CATALOGS
from physhorizon.theory_catalog import build_catalog
from mechanics_analysis_probes import probes


class MechanicsAnalysisInterfaceTests(unittest.TestCase):
    def test_missing_backend_preserves_independent_checks(self):
        for catalog, name in (("mechanics.hyperbolic_scattering", "deflection_formula"),
                              ("mechanics.korn", "korn_l2_inequality")):
            with self.subTest(catalog=catalog):
                bundle = build_catalog(catalog, [name])
                assessment = evaluate(bundle, default_registry(lean=False))
                self.assertEqual(assessment["dimensions"]["model_consistency"]["verdict"], "pass")
                self.assertEqual(assessment["dimensions"]["derivation"]["execution_state"], "pending")
                self.assertIsNone(assessment["theory_catalog"]["claims"]["claim:" + name]["verdict"])
                self.assertEqual(assessment["theorem_certificates"], [])


class ActualMechanicsAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = default_registry()
        cls.backend = cls.registry.checkers["lean4.installed_theory"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def test_concrete_solutions_and_false_candidates(self):
        for name, header, statement, proof, positive in probes():
            with self.subTest(name=name):
                binding = digest({"experiment": name})
                result = self.backend.check_source(audit(header, statement, proof, binding), binding)
                self.assertEqual(result.execution_state, "completed", result.to_dict())
                if positive:
                    self.assertEqual(result.verdict, "pass", result.to_dict())
                    self.assertTrue(result.details["audit"]["kernel_checked"])
                else:
                    self.assertEqual(result.verdict, "inconclusive", result.to_dict())
                    self.assertEqual(result.details.get("reason"), "lean_rejected_candidate", result.to_dict())

    def test_full_propositions_and_fresh_replay(self):
        for catalog, (statements, _, _) in CATALOGS.items():
            with self.subTest(catalog=catalog):
                bundle = build_catalog(catalog)
                assessment = evaluate(bundle, self.registry)
                self.assertEqual(assessment["overall"]["verdict"], "pass", assessment)
                certificates = assessment["theorem_certificates"]
                self.assertEqual(len(certificates), len(statements))
                self.assertTrue(all(c["result"]["details"]["audit"]["kernel_checked"]
                                    for c in certificates))
                self.assertEqual(replay(bundle, assessment, default_registry())["verdict"], "pass")
                self.assertIsNone(assessment["acceptance"])

    def test_necessary_physical_and_analytic_premises_cannot_be_deleted(self):
        cases = (
            ("mechanics.korn", "lame_coercivity", "0 < mu → "),
            ("mechanics.korn", "lame_coercivity", "0 ≤ lam → "),
            ("mechanics.korn", "korn_l2_inequality", "PhysHorizon.Korn.AdmissibleGradient G → "),
        )
        for catalog, name, premise in cases:
            with self.subTest(catalog=catalog, name=name):
                expected, proof = CATALOGS[catalog][0][name]
                self.assertIn(premise, expected)
                changed = expected.replace(premise, "", 1)
                binding = digest({"experiment": "missing_"+catalog+"/"+name})
                result = self.backend.check_source(audit(
                    "import PhysHorizon\nnoncomputable section\nopen Matrix\n", changed, proof, binding), binding)
                self.assertEqual(result.execution_state, "completed", result.to_dict())
                self.assertEqual(result.details.get("reason"), "lean_rejected_candidate", result.to_dict())


if __name__ == "__main__":
    unittest.main()
