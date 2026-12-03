"""Model path/evidence regressions and sampled algebraic invariants.

The Fraction oracle uses explicitly realizable scalar observations. This sampled
suite is not an exhaustive proof; the real Lean path theorem is tested separately.
"""

from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
import itertools
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "examples/free_fall"))

from build_chain import build_chain
from physhorizon.canonical import digest
from physhorizon.composition import CHECKER_ID, ScalarChainLink, validate_evidence_closure
from physhorizon.contracts import ErrorContract, compose_chain, compose_triangle
from physhorizon.engine import check, default_registry, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.ir import Artifact, ArtifactRef, Bundle
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_composition import LeanScalarChainChecker, LeanUniformChecker
from physhorizon.plugins import Registry, check_claims
from physhorizon.uniform_gravity import UniformGravityLink
from test_core import revised


class ContractPathTests(unittest.TestCase):
    def test_scalar_path_oracle_roundtrip_and_regrouping(self):
        values = (F(-7, 3), F(0), F(2, 7), F(4))
        refs = [ArtifactRef(str(i), digest({"model": i})) for i in range(5)]
        context = ArtifactRef("context", digest({"c": 1}))
        domain = ArtifactRef("domain", digest({"d": 1}))
        for observations in itertools.product(values, repeat=4):
            contracts = [ErrorContract(refs[i], refs[i + 1], context, domain, "height", "m", "absolute_difference",
                abs(a - b), evidence_refs=("shared-library-theorem",), contribution_ids=("error:" + str(i),))
                for i, (a, b) in enumerate(zip(observations, observations[1:]))]
            total = compose_chain(contracts)
            self.assertLessEqual(abs(observations[0] - observations[-1]), total.upper_bound)
            self.assertEqual(compose_triangle(contracts[0], compose_chain(contracts[1:])), total)
            self.assertEqual(ErrorContract.from_dict(total.to_dict()), total)
            self.assertEqual(total.evidence_refs, ("shared-library-theorem",))
            self.assertEqual(len(total.contribution_ids), 3)

    def test_invalid_path_compatibility_and_duplicate_contributions(self):
        refs = [ArtifactRef(str(i), digest({"m": i})) for i in range(4)]
        a = ErrorContract(refs[0], refs[1], refs[2], refs[3], "height", "m", "absolute_difference", F(1), contribution_ids=("a",))
        b = replace(a, source=refs[1], target=refs[2], contribution_ids=("b",))
        for field, value in (("source", refs[0]), ("context", refs[0]), ("domain", refs[0]),
                             ("unit", "s"), ("observable", "time"), ("contribution_ids", ("a",))):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                compose_chain([a, replace(b, **{field: value})])
        for contracts in ([], [replace(a, contribution_ids=())]):
            with self.assertRaises(ValidationError):
                compose_chain(contracts)


