"""Generated algebraic invariants, independent manufactured oracles and Lean checks."""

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
from physhorizon.engine import check,default_registry
from physhorizon.errors import ValidationError
from physhorizon.geometry import (AffineTensorLink,geometry_source,identity,matmul,matvec,transpose,transform,transition)
from physhorizon.mesh import (PoissonMeshLink,mesh_source,mesh_payload,parse_mesh,assemble,solve_p1,
                             candidate_payload,interpolate_polynomial,calculate)
from physhorizon.migration import revise_bundle,with_acceptance
from physhorizon.acceptance import policy
from physhorizon.polynomial import evaluate as peval


def builder(name):
    s=importlib.util.spec_from_file_location("extension_"+name,ROOT/"examples"/name/"build_bundle.py")
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

geometry=builder("geometry");mesh=builder("mesh")


def edit(bundle,identity,fn):
    p=bundle.get(identity).payload;fn(p);return revise_bundle(bundle,{identity:p})[0]


def dimension_example(n):
    a=identity(n);b=[list(row)for row in a];inv=[list(row)for row in a]
    b[0][0]=F(2);inv[0][0]=F(1,2)
    if n>1:b[0][1]=F(3);inv[0][1]=F(-3,2)
    enc=lambda m:[[str(x)for x in row]for row in m]
    charts=[dict(id="a",matrix=enc(a),inverse=enc(a),offset=["0"]*n),
            dict(id="b",matrix=enc(b),inverse=enc(inv),offset=["1/3"]*n)]
    tensors=[("vector",["up"],"m/s",[str(i-1)for i in range(n)]),
             ("covector",["down"],"N",[str(i+2)for i in range(n)]),
             ("mixed",["up","down"],"1",enc(a))]
    return geometry.build_geometry(charts,tensors)


class GeometryInvariantTests(unittest.TestCase):
    def test_generated_tensor_roundtrip_composition_and_dual_pairing(self):
        rng=random.Random(1729)
        for n in range(1,5):
            for _ in range(30):
                # Construct invertible signed shears/diagonal maps directly.
                A=[list(r)for r in identity(n)];B=[list(r)for r in identity(n)]
                k=F(rng.choice((-3,-1,1,2,4)),rng.choice((1,2,3)))
                A[0][0]=k;B[0][0]=1/k
                if n>1:
                    t=F(rng.randrange(-4,5),3);A[0][1]=t;B[0][1]=-t/k
                v=tuple(F(rng.randrange(-5,6),3)for _ in range(n));w=tuple(F(rng.randrange(-5,6),2)for _ in range(n))
                T=tuple(tuple(F(rng.randrange(-4,5),2)for _ in range(n))for _ in range(n))
                for slots in(itertools.product(("up","down"),repeat=1),itertools.product(("up","down"),repeat=2)):
                    for sig in slots:
                        src=v if len(sig)==1 else T
                        self.assertEqual(transform(transform(src,sig,A,B),sig,B,A),src)
                cov=transform(w,["down"],A,B);vec=transform(v,["up"],A,B)
                self.assertEqual(sum((x*y for x,y in zip(cov,vec)),F(0)),sum((x*y for x,y in zip(w,v)),F(0)))
                mixed=transform(T,["up","down"],A,B)
                self.assertEqual(sum(mixed[i][i]for i in range(n)),sum(T[i][i]for i in range(n)))
                self.assertEqual(matvec(mixed,vec),matvec(A,matvec(T,v)))

    def test_atlas_transition_cocycle_and_reencoding(self):
        b=geometry.build_geometry();o=AffineTensorLink("test").validate(b)
        for a,b_,c in itertools.product(o["charts"],repeat=3):
            ab,shift=transition(o["charts"][a],o["charts"][b_]);bc,shift2=transition(o["charts"][b_],o["charts"][c])
            ac,shift3=transition(o["charts"][a],o["charts"][c])
            self.assertEqual(matmul(bc,ab),ac)
            self.assertEqual(tuple(x+y for x,y in zip(matvec(bc,shift),shift2)),shift3)
        self.assertEqual(Bundle.from_dict(b.to_dict()).to_dict(),b.to_dict())

    def test_geometry_rejects_semantic_mismatches(self):
        b=geometry.build_geometry()
        edits=[("atlas",lambda p:p["charts"][1]["inverse"][0].__setitem__(0,"1")),
               ("atlas",lambda p:p["transitions"][1]["offset"].__setitem__(0,"0")),
               ("atlas",lambda p:p["transitions"].pop()),
               ("transport",lambda p:p["tensors"][0]["target"].__setitem__(0,"100")),
               ("transport",lambda p:p["tensors"][0].update(slots=["down"])),
               ("transport",lambda p:p["tensors"][0].update(target_chart="lab")),
               ("transport",lambda p:p["tensors"][0].update(unit="unregistered")),
               ("transport",lambda p:p["tensors"][0]["target"].pop())]
        for key,fn in edits:
            with self.subTest(key=key),self.assertRaises(ValidationError):check(edit(b,key,fn))

    def test_all_supported_dimensions_and_unknown_preservation(self):
        for n in range(1,5):self.assertEqual(check(dimension_example(n))["verdict"],"pass")
        b=geometry.build_geometry();r=evaluate(b,default_registry(lean=False))
        self.assertEqual(r["overall"]["execution_state"],"pending")
        self.assertEqual(r["dimensions"]["model_consistency"]["verdict"],"pass")
        self.assertEqual(r["geometry_semantics"]["certificate_result"]["execution_state"],"pending")
        self.assertEqual(b.get("scenario").payload["parameter_slots"]["experimental_calibration"],{"kind":"Unknown"})


