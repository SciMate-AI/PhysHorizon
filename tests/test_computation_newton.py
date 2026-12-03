"""Stored computation correspondence, independent oracles, and actual kernel tests."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import Bundle,evaluate,replay
from physhorizon.engine import default_registry,check
from physhorizon.errors import ValidationError
from physhorizon.learned import ReluComputationLink,network_value,parse_weights,relu_source,calculate
from physhorizon.migration import revise_bundle,with_acceptance
from physhorizon.newton import build_newton,NewtonParticleLink,newton_source
from physhorizon.polynomial import evaluate as peval
from physhorizon.theory_catalog import build_catalog
from physhorizon.acceptance import policy

s=importlib.util.spec_from_file_location("computation_test_builder",ROOT/"examples/computation/build_bundle.py")
producer=importlib.util.module_from_spec(s);s.loader.exec_module(producer)


def edit(b,key,fn):
    p=b.get(key).payload;fn(p);return revise_bundle(b,{key:p})[0]


def altered_capture(c,edit_output):
    c=deepcopy(c);edit_output(c["output"])
    c["stdout"]=json.dumps(c["output"],ensure_ascii=False,sort_keys=True)+"\n"
    c["stdout_digest"]="sha256:"+hashlib.sha256(c["stdout"].encode()).hexdigest()
    return c


class ComputationInvariantTests(unittest.TestCase):
    def test_generated_network_identity_and_left_slope_oracle(self):
        rng=random.Random(6174)
        for n in range(2,10):
            nodes=tuple(F(i,n)for i in range(n+1))
            for _ in range(15):
                weights=(F(rng.randrange(-3,4),7),F(rng.randrange(-5,6),3),tuple((F(rng.randrange(-5,6),11),k)for k in nodes[1:-1]))
                ys=tuple(network_value(weights,x)for x in nodes)
                for i,(a,b)in enumerate(zip(nodes,nodes[1:])):
                    slope=(ys[i+1]-ys[i])/(b-a)
                    for j in range(5):
                        x=a+(b-a)*F(j,4)
                        self.assertEqual(network_value(weights,x),ys[i]+slope*(x-a))
                    x=(a+b)/2;eps=(b-a)/4
                    self.assertEqual((network_value(weights,x+eps)-network_value(weights,x-eps))/(2*eps),slope)

    def test_captured_training_and_serialization(self):
        b=producer.build_computation();self.assertEqual(check(b)["verdict"],"pass")
        self.assertEqual(Bundle.from_dict(b.to_dict()).to_dict(),b.to_dict())
        o=ReluComputationLink("test").validate(b);c=calculate(o)
        log=o["run_log"].payload["training_log"]
        self.assertEqual(log["iterations"],2000);self.assertLess(F(log["final_loss"]),F(log["initial_loss"]))
        self.assertEqual(c["R"],0)
        # Manufactured independent oracle u=x-x^3, not the verifier's reference.
        for i,(a,b_)in enumerate(zip(o["nodes"],o["nodes"][1:])):
            for j in range(25):
                x=a+(b_-a)*F(j,24)
                self.assertLessEqual(abs(x-x**3-network_value(o["weights"],x)),c["bounds"]["value"])
                self.assertLessEqual(abs(1-3*x*x-c["cells"][i]["slope"]),c["bounds"]["gradient"])

    def test_wrong_run_and_weight_bindings_rejected(self):
        b=producer.build_computation()
        changes=[("weights",lambda p:p["neurons"][0].update(weight="10")),
            ("weights",lambda p:p["neurons"][0].update(knot="1/7")),
            ("weights",lambda p:p["neurons"].pop()),
            ("input",lambda p:p.update(problem_ref="candidate")),
            ("input",lambda p:p["training_spec"].update(steps=False)),
            ("producer",lambda p:p.update(text=p["text"]+"\n")),
            ("output",lambda p:p.update(raw_stdout="{}")),
            ("output",lambda p:p.update(smooth_reconstruction=["0"])),
            ("log",lambda p:p.update(exit_code=False)),
            ("log",lambda p:p.update(stdout_digest="sha256:"+"0"*64)),
            ("run",lambda p:p.update(arithmetic="exact_rational")),
            ("claim",lambda p:p.update(statement_id="made_up"))]
        for key,fn in changes:
            with self.subTest(key=key),self.assertRaises(ValidationError):check(edit(b,key,fn))

    def test_training_diagnostic_never_substitutes_for_proof(self):
        capture=json.loads((ROOT/"examples/computation/trained.candidate.json").read_text())
        c=altered_capture(capture,lambda p:p["training_log"].update(final_loss="-99999",gradient_linf="0"))
        b=producer.build_computation(c)
        r=evaluate(b,default_registry(lean=False))
        self.assertEqual(r["overall"]["execution_state"],"pending")
        self.assertEqual(r["dimensions"]["numeric_enclosure"]["verdict"],"pass")
        self.assertEqual(r["solver_evidence"]["certificate_result"]["execution_state"],"pending")
        self.assertFalse(r["computation_evidence"]["producer_success_is_proof"])

    def test_bad_boundary_rejected_even_with_internally_bound_output(self):
        capture=json.loads((ROOT/"examples/computation/trained.candidate.json").read_text())
        b=producer.build_computation(altered_capture(capture,lambda p:p["weights"].update(bias="1")))
        with self.assertRaises(ValidationError)as cm:check(b)
        self.assertEqual(cm.exception.code,"boundary_mismatch")

    def test_replay_stales_after_any_computation_input_change(self):
        b=producer.build_computation();reg=default_registry(lean=False);r=evaluate(b,reg)
        changed=edit(b,"input",lambda p:p["training_spec"].update(steps=2001))
        self.assertEqual(replay(changed,r,reg)["execution_state"],"stale")

    def test_missing_checker_keeps_other_dimensions(self):
        r=evaluate(producer.build_computation(),default_registry(lean=False))
        self.assertEqual(r["dimensions"]["model_consistency"]["verdict"],"pass")
        self.assertEqual(r["dimensions"]["derivation"]["execution_state"],"pending")
        self.assertIsNone(r["acceptance"])

    def test_actual_training_producer_is_reproducible_and_changes_with_iterations(self):
        script=ROOT/"tools/candidates/train_relu.py"
        def run(steps):
            p=subprocess.run([sys.executable,str(script)],input=json.dumps(producer.input_spec(4,steps)),text=True,capture_output=True,check=True,timeout=30)
            return p.stdout
        a=run(1);b=run(2000)
        self.assertEqual(b,run(2000));self.assertNotEqual(json.loads(a)["weights"],json.loads(b)["weights"])
        self.assertGreater(F(json.loads(a)["training_log"]["gradient_linf"]),F(json.loads(b)["training_log"]["gradient_linf"]))


class TextbookInvariantTests(unittest.TestCase):
    def test_generated_newton_kinematics_and_work_energy_oracle(self):
        rng=random.Random(2718)
        for n in range(1,5):
            for _ in range(20):
                m=F(rng.randrange(1,8),3);q=tuple(F(rng.randrange(-5,6),4)for i in range(n));v=tuple(F(rng.randrange(-5,6),3)for i in range(n));f=tuple(F(rng.randrange(-5,6),2)for i in range(n))
                b=build_newton(str(m),list(map(str,q)),list(map(str,v)),list(map(str,f)),boost=["0"]*n)
                o=NewtonParticleLink("test").validate(b)
                self.assertEqual(tuple(peval(p,F(0))for p in o["coefficients"]),q)
                for t in(F(0),F(1,3),F(2)):
                    positions=tuple(peval(p,t)for p in o["coefficients"]);velocity=tuple(vi+fi*t/m for vi,fi in zip(v,f))
                    # Work-energy comes from independently defined displacement,
                    # not the coefficient-construction implementation.
                    work=sum((fi*(x-x0)for fi,x,x0 in zip(f,positions,q)),F(0))
                    kinetic=m*sum((vi**2 for vi in velocity),F(0))/2
                    self.assertEqual(kinetic-m*sum((vi**2 for vi in v),F(0))/2,work)
                self.assertEqual(Bundle.from_dict(b.to_dict()).semantic_digest,b.semantic_digest)

    def test_reject_inapplicable_context_units_domain_and_initial_state(self):
        b=build_newton()
        changes=[("context",lambda p:p["mass"].update(value="0")),
            ("context",lambda p:p["mass"].update(kind="Unknown")),
            ("context",lambda p:p["net_force"][0].update(unit="J")),
            ("context",lambda p:p.update(frame="rotating")),
            ("context",lambda p:p["initial_velocity"].pop()),
            ("context",lambda p:p["initial_position"][0].update(value="100")),
            ("model",lambda p:p["position_coefficients"][0].__setitem__(2,"100")),
            ("model",lambda p:p["galilean_boost"][0].update(unit="m")),
            ("domain",lambda p:p["time"].update(upper="-1")),
            ("horizon",lambda p:p.update(law_id="other")),
            ("claim",lambda p:p.update(theorem_id="other"))]
        for key,fn in changes:
            with self.subTest(key=key),self.assertRaises(ValidationError):check(edit(b,key,fn))

    def test_unknown_scenario_preserved_and_execution_not_inferred(self):
        b=build_newton();r=evaluate(b,default_registry(lean=False))
        self.assertEqual(b.get("scenario").payload["parameter_slots"]["mass"],{"kind":"Unknown"})
        self.assertEqual(r["dimensions"]["model_consistency"]["verdict"],"pass")
        self.assertEqual(r["dimensions"]["law_instantiation"]["execution_state"],"pending")

    def test_catalogues_have_independent_signatures_and_no_parameters(self):
        for name,count in(("analysis.coercive_weak",5),("mechanics.newton_particle",8)):
            b=build_catalog(name);self.assertEqual(check(b)["verdict"],"pass")
            self.assertEqual(len(b.resolve(b.request_ref).payload["claim_refs"]),count)
            self.assertEqual(b.get("acceptance").payload["error_limits"],{})
            with self.assertRaises(ValidationError):check(edit(b,"package",lambda p:p["signature"].update(version="99.0.0")))


class LeanComputationTextbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=default_registry();cls.backend=cls.registry.checkers["lean4.free_fall"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def proved(self,b):
        r=evaluate(b,self.registry)
        self.assertEqual(r["overall"]["verdict"],"pass",[c["result"]for c in r["theorem_certificates"]])
        self.assertTrue(all(c["result"]["details"]["audit"]["kernel_checked"]for c in r["theorem_certificates"]))
        self.assertEqual(replay(b,r,self.registry)["verdict"],"pass")
        return r

    def test_general_weak_and_newton_complete_types(self):
        for k in("analysis.coercive_weak","mechanics.newton_particle"):
            self.proved(build_catalog(k))

    def test_stored_network_all_cells_derivatives_and_continuous_errors(self):
        b=producer.build_computation()
        with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("No reference")),patch("physhorizon.mesh.solve_p1",side_effect=AssertionError("No producer")):
            r=self.proved(b)
        statement=r["theorem_certificates"][0]["result"]["details"]["audit"]["statement"]
        self.assertIn("network.eval",statement);self.assertIn("HasDerivAt",statement)
        self.assertEqual(F(r["contracts"][0]["upper_bound"]),F(5,32))
        self.assertFalse(r["solver_evidence"]["reference_solution_used"])

    def test_strict_caller_policy_changes_acceptance_only(self):
        b=producer.build_computation();strict=with_acceptance(b,policy("context",{"value":"1","gradient":"1"},{"value":"1/100000","gradient":"1/100000"}))
        r=evaluate(strict,self.registry)
        self.assertEqual(r["guarantee"]["verdict"],"pass");self.assertEqual(r["acceptance"]["verdict"],"inconclusive")

    def test_newton_dimensions_and_conservation_with_SI(self):
        for n in(1,2,3,4):
            r=self.proved(build_newton(position=["1"]*n,velocity=["-1"]*n,force=["2"]*n,boost=["1/3"]*n))
            self.assertIsNone(r["acceptance"])
            statement=r["theorem_certificates"][0]["result"]["details"]["audit"]["statement"]
            self.assertIn("HasType",statement);self.assertIn("SecondLaw",statement)

    def test_kernel_rejects_wrong_network_weight_and_understated_error(self):
        b=producer.build_computation();o=ReluComputationLink("test").validate(b)
        bias,slope,neurons=o["weights"];bad=list(neurons);bad[0]=(bad[0][0]+1,bad[0][1]);o["weights"]=(bias,slope,tuple(bad))
        r=self.backend.check_source(relu_source(o,o["claim"].digest),o["claim"].digest)
        self.assertEqual(r.verdict,"inconclusive")
        o=ReluComputationLink("test").validate(b);source=relu_source(o,o["claim"].digest)
        from physhorizon.lean_scalar import literal
        changed=source.replace(literal(calculate(o)["V"]),literal(0))
        self.assertNotEqual(source,changed)
        self.assertEqual(self.backend.check_source(changed,o["claim"].digest).verdict,"inconclusive")

    def test_kernel_rejects_wrong_newton_trajectory_even_bypassing_python(self):
        b=build_newton();o=NewtonParticleLink("test").validate(b)
        cs=list(o["coefficients"]);cs[0]=(cs[0][0],cs[0][1],cs[0][2]+1);o["coefficients"]=tuple(cs)
        r=self.backend.check_source(newton_source(o,o["claim"].digest),o["claim"].digest)
        self.assertEqual(r.verdict,"inconclusive")


if __name__=="__main__":unittest.main()
