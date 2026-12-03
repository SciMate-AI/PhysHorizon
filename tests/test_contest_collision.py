"""A local, student-written physics proof uses the real evidence engine."""
import importlib.util
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples/contest_collision"
sys.path.insert(0, str(ROOT / "src"))
_spec = importlib.util.spec_from_file_location("test_contest_local_plugin", HERE / "local_plugin.py")
contest = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(contest)

from physhorizon.canonical import digest
from physhorizon.composition import validate_evidence_closure
from physhorizon.engine import check, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.ir import Bundle
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import audit
from physhorizon.migration import revise_bundle


class ContestInputTests(unittest.TestCase):
    def test_stored_bundle_matches_symbolic_independent_question(self):
        bundle = contest.build_bundle()
        self.assertEqual(Bundle.load(HERE / "bundle.json").to_dict(), bundle.to_dict())
        self.assertEqual(check(bundle, contest.make_registry(lean=False))["verdict"], "pass")
        self.assertEqual(bundle.get("scenario").payload["parameter_slots"],
                         {key: {"kind": "Unknown"} for key in ("m", "l", "v0")})
        self.assertEqual(bundle.get("scenario").payload["question"]["center_of_mass_members"], ["A", "B", "C"])
        self.assertEqual(bundle.get("acceptance").payload["error_limits"], {})
        # The graded proposition asks for the optimum; it does not contain the
        # time formula or the derived value of the minimum distance.
        goal = (HERE / "Problem.lean").read_text().split("def SubmissionSpec", 1)[1]
        self.assertNotIn("/ 6", goal)
        self.assertNotIn("/ 4", goal)
        self.assertNotIn("rootThree", goal)
        self.assertNotIn("ContestCollision.Submission", goal)

    def test_scene_model_goal_and_solution_are_separate_and_roles_explicit(self):
        scene=(HERE/'Scenario.lean').read_text()
        self.assertNotIn('structure ImpactLaws',scene)
        self.assertNotIn('def collision',scene)
        self.assertNotIn('def answerTime',scene)
        problem=(HERE/'Problem.lean').read_text()
        self.assertIn('def ObservationSpec (D : Dynamics)',problem)
        model=(HERE/'Model.lean').read_text()
        self.assertIn('structure Dynamics',model)
        l=contest.statement_ledger();r=l.require_supported_inputs('answer')
        self.assertEqual(r['conditional_on'],['impact_model','newton','post_model'])
        self.assertNotIn('proposed_state',r['dependencies_by_role']['candidate'])
        self.assertFalse(r['evidence_checked'])
        self.assertEqual(contest.build_bundle().get('provenance').payload,l.to_dict())

    def test_changed_target_cut_timing_or_source_is_rejected_with_rehashed_inputs(self):
        bundle = contest.build_bundle()
        for key, field, value in (
                ("horizon", "center_of_mass_members", ["A", "B", "C", "D"]),
                ("horizon", "cut_timing", "before_impact_without_impulse"),
                ("formal_problem", "local_file", "Unreviewed.lean"),
                ("submission", "file_digest", "sha256:" + "0" * 64)):
            with self.subTest(field=field):
                edited, _ = revise_bundle(bundle, {key: dict(bundle.get(key).payload, **{field: value})})
                with self.assertRaises(ValidationError) as caught:
                    check(edited, contest.make_registry(lean=False))
                self.assertEqual(caught.exception.code, "contest_binding_mismatch")

    def test_structural_validation_does_not_use_an_answer_key(self):
        answer = {"form": "coefficient_sqrt3_l_over_v0", "coefficient": "1/2", "unit": "s"}
        wrong = contest.build_bundle(answer)
        self.assertEqual(check(wrong, contest.make_registry(lean=False))["verdict"], "pass")
        for edit in ({"unit": "m"}, {"coefficient": 0.25}, {"coefficient": "not-a-number"}):
            with self.subTest(edit=edit), self.assertRaises(ValidationError):
                contest.build_bundle(dict(answer, **edit))

    def test_missing_lean_keeps_independent_input_validation(self):
        result = evaluate(contest.build_bundle(), contest.make_registry(lean=False))
        self.assertEqual(result["dimensions"]["model_consistency"]["verdict"], "pass")
        self.assertEqual(result["dimensions"]["law_instantiation"]["execution_state"], "pending")
        self.assertEqual(result["dimensions"]["derivation"]["execution_state"], "pending")
        self.assertEqual(result["overall"]["execution_state"], "pending")


class ActualContestSubmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend = LeanBackend()
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")
        cls.registry = contest.make_registry(backend=cls.backend)
        cls.bundle = contest.build_bundle()

    def test_own_submission_proves_laws_and_all_parameter_global_minimum(self):
        result = evaluate(self.bundle, self.registry)
        self.assertEqual(result["overall"]["verdict"], "pass", result["dimensions"])
        self.assertEqual(len(result["theorem_certificates"]), 2)
        for certificate in result["theorem_certificates"]:
            details = certificate["result"]["details"]
            self.assertTrue(details["audit"]["kernel_checked"])
            self.assertEqual(details["audit"]["binding_digest"], certificate["claim"]["digest"])
            self.assertLessEqual(set(details["audit"]["axioms"]), {"propext", "Classical.choice", "Quot.sound"})
        self.assertEqual(validate_evidence_closure(result["theorem_certificates"],
                         result["evidence_closure"]["root_refs"]), result["evidence_closure"])
        answer_certificate = next(c for c in result["theorem_certificates"] if c["claim"]["id"] == "answer_claim")
        self.assertIn("ContestCollision.ObservationSpec", answer_certificate["result"]["details"]["audit"]["statement"])
        self.assertIn("observation_of_submission", answer_certificate["result"]["details"]["wrapper_source"])
        self.assertIsNone(result["acceptance"])
        self.assertEqual(replay(self.bundle, result, self.registry)["verdict"], "pass")
        equivalent = contest.build_bundle({"form": "coefficient_sqrt3_l_over_v0",
                                           "coefficient": "2/8", "unit": "s"})
        self.assertEqual(evaluate(equivalent, self.registry)["overall"]["verdict"], "pass")

    def test_wrong_answer_fails_proof_but_keeps_its_valid_collision_result(self):
        correct = evaluate(self.bundle, self.registry)
        wrong = contest.build_bundle({"form": "coefficient_sqrt3_l_over_v0", "coefficient": "1/2", "unit": "s"})
        result = evaluate(wrong, self.registry)
        self.assertEqual(result["overall"]["verdict"], "inconclusive")
        self.assertEqual(result["dimensions"]["law_instantiation"]["verdict"], "pass")
        self.assertEqual(result["dimensions"]["derivation"]["verdict"], "inconclusive")
        self.assertEqual(result["dimensions"]["derivation"]["details"]["reason"], "lean_rejected_candidate")
        self.assertEqual(replay(wrong, correct, self.registry)["execution_state"], "stale")

    def test_wrong_time_and_velocity_swap_have_actual_mathematical_refutations(self):
        source = contest.submission_source() + "\n" + (HERE / "Counterexamples.lean").read_text()
        statement = """(¬ ContestCollision.SubmissionSpec ContestCollision.Counterexamples.wrongTime) ∧
          (∀ p, ¬ ContestCollision.ImpactLaws p (ContestCollision.Counterexamples.velocitySwap p))"""
        proof = """⟨ContestCollision.Counterexamples.wrong_answer_refuted,
          ContestCollision.Counterexamples.velocity_swap_refuted⟩"""
        binding = digest({"test": "contest_counterexamples", "source": contest.file_digest("Counterexamples.lean")})
        result = self.backend.check_source(audit(source, statement, proof, binding), binding)
        self.assertEqual(result.verdict, "pass", result.to_dict())
        self.assertTrue(result.details["audit"]["kernel_checked"])

    def test_proof_of_true_and_sorry_do_not_discharge_the_question(self):
        statement = "ContestCollision.SubmissionSpec ContestCollision.Submission.answerTime"
        for name, extra, proof in (
                ("true", "", "True.intro"), ("sorry", "", "by sorry"),
                ("axiom", "\naxiom testInventedAnswer : " + statement + "\n", "testInventedAnswer")):
            with self.subTest(name=name):
                binding = digest({"test": "contest_reject", "name": name})
                result = self.backend.check_source(audit(contest.submission_source() + extra,
                                                         statement, proof, binding), binding)
                self.assertEqual(result.execution_state, "completed")
                self.assertEqual(result.verdict, "inconclusive", result.to_dict())
                self.assertEqual(result.details.get("reason"), "lean_rejected_candidate")


if __name__ == "__main__":
    unittest.main()
