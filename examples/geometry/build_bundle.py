#!/usr/bin/env python3
"""Three exact global affine charts; explicit tensors of all variances <= 2."""

import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.acceptance import PROFILES
from physhorizon.geometry import (DIALECT,PLUGIN_ID,CHECKER_ID,STATEMENT_ID,package_payload,
                                 identity,vector,matrix,transition,transform)
from physhorizon.ir import Artifact,Bundle


def build_geometry(charts=None,tensors=None):
    charts=charts if charts is not None else [
        {"id":"lab","matrix":[["1","0"],["0","1"]],"inverse":[["1","0"],["0","1"]],"offset":["0","0"]},
        {"id":"shear","matrix":[["2","1"],["0","1"]],"inverse":[["1/2","-1/2"],["0","1"]],"offset":["3","-2"]},
        {"id":"rotated","matrix":[["0","-1"],["1","0"]],"inverse":[["0","1"],["-1","0"]],"offset":["1/3","2"]}]
    n=len(charts[0]["matrix"]); names=[c["id"]for c in charts]
    parsed={c["id"]:{"matrix":matrix(c["matrix"],n),"inverse":matrix(c["inverse"],n),"offset":vector(c["offset"],n)}for c in charts}
    def encode(x):
        if isinstance(x,tuple):return[encode(y)for y in x]
        return str(x)
    transitions=[]
    for a in names:
        for b in names:
            m,s=transition(parsed[a],parsed[b]);transitions.append({"source_id":a,"target_id":b,"matrix":encode(m),"offset":encode(s)})
    if tensors is None:
        if n!=2:raise ValueError("Pass tensors for dimensions other than two")
        tensors=[("speed",["up"],"m/s",["1","-2"]),("force",["down"],"N",["3","4"]),
                 ("metric",["down","down"],"1",[["1","0"],["0","1"]]),
                 ("stress",["up","up"],"Pa",[["2","1"],["1","3"]]),
                 ("operator",["up","down"],"1",[["1","2"],["3","4"]]),
                 ("dual_operator",["down","up"],"1",[["2","0"],["1","-1"]]),("mass",[],"kg","2")]
    ts=[];a,_=transition(parsed[names[0]],parsed[names[1]]);b,_=transition(parsed[names[1]],parsed[names[0]])
    from physhorizon.intervals import rational
    for name,slots,unit,values in tensors:
        src=rational(values)if not slots else vector(values,n)if len(slots)==1 else matrix(values,n)
        ts.append({"id":name,"slots":slots,"unit":unit,"source_chart":names[0],"target_chart":names[1],
                   "source":values,"target":encode(transform(src,slots,a,b))})
    items={}
    def add(key,kind,payload,inputs=()):
        items[key]=Artifact.create(key,kind,DIALECT,payload,[items[k].ref for k in inputs]);return items[key]
    add("source","source",{"text":"A real affine space with explicitly declared coordinate charts and tensors."})
    add("scenario","scenario",{"source_refs":["source"],"parameter_slots":{"experimental_calibration":{"kind":"Unknown"}}},["source"])
    add("context","model_context",{"scenario_ref":"scenario","space":"real_affine_space","dimension":n,"coordinate_unit":"m"},["scenario"])
    add("package","theory_package",package_payload())
    add("atlas","coordinate_atlas",{"context_ref":"context","domain":"all_real_space","charts":charts,"transitions":transitions},["context"])
    add("transport","tensor_transport",{"context_ref":"context","atlas_ref":"atlas","source_id":names[0],"target_id":names[1],"tensors":ts},["context","atlas"])
    shared={"context_ref":"context","atlas_ref":"atlas","transport_ref":"transport","package_ref":"package"}
    add("claim","claim",dict(shared,theorem_id="affine_tensor",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),shared.values())
    add("acceptance","acceptance_spec",{"context_ref":"context","evidence_profile":"formal_theorems","required_dimensions":sorted(PROFILES["formal_theorems"]),
        "error_limits":{},"interval_rule":"contained_disjoint_overlap","aggregation_rule":"all_required_pass"},["context"])
    req=add("request","evaluation_request",dict(shared,plugin_id=PLUGIN_ID,claim_ref="claim",acceptance_ref="acceptance",observables=[]),list(shared.values())+["claim","acceptance"])
    return Bundle(tuple(items.values()),req.ref)


if __name__=="__main__":
    b=build_geometry();Path(__file__).with_name("bundle.json").write_text(json.dumps(b.to_dict(),ensure_ascii=False,indent=2)+"\n");print(b.semantic_digest)