class ChainInterfaceTests(unittest.TestCase):
    def test_builder_and_structural_validation(self):
        bundle = build_chain()
        self.assertEqual(Bundle.load(ROOT / "examples/free_fall/chain.bundle.json").to_dict(), bundle.to_dict())
        self.assertEqual(check(bundle)["verdict"], "pass")
        self.assertEqual(len(bundle.artifacts), 26)

    def test_invalid_order_observation_domain_and_parameter_rejected(self):
        bundle = build_chain()
        edits = [("chain:free_fall", lambda p: p["step_request_refs"].reverse()),
                 ("chain:free_fall", lambda p: p["step_request_refs"].append(p["step_request_refs"][0])),
                 ("request:uniform_parameter:1", lambda p: p.update(observables=["position"])),
                 ("view:uniform_parameter:1", lambda p: p["gravity"].update(value="10")),
                 ("view:uniform_parameter:1", lambda p: p["gravity"].update(unit="m")),
                 ("view:uniform_parameter:1", lambda p: p["mathematical_problem"]["event"].update(selection="any")),
                 ("domain:radial_comparison", lambda p: p.update(time_window="all_time"))]
        for identity, edit in edits:
            with self.subTest(identity=identity), self.assertRaises(ValidationError):
                check(revised(bundle, identity, edit))

    def test_pending_evidence_keeps_numeric_and_each_step(self):
        output = evaluate(build_chain(), default_registry(lean=False))
        self.assertEqual(output["overall"]["execution_state"], "pending")
        self.assertEqual(output["dimensions"]["numeric_enclosure"]["verdict"], "pass")
        self.assertEqual(output["dimensions"]["error_budget_given_dependency_claims"]["verdict"], "pass")
        self.assertEqual(len(output["steps"]), 2)
        self.assertEqual(len(output["contracts"]), 2)
        self.assertTrue(all(step["dimensions"]["model_consistency"]["verdict"] == "pass" for step in output["steps"]))

    def test_unknown_step_parameter_and_unsupported_plugin_keep_other_steps(self):
        bundle = revised(build_chain(), "view:uniform_parameter:1", lambda p: p.update(gravity={"kind": "Unknown"}))
        output = evaluate(bundle, default_registry(lean=False))
        self.assertEqual(output["overall"]["execution_state"], "pending")
        self.assertEqual(output["steps"][0]["dimensions"]["numeric_enclosure"]["verdict"], "pass")
        self.assertEqual(output["steps"][1]["dimensions"]["numeric_enclosure"]["execution_state"], "pending")
        registry = default_registry(lean=False)
        del registry.links["newtonian.uniform.parameter_change"]
        output = evaluate(build_chain(), registry)
        self.assertEqual(output["overall"]["execution_state"], "unsupported")
        self.assertEqual(output["steps"][0]["dimensions"]["numeric_enclosure"]["verdict"], "pass")

    def test_evidence_integrity_closure_and_shared_dependencies(self):
        def cert(parents):
            body = {"result": {"execution_state": "completed", "verdict": "pass", "details": {}, "evidence_refs": []},
                    "premise_evidence_refs": parents}
            return dict(body, certificate_digest=digest(body))
        shared = cert([])
        left = cert([shared["certificate_digest"]])
        right = cert([shared["certificate_digest"]])
        root = cert([left["certificate_digest"], right["certificate_digest"]])
        closure = validate_evidence_closure([shared, left, right, root], [root["certificate_digest"]])
        self.assertEqual(len(closure["certificate_refs"]), 3)
        with self.assertRaisesRegex(ValidationError, "missing"):
            validate_evidence_closure([left, root], [root["certificate_digest"]])
        tampered = deepcopy(root)
        tampered["result"]["verdict"] = "fail"
        with self.assertRaisesRegex(ValidationError, "differs"):
            validate_evidence_closure([shared, left, tampered], [root["certificate_digest"]])

    def test_semantic_input_is_not_an_inference_premise(self):
        unused = Artifact.create("claim:unused", "claim", "test/1", {"premise_refs": [], "checker_id": "absent"})
        selected = Artifact.create("claim:selected", "claim", "test/1", {"premise_refs": [], "checker_id": "absent", "input_ref": unused.id}, [unused.ref])
        request = Artifact.create("request", "evaluation_request", "test/1", {"claim_ref": selected.id}, [selected.ref])
        result, _, _ = check_claims(Bundle((unused, selected, request), request.ref), [selected.id], Registry())
        self.assertEqual(set(result), {selected.id})


class LeanChainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend = LeanBackend()
        status = cls.backend.status()
        if not status["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(status)
            raise unittest.SkipTest("Lean backend unavailable: " + status["reason"])
        from physhorizon.lean_backend import LeanFreeFallChecker
        cls.registry = default_registry(lean=False)
        cls.registry.register_checker(LeanFreeFallChecker(cls.backend))
        cls.registry.register_checker(LeanUniformChecker(cls.backend))
        cls.registry.register_checker(LeanScalarChainChecker(cls.backend))

    def test_real_two_step_pass_trace_replay_and_stale_version(self):
        bundle = build_chain()
        assessment = evaluate(bundle, self.registry)
        self.assertEqual(assessment["overall"]["verdict"], "pass")
        result = assessment["dimensions"]["horizon_link"]["details"]
        self.assertTrue(result["audit"]["kernel_checked"])
        self.assertIn("CertifiedChainPosition", result["audit"]["statement"])
        self.assertIn("BoundedPath.cons", result["wrapper_source"])
        roots = assessment["evidence_closure"]["root_refs"]
        certificates = assessment["theorem_certificates"] + assessment["composition_certificates"]
        self.assertEqual(validate_evidence_closure(certificates, roots), assessment["evidence_closure"])
        self.assertEqual(len(assessment["theorem_certificates"]), 5)
        self.assertEqual(len(assessment["evidence_closure"]["certificate_refs"]), 10)
        for contract in assessment["contracts"]:
            contributions = contract["contribution_ids"]
            self.assertEqual(len(contributions), 2)
            self.assertTrue(set(roots) <= set(contract["evidence_refs"]))
        self.assertEqual(replay(bundle, assessment, self.registry)["verdict"], "pass")
        changed = revised(bundle, "view:uniform_parameter:1", lambda p: p["gravity"].update(value="9.80659"))
        self.assertEqual(replay(changed, assessment, self.registry)["execution_state"], "stale")
        self.assertTrue(all(value == {"kind": "Unknown"} for value in bundle.get("scenario:free_fall").payload["parameter_slots"].values()))

    def test_three_step_path_and_zero_parameter_change(self):
        for gravities in (("9.80663", "9.8066"), ("9.80665",)):
            with self.subTest(gravities=gravities):
                output = evaluate(build_chain(gravities=gravities), self.registry)
                self.assertEqual(output["overall"]["verdict"], "pass")
                self.assertEqual(len(output["steps"]), 1 + len(gravities))

    def test_single_observation_and_tight_final_budget(self):
        for observables in (("position",), ("impact_time",)):
            with self.subTest(observables=observables):
                output = evaluate(build_chain(observables=observables), self.registry)
                self.assertEqual(output["overall"]["verdict"], "pass")
                self.assertEqual(len(output["contracts"]), 1)
        bundle = revised(build_chain(), "acceptance:chain", lambda p: p["error_limits"]["position"].update(value="0.0001"))
        output = evaluate(bundle, self.registry)
        self.assertEqual(output["dimensions"]["horizon_link"]["verdict"], "pass")
        self.assertEqual(output["overall"]["verdict"], "inconclusive")

    def test_step_budget_does_not_override_broader_final_acceptance(self):
        bundle = revised(build_chain(), "acceptance:uniform_parameter:1",
                         lambda p: p["error_limits"]["position"].update(value="0"))
        output = evaluate(bundle, self.registry)
        self.assertEqual(output["steps"][1]["dimensions"]["error_budget"]["verdict"], "inconclusive")
        self.assertEqual(output["overall"]["verdict"], "pass")

    def test_missing_composer_preserves_proved_leaves(self):
        registry = default_registry(lean=False)
        registry.register_checker(LeanUniformChecker(self.backend))
        from physhorizon.lean_backend import LeanFreeFallChecker
        registry.register_checker(LeanFreeFallChecker(self.backend))
        output = evaluate(build_chain(), registry)
        self.assertEqual(output["dimensions"]["derivation"]["verdict"], "pass")
        self.assertEqual(output["dimensions"]["horizon_link"]["execution_state"], "pending")
        self.assertEqual(output["dimensions"]["error_budget_given_dependency_claims"]["verdict"], "pass")

    def test_understated_composed_bound_rejected_by_lean(self):
        bundle = build_chain(observables=("position",))
        objects = ScalarChainLink(digest({"test": 1})).validate(bundle)
        contract = ErrorContract(bundle.get(objects["request"].payload["source_view_ref"]).ref,
            bundle.get(objects["request"].payload["target_view_ref"]).ref, objects["context"].ref, objects["domain"].ref,
            "radial_position_at_T0", "m", "absolute_difference", F(0), contribution_ids=("test",))
        result = self.registry.checkers[CHECKER_ID].check_composition(bundle, objects, [contract])
        self.assertEqual(result.verdict, "inconclusive")
        self.assertEqual(result.details["reason"], "lean_rejected_candidate")


if __name__ == "__main__":
    unittest.main()
