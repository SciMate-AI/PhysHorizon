"""Public interface regressions and finite-domain algebraic invariants.

Uses unittest without an added testing dependency. These sampled invariants are
not exhaustive formal verification or a generative PBT framework.
"""

from dataclasses import replace
from fractions import Fraction as F
import itertools
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "examples/free_fall"))

from build_bundle import build
from physhorizon.assessment import CheckResult, aggregate
from physhorizon.canonical import canonical_bytes, digest, loads
from physhorizon.contracts import ErrorContract, compose_triangle
from physhorizon.engine import check, default_registry, evaluate, replay
from physhorizon.engine import evaluate as evaluate_with_backends, replay as replay_with_backends
from physhorizon.errors import MissingParameter, ValidationError
from physhorizon.free_fall import DIALECT, calculate_bounds
from physhorizon.intervals import Interval, decimal_endpoint, sqrt_interval
from physhorizon.ir import Artifact, ArtifactRef, Bundle, dependency_order
from physhorizon.plugins import Capability
from physhorizon.quantities import QuantityValue, ScalarType, infer


# Core tests are backend-independent; real Lean has its own integration suite.
def evaluate(bundle, registry=None, precision=60):
    return evaluate_with_backends(bundle, registry if registry is not None else default_registry(lean=False), precision)


def replay(bundle, assessment, registry=None):
    return replay_with_backends(bundle, assessment, registry if registry is not None else default_registry(lean=False))


def revised(bundle, artifact_id, edit):
    """Model an intentional edit and re-pin its downstream closure."""
    artifacts = {}
    for key in dependency_order({item.id: [ref.id for ref in item.input_refs] for item in bundle.artifacts}):
        old = bundle.get(key)
        payload = old.payload
        if key == artifact_id:
            edit(payload)
        artifacts[key] = Artifact.create(key, old.kind, old.dialect, payload,
                                        [artifacts[ref.id].ref for ref in old.input_refs])
    return Bundle(tuple(artifacts.values()), artifacts[bundle.request_ref.id].ref)


class CanonicalTests(unittest.TestCase):
    def test_key_order_and_roundtrip(self):
        fields = [("a", "9.80665"), ("中", ["1/3", {"kind": "Unknown"}]), ("z", True)]
        expected = digest(dict(fields))
        for order in itertools.permutations(fields):
            value = dict(order)
            self.assertEqual(digest(value), expected)
            self.assertEqual(loads(canonical_bytes(value)), value)

    def test_reject_ambiguous_json(self):
        for text in ('{"x":1,"x":2}', '{"value": 0.1}', '{"value": NaN}', '{"value": Infinity}'):
            with self.subTest(text=text), self.assertRaises(ValidationError):
                loads(text)
        with self.assertRaises(ValidationError):
            canonical_bytes({"x": float("nan")})

    def test_envelope_isolation_and_metadata(self):
        payload = {"slots": {"x": {"kind": "Unknown"}}}
        artifact = Artifact.create("s", "scenario", "test/1", payload, metadata={"author": "a"})
        original = artifact.digest
        payload["slots"]["x"] = "0"
        detached = artifact.payload
        detached.clear()
        self.assertEqual(artifact.digest, original)
        same = Artifact.create("s", "scenario", "test/1", artifact.payload, metadata={"author": "b"})
        self.assertEqual(same.digest, original)
        self.assertEqual(Artifact.from_dict(artifact.to_dict()), artifact)

    def test_invalid_envelope_shapes(self):
        artifact = Artifact.create("q", "evaluation_request", "test/1", {})
        for invalid in (None, [], 0):
            value = artifact.to_dict()
            value["metadata"] = invalid
            with self.subTest(metadata=invalid), self.assertRaises(ValidationError):
                Artifact.from_dict(value)
        with self.assertRaises(ValidationError):
            Artifact.create("q", "evaluation_request", "test/1", {}, [{"id": "bad"}])


class GraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = build()

    def test_stored_bundle_matches_builder(self):
        stored = Bundle.load(ROOT / "examples/free_fall/bundle.json")
        self.assertEqual(stored.to_dict(), self.bundle.to_dict())
        roundtrip = Bundle.from_dict(loads(canonical_bytes(stored.to_dict())))
        self.assertEqual(roundtrip.to_dict(), stored.to_dict())

    def test_dangling_version_and_duplicates(self):
        request = self.bundle.resolve(self.bundle.request_ref)
        with self.assertRaisesRegex(ValidationError, "requires"):
            Bundle(tuple(item for item in self.bundle.artifacts if item.id != "source:question"), request.ref)
        with self.assertRaisesRegex(ValidationError, "unique"):
            Bundle(self.bundle.artifacts + (request,), request.ref)
        old = self.bundle.get("context:vacuum_radial")
        payload = old.payload
        payload["parameters"]["H"]["value"] = "101"
        changed = Artifact.create(old.id, old.kind, old.dialect, payload, old.input_refs)
        with self.assertRaisesRegex(ValidationError, "older version"):
            Bundle(tuple(changed if item.id == old.id else item for item in self.bundle.artifacts), request.ref)

    def test_payload_refs_must_be_pinned(self):
        artifact = Artifact.create("q", "evaluation_request", "test/1", {"context_ref": "c"})
        with self.assertRaisesRegex(ValidationError, "c"):
            Bundle((artifact,), artifact.ref)

    def test_cycles_and_valid_order(self):
        with self.assertRaisesRegex(ValidationError, "Cyclic"):
            dependency_order({"a": ["b"], "b": ["a"]})
        rng = random.Random(193)
        for count in range(1, 40):
            keys = [f"n{n:02d}" for n in range(count)]
            graph = {key: [parent for parent in keys[:index] if rng.randrange(4) == 0] for index, key in enumerate(keys)}
            order = dependency_order(graph)
            positions = {key: index for index, key in enumerate(order)}
            self.assertEqual(len(positions), count)
            for key, parents in graph.items():
                self.assertTrue(all(positions[parent] < positions[key] for parent in parents))
            self.assertEqual(order, dependency_order(dict(reversed(list(graph.items())))))

    def test_digest_tampering(self):
        value = self.bundle.to_dict()
        value["artifacts"][0]["payload"]["extra"] = True
        with self.assertRaisesRegex(ValidationError, "content changed"):
            Bundle.from_dict(value)


