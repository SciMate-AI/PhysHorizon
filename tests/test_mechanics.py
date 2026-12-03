"""Exact phase invariants, semantic boundaries and actual mechanics proofs."""
from fractions import Fraction as F
import os
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon import Bundle, evaluate, replay
from physhorizon.engine import check, default_registry
from physhorizon.errors import ValidationError
from physhorizon.lean_scalar import HEADER, audit, literal
from physhorizon.migration import revise_bundle
from physhorizon.oscillator import build_oscillator, HarmonicMotionLink, harmonic_source
from physhorizon.theory_catalog import build_catalog, CATALOGS


def edit(bundle, key, fn):
    p = bundle.get(key).payload
    fn(p)
    return revise_bundle(bundle, {key: p})[0]


class MechanicsInvariantTests(unittest.TestCase):
    def test_generated_exact_phase_rotation_invariants(self):
        # Rational points on the unit circle give exact phase changes without
        # duplicating the verifier's symbolic or trigonometric implementation.
        rng = random.Random(1618033)
        reg = default_registry(lean=False)
        for n in range(1, 5):
            for _ in range(12):
                m, w = F(rng.randrange(1, 8), 3), F(rng.randrange(1, 7), 5)
                q = tuple(F(rng.randrange(-5, 6), 7) for _ in range(n))
                v = tuple(F(rng.randrange(-5, 6), 3) for _ in range(n))
                def model(qs, vs):
                    b = build_oscillator(str(m), str(m*w*w), str(w), tuple(map(str, qs)), tuple(map(str, vs)))
                    self.assertEqual(Bundle.from_dict(b.to_dict()).semantic_digest, b.semantic_digest)
                    return evaluate(b, reg)["textbook_model"]
                reference = model(q, v)
                L = [[F(x) for x in row] for row in reference["angular_components"]]
                self.assertTrue(all(L[i][j] == -L[j][i] for i in range(n) for j in range(n)))
                for c, s in ((F(0), F(1)), (F(3, 5), F(4, 5)), (F(-1), F(0))):
                    rotated = model(tuple(a*c + b*s/w for a, b in zip(q, v)),
                                    tuple(-w*a*s + b*c for a, b in zip(q, v)))
                    self.assertEqual(rotated["initial_energy"], reference["initial_energy"])
                    self.assertEqual(rotated["angular_components"], reference["angular_components"])

    def test_known_planar_energy_and_nonzero_angular_momentum(self):
        b = build_oscillator(position=("1", "0"), velocity=("0", "2"))
        r = evaluate(b, default_registry(lean=False))
        self.assertEqual(r["textbook_model"]["initial_energy"], dict(value="8", unit="J"))
        self.assertEqual(r["textbook_model"]["angular_components"], [["0", "4"], ["-4", "0"]])

    def test_parameters_initial_data_phase_and_units_rejected(self):
        b = build_oscillator()
        changes = [
            ("context", lambda p: p["mass"].update(value="0")),
            ("context", lambda p: p["stiffness"].update(value="-8")),
            ("context", lambda p: p["frequency"].update(value="0")),
            ("context", lambda p: p["frequency"].update(value="-2")),
            ("context", lambda p: p["frequency"].update(value="3")),
            ("context", lambda p: p["frequency"].update(unit="Hz")),
            ("context", lambda p: p["stiffness"].update(unit="N")),
            ("context", lambda p: p["initial_velocity"].clear()),
            ("context", lambda p: p["initial_position"][0].update(value="99")),
            ("context", lambda p: p.update(dimension=True)),
            ("context", lambda p: p.update(frame="rotating")),
            ("context", lambda p: p.update(source_refs=[])),
            ("model", lambda p: p["position_coefficients"][0].__setitem__(1, "1")),
            ("model", lambda p: p.update(phase="omega_times_time_plus_pi")),
            ("model", lambda p: p.update(time_origin="1")),
            ("model", lambda p: p.update(views=["newton"])),
            ("model", lambda p: p.update(coefficient_unit="m/s")),
            ("domain", lambda p: p["time"].update(upper="-1")),
            ("horizon", lambda p: p.update(law_id="damped_hooke_force")),
            ("claim", lambda p: p.update(statement_id="other")),
        ]
        for key, fn in changes:
            with self.subTest(key=key, mutation=fn), self.assertRaises(ValidationError):
                check(edit(b, key, fn))

    def test_absent_unknown_or_interval_parameters_are_not_filled(self):
        b = build_oscillator()
        for update in (lambda p: p.pop("frequency"),
                       lambda p: p.update(frequency={"kind": "Unknown"}),
                       lambda p: p.update(frequency=dict(kind="Interval", lower="1", upper="3", unit="s^-1",
                           semantics="validated_enclosure", epistemic_role="measured"))):
            with self.assertRaises(ValidationError):
                check(edit(b, "context", update))

    def test_missing_checker_keeps_context_but_not_certification(self):
        b = build_oscillator()
        r = evaluate(b, default_registry(lean=False))
        self.assertEqual(b.get("scenario").payload["parameter_slots"]["mass"], {"kind": "Unknown"})
        self.assertEqual(r["dimensions"]["model_consistency"]["verdict"], "pass")
        self.assertEqual(r["dimensions"]["law_instantiation"]["execution_state"], "pending")
        self.assertEqual(r["textbook_model"]["certificate_result"]["execution_state"], "pending")
        self.assertIsNone(r["acceptance"])
        self.assertEqual(r["contracts"], [])
        self.assertEqual(r["values"], {})

    def test_catalogue_counts_and_full_hypotheses(self):
        for key, count in (("central_force", 4), ("harmonic_oscillator", 5), ("analytical_1d", 7)):
            b = build_catalog("mechanics." + key)
            self.assertEqual(check(b)["verdict"], "pass")
            self.assertEqual(len(b.resolve(b.request_ref).payload["claim_refs"]), count)
            self.assertEqual(b.get("acceptance").payload["error_limits"], {})
            with self.assertRaises(ValidationError):
                check(edit(b, "package", lambda p: p["signature"].update(version="99.0.0")))
        unique = CATALOGS["mechanics.harmonic_oscillator"][0]["harmonic_uniqueness"][0]
        self.assertIn("q.velocity 0=r.velocity 0", unique)
        self.assertIn("0<m", unique)
        self.assertIn("Hooke", unique)

    def test_revised_model_stales_previous_assessment(self):
        b = build_oscillator()
        reg = default_registry(lean=False)
        r = evaluate(b, reg)
        changed = edit(b, "domain", lambda p: p["time"].update(upper="4"))
        self.assertEqual(replay(changed, r, reg)["execution_state"], "stale")


class LeanMechanicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = default_registry()
        cls.backend = cls.registry.checkers["lean4.harmonic_motion"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN") == "1":
                raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def proved(self, b):
        r = evaluate(b, self.registry)
        self.assertEqual(r["overall"]["verdict"], "pass", [c["result"] for c in r["theorem_certificates"]])
        self.assertTrue(all(c["result"]["details"]["audit"]["kernel_checked"] for c in r["theorem_certificates"]))
        self.assertEqual(replay(b, r, self.registry)["verdict"], "pass")
        return r

    def rejected(self, source, binding):
        result = self.backend.check_source(source, binding)
        self.assertEqual(result.verdict, "inconclusive", result.to_dict())
        self.assertEqual(result.details["reason"], "lean_rejected_candidate")

    def test_all_sixteen_universal_theorems(self):
        for key in ("central_force", "harmonic_oscillator", "analytical_1d"):
            self.proved(build_catalog("mechanics." + key))

    def test_one_through_four_dimensions(self):
        for n in range(1, 5):
            r = self.proved(build_oscillator(position=[str(i-1) for i in range(n)],
                velocity=[str(2-i) for i in range(n)]))
            statement = r["theorem_certificates"][0]["result"]["details"]["audit"]["statement"]
            for key in ("Hooke", "HasType", "angular", "springPotential"):
                self.assertIn(key, statement)
            if n == 1:
                self.assertIn("HamiltonEquations", statement)
                self.assertIn("EulerLagrange", statement)
            self.assertIsNone(r["acceptance"])

    def test_fractional_parameters_zero_state_and_singleton_domain(self):
        self.proved(build_oscillator(mass="3/2", stiffness="2/3", frequency="2/3",
            position=("-1/3",), velocity=("5/7",), duration="7/3"))
        r = self.proved(build_oscillator(position=("0",), velocity=("0",), duration="0"))
        self.assertEqual(r["textbook_model"]["initial_energy"]["value"], "0")

    def test_kernel_rejects_wrong_initial_velocity_and_frequency_law(self):
        b = build_oscillator()
        for key in ("coefficients", "stiffness"):
            o = HarmonicMotionLink("test").validate(b)
            if key == "coefficients":
                o[key] = ((F(1), F(1)),)
            else:
                o[key] += 1
            self.rejected(harmonic_source(o, o["claim"].digest), o["claim"].digest)

    def test_kernel_rejects_wrong_energy_and_angular_constants(self):
        b = build_oscillator(position=("1", "0"), velocity=("0", "2"))
        o = HarmonicMotionLink("test").validate(b)
        source = harmonic_source(o, o["claim"].digest)
        for fragment in (f"springPotential spring motion t={literal(8)}", f"angular mass motion t 0 1={literal(4)}"):
            self.assertIn(fragment, source)
            self.rejected(source.replace(fragment, fragment[:fragment.index("=")+1] + literal(0)), o["claim"].digest)

    def test_kernel_rejects_missing_velocity_or_central_force_hypothesis(self):
        cases = (("mechanics.harmonic_oscillator", "harmonic_uniqueness", "q.velocity 0=r.velocity 0 → "),
                 ("mechanics.central_force", "angular_conservation", "PhysHorizon.Mechanics.Central q force → "))
        for catalogue, theorem, premise in cases:
            statement, proof = CATALOGS[catalogue][0][theorem]
            self.assertIn(premise, statement)
            binding = build_catalog(catalogue, [theorem]).get("claim:" + theorem).digest
            self.rejected(audit(HEADER, statement.replace(premise, ""), proof, binding), binding)


if __name__ == "__main__":
    unittest.main()
