#!/usr/bin/env python3
"""Exact multi-cell P1 candidates with a solver-neutral certificate request."""

import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.acceptance import policy
from physhorizon.ir import Artifact,Bundle
from physhorizon.mesh import DIALECT,PLUGIN_ID,CHECKER_ID,STATEMENT_ID,package_payload,mesh_payload,candidate_payload


def build_mesh(nodes=("0","1/3","2/3","1"),forcing=("0","6"),boundary=("0","0"),candidate=None,limits=None):
    mp=mesh_payload(nodes);candidate=candidate if candidate is not None else candidate_payload(mp,forcing,boundary)
    items={}
    def add(key,kind,payload,inputs=()):
        items[key]=Artifact.create(key,kind,DIALECT,payload,[items[k].ref for k in inputs]);return items[key]
    add("source","source",{"text":"A declared one-dimensional Poisson problem and a caller-supplied interval mesh."})
    add("scenario","scenario",{"source_refs":["source"],"parameter_slots":{"material_measurement":{"kind":"Unknown"}}},["source"])
    add("context","model_context",{"scenario_ref":"scenario","assumptions":["classical_scalar_poisson","closed_unit_interval"],"unit_system":"dimensionless"},["scenario"])
    add("problem","model_view",{"context_ref":"context","law_id":"negative_second_derivative","domain":{"lower":"0","upper":"1"},
        "forcing":list(forcing),"boundary":{"kind":"dirichlet","left":boundary[0],"right":boundary[1]}},["context"])
    add("mesh","mesh",mp)
    add("discretization","discretization",{"problem_ref":"problem","mesh_ref":"mesh","basis":"continuous_P1","assembly":"exact_polynomial_integrals",
        "boundary_enforcement":"strong_dirichlet","cell_selector":"left_at_interior_vertices"},["problem","mesh"])
    add("run","solver_run",{"problem_ref":"problem","mesh_ref":"mesh","discretization_ref":"discretization","producer":candidate["producer"],
        "arithmetic":"exact_rational","execution_state":"completed"},["problem","mesh","discretization"])
    add("candidate","model_view",dict(candidate,context_ref="context",problem_ref="problem",mesh_ref="mesh",discretization_ref="discretization",run_ref="run"),
        ["context","problem","mesh","discretization","run"])
    add("package","theory_package",package_payload())
    add("domain","domain",{"context_ref":"context","coordinate":"x","unit":"1","interval":{"lower":"0","upper":"1"}},["context"])
    shared={"context_ref":"context","source_view_ref":"problem","target_view_ref":"candidate","package_ref":"package","domain_ref":"domain"}
    add("claim","claim",dict(shared,theorem_id="poisson_mesh",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),shared.values())
    add("link","horizon_link",dict(shared,plugin_id=PLUGIN_ID,claim_ref="claim"),list(shared.values())+["claim"])
    add("acceptance","acceptance_spec",policy("context",{"value":"1","gradient":"1"},limits),["context"])
    req=add("request","evaluation_request",{"plugin_id":PLUGIN_ID,"context_ref":"context","source_view_ref":"problem","target_view_ref":"candidate",
        "link_ref":"link","acceptance_ref":"acceptance","observables":["value","gradient"]},["context","problem","candidate","link","acceptance"])
    return Bundle(tuple(items.values()),req.ref)


if __name__=="__main__":
    for filename,nodes in (("bundle.json",("0","1/3","2/3","1")),("nonuniform.bundle.json",("0","1/5","1/2","4/5","1"))):
        b=build_mesh(nodes);Path(__file__).with_name(filename).write_text(json.dumps(b.to_dict(),ensure_ascii=False,indent=2)+"\n");print(filename,b.semantic_digest)
