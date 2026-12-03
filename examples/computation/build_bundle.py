#!/usr/bin/env python3
"""Build a certification request from captured independent training output.

Rebuilding the bundle does not rerun training. tools/experiment_computation.py
explicitly executes the producer and records fresh candidates.
"""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.acceptance import policy
from physhorizon.ir import Artifact,Bundle
from physhorizon.learned import DIALECT,PLUGIN_ID,CHECKER_ID,STATEMENT_ID,package_payload
from physhorizon.mesh import mesh_payload
from physhorizon.theory_catalog import build_catalog


def input_spec(cells=4,steps=2000,forcing=("0","6"),boundary=("0","0")):
    return dict(nodes=[str(F(i,cells))for i in range(cells+1)],forcing=list(forcing),boundary=list(boundary),
        training_spec=dict(objective="dirichlet_ritz_energy",optimizer="full_batch_gradient_descent",steps=steps,
                           learning_rate="3/4",quadrature_points=cells*64,initial_weights="zero",rounding_digits=6))


def build_computation(captured=None,limits=None):
    captured=captured if captured is not None else json.loads(Path(__file__).with_name("trained.candidate.json").read_text())
    raw=captured["input"];out=captured["output"];weights=out["weights"];producer=out["producer"]
    items={}
    def add(key,kind,p,refs=()):
        items[key]=Artifact.create(key,kind,DIALECT,p,[items[r].ref for r in refs]);return items[key]
    add("source","source",dict(text="An explicit Poisson boundary value problem; a separately trained ReLU candidate."))
    add("scenario","scenario",dict(source_refs=["source"],parameter_slots={"material_measurement":{"kind":"Unknown"}}),["source"])
    add("context","model_context",dict(scenario_ref="scenario",assumptions=["classical_scalar_poisson","closed_unit_interval"],unit_system="dimensionless"),["scenario"])
    add("problem","model_view",dict(context_ref="context",law_id="negative_second_derivative",domain={"lower":"0","upper":"1"},
        forcing=raw["forcing"],boundary=dict(kind="dirichlet",left=raw["boundary"][0],right=raw["boundary"][1])),["context"])
    add("mesh","mesh",mesh_payload(raw["nodes"]))
    add("discretization","discretization",dict(problem_ref="problem",mesh_ref="mesh",basis="continuous_P1",assembly="exact_polynomial_integrals",
        boundary_enforcement="strong_dirichlet",cell_selector="left_at_interior_vertices"),["problem","mesh"])
    add("producer","producer_source",captured["producer_source"])
    add("input","computation_input",dict(problem_ref="problem",mesh_ref="mesh",discretization_ref="discretization",training_spec=raw["training_spec"]),["problem","mesh","discretization"])
    add("weights","network_weights",weights)
    add("output","computation_output",dict(input_ref="input",weights_ref="weights",representation="stored_relu",
        smooth_reconstruction=out["smooth_reconstruction"],producer=producer,raw_stdout=captured["stdout"]),["input","weights"])
    add("log","run_log",dict(input_ref="input",output_ref="output",producer_ref="producer",exit_code=captured["exit_code"],
        stdout_digest=captured["stdout_digest"],stderr=captured["stderr"],training_log=out["training_log"]),["input","output","producer"])
    add("run","solver_run",dict(problem_ref="problem",mesh_ref="mesh",discretization_ref="discretization",producer=producer,
        arithmetic="binary64_training_exact_stored_decimal",execution_state="completed",input_ref="input",output_ref="output",producer_ref="producer",log_ref="log"),
        ["problem","mesh","discretization","input","output","producer","log"])
    add("candidate","model_view",dict(context_ref="context",problem_ref="problem",mesh_ref="mesh",discretization_ref="discretization",run_ref="run",
        representation="stored_relu",weights_ref="weights",smooth_reconstruction=out["smooth_reconstruction"],producer=producer),
        ["context","problem","mesh","discretization","run","weights"])
    add("package","theory_package",package_payload())
    add("domain","domain",dict(context_ref="context",coordinate="x",unit="1",interval={"lower":"0","upper":"1"}),["context"])
    shared=dict(context_ref="context",source_view_ref="problem",target_view_ref="candidate",package_ref="package",domain_ref="domain")
    add("claim","claim",dict(shared,theorem_id="relu_poisson",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),shared.values())
    add("link","horizon_link",dict(shared,plugin_id=PLUGIN_ID,claim_ref="claim"),list(shared.values())+["claim"])
    add("acceptance","acceptance_spec",policy("context",{"value":"1","gradient":"1"},limits),["context"])
    req=add("request","evaluation_request",dict(plugin_id=PLUGIN_ID,context_ref="context",source_view_ref="problem",target_view_ref="candidate",
        link_ref="link",acceptance_ref="acceptance",observables=["value","gradient"]),["context","problem","candidate","link","acceptance"])
    return Bundle(tuple(items.values()),req.ref)


if __name__=="__main__":
    for name,b in (("bundle.json",build_computation()),("weak.bundle.json",build_catalog("analysis.coercive_weak"))):
        Path(__file__).with_name(name).write_text(json.dumps(b.to_dict(),ensure_ascii=False,indent=2)+"\n")
        print(name,b.semantic_digest)
