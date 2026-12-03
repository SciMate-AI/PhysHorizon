#!/usr/bin/env python3
"""Leaf certificates → triangle → domain restriction → cubic observable."""

import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.acceptance import policy
from physhorizon.ir import Artifact,Bundle
from physhorizon.calculus import DIALECT,PLUGIN_ID,CHECKER_ID,STATEMENT_ID,package_payload
from physhorizon.polynomial import add as poly_add, compose, polynomial, scale
from fractions import Fraction


def build_program(observable=("0","0","0","1"),cover=False,steps=None):
    spec=importlib.util.spec_from_file_location("scalar_leaf_builder",ROOT/"examples/scalar_pipeline/build_bundle.py")
    scalar=importlib.util.module_from_spec(spec);spec.loader.exec_module(scalar)
    artifacts={}
    def add(identity,kind,payload,inputs=()):
        item=Artifact.create(identity,kind,DIALECT,payload,[artifacts[k].ref for k in inputs]);artifacts[identity]=item;return item
    def import_leaf(prefix,bundle):
        mapping={a.id:prefix+a.id for a in bundle.artifacts}
        def rename(value,key=""):
            if type(value)is dict:return {k:rename(v,k)for k,v in value.items()}
            if type(value)is list:return [rename(x,key[:-1] if key.endswith("_refs")else key)for x in value]
            return mapping[value] if key.endswith("_ref")and type(value)is str else value
        for identity in bundle.closure(bundle.request_ref.id):
            a=bundle.get(identity)
            item=Artifact.create(mapping[a.id],a.kind,a.dialect,rename(a.payload),[artifacts[mapping[r.id]].ref for r in a.input_refs])
            artifacts[item.id]=item
        return mapping[bundle.request_ref.id]
    a=import_leaf("a:",scalar.build_scalar(["0","1"],["1/100","1"],["-1","1"],["-1","1"],["0","1"]))
    b=import_leaf("b:",scalar.build_scalar(["1/100","1"],["1/50","1"],["-1","1"],["-1","1"],["0","1"]))
    add("context","model_context",{"coordinate":"x","input_unit":"1","assumptions":["explicit_total_polynomial_maps"]})
    add("package","theory_package",package_payload())
    for name,lo,hi in (("domain","-1","1"),("restricted","0","1"),("left","-1","0"),("right","0","1")):
        add(name,"domain",{"context_ref":"context","coordinate":"x","unit":"1","interval":{"lower":lo,"upper":hi}},["context"])
    def view(name,values):
        add(name,"model_view",{"context_ref":"context","coefficients":list(values),"unit":"1","coefficient_units":["1"]*len(values)},["context"])
    for name,values in (("f",["0","1"]),("g",["1/100","1"]),("h",["1/50","1"])):view(name,values)
    ff,gg=polynomial(["0","1"]),polynomial(["1/50","1"])
    if steps is not None:
        for step in steps:
            gain=Fraction(step["gain"])
            ff=poly_add(scale(ff,gain),(Fraction(step["source_offset"]),))
            gg=poly_add(scale(gg,gain),(Fraction(step["target_offset"]),))
        view("evolved_f",[str(x)for x in ff]);view("evolved_h",[str(x)for x in gg])
    q=polynomial(list(observable))
    for name,values in (("qf",ff),("qh",gg)):
        view(name,[str(x)for x in compose(q,values)])
    def node(identity,rule,source,target,domain="domain",**extra):
        return dict(id=identity,rule=rule,source_view_ref=source,target_view_ref=target,domain_ref=domain,**extra)
    nodes=[node("a","leaf","f","g",request_ref=a,contribution_id="a"),node("b","leaf","g","h",request_ref=b,contribution_id="b"),
           node("sum","triangle","f","h",left_id="a",right_id="b")]
    if cover:
        nodes += [node("left","restrict","f","h","left",parent_id="sum"),node("right","restrict","f","h","right",parent_id="sum"),
                  node("covered","cover","f","h",cell_ids=["left","right"])]
        parent,domain="covered","domain"
    else:
        nodes.append(node("restricted","restrict","f","h","restricted",parent_id="sum"));parent,domain="restricted","restricted"
    source_name,target_name="f","h"
    if steps is not None:
        nodes.append(node("evolved","evolve","evolved_f","evolved_h",domain,parent_id=parent,steps=steps))
        parent,source_name,target_name="evolved","evolved_f","evolved_h"
    nodes.append(node("output","transport","qf","qh",domain,parent_id=parent,map_coefficients=list(observable),
                      input_unit="1",output_unit="1",coefficient_units=["1"]*len(observable)))
    shared={"context_ref":"context","source_view_ref":"qf","target_view_ref":"qh","package_ref":"package","domain_ref":domain,
            "nodes":nodes,"root_id":"output"}
    inputs=[a,b,"context","package","domain","restricted","left","right","f","g","h","qf","qh"]
    if steps is not None:inputs.extend([source_name,target_name])
    add("claim","claim",dict(shared,theorem_id="certificate_program",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),inputs)
    add("link","horizon_link",dict(shared,plugin_id=PLUGIN_ID,claim_ref="claim"),inputs+["claim"])
    add("acceptance","acceptance_spec",policy("context",{"value":"1"}),["context"])
    request=add("request","evaluation_request",{"plugin_id":PLUGIN_ID,"context_ref":"context","source_view_ref":"qf","target_view_ref":"qh",
        "link_ref":"link","acceptance_ref":"acceptance","observables":["value"]},["context","qf","qh","link","acceptance"])
    return Bundle(tuple(artifacts.values()),request.ref)


def evolution_steps():
    return [dict(gain=gain,source_offset="0",target_offset="1/1000",unit="1",contribution_id="local:"+str(i))
            for i,gain in enumerate(("3/2","-1/2","2"))]


if __name__=="__main__":
    for filename,kwargs in (("bundle.json",{}),("cover.bundle.json",{"cover":True}),
                             ("dynamics.bundle.json",{"observable":("0","1"),"steps":evolution_steps()})):
        result=build_program(**kwargs)
        Path(__file__).with_name(filename).write_text(json.dumps(result.to_dict(),ensure_ascii=False,indent=2)+"\n")
        print(filename,result.semantic_digest)
