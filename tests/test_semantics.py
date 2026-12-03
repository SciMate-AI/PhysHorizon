"""Semantic regressions, independent oracles and seeded generated invariants.

Uses the existing unittest dependency policy. Finite generated tests complement
the actual Lean theorems; they are never counted as formal proofs.
"""

from fractions import Fraction as F
import importlib.util
import itertools
import os
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import Bundle,evaluate,replay
from physhorizon.calculus import ErrorTransformer,CertificateProgramLink,program_source
from physhorizon.canonical import digest
from physhorizon.engine import check,default_registry
from physhorizon.errors import ValidationError
from physhorizon.migration import revise_bundle
from physhorizon.scenario import Formula,Vocabulary,entity_table,validate_interpretation
from physhorizon.modeling import compile_term
from physhorizon.polynomial import evaluate as poly_eval

def builder(name):
    spec=importlib.util.spec_from_file_location("semantics_"+name,ROOT/"examples"/name/"build_bundle.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

model_builder=builder("typed_model")
program_builder=builder("certificate_program")
freefall_builder=builder("free_fall")
library_builder=builder("library")
probability_builder=builder("probability")
_rspec=importlib.util.spec_from_file_location("residual_builder",ROOT/"examples/poisson1d/build_residual.py")
residual_builder=importlib.util.module_from_spec(_rspec);_rspec.loader.exec_module(residual_builder)

def edit(bundle,identity,fn):
    payload=bundle.get(identity).payload;fn(payload)
    return revise_bundle(bundle,{identity:payload})[0]

def edit_program(bundle,fn):
    link=bundle.get("link").payload;fn(link)
    claim={k:v for k,v in link.items()if k not in("plugin_id","claim_ref")}
    old=bundle.get("claim").payload
    claim.update({k:old[k]for k in("theorem_id","checker_id","statement_id","premise_refs")})
    return revise_bundle(bundle,{"link":link,"claim":claim})[0]

class ScenarioLanguageTests(unittest.TestCase):
    def setUp(self):
        self.v=Vocabulary.from_dict({"sorts":["particle","frame"],"predicates":{"in":["particle","frame"],"free":["particle"]}})
        self.entities={"p":"particle","r":"frame"}

    def test_vocabulary_formula_roundtrip_and_rename_semantics(self):
        self.assertEqual(Vocabulary.from_dict(self.v.to_dict()),self.v)
        p=Formula("atom",("p","r"),"in")
        q=Formula("atom",("p",),"free")
        formulas=[p,q,Formula("true"),Formula("equal",("p","p"))]
        rng=random.Random(271828)
        for _ in range(180):
            a,b=rng.choice(formulas),rng.choice(formulas)
            f=Formula("not",(a,))if rng.randrange(3)==0 else Formula(rng.choice(("and","or")),(a,b))
            if len(str(f.to_dict()))<6000:formulas.append(f)
        mapping={"p":"object:0","r":"frame:1"}
        for f in formulas:
            self.assertEqual(Formula.from_dict(f.to_dict()).check_type(self.v,self.entities),f)
            for x,y in itertools.product((None,False,True),repeat=2):
                facts={("in",("p","r")):x,("free",("p",)):y}
                renamed={(name,tuple(mapping[a]for a in args)):v for(name,args),v in facts.items()}
                self.assertEqual(f.evaluate(facts),f.rename(mapping).evaluate(renamed))

    def test_unknown_is_not_false_and_assertion_polarity_is_explicit(self):
        p=Formula("atom",("p",),"free")
        self.assertIsNone(p.evaluate({}))
        self.assertIsNone(Formula("not",(p,)).evaluate({}))
        self.assertFalse(p.evaluate({("free",("p",)):False}))
        self.assertTrue(Formula("not",(p,)).evaluate({("free",("p",)):False}))

    def test_bad_predicate_sort_arity_entity_and_interpretation(self):
        for f in(Formula("atom",("p",),"unknown"),Formula("atom",("p",),"in"),
                 Formula("atom",("r","p"),"in"),Formula("atom",("unknown",),"free"),Formula("equal",("p","r"))):
            with self.subTest(f=f),self.assertRaises(ValidationError):f.check_type(self.v,self.entities)
        for mapping in({"p":"r","r":"p"},{"p":"p"}):
            with self.assertRaises(ValidationError):validate_interpretation(mapping,self.entities,self.entities)
        with self.assertRaises(ValidationError):
            entity_table([{"id":"p","sort":"particle"},{"id":"p","sort":"frame"}],self.v)

    def test_undeclared_legacy_predicate_regression(self):
        bundle=freefall_builder.build()
        changed=edit(bundle,"scenario:free_fall",lambda p:p["assertions"][0]["proposition"].update(predicate="undeclared_predicate_probe"))
        with self.assertRaises(ValidationError)as exc:check(changed)
        self.assertEqual(exc.exception.code,"undeclared_predicate")

    def test_malformed_syntax_is_rejected(self):
        for value in(None,{}, {"op":"run","args":[]},{"op":"not","args":[]},
                     {"op":"atom","predicate":"free","arguments":[3]}):
            with self.subTest(value=value),self.assertRaises(ValidationError):Formula.from_dict(value)

    def test_exact_term_compilation_independent_value_oracle(self):
        rng=random.Random(161803)
        env={"x":((F(0),F(1)),(F(0),)*7)}
        def term(depth):
            if depth==0:return {"var":"x"}if rng.randrange(2)else{"value":str(F(rng.randrange(-5,6),3)),"unit":"1"}
            return {"op":rng.choice(("add","sub","mul")),"args":[term(depth-1),term(depth-1)]}
        def oracle(t,x):
            if "var"in t:return x
            if "value"in t:return F(t["value"])
            a,b=(oracle(v,x)for v in t["args"])
            return {"add":lambda:a+b,"sub":lambda:a-b,"mul":lambda:a*b}[t["op"]]()
        for _ in range(120):
            t=term(rng.randrange(4));values,dim=compile_term(t,env)
            self.assertEqual(dim,(F(0),)*7)
            for x in(F(-2),F(0),F(2,3)):self.assertEqual(poly_eval(values,x),oracle(t,x))

class TransformerAndProgramTests(unittest.TestCase):
    def test_transformer_associativity_identity_and_monotonicity(self):
        rng=random.Random(314159)
        for _ in range(300):
            a,b,c=[ErrorTransformer(F(rng.randrange(6),3),F(rng.randrange(8),7),"1","1")for _ in range(3)]
            self.assertEqual(a.then(b).then(c),a.then(b.then(c)))
            self.assertEqual(a.then(ErrorTransformer.identity("1")),a)
            self.assertEqual(ErrorTransformer.identity("1").then(a),a)
            x,y=sorted((F(rng.randrange(10),7),F(rng.randrange(10),7)))
            self.assertLessEqual(a.apply(x),a.apply(y))
            self.assertEqual(a.then(b).apply(x),b.apply(a.apply(x)))
        a=ErrorTransformer(F(2),F(1),"m/s","kg*m/s")
        self.assertEqual(a.gain_unit,"kg")
        with self.assertRaises(ValidationError):a.then(ErrorTransformer.identity("s"))
        with self.assertRaises(ValidationError):ErrorTransformer(F(-1),F(0),"1","1")

    def test_builders_roundtrip_and_missing_backend(self):
        for path,bundle in(("typed_model/bundle.json",model_builder.build_model()),
                            ("certificate_program/bundle.json",program_builder.build_program()),
                            ("certificate_program/cover.bundle.json",program_builder.build_program(cover=True)),
                            ("certificate_program/dynamics.bundle.json",program_builder.build_program(observable=("0","1"),steps=program_builder.evolution_steps()))):
            self.assertEqual(Bundle.load(ROOT/"examples"/path).to_dict(),bundle.to_dict())
            self.assertEqual(check(bundle)["verdict"],"pass")
            result=evaluate(bundle,default_registry(lean=False))
            self.assertEqual(result["overall"]["execution_state"],"pending")
            self.assertEqual(result["dimensions"]["model_consistency"]["verdict"],"pass")
            self.assertIsNone(result["acceptance"])

    def test_program_wrong_map_domain_and_double_count_rejected(self):
        bundle=program_builder.build_program()
        mutations=[lambda p:p["nodes"][1].update(contribution_id="a"),
                   lambda p:p["nodes"][2].update(right_id="a"),
                   lambda p:p["nodes"][-1].update(map_coefficients=["0","1"],coefficient_units=["1","1"])]
        for fn in mutations:
            with self.assertRaises(ValidationError):check(edit_program(bundle,fn))
        changed=edit(bundle,"restricted",lambda p:p["interval"].update(upper="2"))
        with self.assertRaises(ValidationError):check(changed)
        changed=edit(bundle,"qh",lambda p:p["coefficients"].__setitem__(0,"2"))
        with self.assertRaises(ValidationError):check(changed)

    def test_evolution_transformer_against_independent_state_oracle(self):
        rng=random.Random(57721)
        plugin=CertificateProgramLink(digest({"test":"evolution_oracle"}))
        for _ in range(60):
            steps=[dict(gain=str(F(rng.randrange(-4,5),2)),source_offset=str(F(rng.randrange(-3,4),7)),
                        target_offset=str(F(rng.randrange(-3,4),7)),unit="1",contribution_id="step:"+str(i))
                   for i in range(rng.randrange(1,9))]
            o=plugin.validate(program_builder.build_program(observable=("0","1"),steps=steps))
            for x in (F(0),F(1,3),F(1)):
                a,b=x,x+F(1,50)
                for step in steps:
                    a=F(step["gain"])*a+F(step["source_offset"])
                    b=F(step["gain"])*b+F(step["target_offset"])
                self.assertLessEqual(abs(a-b),o["root"]["error"])
                self.assertEqual(poly_eval(o["root"]["f"],x),a)
                self.assertEqual(poly_eval(o["root"]["g"],x),b)

    def test_evolution_changes_units_endpoints_and_contributions_rejected(self):
        b=program_builder.build_program(observable=("0","1"),steps=program_builder.evolution_steps())
        for fn in (lambda p:p["nodes"][-2]["steps"][0].update(unit="kg"),
                   lambda p:p["nodes"][-2]["steps"][0].update(gain="10"),
                   lambda p:p["nodes"][-2]["steps"][0].update(contribution_id="a"),
                   lambda p:p.update(root_id=[])):
            with self.assertRaises(ValidationError):check(edit_program(b,fn))

    def test_residual_stored_bundles_and_missing_backend(self):
        from physhorizon.poisson import bernstein_candidate
        for path,candidate in (("residual.bundle.json",None),("residual_exact.bundle.json",bernstein_candidate(["0","1/3","2/3","0"]))):
            b=residual_builder.build_residual(candidate)
            self.assertEqual(Bundle.load(ROOT/"examples/poisson1d"/path).to_dict(),b.to_dict())
            with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("Reference solver must not run")):
                result=evaluate(b,default_registry(lean=False))
            self.assertEqual(result["overall"]["execution_state"],"pending")
            self.assertEqual(result["dimensions"]["numeric_enclosure"]["verdict"],"pass")
            self.assertFalse(result["solver_evidence"]["reference_solution_used"])

    def test_residual_schema_and_boundary_mutations_rejected(self):
        b=residual_builder.build_residual()
        for identity,fn in (("candidate",lambda p:p["coefficients"].__setitem__(0,"1")),
                            ("package",lambda p:p["stability_constants"].update(value="0")),
                            ("link",lambda p:p.update(plugin_id="pde.poisson1d.polynomial_candidate")),
                            ("claim",lambda p:p.update(statement_id="unknown"))):
            with self.assertRaises(ValidationError):check(edit(b,identity,fn))

    def test_cover_gaps_and_context_fact_conflicts_rejected(self):
        bundle=program_builder.build_program(cover=True)
        changed=edit(bundle,"left",lambda p:p["interval"].update(upper="-1/4"))
        with self.assertRaises(ValidationError):check(changed)
        bundle=model_builder.build_model()
        changed=edit(bundle,"context",lambda p:p["facts"].append(dict(p["facts"][0],value=False)))
        with self.assertRaises(ValidationError):check(changed)
        changed=edit(bundle,"model",lambda p:p["state"]["coefficient_units"].__setitem__(1,"kg"))
        with self.assertRaises(ValidationError):check(changed)

class LeanSemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=default_registry();cls.backend=cls.registry.checkers["lean4.free_fall"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def assert_proved(self,bundle):
        result=evaluate(bundle,self.registry)
        diagnostics=[c["result"]["details"].get("diagnostic")for c in result["theorem_certificates"]]
        self.assertEqual(result["overall"]["verdict"],"pass",diagnostics)
        self.assertTrue(all(c["result"]["details"].get("audit",{}).get("kernel_checked")for c in result["theorem_certificates"]))
        return result

    def test_typed_model_realization_and_replay(self):
        bundle=model_builder.build_model();result=self.assert_proved(bundle)
        self.assertEqual(result["model_semantics"]["semantics_status"],"certified")
        self.assertEqual(result["model_semantics"]["unknown_parameter_slots"]["experimental_calibration"],{"kind":"Unknown"})
        self.assertEqual(replay(bundle,result,self.registry)["verdict"],"pass")
        for speed in("-3/2","0","7/3"):self.assert_proved(model_builder.build_model(speed=speed,duration="3/2"))

    def test_generic_metatheorems_are_checked_with_exact_types(self):
        from physhorizon.library import THEOREMS,DEFAULT_THEOREMS
        names=sorted(set(THEOREMS)-set(DEFAULT_THEOREMS))
        bundle=library_builder.build_library(names)
        self.assertEqual(Bundle.load(ROOT/"examples/library/semantics.bundle.json").to_dict(),bundle.to_dict())
        result=self.assert_proved(bundle)
        self.assertEqual(len(result["theorem_certificates"]),19)
        self.assertEqual(replay(bundle,result,self.registry)["verdict"],"pass")

    def test_negative_context_boolean_formulas_multiple_laws_and_constraints(self):
        b=model_builder.build_model()
        cp=b.get("context").payload
        cp["facts"][1]["value"]=False
        cp["assumptions"][0]["formula"]={"op":"not","args":[cp["assumptions"][0]["formula"]]}
        vp=b.get("model").payload
        vp["laws"].append({"lhs":{"op":"sub","args":[{"var":"position"},{"var":"position"}]},"rhs":{"value":"0","unit":"m"}})
        hp=b.get("horizon").payload
        hp["constraints"].extend([{"term":{"var":"position"},"lower":"0","upper":"2","unit":"m"},
                                  {"term":{"var":"t"},"lower":"0","upper":"1","unit":"s"}])
        self.assert_proved(revise_bundle(b,{"context":cp,"model":vp,"horizon":hp})[0])

    def test_affine_evolution_zero_signed_and_stable_gains(self):
        cases=[program_builder.evolution_steps(),
               [dict(gain="0",source_offset="-2",target_offset="1",unit="1",contribution_id="reset")],
               [dict(gain="1/2",source_offset="0",target_offset="0",unit="1",contribution_id="s"+str(i))for i in range(4)]]
        for steps in cases:
            bundle=program_builder.build_program(observable=("0","1"),steps=steps)
            result=self.assert_proved(bundle)
            self.assertIn("mapModel",result["theorem_certificates"][-1]["result"]["details"]["audit"]["statement"])
            self.assertEqual(replay(bundle,result,self.registry)["verdict"],"pass")

    def test_probability_transport_keeps_correlation_and_zero_map(self):
        for slope in("-3/2","0","2"):
            post=dict(slope=slope,offset="7",input_unit="m",output_unit="m/s")
            bundle=probability_builder.build_probability(postprocess=post)
            result=self.assert_proved(bundle);c=result["probabilistic_contracts"][0]
            self.assertEqual(F(c["error_bound"]),abs(F(slope))*F(1,50))
            self.assertEqual(F(c["failure_probability_bound"]),F(1,5))
            self.assertEqual(F(c["actual_failure_probability"]),F(0)if slope=="0"else F(1,10))
            self.assertEqual(c["unit"],"m/s")
            self.assertEqual(replay(bundle,result,self.registry)["verdict"],"pass")

    def test_residual_certificate_never_calls_reference_solver(self):
        from physhorizon.poisson import bernstein_candidate
        for candidate in(None,bernstein_candidate(["0","1/3","2/3","0"])):
            bundle=residual_builder.build_residual(candidate)
            with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("Reference solver must not run")):
                result=self.assert_proved(bundle)
                self.assertEqual(replay(bundle,result,self.registry)["verdict"],"pass")
            self.assertEqual([F(c["upper_bound"])for c in result["contracts"]],[F(3),F(3)]if candidate is None else [F(0),F(0)])
            self.assertNotIn("exact_solution_coefficients",result["solver_evidence"])
            self.assertFalse(result["solver_evidence"]["reference_solution_used"])

    def test_residual_low_bound_is_rejected_by_kernel(self):
        from physhorizon.residual import ResidualPoissonLink,residual_source
        bundle=residual_builder.build_residual()
        o=ResidualPoissonLink(digest({"test":"residual_bound"})).validate(bundle)
        source=residual_source(o,o["claim"].digest)
        self.assertIn("((3 : ℝ) / (1 : ℝ))",source)
        result=self.backend.check_source(source.replace("((3 : ℝ) / (1 : ℝ))","((0 : ℝ) / (1 : ℝ))"),o["claim"].digest)
        self.assertEqual(result.verdict,"inconclusive")

    def test_residual_nonzero_boundary_and_explicit_acceptance(self):
        from physhorizon.acceptance import policy
        from physhorizon.migration import with_acceptance
        from physhorizon.poisson import bernstein_candidate
        bundle=residual_builder.build_residual(bernstein_candidate(["1","2","2"]),forcing=("2",),boundary=("1","2"))
        result=self.assert_proved(bundle)
        self.assertEqual(result["contracts"][0]["upper_bound"],"0")
        loose=residual_builder.build_residual(limits={"value":"1/100","gradient":"1/100"})
        r=evaluate(loose,self.registry)
        self.assertEqual(r["guarantee"]["verdict"],"pass")
        self.assertEqual(r["acceptance"]["verdict"],"inconclusive")
        tight=with_acceptance(bundle,policy("context",{"value":"1","gradient":"1"},{"value":"1/100","gradient":"1/100"}))
        self.assert_proved(tight)

    def test_unknown_or_refuted_context_does_not_prove_model(self):
        bundle=model_builder.build_model()
        unknown=edit(bundle,"context",lambda p:p["facts"].pop())
        result=evaluate(unknown,self.registry)
        self.assertEqual(result["dimensions"]["derivation"]["execution_state"],"pending")
        false=edit(bundle,"context",lambda p:p["facts"][0].update(value=False))
        result=evaluate(false,self.registry)
        self.assertEqual(result["overall"]["verdict"],"fail")
        self.assertEqual(result["dimensions"]["model_consistency"]["verdict"],"pass")

    def test_false_law_and_outside_horizon_are_rejected_by_kernel(self):
        bundle=model_builder.build_model()
        for identity,fn in(("model",lambda p:p["laws"][0]["rhs"].update(value="3")),
                            ("horizon",lambda p:p["constraints"][0].update(upper="1",lower="0"))):
            result=evaluate(edit(bundle,identity,fn),self.registry)
            self.assertEqual(result["overall"]["verdict"],"inconclusive")
            self.assertFalse(result["theorem_certificates"][0]["result"]["details"].get("audit",{}).get("kernel_checked",False))

    def test_mixed_program_and_cover_replay(self):
        for cover in(False,True):
            bundle=program_builder.build_program(cover=cover);result=self.assert_proved(bundle)
            self.assertEqual(F(result["contracts"][0]["upper_bound"]),F(7803,125000))
            self.assertEqual(replay(bundle,result,self.registry)["verdict"],"pass")
            self.assertEqual(result["contracts"][0]["contribution_ids"],["a","b"])

    def test_general_polynomial_observables(self):
        for observable in(("1",),("1","-2","0","1/3"),("0","0","0","0","1")):
            self.assert_proved(program_builder.build_program(observable=observable))

    def test_understated_composition_is_not_accepted(self):
        bundle=program_builder.build_program();o=CertificateProgramLink(digest({"test":"bound"})).validate(bundle)
        source=program_source(o,o["claim"].digest)
        original="((7803 : ℝ) / (125000 : ℝ))"
        self.assertIn(original,source)
        wrong=source.replace(original,"((0 : ℝ) / (1 : ℝ))")
        result=self.backend.check_source(wrong,o["claim"].digest)
        self.assertEqual(result.verdict,"inconclusive")

if __name__=="__main__":unittest.main()