class NumericTests(unittest.TestCase):
    def test_sqrt_and_outward_rounding_domain(self):
        for numerator, denominator in itertools.product(range(30), range(1, 18)):
            x = F(numerator, denominator)
            low_precision = None
            for digits in (1, 2, 9):
                interval = sqrt_interval(x, digits)
                self.assertLessEqual(interval.lower**2, x)
                self.assertGreaterEqual(interval.upper**2, x)
                self.assertLessEqual(interval.upper - interval.lower, F(1, 10**digits))
                if low_precision:
                    self.assertGreaterEqual(interval.lower, low_precision.lower)
                    self.assertLessEqual(interval.upper, low_precision.upper)
                low_precision = interval
            for sign in (-1, 1):
                value = x * sign
                lo, hi = F(decimal_endpoint(value, 5)), F(decimal_endpoint(value, 5, upper=True))
                self.assertLessEqual(lo, value)
                self.assertGreaterEqual(hi, value)
                self.assertLessEqual(hi - lo, F(1, 10**5))

    def test_interval_judgment_against_set_oracle(self):
        pairs = list(itertools.combinations_with_replacement(range(-3, 4), 2))
        for (lo, hi), (al, au) in itertools.product(pairs, pairs):
            # Half-grid witnesses capture overlap for integer endpoints.
            actual, allowed = set(range(2 * lo, 2 * hi + 1)), set(range(2 * al, 2 * au + 1))
            expected = "pass" if actual <= allowed else "fail" if actual.isdisjoint(allowed) else "inconclusive"
            self.assertEqual(Interval(F(lo), F(hi)).assess(Interval(F(al), F(au))), expected)

    def test_dimensions_frames_unknowns(self):
        with self.assertRaises(MissingParameter):
            QuantityValue.from_dict({"kind": "Unknown"}).require_exact("density", "kg")
        variables = {"a": ScalarType((F(1), F(0), F(0)), "distance", "frame1"),
                     "b": ScalarType((F(0), F(1), F(0)), "duration", "frame1")}
        expression = {"op": "eq", "args": [{"var": "a"}, {"var": "b"}]}
        with self.assertRaisesRegex(ValidationError, "Dimension mismatch"):
            infer(expression, variables)
        expression["op"] = "add"
        variables["b"] = replace(variables["a"], frame="frame2")
        with self.assertRaisesRegex(ValidationError, "Frame mismatch"):
            infer(expression, variables)
        variables["b"] = replace(variables["a"], quantity_kind="other_kind")
        with self.assertRaisesRegex(ValidationError, "quantity kinds"):
            infer(expression, variables)

    def test_free_fall_bounds_across_parameter_grid(self):
        for height, radius, gravity in itertools.product((F(1, 10), F(100), F(10000)), (F(1000000), F(6371000)), (F(1), F(196133, 20000))):
            position = calculate_bounds(height, radius, gravity, 30)["error_intervals"]["position"].upper
            # Independently expanded identity and limiting bound.
            self.assertEqual(position, height**2 * (2 * radius + height) / (radius + height)**2)
            self.assertGreater(position, 0)
            self.assertLess(position, height)
            self.assertLessEqual(position, 2 * height**2 / radius)


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.refs = [ArtifactRef(name, digest({"name": name})) for name in ("a", "b", "c", "d", "scope", "domain")]

    def contract(self, i, upper):
        return ErrorContract(self.refs[i], self.refs[i + 1], self.refs[4], self.refs[5], "position", "m",
                             "absolute_difference", F(upper), contribution_ids=(str(i),))

    def test_associativity_and_triangle_witnesses(self):
        a, b, c = (self.contract(index, F(index + 1, 10)) for index in range(3))
        self.assertEqual(compose_triangle(compose_triangle(a, b), c), compose_triangle(a, compose_triangle(b, c)))
        for x, y, z in itertools.product(range(-2, 3), repeat=3):
            left, right = replace(a, upper_bound=F(abs(x - y))), replace(b, upper_bound=F(abs(y - z)))
            self.assertLessEqual(abs(x - z), compose_triangle(left, right).upper_bound)

    def test_reject_incompatible_contracts_and_double_counting(self):
        a, b = self.contract(0, 1), self.contract(1, 2)
        for changed in (replace(b, source=self.refs[0]), replace(b, unit="s"), replace(b, observable="velocity"),
                        replace(b, context=self.refs[0]), replace(b, domain=self.refs[0]), replace(b, contribution_ids=("0",))):
            with self.subTest(changed=changed), self.assertRaises(ValidationError):
                compose_triangle(a, changed)
        with self.assertRaisesRegex(ValidationError, "single-valued"):
            replace(a, comparison_semantics="existential_relation")


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = build()

    def test_unknown_source_and_scoped_completion(self):
        before = self.bundle.to_dict()
        output = evaluate(self.bundle)
        self.assertEqual(self.bundle.to_dict(), before)
        self.assertTrue(all(value == {"kind": "Unknown"} for value in self.bundle.get("scenario:free_fall").payload["parameter_slots"].values()))
        for dimension in ("model_consistency", "law_instantiation", "numeric_enclosure", "error_budget_given_dependency_claims"):
            self.assertEqual(output["dimensions"][dimension]["verdict"], "pass")
        self.assertEqual(output["overall"]["execution_state"], "pending")
        self.assertIsNone(output["overall"]["verdict"])
        self.assertEqual(len(output["contracts"]), 2)
        self.assertEqual(replay(self.bundle, output)["verdict"], "pass")
        self.assertEqual(evaluate(self.bundle), output)

    def test_numeric_profile_can_complete(self):
        def select(p):
            p["evidence_profile"] = "numeric_contract_only"
            p["required_dimensions"] = ["numeric_enclosure", "error_budget_given_dependency_claims"]
        bundle = revised(self.bundle, "acceptance:free_fall", select)
        self.assertEqual(evaluate(bundle)["overall"]["verdict"], "pass")

    def test_tighter_upper_bound_is_inconclusive_not_false(self):
        bundle = revised(self.bundle, "acceptance:free_fall", lambda p: p["error_limits"]["position"].update(value="0.00001"))
        self.assertEqual(evaluate(bundle)["dimensions"]["error_budget_given_dependency_claims"]["verdict"], "inconclusive")

    def test_missing_exact_parameter(self):
        bundle = revised(self.bundle, "context:vacuum_radial", lambda p: p["parameters"].update(H={"kind": "Unknown"}))
        result = evaluate(bundle)
        self.assertEqual(result["dimensions"]["numeric_enclosure"]["execution_state"], "pending")
        self.assertEqual(result["dimensions"]["law_instantiation"]["verdict"], "pass")
        self.assertEqual(result["enclosures"], {})

    def test_units_laws_domains_and_missing_theorems_rejected(self):
        edits = [("context:vacuum_radial", lambda p: p["parameters"]["H"].update(unit="s")),
                 ("context:vacuum_radial", lambda p: p["parameters"]["R"].update(value="0")),
                 ("view:constant_gravity", lambda p: p["mathematical_problem"]["initial_conditions"].update(v={"rational": "1"})),
                 ("view:constant_gravity", lambda p: p["interpretation"].update(particle_entity_id="entity:earth", source_entity_id="entity:body")),
                 ("domain:radial_comparison", lambda p: p.update(time_window="all_time")),
                 ("claim:position_comparison", lambda p: p.update(premise_refs=[])),
                 ("acceptance:free_fall", lambda p: p.update(required_dimensions=["numeric_enclosure"]))]
        for key, edit in edits:
            with self.subTest(key=key), self.assertRaises(ValidationError):
                check(revised(self.bundle, key, edit))

    def test_conflicting_scenario_has_no_confirmed_model(self):
        def edit(p):
            contradiction = dict(p["assertions"][0], id="assertion:opposite", declared_polarity="negative")
            p["assertions"].append(contradiction)
        with self.assertRaisesRegex(ValidationError, "consistent scenario"):
            evaluate(revised(self.bundle, "scenario:free_fall", edit))

    def test_replay_versions_and_tampering(self):
        result = evaluate(self.bundle)
        changed = revised(self.bundle, "context:vacuum_radial", lambda p: p["parameters"]["H"].update(value="101"))
        self.assertEqual(replay(changed, result)["execution_state"], "stale")
        result["overall"]["verdict"] = "pass"
        with self.assertRaisesRegex(ValidationError, "does not match"):
            replay(self.bundle, result)

    def test_unrelated_artifact_and_audit_metadata_do_not_change_result(self):
        original = evaluate(self.bundle)
        extra = Artifact.create("unrelated", "note", "other/1", {"text": "outside request"})
        expanded = Bundle(self.bundle.artifacts + (extra,), self.bundle.request_ref)
        self.assertEqual(evaluate(expanded), original)
        old = self.bundle.get("source:question")
        annotated = Artifact.create(old.id, old.kind, old.dialect, old.payload, old.input_refs, {"author": "audit"})
        metadata_changed = Bundle(tuple(annotated if item.id == old.id else item for item in self.bundle.artifacts), self.bundle.request_ref)
        self.assertEqual(evaluate(metadata_changed), original)

    def test_incompatible_checker_cannot_discharge_formal_claims(self):
        class CandidateChecker:
            capability = Capability("lean4.free_fall", "test-only", digest({"checker": "candidate"}), (DIALECT,), ("candidate_solution",), ())

            def check(self, *args):
                raise AssertionError("Must not dispatch incompatible capability")

        registry = default_registry(lean=False)
        registry.register_checker(CandidateChecker())
        self.assertEqual(evaluate(self.bundle, registry)["overall"]["execution_state"], "unsupported")

    def test_pending_cannot_erase_fail_or_independent_pass(self):
        results = {"a": CheckResult.passed(), "b": CheckResult.pending("not_executed")}
        self.assertEqual(aggregate(results, ["a"]).verdict, "pass")
        self.assertIsNone(aggregate(results, ["a", "b"]).verdict)
        results["c"] = CheckResult("completed", "fail")
        self.assertEqual(aggregate(results, ["b", "c"]).verdict, "fail")

    def test_unsupported_dialect(self):
        request = Artifact.create("q", "evaluation_request", "other/1", {"plugin_id": "unknown"})
        self.assertEqual(evaluate(Bundle((request,), request.ref))["overall"]["execution_state"], "unsupported")

    def test_registered_checker_dispatch_and_certificates(self):
        # Test-only checker verifies dispatch; it is never a shipped physics proof.
        class TestChecker:
            capability = Capability("lean4.free_fall", "test-only", digest({"checker": "unit_test"}), (DIALECT,), ("formal_proof",), ("test_stub",))

            def check(self, claim, bundle, premise_results):
                return CheckResult.passed(test_only=True, exact_claim_digest=claim.digest)

        registry = default_registry(lean=False)
        registry.register_checker(TestChecker())
        output = evaluate(self.bundle, registry)
        self.assertEqual(output["overall"]["verdict"], "pass")
        self.assertEqual(len(output["theorem_certificates"]), 4)
        for cert in output["theorem_certificates"]:
            self.assertEqual(cert["claim"]["digest"], self.bundle.get(cert["claim"]["id"]).digest)
            if self.bundle.get(cert["claim"]["id"]).payload["premise_refs"]:
                self.assertTrue(cert["premise_evidence_refs"])
        self.assertEqual(replay(self.bundle, output)["execution_state"], "stale")
        self.assertEqual(replay(self.bundle, output, registry)["verdict"], "pass")


