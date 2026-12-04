"""Shared model semantics, profile invariants, and real Lean candidate checks."""
import itertools
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

from physhorizon import MechanicalScene, MechanicalModel, TheoryProfile, newtonian, installed_index
from physhorizon.canonical import digest
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.errors import ValidationError, MissingParameter
from physhorizon.ir import Bundle
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.migration import revise_bundle


def model(kind="constant",n=1):
    scene=MechanicalScene.create("A model specification; the source is not parsed.")
    law=dict(kind="constant",force=["3"]*n) if kind=="constant" else dict(kind="hooke",stiffness="3")
    return newtonian(dimension=n).particle(scene,"body",mass="2",position=["1"]*n,velocity=["-1"]*n,law=law)


def system_model():
    scene=MechanicalScene.create("Two modeled particles.",entity_ids=("a","b"))
    return newtonian(dimension=1).particles(scene,[
        dict(entity_id="a",mass="1",position=["0"],velocity=["1"],law=dict(kind="constant",force=["2"])),
        dict(entity_id="b",mass="2",position=["2"],velocity=["-1"],law=dict(kind="constant",force=["-1"]))])


class MechanicalDefinitionTests(unittest.TestCase):
    def test_profile_expansion_roundtrip_and_immutability_over_supported_choices(self):
        for n,name in itertools.product(range(1,5),("lab","moving origin label","实验室")):
            with self.subTest(n=n,name=name):
                p=newtonian(dimension=n,reference_frame_id=name)
                self.assertEqual(TheoryProfile.from_dict(p.to_dict()),p)
                edited=p.choices;edited["dimension"]=99
                self.assertEqual(p.choices["dimension"],n)
                changed=p.derive(reference_frame_id=name+"-other")
                self.assertNotEqual(p.digest,changed.digest)
                self.assertEqual(p.choices["reference_frame_id"],name)
                self.assertNotIn("mass",p.choices)
                self.assertNotIn("error_limits",p.to_dict())

    def test_profile_rejects_unsupported_or_forged_semantics(self):
        for kw in (dict(dimension=True),dict(dimension=0),dict(dimension=5),dict(frame="rotating"),dict(spacetime="minkowski"),dict(unit_system="cgs"),dict(tolerance="1/100")):
            with self.subTest(kw=kw),self.assertRaises(ValidationError):newtonian(**kw)
        for key in ("version","choices","defaults"):
            p=newtonian().to_dict()
            p[key]="changed" if key=="version"else dict(p[key],dimension=4)
            with self.assertRaises(ValidationError):TheoryProfile.from_dict(p)

    def test_model_roundtrip_preserves_scenario_and_has_no_candidate(self):
        for n,mass,v in itertools.product(range(1,5),("1/3","7"),("-2/5","0","11/3")):
            scene=MechanicalScene.create("Source remains unchanged.")
            before=scene.to_dict()
            definition=newtonian(dimension=n).particle(scene,"body",mass=mass,position=[v]*n,velocity=[v]*n,law=dict(kind="constant",force=["1/7"]*n))
            rebuilt=MechanicalModel.from_dict(json.loads(json.dumps(definition.to_dict())))
            self.assertEqual(rebuilt.digest,definition.digest)
            self.assertFalse(any(a.kind=="candidate_solution"for a in definition.artifacts))
            bundle=definition.request(duration="1/3")
            self.assertEqual(scene.to_dict(),before)
            self.assertEqual(bundle.get("scenario").to_dict(),scene.artifacts[1].to_dict())
            self.assertEqual(bundle.get("source").to_dict(),scene.artifacts[0].to_dict())
            self.assertEqual(Bundle.from_dict(bundle.to_dict()).semantic_digest,bundle.semantic_digest)
            self.assertNotEqual(bundle.get("candidate").kind,bundle.get("model").kind)

    def test_unknown_symbolic_and_interval_inputs_remain_definitions(self):
        scene=MechanicalScene.create("No measured mass or initial state.")
        for value in (None,dict(kind="Symbolic",name="m",unit="kg"),
                      dict(kind="Interval",lower="1",upper="2",unit="kg",semantics="reported_range",epistemic_role="measured")):
            d=newtonian().particle(scene,"body",mass=value)
            self.assertEqual(MechanicalModel.from_dict(d.to_dict()).to_dict(),d.to_dict())
            self.assertIn("0.mass",d.missing_parameters)
            self.assertIn("0.law",d.missing_parameters)
            with self.assertRaises(MissingParameter):d.request(duration="1")
            self.assertEqual(d.artifacts[-1].payload["state_semantics"],"all_twice_differentiable_motions")

    def test_known_source_binding_and_conflict_detection(self):
        exact=lambda v,u:dict(kind="Exact",value=v,unit=u,epistemic_role="measured")
        scene=MechanicalScene.create("A measured body.",parameters={"body.mass":exact("2","kg"),"body.position":[exact("1","m")]})
        d=newtonian(dimension=1).particle(scene,"body",velocity=["0"],law=dict(kind="constant",force=["0"]))
        self.assertEqual(d.to_dict()["particles"][0]["binding_origins"]["mass"],"scenario")
        self.assertEqual(d.missing_parameters,())
        with self.assertRaises(ValidationError)as error:
            newtonian(dimension=1).particle(scene,"body",mass="3")
        self.assertEqual(error.exception.code,"scenario_conflict")
        with self.assertRaises(ValidationError):newtonian(dimension=2).particle(scene,"body")

    def test_reported_range_is_not_replaced_with_midpoint(self):
        q=dict(kind="Interval",lower="1",upper="3",unit="kg",semantics="reported_range",epistemic_role="measured")
        scene=MechanicalScene.create("A range.",parameters={"body.mass":q})
        self.assertEqual(newtonian().particle(scene,"body").to_dict()["particles"][0]["mass"],q)
        chosen=newtonian().particle(scene,"body",mass="5/2")
        self.assertEqual(chosen.to_dict()["particles"][0]["mass"]["value"],"5/2")
        with self.assertRaises(ValidationError):newtonian().particle(scene,"body",mass="4")
        self.assertEqual(scene.artifacts[1].payload["parameter_slots"]["body.mass"],q)

    def test_exact_inputs_dimensions_entities_and_membership(self):
        scene=MechanicalScene.create("A body.")
        for kw in (dict(mass=2.0),dict(mass="0"),dict(mass="-1"),dict(position=["0"]),dict(law=dict(kind="hooke",stiffness="-1")),dict(mass=dict(kind="Exact",value="1",unit="s",epistemic_role="model_specification"))):
            with self.subTest(kw=kw),self.assertRaises(ValidationError):newtonian().particle(scene,"body",**kw)
        with self.assertRaises(ValidationError):newtonian().particle(scene,"absent")
        with self.assertRaises(ValidationError):newtonian().particles(scene,[dict(entity_id="body"),dict(entity_id="body")])
        with self.assertRaises(ValidationError):newtonian().particles(scene,[])
        d=model()
        with self.assertRaises(ValidationError):d.request(duration="-1")
        self.assertIsNone(d.request(duration="0").get("acceptance").payload.get("implicit_tolerance"))

    def test_finite_system_cannot_silently_assert_uninstalled_closure(self):
        scene=MechanicalScene.create("Two springs.",entity_ids=("a","b"))
        d=newtonian(dimension=1).particles(scene,[dict(entity_id=x,mass="1",position=["1"],velocity=["0"],law=dict(kind="hooke",stiffness=k))for x,k in (("a","1"),("b","2"))])
        with self.assertRaises(ValidationError)as error:d.request(duration="2")
        self.assertEqual(error.exception.code,"unsupported_closure")

    def test_profile_change_rebinds_context_and_request(self):
        d=model();p=d.to_dict();p["profile"]=newtonian(dimension=1,reference_frame_id="other-lab").to_dict()
        other=MechanicalModel.from_dict(p)
        a=d.request(duration="1");b=other.request(duration="1")
        self.assertEqual(a.get("scenario").ref,b.get("scenario").ref)
        for name in ("profile","context","model","claim","request"):
            self.assertNotEqual(a.get(name).ref,b.get(name).ref)

    def test_resources_prepare_same_bundle_without_running_a_solver(self):
        d=model("hooke");index=installed_index()
        self.assertEqual(index.get("mechanics.core_models/adapter").to_dict()["kind"],"model_builder")
        result=index.prepare("mechanics.core_models/adapter",dict(definition=d.to_dict(),duration="2"))
        self.assertEqual(result.to_dict(),d.request(duration="2").to_dict())
        self.assertEqual(index.get("mechanics.newtonian/profile").to_dict()["kind"],"concept")

    def test_missing_backend_keeps_structural_check_and_pending_law(self):
        result=evaluate(model().request(duration="1"),default_registry(lean=False))
        self.assertEqual(result["dimensions"]["model_consistency"]["verdict"],"pass")
        self.assertEqual(result["dimensions"]["derivation"]["execution_state"],"pending")
        self.assertIsNone(result["acceptance"])

    def test_legacy_default_bundles_keep_their_semantic_content(self):
        from physhorizon.newton import build_newton
        from physhorizon.oscillator import build_oscillator
        for build,path in ((build_newton,"newton/bundle.json"),(build_oscillator,"mechanics/oscillator.bundle.json")):
            self.assertEqual(build().to_dict(),Bundle.load(ROOT/"examples"/path).to_dict())


class ActualMechanicalModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=default_registry();cls.backend=cls.registry.checkers["lean4.mechanical_model"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def test_two_force_families_and_center_projection_use_shared_builders(self):
        for d in (model("constant",3),model("hooke",2),system_model()):
            with self.subTest(representation=d.to_dict()["representation"]):
                bundle=d.request(duration="3");a=evaluate(bundle,self.registry)
                self.assertEqual(a["overall"]["verdict"],"pass",a)
                proof=a["theorem_certificates"][0]["result"]["details"]
                self.assertTrue(proof["audit"]["kernel_checked"])
                self.assertTrue(set(proof["audit"]["axioms"])<={"propext","Classical.choice","Quot.sound"})
                self.assertIn("model.realizes"if d.to_dict()["representation"]=="particle"else"sourceModel.realizes",proof["audit"]["statement"])
                self.assertIsNone(a["acceptance"])
                self.assertEqual(replay(bundle,a,self.registry)["verdict"],"pass")
        self.assertEqual(replay(bundle,a,default_registry())["verdict"],"pass")

    def test_wrong_candidates_are_actual_completed_lean_rejections(self):
        for kind,field,val in (("constant","acceleration",["99"]),("constant","position",["9"]),("hooke","frequency_squared","2")):
            d=model(kind);candidate=d.request(duration="1").get("candidate").payload
            candidate["bodies"][0][field]=val
            b=d.request(duration="1",candidate={"bodies":candidate["bodies"]})
            a=evaluate(b,self.registry);result=a["theorem_certificates"][0]["result"]
            self.assertEqual(result["execution_state"],"completed",result)
            self.assertEqual(result["details"]["reason"],"lean_rejected_candidate",result)
            self.assertNotEqual(result["verdict"],"pass")
            self.assertEqual(a["dimensions"]["model_consistency"]["verdict"],"pass")

    def test_profile_changes_invalidate_previous_evidence(self):
        d=model();b=d.request(duration="1");a=evaluate(b,self.registry)
        changed=d.to_dict();changed["profile"]=newtonian(dimension=1,reference_frame_id="another-base").to_dict()
        other=MechanicalModel.from_dict(changed).request(duration="1")
        self.assertEqual(replay(other,a,self.registry)["execution_state"],"stale")
        altered=b.get("profile").payload
        altered["choices"]["frame"]="rotating"
        tampered=revise_bundle(b,{"profile":altered})[0]
        with self.assertRaises(ValidationError):evaluate(tampered,self.registry)

    def test_generic_representation_bridges_preserve_arbitrary_context(self):
        expected='''∀ (n : ℕ) (O : Type) (m : ℝ) (hm : 0<m) (D : Set ℝ)
  (U : PhysHorizon.Newton.Vec n → ℝ) (g : PhysHorizon.Newton.Vec n → PhysHorizon.Newton.Vec n)
  (gradient : PhysHorizon.Analytical.PotentialGradient U g)
  (c : PhysHorizon.MechanicalModels.Context (PhysHorizon.Newton.Motion n) O),
  ∀ q, ((PhysHorizon.MechanicalModels.naturalParticle m hm D g).model c).realizes q ↔
    (PhysHorizon.MechanicalModels.hamiltonModel m D U g gradient c).realizes q'''
        proof='''by
  intro n O m hm D U g gradient c q
  exact ⟨(PhysHorizon.MechanicalModels.newtonToHamilton m hm D U g gradient c).valid q,
    (PhysHorizon.MechanicalModels.hamiltonToNewton m hm D U g gradient c).valid q⟩'''
        binding=digest(dict(probe="generic_context_bridge"));result=self.backend.check_source(audit(HEADER,expected,proof,binding),binding)
        self.assertEqual(result.verdict,"pass",result.to_dict())

    def test_projection_without_force_closure_and_empty_model_are_rejected(self):
        probes=[("missing_closure",'''∀ (n k : ℕ) (O : Type)
  (p : PhysHorizon.MechanicalModels.ParticleSystem n k)
  (F : PhysHorizon.Newton.Motion n → ℝ → PhysHorizon.Newton.Vec n)
  (c : PhysHorizon.MechanicalModels.Context (PhysHorizon.Newton.Motion n) O)
  (micro : (Fin k → PhysHorizon.Newton.Motion n) → Prop),
  Nonempty (PhysHorizon.Modeling.Refinement
    (p.model ((c.pullback p.material.motion).restrict micro))
    ((PhysHorizon.MechanicalModels.Particle.mk p.material.total p.material.total_positive p.domain F).model c))''',
          "by intros; exact ⟨PhysHorizon.MechanicalModels.centerRefinement _ _ _ _ (by intros; rfl)⟩"),
          ("empty_model","PhysHorizon.Behavior.CertifiedObservation (fun _ : ℝ => False) id (fun _ => True)",
           "by constructor; exact ⟨0,by trivial⟩; intros; trivial")]
        for name,expected,proof in probes:
            binding=digest(dict(probe=name));r=self.backend.check_source(audit(HEADER,expected,proof,binding),binding)
            self.assertEqual(r.execution_state,"completed",r.to_dict())
            self.assertEqual(r.details.get("reason"),"lean_rejected_candidate",r.to_dict())


if __name__=="__main__":unittest.main()
