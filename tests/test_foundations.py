"""Foundational semantics, independent algebra oracles, and real Lean integrations."""

from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
import importlib.util
import itertools
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "examples/free_fall"))

from build_bundle import build
from build_chain import build_chain
from physhorizon.acceptance import policy
from physhorizon.canonical import digest
from physhorizon.contracts import ErrorContract, SensitivityContract, push_forward
from physhorizon.engine import check, default_registry, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.ir import ArtifactRef, Bundle
from physhorizon.lean_backend import LeanBackend
from physhorizon.migration import revise_bundle, with_acceptance
from physhorizon.packages import TheorySignature
from physhorizon.poisson import bernstein_candidate, fem_bubble, solve_exact
from physhorizon.polynomial import compose, derivative, enclosure, evaluate as poly_eval, polynomial
from physhorizon.quantities import dimension_unit, unit_dimension


def builder(name):
    spec = importlib.util.spec_from_file_location("builder_" + name, ROOT / "examples" / name / "build_bundle.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scalar_builder = builder("scalar_pipeline")
poisson_builder = builder("poisson1d")
probability_builder = builder("probability")
library_builder = builder("library")


class FoundationTests(unittest.TestCase):
    def test_report_only_acceptance_has_no_invented_budget(self):
        for bundle in (build(), build_chain()):
            request = bundle.resolve(bundle.request_ref)
            units = {"position": "m", "impact_time": "s"}
            report = with_acceptance(bundle, policy(request.payload["context_ref"], units))
            output = evaluate(report, default_registry(lean=False))
            self.assertEqual(output["evaluation_mode"], "guarantees")
            self.assertIsNone(output["acceptance"])
            self.assertIsNone(output["conditional_numeric_verdict"])
            self.assertNotIn("error_budget", output["dimensions"])
            self.assertEqual(len(output["contracts"]), 2)
            self.assertEqual(output["dimensions"]["numeric_enclosure"]["verdict"], "pass")

    def test_policy_cannot_omit_budget_or_weaken_formal_profile(self):
        payload = policy("c", {"value": "m"})
        payload["required_dimensions"].append("error_budget")
        from physhorizon.acceptance import validate_policy
        with self.assertRaises(ValidationError):
            validate_policy(payload, "c", ["value"], {"value": "m"})
        for limit in ({}, {"value": "-1"}, {"value": 1.0}):
            with self.assertRaises(ValidationError):
                policy("c", {"value": "m"}, limit)

    def test_seven_si_dimensions_and_composition_roundtrip(self):
        for name in ("N", "J", "Pa", "W", "C", "V", "T", "kg*m^2/s^2", "J/kg", "K", "mol", "cd"):
            dimensions = unit_dimension(name)
            self.assertEqual(len(dimensions), 7)
            self.assertEqual(unit_dimension(dimension_unit(dimensions)), dimensions)
        self.assertEqual(unit_dimension("J/kg"), unit_dimension("m^2/s^2"))
        for powers in itertools.product(range(-2, 3), repeat=3):
            dimensions = tuple(powers) + (0,) * 4
            self.assertEqual(unit_dimension(dimension_unit(dimensions)), dimensions)
        for invalid in ("m//s", "m s", "Celsius", "m^1/2", "m^99", "", None):
            with self.assertRaises(ValidationError):
                unit_dimension(invalid)

    def test_polynomial_interval_and_composition_oracle(self):
        for coefficients in itertools.product((F(-1), F(0), F(2, 3)), repeat=4):
            domain = __import__("physhorizon.intervals", fromlist=["Interval"]).Interval(F(-2), F(3, 2))
            interval = enclosure(coefficients, domain)
            for x in (F(-2), F(-1), F(0), F(1), F(3, 2)):
                value = sum((coefficient*x**i for i, coefficient in enumerate(coefficients)), F(0))
                self.assertLessEqual(interval.lower, value)
                self.assertLessEqual(value, interval.upper)
                q = (F(1), F(-1, 3), F(2))
                self.assertEqual(poly_eval(compose(q, coefficients), x), poly_eval(q, value))

    def test_sensitivity_units_and_realisable_error_oracle(self):
        refs = [ArtifactRef(str(i), digest({"i": i})) for i in range(7)]
        for a, b, slope in itertools.product((F(-2), F(0), F(1, 3)), repeat=3):
            error = ErrorContract(refs[0], refs[1], refs[4], refs[5], "velocity", "m/s", "absolute_difference", abs(a-b), contribution_ids=("parameter",))
            sensitivity = SensitivityContract(*refs[:4], refs[4], refs[5], refs[6], "velocity", "momentum", "m/s", "kg*m/s", abs(slope))
            result = push_forward(error, sensitivity)
            self.assertLessEqual(abs(slope*a - slope*b), result.upper_bound)
            self.assertEqual(result.contribution_ids, error.contribution_ids)
            self.assertEqual(unit_dimension(sensitivity.constant_unit), unit_dimension("kg"))
            self.assertIn(refs[6], result.premise_refs)
            with self.assertRaises(ValidationError):
                push_forward(error, replace(sensitivity, input_unit="s"))

    def test_scalar_domain_and_dimension_corruption(self):
        bundle = scalar_builder.example()
        for identity, edit in (("domain", lambda p: p["interval"].update(upper="2")),
                               ("f", lambda p: p["coefficient_units"].__setitem__(1, "kg")),
                               ("observable", lambda p: p.update(input_unit="kg"))):
            payload = bundle.get(identity).payload
            edit(payload)
            with self.subTest(identity=identity), self.assertRaises(ValidationError):
                check(revise_bundle(bundle, {identity: payload})[0])

    def test_migration_rebinds_downstream_and_keeps_history(self):
        bundle = scalar_builder.example()
        original = bundle.to_dict()
        payload = bundle.get("g").payload
        payload["coefficients"][0] = "1/100"
        updated, record = revise_bundle(bundle, {"g": payload})
        self.assertEqual(bundle.to_dict(), original)
        self.assertNotEqual(updated.request_ref, bundle.request_ref)
        changed_ids = {item["after"]["id"] for item in record["changes"]}
        self.assertIn("claim", changed_ids)
        self.assertIn("link", changed_ids)
        self.assertNotIn("scenario", changed_ids)
        self.assertEqual(record["migration_digest"], digest({k: v for k, v in record.items() if k != "migration_digest"}))
        self.assertEqual(check(updated)["verdict"], "pass")

    def test_manifest_requirements_and_signatures(self):
        registry = default_registry(lean=False)
        requirement = {"plugin_id": "scalar.polynomial_pipeline", "dialect": "physhorizon.scalar_polynomial/0.1", "produces": ["domain_restriction"]}
        self.assertEqual(registry.requirements([requirement]).verdict, "pass")
        self.assertEqual(registry.requirements([dict(requirement, version="999")]).execution_state, "unsupported")
        signature = TheorySignature.from_dict({"package_id": "classical", "version": "0.1.0", "concepts": ["state"],
            "laws": ["newton"], "theorems": ["momentum"], "observables": ["velocity"]})
        successor = TheorySignature.from_dict(dict(signature.to_dict(), version="0.2.0", laws=["newton", "hamilton"]))
        self.assertTrue(signature.compare(successor)["compatible_extension"])
        self.assertEqual(TheorySignature.from_dict(signature.to_dict()), signature)
        self.assertFalse(successor.compare(signature)["compatible_extension"])
        bundle = scalar_builder.example()
        payload = bundle.resolve(bundle.request_ref).payload
        payload["plugin_requirements"] = [dict(requirement, version="999")]
        result = evaluate(revise_bundle(bundle, {bundle.request_ref.id: payload})[0], registry)
        self.assertEqual(result["overall"]["execution_state"], "unsupported")

    def test_poisson_adapter_exactness_and_bad_boundary(self):
        forcing = polynomial(["0", "6"])
        exact = solve_exact(forcing, F(0), F(0))
        self.assertEqual(exact, (F(0), F(1), F(0), F(-1)))
        surrogate = bernstein_candidate(["0", "1/3", "2/3", "0"])
        self.assertEqual(polynomial(surrogate["coefficients"]), exact)
        fem = fem_bubble(forcing)
        self.assertEqual(F(fem["producer"]["load"])/F(fem["producer"]["stiffness"]), F(3, 2))
        bundle = poisson_builder.build_poisson()
        payload = bundle.get("candidate").payload
        payload["coefficients"][0] = "1/100"
        with self.assertRaisesRegex(ValidationError, "boundary"):
            check(revise_bundle(bundle, {"candidate": payload})[0])
        payload = bundle.get("problem").payload
        payload["boundary"]["right"] = "1"
        with self.assertRaises(ValidationError):
            check(revise_bundle(bundle, {"problem": payload})[0])

    def test_all_new_bundles_match_builders(self):
        for path, bundle in (("scalar_pipeline/bundle.json", scalar_builder.example()),
                             ("poisson1d/fem.bundle.json", poisson_builder.build_poisson()),
                             ("poisson1d/surrogate.bundle.json", poisson_builder.build_poisson(candidate=bernstein_candidate(["0", "1/3", "2/3", "0"]))),
                             ("probability/bundle.json", probability_builder.build_probability()),
                             ("library/bundle.json", library_builder.build_library())):
            self.assertEqual(Bundle.load(ROOT / "examples" / path).to_dict(), bundle.to_dict())

    def test_probability_union_bound_oracle_and_invalid_spaces(self):
        from physhorizon.probability import FiniteProbabilityLink, calculate
        base = probability_builder.build_probability()
        plugin = FiniteProbabilityLink(digest({"test": "oracle"}))
        for endpoint in ("0", "1", "2"):
            bundle = probability_builder.build_probability(values=[{"ordinary": "0", "tail": "0"},
                {"ordinary": "1/100", "tail": "1"}, {"ordinary": "1/50", "tail": endpoint}])
            result = calculate(plugin.validate(bundle))
            self.assertLessEqual(result["actual_failure"], result["failure_bound"])
        for identity, change in (("space", lambda p: p["probabilities"].update(tail="1/5")),
                                 ("view:1", lambda p: p["values"].pop("tail")),
                                 ("link", lambda p: p["edges"][1].update(contribution_id="0"))):
            payload = base.get(identity).payload
            change(payload)
            with self.assertRaises(ValidationError):
                check(revise_bundle(base, {identity: payload})[0])

    def test_domain_restriction_preserves_guarantee_and_rejects_extension(self):
        from physhorizon.domains import ClosedIntervalDomain, restrict_contract
        from physhorizon.intervals import Interval
        refs = [ArtifactRef(str(i), digest({"i": i})) for i in range(7)]
        parent = ClosedIntervalDomain(refs[3], refs[2], "t", "s", Interval(F(0), F(2)))
        child = ClosedIntervalDomain(refs[4], refs[2], "t", "s", Interval(F(1), F(1)))
        contract = ErrorContract(refs[0], refs[1], refs[2], refs[3], "height", "m", "absolute_difference", F(1, 100), contribution_ids=("a",))
        result = restrict_contract(contract, parent, child, refs[5])
        self.assertEqual(result.upper_bound, contract.upper_bound)
        self.assertEqual(result.contribution_ids, contract.contribution_ids)
        self.assertEqual(result.domain, child.ref)
        self.assertIn(refs[5], result.premise_refs)
        with self.assertRaises(ValidationError):
            restrict_contract(contract, parent, replace(child, interval=Interval(F(1), F(3))), refs[5])
        with self.assertRaises(ValidationError):
            restrict_contract(contract, parent, replace(child, unit="m"), refs[5])

    def test_library_is_parameter_and_tolerance_free(self):
        output = evaluate(library_builder.build_library(), default_registry(lean=False))
        self.assertIsNone(output["acceptance"])
        self.assertEqual(output["contracts"], [])
        self.assertEqual(output["enclosures"], {})
        self.assertNotIn("numeric_enclosure", output["dimensions"])
        self.assertEqual(output["overall"]["execution_state"], "pending")

    def test_cli_report_override_persists_effective_request(self):
        import json
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            output, effective = target / "assessment.json", target / "request.json"
            environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
            process = subprocess.run([sys.executable, "-m", "physhorizon", "run", str(ROOT / "examples/free_fall/acceleration.bundle.json"),
                "--guarantees", "--bundle-output", str(effective), "--output", str(output)], cwd=ROOT, env=environment, capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            result = json.loads(output.read_text())
            self.assertIsNone(result["acceptance"])
            self.assertEqual(Bundle.load(effective).request_ref.to_dict(), result["request_ref"])


class LeanFoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = default_registry()
        cls.backend = cls.registry.checkers["lean4.free_fall"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Lean unavailable")

    def test_guarantee_independent_of_arbitrary_tolerances(self):
        bundle = scalar_builder.example()
        report = evaluate(bundle, self.registry)
        self.assertEqual(report["overall"]["verdict"], "pass")
        self.assertIsNone(report["acceptance"])
        self.assertTrue(report["theorem_certificates"][0]["result"]["details"]["audit"]["kernel_checked"])
        for limit, expected in (("1/100", "pass"), ("1/100000", "inconclusive")):
            updated = with_acceptance(bundle, policy("context", {"value": "J/kg"}, {"value": limit}))
            output = evaluate(updated, self.registry)
            self.assertEqual(output["guarantee"]["verdict"], "pass")
            self.assertEqual(output["acceptance"]["verdict"], expected)
            self.assertEqual(output["contracts"][0]["upper_bound"], report["contracts"][0]["upper_bound"])
            self.assertEqual(output["theorem_certificates"], report["theorem_certificates"])
        self.assertEqual(replay(bundle, report, self.registry)["verdict"], "pass")

    def test_signed_nonlinear_and_point_domains(self):
        cases = [(["0", "1", "-1/3"], ["1/100", "1", "-1/3"], ["-1", "2"], ["-1/2", "1/2"], ["2", "-3", "1/2"]),
                 (["0", "-1"], ["0", "-1"], ["-2", "2"], ["0", "0"], ["1", "0", "1"]),
                 (["0", "1"], ["0", "2"], ["-1", "1"], ["-1", "1"], ["0"])]
        for args in cases:
            output = evaluate(scalar_builder.build_scalar(*args), self.registry)
            self.assertEqual(output["overall"]["verdict"], "pass")
        self.assertEqual(output["contracts"][0]["upper_bound"], "0")

    def test_poisson_two_adapters_and_replay(self):
        for candidate in (None, bernstein_candidate(["0", "1/3", "2/3", "0"])):
            bundle = poisson_builder.build_poisson(candidate=candidate)
            output = evaluate(bundle, self.registry)
            self.assertEqual(output["overall"]["verdict"], "pass")
            self.assertTrue(output["solver_evidence"]["boundary_checked"])
            self.assertEqual(replay(bundle, output, self.registry)["verdict"], "pass")
            if candidate:
                self.assertTrue(all(F(contract["upper_bound"]) == 0 for contract in output["contracts"]))
        bundle = poisson_builder.build_poisson(forcing=("2",), candidate=bernstein_candidate(["1", "2", "2"]), boundary=("1", "2"))
        self.assertEqual(evaluate(bundle, self.registry)["overall"]["verdict"], "pass")

    def test_missing_backend_and_corrupted_solver_claim(self):
        bundle = poisson_builder.build_poisson()
        pending = evaluate(bundle, default_registry(lean=False))
        self.assertEqual(pending["overall"]["execution_state"], "pending")
        self.assertEqual(pending["dimensions"]["numeric_enclosure"]["verdict"], "pass")
        exact = evaluate(poisson_builder.build_poisson(candidate=bernstein_candidate(["0", "1/3", "2/3", "0"])), self.registry)
        payload = bundle.get("problem").payload
        payload["forcing"] = ["0", "12"]
        changed = revise_bundle(bundle, {"problem": payload})[0]
        result = evaluate(changed, self.registry)
        self.assertEqual(result["guarantee"]["verdict"], "pass")
        self.assertEqual(replay(changed, exact, self.registry)["execution_state"], "stale")
        self.assertNotEqual(result["solver_evidence"]["exact_solution_coefficients"], exact["solver_evidence"]["exact_solution_coefficients"])

    def test_kernel_rejects_understated_polynomial_bound(self):
        from physhorizon.lean_scalar import HEADER, absolute_range, audit, range_proof
        from physhorizon.intervals import Interval
        source = HEADER + "abbrev DOMAIN_LO : ℝ := (0 : ℝ)/1\nabbrev DOMAIN_HI : ℝ := (1 : ℝ)/1\n"
        code, interval = range_proof("bad", (F(1),), Interval(F(0), F(1)))
        source += code + absolute_range("bad", interval, F(0))
        result = self.backend.check_source(audit(source, "True", "True.intro", digest({"bad": "understated"})), digest({"bad": "understated"}))
        self.assertNotEqual(result.verdict, "pass")

    def test_probability_correlated_path_and_certified_rejection(self):
        bundle = probability_builder.build_probability()
        output = evaluate(bundle, self.registry)
        self.assertEqual(output["overall"]["verdict"], "pass")
        contract = output["probabilistic_contracts"][0]
        self.assertEqual(contract["failure_probability_bound"], "1/5")
        self.assertEqual(contract["actual_failure_probability"], "1/10")
        rejected = with_acceptance(bundle, policy("context", {"failure_probability": "1"}, {"failure_probability": "1/20"}))
        result = evaluate(rejected, self.registry)
        self.assertEqual(result["guarantee"]["verdict"], "pass")
        self.assertEqual(result["acceptance"]["verdict"], "fail")
        self.assertEqual(replay(bundle, output, self.registry)["verdict"], "pass")

    def test_probability_understated_leaf_is_not_formal_evidence(self):
        edges = [{"upper_bound": "1/100", "failure_limit": "0", "contribution_id": str(i)} for i in range(2)]
        output = evaluate(probability_builder.build_probability(edges=edges), self.registry)
        self.assertNotEqual(output["dimensions"]["horizon_link"]["verdict"], "pass")

    def test_universal_library_theorems_have_actual_proofs(self):
        bundle = library_builder.build_library()
        output = evaluate(bundle, self.registry)
        self.assertEqual(output["overall"]["verdict"], "pass")
        self.assertIsNone(output["acceptance"])
        self.assertEqual(len(output["theorem_certificates"]), 6)
        for certificate in output["theorem_certificates"]:
            audit = certificate["result"]["details"]["audit"]
            self.assertTrue(audit["kernel_checked"])
            self.assertIn("∀", audit["statement"])
        self.assertEqual(replay(bundle, output, self.registry)["verdict"], "pass")
