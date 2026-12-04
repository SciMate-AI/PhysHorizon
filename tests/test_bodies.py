"""Object semantics, exact mass-center invariants and genuine kernel checks."""
from fractions import Fraction as F
import os
from pathlib import Path
import random
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import Bundle,evaluate,replay
from physhorizon.bodies import build_bodies,center,inertia_tensor,MechanicalObjectsLink,objects_source
from physhorizon.engine import check,default_registry
from physhorizon.errors import ValidationError
from physhorizon.geometry import matvec,matmul,transpose
from physhorizon.lean_scalar import HEADER,audit
from physhorizon.mechanics_catalog import CATALOGS
from physhorizon.migration import revise_bundle
from physhorizon.theory_catalog import build_catalog


def edit(b,key,fn):
    p=b.get(key).payload;fn(p)
    return revise_bundle(b,{key:p})[0]


class ObjectInvariantTests(unittest.TestCase):
    def test_generated_center_translation_permutation_and_inertia_covariance(self):
        rng=random.Random(20261202)
        rotations=[((F(3,5),F(-4,5),F(0)),(F(4,5),F(3,5),F(0)),(F(0),F(0),F(1))),
            ((F(0),F(0),F(1)),(F(1),F(0),F(0)),(F(0),F(1),F(0)))]
        for k in range(1,9):
            ms=tuple(F(rng.randrange(1,10),3)for _ in range(k))
            ps=tuple(tuple(F(rng.randrange(-9,10),7)for _ in range(3))for _ in range(k))
            shift=tuple(F(rng.randrange(-9,10),5)for _ in range(3))
            c=center(ms,ps)
            shifted=tuple(tuple(x+y for x,y in zip(p,shift))for p in ps)
            self.assertEqual(center(ms,shifted),tuple(x+y for x,y in zip(c,shift)))
            order=list(range(k));rng.shuffle(order)
            self.assertEqual(center(tuple(ms[i]for i in order),tuple(ps[i]for i in order)),c)
            self.assertEqual(inertia_tensor(ms,ps),inertia_tensor(tuple(ms[i]for i in order),tuple(ps[i]for i in order)))
            for Q in rotations:
                rotated=tuple(matvec(Q,p)for p in ps)
                self.assertEqual(center(ms,rotated),matvec(Q,c))
                self.assertEqual(inertia_tensor(ms,rotated),matmul(matmul(Q,inertia_tensor(ms,ps)),transpose(Q)))
                omega=tuple(F(rng.randrange(-5,6),3)for _ in range(3))
                momentum=matvec(inertia_tensor(ms,ps),omega)
                self.assertGreaterEqual(sum((a*b for a,b in zip(omega,momentum)),F(0)),0)

    def test_same_entity_different_representation_and_roundtrip(self):
        b=build_bodies()
        self.assertEqual(Bundle.from_dict(b.to_dict()).semantic_digest,b.semantic_digest)
        self.assertEqual(b.get("rigid").payload["entity_id"],b.get("particle").payload["entity_id"])
        self.assertEqual(b.get("scenario").payload["entities"][0]["sort"],"physical_body")
        self.assertEqual(b.get("scenario").payload["parameter_slots"]["interactions"],dict(kind="Unknown"))
        self.assertEqual(check(b)["verdict"],"pass")

    def test_free_particle_is_distinct_from_balanced_force(self):
        r=default_registry(lean=False)
        free=evaluate(build_bodies(),r)["mechanical_objects"]
        balanced=evaluate(build_bodies(forces=(("left",("1","0","0")),("right",("-1","0","0")))),r)["mechanical_objects"]
        self.assertTrue(free["free_particle"]);self.assertTrue(free["zero_net_external_force"])
        self.assertFalse(balanced["free_particle"]);self.assertTrue(balanced["zero_net_external_force"])
        internal=evaluate(build_bodies(forces=(("body:A",("5","0","0")),)),r)["mechanical_objects"]
        self.assertTrue(internal["free_particle"])

    def test_unknown_inventory_is_not_zero_or_free(self):
        b=build_bodies(interaction_status="unknown")
        self.assertEqual(b.get("particle").payload["net_force"],dict(kind="Unknown"))
        a=evaluate(b,default_registry(lean=False))
        self.assertIsNone(a["mechanical_objects"]["free_particle"])
        self.assertIsNone(a["mechanical_objects"]["zero_net_external_force"])
        self.assertEqual(a["dimensions"]["law_instantiation"]["execution_state"],"pending")
        self.assertEqual(a["dimensions"]["model_consistency"]["verdict"],"pass")
        self.assertIsNone(a["acceptance"])
        changed=edit(b,"particle",lambda p:p.update(net_force=build_bodies().get("particle").payload["net_force"]))
        with self.assertRaises(ValidationError):check(changed)

    def test_missing_checker_cannot_certify_frame(self):
        a=evaluate(build_bodies(observer_spin="2"),default_registry(lean=False))
        self.assertEqual(a["mechanical_objects"]["observer_property_result"]["execution_state"],"pending")
        self.assertEqual(a["dimensions"]["horizon_link"]["execution_state"],"pending")

    def test_identity_constraints_units_and_projection_mismatches_rejected(self):
        b=build_bodies()
        changes=[("observer",lambda p:p["orientation"][0].__setitem__(0,"2")),
            ("observer",lambda p:p.pop("orientation")),
            ("observer",lambda p:p["angular_rate"].update(unit="Hz")),
            ("rigid",lambda p:p.update(entity_id="another")),
            ("particle",lambda p:p.update(entity_id="another")),
            ("projection",lambda p:p.update(observable="all_observables")),
            ("projection",lambda p:p.update(entity_id="another")),
            ("system",lambda p:p.update(member_ids=[])),
            ("rigid",lambda p:p["material_points"][0]["mass"].update(value="0")),
            ("rigid",lambda p:p["inertia"]["components"][1].__setitem__(1,"0")),
            ("rigid",lambda p:p["material_points"][0].update(reference=p["material_points"][1]["reference"])),
            ("particle",lambda p:p["mass"].update(value="3")),
            ("particle",lambda p:p["net_force"][0].update(value="1")),
            ("context",lambda p:p.update(source_refs=[])),
            ("scenario",lambda p:p["entities"][0].update(sort="rigid_body")),
            ("domain",lambda p:p["time"].update(upper="-1")),
            ("interactions",lambda p:p.update(knowledge="assumed_zero"))]
        for key,fn in changes:
            with self.subTest(key=key,fn=fn),self.assertRaises(ValidationError):check(edit(b,key,fn))

    def test_object_unknown_values_cannot_be_filled(self):
        b=build_bodies()
        for key,fn in [("observer",lambda p:p.update(angular_rate=dict(kind="Unknown"))),
            ("rigid",lambda p:p["material_points"][0].update(mass=dict(kind="Unknown")))]:
            with self.assertRaises(ValidationError):check(edit(b,key,fn))

    def test_body_builder_recenters_actual_mass_distribution(self):
        b=build_bodies(masses=("1","3"),points=(("1","0","0"),("3","0","0")))
        o=MechanicalObjectsLink("test").validate(b)
        self.assertEqual(o["points"],((F(-3,2),F(0),F(0)),(F(1,2),F(0),F(0))))
        self.assertEqual(o["inertia"][1][1],F(3))

    def test_law_generation_omits_unknown_inventory_claims(self):
        b=build_bodies(interaction_status="unknown");o=MechanicalObjectsLink("test").validate(b)
        source=objects_source(o,o["claim"].digest)
        self.assertNotIn("theorem law :",source)
        self.assertNotIn("FreeParticle particle",source)


class ActualObjectProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=default_registry();cls.backend=cls.registry.checkers["lean4.mechanical_objects"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean backend unavailable")

    def assert_checked(self,b,overall="pass"):
        a=evaluate(b,self.registry)
        self.assertEqual(a["overall"]["verdict"],overall,a)
        self.assertTrue(all(c["result"]["details"].get("audit",{}).get("kernel_checked")for c in a["theorem_certificates"]))
        self.assertEqual(replay(b,a,self.registry)["verdict"],"pass")
        return a

    def test_same_body_point_rigid_and_free_inertia(self):
        self.assert_checked(build_bodies())
        self.assert_checked(build_bodies(forces=(("body:A",("3","1","-2")),)))

    def test_accelerated_and_rotating_observers(self):
        for b in (build_bodies(observer_acceleration=("1/3","0","-2")),build_bodies(observer_spin="2",body_spin="3")):
            a=self.assert_checked(b)
            self.assertEqual(a["mechanical_objects"]["observer_property"],"noninertial")

    def test_force_balance_is_not_free(self):
        a=self.assert_checked(build_bodies(forces=(("left",("1","0","0")),("right",("-1","0","0")))))
        self.assertFalse(a["mechanical_objects"]["free_particle"])

    def test_unknown_retains_independent_proof(self):
        b=build_bodies(interaction_status="unknown")
        a=evaluate(b,self.registry)
        self.assertEqual(a["overall"]["execution_state"],"pending")
        self.assertEqual(a["dimensions"]["derivation"]["verdict"],"pass")
        self.assertEqual(a["dimensions"]["law_instantiation"]["execution_state"],"pending")
        self.assertEqual(replay(b,a,self.registry)["verdict"],"pass")

    def test_all_four_new_catalogues_have_actual_proofs(self):
        # CATALOGS also merges later extensions. Keep this object-layer test
        # on its four catalogs; extension suites and the textbook experiment
        # check their own complete propositions separately.
        for c in ("mechanics.frames", "mechanics.bodies", "mechanics.analytical_nd",
                  "mechanics.variational_quadratic"):
            with self.subTest(catalog=c):
                self.assert_checked(build_catalog(c))

    def test_wrong_inertia_and_missing_dynamical_premise_rejected(self):
        b=build_bodies();o=MechanicalObjectsLink("test").validate(b);o["inertia"]=((F(0),)*3,)*3
        result=self.backend.check_source(objects_source(o,o["claim"].digest),o["claim"].digest)
        self.assertEqual(result.details["reason"],"lean_rejected_candidate")
        s,proof=CATALOGS["mechanics.frames"][0]["local_inertia_position"]
        hypothesis="(∀ t ∈ Set.Icc a b, ∀ i, force t i=0) → "
        self.assertIn(hypothesis,s)
        result=self.backend.check_source(audit(HEADER,s.replace(hypothesis,""),proof,b.get("claim").digest),b.get("claim").digest)
        self.assertEqual(result.details["reason"],"lean_rejected_candidate")

    def test_entity_change_invalidates_old_evidence(self):
        b=build_bodies();a=self.assert_checked(b)
        changed=edit(b,"source",lambda p:p.update(text="同一形式化建模，新来源版本"))
        self.assertEqual(replay(changed,a,self.registry)["execution_state"],"stale")


if __name__=="__main__":unittest.main()