class MeshInvariantTests(unittest.TestCase):
    def test_generated_assembly_energy_and_linear_field_patch(self):
        rng=random.Random(314159)
        for count in range(3,12):
            for _ in range(8):
                interior=sorted(rng.sample(range(1,100),count-2));nodes=(F(0),)+tuple(F(x,100)for x in interior)+(F(1),)
                K,load=assemble(nodes,(F(0),));y=tuple(F(rng.randrange(-4,5),3)for _ in nodes)
                self.assertEqual(K,transpose(K));self.assertEqual(load,(F(0),)*len(nodes))
                energy=sum((y[i]*K[i][j]*y[j]for i in range(len(nodes))for j in range(len(nodes))),F(0))
                self.assertEqual(energy,sum(((y[i+1]-y[i])**2/(nodes[i+1]-nodes[i])for i in range(len(nodes)-1)),F(0)))
                self.assertGreaterEqual(energy,0)
                solution=solve_p1(nodes,(F(0),),F(-2),F(3))
                self.assertEqual(solution,tuple(-2+5*x for x in nodes))

    def test_exact_P1_solution_and_independent_manufactured_oracle(self):
        for nodes in(("0","1/2","1"),("0","1/5","1/2","4/5","1"),("0","1/3","2/3","1")):
            b=mesh.build_mesh(nodes);o=PoissonMeshLink("test").validate(b);c=calculate(o)
            # The separately specified manufactured solution u=x-x^3 gives f=6x.
            self.assertEqual(o["values"],tuple(x-x**3 for x in o["nodes"]))
            self.assertTrue(all(x==0 for x in c["defect"]))
            for i,cell in enumerate(c["cells"]):
                a,b_=o["nodes"][i:i+2]
                for j in range(25):
                    x=a+(b_-a)*F(j,24)
                    self.assertLessEqual(abs(x-x**3-peval(cell["p"],x)),c["bounds"]["value"])
                    self.assertLessEqual(abs(1-3*x*x-cell["slope"]),c["bounds"]["gradient"])

    def test_generated_nodal_interpolation_and_arbitrary_candidate(self):
        rng=random.Random(1234)
        for n in range(3,10):
            xs=tuple(F(i,n-1)for i in range(n));ys=tuple(F(rng.randrange(-3,4),5)for _ in xs)
            p=interpolate_polynomial(xs,ys)
            self.assertEqual(tuple(peval(p,x)for x in xs),ys)
        c=candidate_payload(mesh_payload(["0","1/3","2/3","1"]));c["values"][1]="0"
        b=mesh.build_mesh(candidate=c);o=PoissonMeshLink("test").validate(b)
        self.assertTrue(any(calculate(o)["defect"]))
        r=evaluate(b,default_registry(lean=False))
        self.assertFalse(r["solver_evidence"]["discrete_equations_satisfied"])
        self.assertEqual(r["overall"]["execution_state"],"pending")
        self.assertEqual(r["dimensions"]["numeric_enclosure"]["verdict"],"pass")

    def test_reject_mesh_boundaries_discretization_and_run_mismatches(self):
        b=mesh.build_mesh()
        edits=[("mesh",lambda p:p["nodes"].__setitem__(1,"0")),
               ("mesh",lambda p:p["cells"].pop()),
               ("mesh",lambda p:p["cells"][0].__setitem__(0,False)),
               ("mesh",lambda p:p["boundary_tags"]["left"].__setitem__(0,1)),
               ("candidate",lambda p:p["values"].__setitem__(0,"1/10")),
               ("candidate",lambda p:p["smooth_reconstruction"].__setitem__(0,"1/10")),
               ("candidate",lambda p:p["values"].pop()),
               ("discretization",lambda p:p.update(assembly="quadrature_unspecified")),
               ("run",lambda p:p["producer"].update(version="wrong")),
               ("run",lambda p:p.update(arithmetic="float64"))]
        for key,fn in edits:
            with self.subTest(key=key),self.assertRaises(ValidationError):check(edit(b,key,fn))

    def test_nonzero_boundaries_and_no_reference_or_solver_in_verification(self):
        b=mesh.build_mesh(("0","1/3","1"),forcing=("2",),boundary=("1","2"))
        with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("No reference")),patch("physhorizon.mesh.solve_p1",side_effect=AssertionError("No solver")):
            o=PoissonMeshLink("test").validate(b);c=calculate(o)
        self.assertEqual(o["values"],tuple(1+2*x-x*x for x in o["nodes"]))
        self.assertEqual(c["R"],0)


class LeanGeometryMeshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=default_registry();cls.backend=cls.registry.checkers["lean4.free_fall"].backend
        if not cls.backend.status()["available"]:
            if os.environ.get("PHYSHORIZON_REQUIRE_LEAN")=="1":raise AssertionError(cls.backend.status())
            raise unittest.SkipTest("Actual Lean unavailable")

    def proved(self,b):
        r=evaluate(b,self.registry)
        self.assertEqual(r["overall"]["verdict"],"pass",[c["result"]["details"].get("diagnostic")for c in r["theorem_certificates"]])
        self.assertTrue(all(c["result"]["details"]["audit"]["kernel_checked"]for c in r["theorem_certificates"]))
        return r

    def test_all_variances_atlas_smoothness_jacobian_and_replay(self):
        b=geometry.build_geometry();r=self.proved(b)
        self.assertEqual(replay(b,r,self.registry)["verdict"],"pass")
        statement=r["theorem_certificates"][0]["result"]["details"]["audit"]["statement"]
        self.assertIn("HasFDerivAt",statement);self.assertIn("ContDiff",statement)
        self.assertEqual(r["geometry_semantics"]["tensor_count"],7)

    def test_one_three_four_dimensions(self):
        for n in(1,3,4):self.proved(dimension_example(n))

    def test_uniform_nonuniform_and_nonzero_boundary_mesh(self):
        cases=[mesh.build_mesh(),mesh.build_mesh(("0","1/2","1")),mesh.build_mesh(("0","1/5","1/2","4/5","1")),
               mesh.build_mesh(("0","1/3","1"),forcing=("2",),boundary=("1","2"))]
        with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("No reference")),patch("physhorizon.mesh.solve_p1",side_effect=AssertionError("No solver")):
            for b in cases:
                r=self.proved(b);self.assertEqual(replay(b,r,self.registry)["verdict"],"pass")
                self.assertFalse(r["solver_evidence"]["reference_solution_used"])
                self.assertTrue(r["solver_evidence"]["discrete_equations_satisfied"])
                if len(b.get("mesh").payload["nodes"])==3 and b.get("problem").payload["forcing"]==["0","6"]:
                    self.assertEqual(r["solver_evidence"]["smooth_residual_bound"],"3")

    def test_arbitrary_wrong_discrete_solution_still_gets_its_actual_guarantee(self):
        candidate=candidate_payload(mesh_payload(["0","1/3","2/3","1"]));candidate["values"][1]="0"
        b=mesh.build_mesh(candidate=candidate);r=self.proved(b)
        self.assertFalse(r["solver_evidence"]["discrete_equations_satisfied"])
        self.assertGreater(F(r["contracts"][0]["upper_bound"]),0)

    def test_caller_tolerance_and_no_implicit_threshold(self):
        b=mesh.build_mesh();r=self.proved(b);self.assertIsNone(r["acceptance"])
        limited=with_acceptance(b,policy("context",{"value":"1","gradient":"1"},{"value":"1/100000","gradient":"1/100000"}))
        r=evaluate(limited,self.registry)
        self.assertEqual(r["guarantee"]["verdict"],"pass");self.assertEqual(r["acceptance"]["verdict"],"inconclusive")

    def test_understated_cell_bound_fails_actual_kernel(self):
        b=mesh.build_mesh();o=PoissonMeshLink("test").validate(b);source=mesh_source(o,o["claim"].digest)
        c=calculate(o)
        from physhorizon.lean_scalar import literal
        self.assertNotEqual(c["V"],0)
        altered=source.replace(literal(c["V"]),literal(0))
        self.assertNotEqual(source,altered)
        r=self.backend.check_source(altered,o["claim"].digest)
        self.assertEqual(r.verdict,"inconclusive")

    def test_wrong_tensor_target_is_also_rejected_by_lean(self):
        b=geometry.build_geometry();o=AffineTensorLink("test").validate(b)
        o["tensors"][0]["dst"]=(F(100),F(-2))
        r=self.backend.check_source(geometry_source(o,o["claim"].digest),o["claim"].digest)
        self.assertEqual(r.verdict,"inconclusive")


if __name__=="__main__":unittest.main()
