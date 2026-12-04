"""Shared components, independent model inputs, and actual composition proofs."""
import importlib.util
import itertools
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import (MechanicalScene,newtonian,Observer,AffineConstraint,
    RigidModel,ComposedModel,installed_index)
from physhorizon.canonical import digest
from physhorizon.engine import default_registry,evaluate,replay
from physhorizon.errors import MissingParameter,ValidationError
from physhorizon.geometry import identity,matmul,transpose
from physhorizon.ir import Bundle
from physhorizon.lean_scalar import HEADER,audit
from physhorizon.mechanics_components import inverse
from physhorizon.migration import revise_bundle

spec=importlib.util.spec_from_file_location("composition_examples",ROOT/"examples/composable_mechanics/build_bundle.py")
examples=importlib.util.module_from_spec(spec);spec.loader.exec_module(examples)


def proposal(definition):
    return {k:v for k,v in definition.request(duration="3").get("candidate").payload.items() if k!="model_ref"}


class ComponentDefinitionTests(unittest.TestCase):
    def test_component_roundtrip_immutability_and_order(self):
        for n,a,b in itertools.product(range(1,5),("0","-1/3","2"),("0","3/7")):
            f=Observer.cartesian(dimension=n,origin=[a]*n,velocity=[b]*n,acceleration=[a]*n)
            C=AffineConstraint.create([["1"]+["0"]*(n-1)],[b],position=["1"])
            base=examples.particle(dimension=n)
            x=base.constrained(C).observed_by(f);y=base.observed_by(f).constrained(C)
            self.assertEqual(x.digest,y.digest)
            self.assertEqual(ComposedModel.from_dict(json.loads(json.dumps(x.to_dict()))),x)
            self.assertEqual(Observer.from_dict(f.to_dict()),f)
            self.assertEqual(AffineConstraint.from_dict(C.to_dict()),C)
            changed=x.to_dict();changed["observer"]["origin"][0]["value"]="999"
            self.assertNotEqual(changed,x.to_dict())
            self.assertEqual(x.artifacts[1].ref,base.artifacts[1].ref)
            self.assertFalse(any(t.kind=="candidate_solution" for t in x.artifacts))

    def test_exact_inverse_candidates_obey_both_identities_on_ranked_grid(self):
        from fractions import Fraction as F
        for a,b,c in itertools.product((F(-3),F(1,2),F(2)),repeat=3):
            A=((a,b,F(0)),(F(0),c,F(1)))
            gram=matmul(A,transpose(A));G=inverse(gram)
            self.assertEqual(matmul(gram,G),identity(2))
            self.assertEqual(matmul(G,gram),identity(2))
            self.assertEqual(AffineConstraint.from_dict(AffineConstraint.create(
                [[str(x) for x in row] for row in A],["0","0"]).to_dict()).to_dict()["dimension"],3)

    def test_unknowns_are_not_candidates_or_zero(self):
        f=Observer.cartesian(origin=None,velocity=["0"]*3,acceleration=["0"]*3)
        c=AffineConstraint.create([["1","0","0"]],None)
        d=examples.particle().constrained(c).observed_by(f)
        self.assertEqual(d.missing_parameters,("constraint.velocity","observer.origin"))
        self.assertEqual(d.to_dict()["observer"]["origin"],dict(kind="Unknown"))
        with self.assertRaises(MissingParameter):d.request(duration="1")
        s=MechanicalScene.create("The shape and torque have not been supplied.")
        r=newtonian().rigid_body(s,"body")
        self.assertEqual(RigidModel.from_dict(r.to_dict()),r)
        self.assertIn("material",r.missing_parameters)
        self.assertIn("torque",r.missing_parameters)
        self.assertFalse(any(t.kind=="candidate_solution" for t in r.artifacts))

    def test_units_dimensions_rank_and_repeated_components_reject(self):
        calls=[lambda:Observer.cartesian(dimension=1,origin=[0.0],velocity=["0"],acceleration=["0"]),
            lambda:Observer.cartesian(dimension=1,origin=["0"],velocity=["0"],acceleration=["0"],basis=[["2"]]),
            lambda:AffineConstraint.create([["1","0"],["2","0"]],["0","0"]),
            lambda:examples.particle().constrained(AffineConstraint.create([["1"]],["0"])),
            lambda:examples.particle().observed_by(examples.observer(1)),
            lambda:examples.constrained_model().constrained(AffineConstraint.create([["1","0","0"]],["0"])),
            lambda:examples.rotating_model().observed_by(examples.observer()),
            lambda:examples.particle(spring=True).constrained(AffineConstraint.create([["1","0","0"]],["0"])),
            lambda:examples.rigid_model().constrained(AffineConstraint.create([["1","0","0"]],["0"]))]
        for call in calls:
            with self.subTest(call=call),self.assertRaises(ValidationError):call()
        q=dict(kind="Exact",value="1",unit="N",epistemic_role="measured")
        with self.assertRaises(ValidationError):AffineConstraint.create([["1"]],[q])

    def test_rigid_input_identity_center_mass_sources_and_unknowns(self):
        d=examples.rigid_model();data=d.to_dict()
        self.assertEqual(RigidModel.from_dict(data),d)
        self.assertNotIn("candidate",json.dumps(data))
        self.assertNotIn("pose",data["body"])
        with self.assertRaises(ValidationError):newtonian(dimension=2).rigid_body(MechanicalScene.create("body"),"body")
        kwargs=dict(masses=["1","1"],points=[["0","0","0"],["1","0","0"]])
        with self.assertRaises(ValidationError):newtonian().rigid_body(MechanicalScene.create("body"),"body",**kwargs)
        kwargs["points"]=[["0","0","0"],["0","0","0"]]
        with self.assertRaises(ValidationError):newtonian().rigid_body(MechanicalScene.create("body"),"body",**kwargs)
        data["body"]["binding_origins"]["force"]="scenario"
        with self.assertRaises(ValidationError):RigidModel.from_dict(data)
        scene=MechanicalScene.create("Measured mass.",parameters={"body.mass":dict(kind="Exact",value="3",unit="kg",epistemic_role="measured")})
        with self.assertRaises(ValidationError):newtonian().rigid_body(scene,"body",masses=["1","1"],points=[["-1","0","0"],["1","0","0"]])

    def test_request_discovery_and_bundle_roundtrip(self):
        index=installed_index()
        for name,d in examples.definitions().items():
            with self.subTest(name=name):
                b=d.request(duration="3")
                self.assertEqual(Bundle.from_dict(json.loads(json.dumps(b.to_dict()))).to_dict(),b.to_dict())
                self.assertEqual(index.prepare("mechanics.core_models/adapter",dict(definition=d.to_dict(),duration="3")).to_dict(),b.to_dict())
                a=evaluate(b,default_registry(lean=False))
                self.assertEqual(a["dimensions"]["model_consistency"]["verdict"],"pass")
                self.assertEqual(a["dimensions"]["derivation"]["execution_state"],"pending")
                self.assertIsNone(a["acceptance"])


class ActualCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=default_registry();cls.backend=cls.registry.checkers["lean4.mechanical_model"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def check_bundle(self,b):
        a=evaluate(b,self.registry)
        self.assertEqual(a["overall"]["verdict"],"pass",a)
        details=a["theorem_certificates"][0]["result"]["details"]
        self.assertTrue(details["audit"]["kernel_checked"])
        self.assertTrue(set(details["audit"]["axioms"])<={"propext","Classical.choice","Quot.sound"})
        self.assertEqual(replay(b,a,self.registry)["verdict"],"pass")
        return a,details

    def test_six_compositions_have_actual_nonempty_models_and_replay(self):
        for name,d in examples.definitions().items():
            with self.subTest(name=name):
                b=d.request(duration="3");a,details=self.check_bundle(b)
                self.assertIn("∃",details["audit"]["statement"])
                if name=="constraint_observer":self.assertIn("constraintInFrame",details["audit"]["statement"])
                if name=="rigid_observer":self.assertIn("composedBridge",details["wrapper_source"])
        self.assertEqual(replay(b,a,default_registry())["verdict"],"pass")

    def test_wrong_acceleration_multiplier_inverse_local_force_and_spin_reject(self):
        for name,edit in (("spring_observer",lambda c:c.update(observer_acceleration_at_zero=["-3/2"]*3)),
                ("rotating_observer",lambda c:c.update(observer_acceleration_at_zero=["2"]*3)),
                ("affine_constraint",lambda c:c.update(multipliers=["0"])),
                ("affine_constraint",lambda c:c.update(gram_inverse=[["1"]])),
                ("constraint_observer",lambda c:c["bodies"][0].update(acceleration=["2"]*3)),
                ("rigid",lambda c:c["body"].update(angular_rate="0")),
                ("rigid_observer",lambda c:c["body"].update(acceleration=["0"]*3))):
            with self.subTest(name=name):
                d=examples.definitions()[name];c=proposal(d);edit(c)
                a=evaluate(d.request(duration="3",candidate=c),self.registry)
                result=a["theorem_certificates"][0]["result"]
                self.assertEqual(result["execution_state"],"completed",result)
                self.assertEqual(result["details"].get("reason"),"lean_rejected_candidate",result)
                self.assertNotEqual(result["verdict"],"pass")
                self.assertEqual(a["dimensions"]["model_consistency"]["verdict"],"pass")

    def test_incompatible_position_constraint_or_torque_cannot_be_vacuously_certified(self):
        base=examples.particle()
        wrong_position=base.constrained(AffineConstraint.create([["1","1","0"]],["4"],position=["999"]))
        wrong_velocity=base.constrained(AffineConstraint.create([["1","1","0"]],["0"]))
        raw=examples.rigid_model().to_dict();raw["body"]["torque"]=[dict(kind="Exact",value="0",unit="N*m",epistemic_role="model_specification")]*3
        for d in (wrong_position,wrong_velocity,RigidModel.from_dict(raw)):
            a=evaluate(d.request(duration="3"),self.registry)
            result=a["theorem_certificates"][0]["result"]
            self.assertEqual(result["execution_state"],"completed",result)
            self.assertEqual(result["details"].get("reason"),"lean_rejected_candidate",result)

    def test_rank_two_velocity_only_and_inertial_or_accelerating_rotating_observers(self):
        d=examples.particle().constrained(AffineConstraint.create([["1","0","1"],["0","1","0"]],["4","2"]))
        self.check_bundle(d.request(duration="2"))
        for n in (1,4):
            p=examples.particle(dimension=n).observed_by(Observer.cartesian(dimension=n,origin=["0"]*n,velocity=["1"]*n,acceleration=["0"]*n))
            self.check_bundle(p.request(duration="0"))
        f=Observer.axial(origin=["0"]*3,velocity=["0"]*3,acceleration=["1","0","0"],angular_rate="2")
        self.check_bundle(examples.particle().observed_by(f).request(duration="1"))

    def test_components_and_source_changes_invalidate_old_evidence(self):
        d=examples.rotating_model();b=d.request(duration="3");a,_=self.check_bundle(b)
        changed=examples.particle().observed_by(examples.observer()).request(duration="3")
        self.assertEqual(replay(changed,a,self.registry)["execution_state"],"stale")
        value=b.get("observer").payload;value["angular_rate"]["value"]="99"
        with self.assertRaises(ValidationError):evaluate(revise_bundle(b,{"observer":value})[0],self.registry)

    def test_generic_force_constraint_and_observer_laws_are_not_tied_to_examples(self):
        expected='''∀ (n r : ℕ) (p : PhysHorizon.MechanicalModels.Particle n)
 (C : PhysHorizon.Nonholonomic.Constraint n r) (f : PhysHorizon.Frames.Frame n)
 (s : PhysHorizon.MechanicalModels.ConstrainedMotion n r),
 PhysHorizon.MechanicalModels.constrainedLaw (p.inFrame f)
   (PhysHorizon.MechanicalModels.constraintInFrame C f) s ↔
 PhysHorizon.MechanicalModels.constrainedLaw p C (f.lift s.1,s.2)'''
        result=self.backend.check_source(audit(HEADER,expected,
            "by intro n r p C f s; exact PhysHorizon.MechanicalModels.constrained_frame_law_iff p C f s",digest(dict(probe="generic_composition"))),digest(dict(probe="generic_composition")))
        self.assertEqual(result.verdict,"pass",result.to_dict())
        bad='''∀ (k : ℕ) (p : PhysHorizon.MechanicalModels.Rigid k)
 (s : PhysHorizon.MechanicalModels.RigidMotion),
 p.law s'''
        key=digest(dict(probe="missing_rigid_law"))
        result=self.backend.check_source(audit(HEADER,bad,"by intro k p s; exact ⟨(by intros; rfl),(by intros; rfl),(by intros; rfl),(by intros; rfl)⟩",key),key)
        self.assertEqual(result.execution_state,"completed",result.to_dict())
        self.assertEqual(result.details.get("reason"),"lean_rejected_candidate",result.to_dict())


if __name__=="__main__":unittest.main()
