"""Real microscopic/macroscopic semantics, closure bounds and proof rejection."""
import os
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.coarse_graining import build_projection, FiniteMomentLink, calculate, projection_source
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.ir import Bundle
from physhorizon.migration import revise_bundle
from physhorizon.theory_catalog import build_catalog


def example(limits=None):
    return build_projection(["1","3"],["-1","1"],["2","-2"],["1","2","3"],limits)


class MomentProtocolTests(unittest.TestCase):
    def test_unknowns_and_missing_checker_preserve_independent_results(self):
        b=example();self.assertEqual(Bundle.from_dict(b.to_dict()).to_dict(),b.to_dict())
        self.assertTrue(all(x=={"kind":"Unknown"}for x in b.get("scenario").payload["parameter_slots"].values()))
        a=evaluate(b,default_registry(lean=False))
        self.assertEqual(a["dimensions"]["model_consistency"]["verdict"],"pass")
        self.assertEqual(a["dimensions"]["numeric_enclosure"]["verdict"],"pass")
        self.assertEqual(a["dimensions"]["horizon_link"]["execution_state"],"pending")
        self.assertIsNone(a["moment_projection"]["certificate_result"]["verdict"])
        self.assertIsNone(a["acceptance"])

    def test_mismatched_entity_field_units_and_horizon_are_rejected(self):
        b=example()
        for key,fn in [
            ("macro",lambda p:p.update(entity_id="other")),
            ("macro",lambda p:p.update(representation="finite_particles")),
            ("macro_horizon",lambda p:p.update(retained_state=["all_particle_velocities"])),
            ("field",lambda p:p["coefficients"][2].update(unit="s^-2")),
            ("state",lambda p:p["masses"][0].update(value="0")),
            ("state",lambda p:p["positions"].pop()),
            ("domain",lambda p:p.update(semantics="all_times")),
            ("link",lambda p:p.update(observable_alignment="same_name")),
            ("claim",lambda p:p.update(statement_id="other")),
        ]:
            with self.subTest(artifact=key):
                p=b.get(key).payload;fn(p)
                with self.assertRaises(ValidationError):FiniteMomentLink("test").validate(revise_bundle(b,{key:p})[0])


class ActualMomentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=default_registry();cls.backend=cls.registry.checkers["lean4.finite_moment_projection"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def checked(self,b):
        a=evaluate(b,self.registry)
        self.assertEqual(a["guarantee"]["verdict"],"pass",a)
        self.assertTrue(all(c["result"]["details"]["audit"]["kernel_checked"]for c in a["theorem_certificates"]))
        self.assertEqual(replay(b,a,self.registry)["verdict"],"pass")
        return a

    def test_nonuniform_field_and_discarded_kinetic_energy_are_certified(self):
        a=self.checked(example());n=a["moment_projection"]["moments"]
        self.assertEqual(n["position_variance"],"3/4")
        self.assertEqual(n["closure"],"9/4")
        self.assertEqual(n["internal_energy"],"6")
        self.assertEqual([c["upper_bound"]for c in a["contracts"]],["9/4","6"])
        self.assertIsNone(a["acceptance"])

    def test_affine_and_cold_limits_are_exact(self):
        affine=self.checked(build_projection(["1","3"],["-1","1"],["2","-2"],["1","2","0"]))
        cold=self.checked(build_projection(["1","1"],["0","0"],["2","2"],["0","0","3"]))
        self.assertEqual(affine["contracts"][0]["upper_bound"],"0")
        self.assertTrue(all(c["upper_bound"]=="0"for c in cold["contracts"]))

    def test_explicit_acceptance_can_fail_without_destroying_proven_link(self):
        a=self.checked(example({"acceleration":"2","kinetic_energy":"5"}))
        self.assertEqual(a["acceptance"]["verdict"],"fail")
        self.assertEqual(a["dimensions"]["horizon_link"]["verdict"],"pass")

    def test_forged_closure_or_internal_energy_is_rejected_by_lean(self):
        o=FiniteMomentLink("test").validate(example());n=calculate(o)
        from unittest.mock import patch
        for field in ("closure","micro_energy","position_variance","internal_energy"):
            wrong=dict(n);wrong[field]+=1
            with self.subTest(field=field),patch("physhorizon.coarse_graining.calculate",return_value=wrong):
                source=projection_source(o,o["claim"].digest)
            # The closure output is used as an absolute error in the full statement.
            result=self.backend.check_source(source,o["claim"].digest)
            self.assertEqual(result.details.get("reason"),"lean_rejected_candidate",result.to_dict())

    def test_source_revision_invalidates_projection_evidence(self):
        b=example();a=self.checked(b);p=b.get("source").payload;p["revision"]="updated"
        self.assertEqual(replay(revise_bundle(b,{"source":p})[0],a,self.registry)["execution_state"],"stale")

    def test_universal_dynamics_and_probability_conflict_are_kernel_checked(self):
        self.checked(build_catalog("mechanics.coarse_graining"))

    def test_cli_explicit_budget_and_saved_request_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            supplied=path/"supplied.json";effective=path/"effective.json";report=path/"assessment.json"
            supplied.write_text(json.dumps(example().to_dict()))
            environment=dict(os.environ,PYTHONPATH=str(ROOT/"src"))
            run=subprocess.run([sys.executable,"-m","physhorizon","run",str(supplied),
                "--limit","acceleration=2","--limit","kinetic_energy=5",
                "--bundle-output",str(effective),"--output",str(report)],
                cwd=ROOT,env=environment,capture_output=True,text=True,check=True)
            a=json.loads(report.read_text())
            self.assertEqual(a["acceptance"]["verdict"],"fail",run.stdout)
            self.assertEqual(a["guarantee"]["verdict"],"pass")
            repeated=subprocess.run([sys.executable,"-m","physhorizon","replay",str(effective),str(report)],
                cwd=ROOT,env=environment,capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(repeated.stdout)["verdict"],"pass")


if __name__=="__main__":unittest.main()
