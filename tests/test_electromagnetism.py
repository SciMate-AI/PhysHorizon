"""Electrodynamic foundations use the same complete-type and evidence checks."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

from physhorizon.canonical import digest
from physhorizon.discovery import installed_index, describe_theorems
from physhorizon.electromagnetism_catalog import CATALOGS, E
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog
from electromagnetism_probes import probes


class ElectromagnetismInterfaceTests(unittest.TestCase):
    def test_missing_backend_preserves_independent_checks(self):
        for catalog in CATALOGS:
            with self.subTest(catalog=catalog):
                assessment = evaluate(build_catalog(catalog), default_registry(lean=False))
                self.assertEqual(assessment["dimensions"]["model_consistency"]["verdict"], "pass")
                self.assertEqual(assessment["dimensions"]["derivation"]["execution_state"], "pending")
                self.assertEqual(assessment["theorem_certificates"], [])
                self.assertIsNone(assessment["acceptance"])

    def test_resources_are_discoverable_and_prepare_existing_requests(self):
        index = installed_index()
        for catalog, (statements, _, _) in CATALOGS.items():
            for name in statements:
                key = catalog + "/" + name
                self.assertEqual(index.get(key).to_dict()["kind"], "theorem")
                self.assertEqual(index.template(key), statements[name])
                prepared = index.prepare(key, {})
                self.assertEqual(prepared.semantic_digest, build_catalog(catalog, [name]).semantic_digest)


class ActualElectromagnetismTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = default_registry()
        cls.backend = cls.registry.checkers["lean4.installed_theory"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def test_full_propositions_and_fresh_replay(self):
        for catalog, (statements, _, _) in CATALOGS.items():
            with self.subTest(catalog=catalog):
                bundle = build_catalog(catalog)
                assessment = evaluate(bundle, self.registry)
                self.assertEqual(assessment["overall"]["verdict"], "pass", assessment)
                certs = assessment["theorem_certificates"]
                self.assertEqual(len(certs), len(statements))
                self.assertTrue(all(c["result"]["details"]["audit"]["kernel_checked"] for c in certs))
                self.assertEqual(replay(bundle, assessment, default_registry())["verdict"], "pass")
                self.assertIsNone(assessment["acceptance"])

    def test_concrete_predictions_and_false_submissions(self):
        for name, header, statement, proof, positive in probes():
            with self.subTest(name=name):
                binding = digest({"experiment": name})
                result = self.backend.check_source(audit(header, statement, proof, binding), binding)
                self.assertEqual(result.execution_state, "completed", result.to_dict())
                if positive:
                    self.assertEqual(result.verdict, "pass", result.to_dict())
                    self.assertTrue(result.details["audit"]["kernel_checked"])
                else:
                    self.assertEqual(result.details.get("reason"), "lean_rejected_candidate", result.to_dict())

    def test_missing_required_premises_do_not_produce_certificates(self):
        cases = [
            ("electromagnetism.maxwell", "charge_conservation", f"IsOpen D → "),
            ("electromagnetism.maxwell", "charge_conservation", f"{E}.MaxwellOn F G S D → "),
            ("electromagnetism.maxwell", "poynting_balance", "m.MaxwellOn F S D → "),
            ("electromagnetism.horizon_links", "static_equivalence", f"{E}.SteadyOn F G D → "),
            ("electromagnetism.horizon_links", "induction_bound", f"|({E}.dt (P.vector i)).value z|≤eps → "),
            ("electromagnetism.examples", "plane_wave", "m.epsilon*m.mu*c^2=1 → "),
        ]
        for catalog, name, premise in cases:
            with self.subTest(catalog=catalog, name=name, premise=premise):
                expected, proof = CATALOGS[catalog][0][name]
                self.assertIn(premise, expected)
                binding = digest({"missing_premise": catalog + "/" + name, "premise": premise})
                result = self.backend.check_source(
                    audit(HEADER, expected.replace(premise, "", 1), proof, binding), binding)
                self.assertEqual(result.execution_state, "completed", result.to_dict())
                self.assertEqual(result.details.get("reason"), "lean_rejected_candidate", result.to_dict())

    def test_actual_discovery_exports_types_and_transitive_axioms(self):
        index = installed_index()
        keys = [catalog + "/" + name for catalog, (items, _, _) in CATALOGS.items() for name in items]
        report = describe_theorems(index, keys, self.backend)
        self.assertEqual(report["reason"], "checked", report)
        self.assertEqual(len(report["rows"]), len(keys))
        for row in report["rows"]:
            self.assertTrue(row["kernel_checked"])
            self.assertFalse(set(row["axioms"]) - {"propext", "Classical.choice", "Quot.sound"})


if __name__ == "__main__":
    unittest.main()