class CliTests(unittest.TestCase):
    def test_cli_execution_replay_and_structured_error(self):
        environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        prefix = [sys.executable, "-m", "physhorizon"]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "assessment.json"
            process = subprocess.run(prefix + ["run", str(ROOT / "examples/free_fall/bundle.json"), "--output", str(output)],
                                     env=environment, capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            assessment = loads(output.read_text())
            ready = next(capability for capability in assessment["runtime"]["capabilities"]
                         if capability["plugin_id"] == "lean4.free_fall")
            # Both environments are supported. Actual kernel integration is mandatory
            # in test_lean when PHYSHORIZON_REQUIRE_LEAN=1 is set.
            self.assertTrue(ready["implementation_digest"].startswith("sha256:"))
            if assessment["dimensions"]["derivation"]["execution_state"] == "completed":
                self.assertEqual(assessment["overall"]["verdict"], "pass")
            else:
                self.assertEqual(assessment["overall"]["execution_state"], "pending")
            process = subprocess.run(prefix + ["replay", str(ROOT / "examples/free_fall/bundle.json"), str(output)],
                                     env=environment, capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(loads(process.stdout)["verdict"], "pass")
            broken = Path(temporary) / "duplicate.json"
            broken.write_text('{"artifacts":[],"artifacts":[]}')
            process = subprocess.run(prefix + ["check", str(broken)], env=environment, capture_output=True, text=True)
            self.assertEqual(process.returncode, 2)
            self.assertEqual(loads(process.stderr)["error"]["code"], "duplicate_key")


if __name__ == "__main__":
    unittest.main()
