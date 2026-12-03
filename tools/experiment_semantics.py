#!/usr/bin/env python3
"""Reproduce semantic kernels, certificate composition and reference-free compute."""

import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import Bundle, evaluate, replay
from physhorizon.canonical import digest
from physhorizon.engine import default_registry, implementation_digest
from physhorizon.errors import ValidationError
from physhorizon.library import THEOREMS,DEFAULT_THEOREMS
from physhorizon.migration import revise_bundle


def module(name,filename="build_bundle.py"):
    spec=importlib.util.spec_from_file_location(name.replace("/","_")+"_semantics_experiment",ROOT/"examples"/name/filename)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver-python",default=".physhorizon/solver-env/bin/python")
    parser.add_argument("--output",default="docs/experiments/semantics.json")
    parser.add_argument("--report",default="docs/experiments/semantics.md")
    args=parser.parse_args()
    registry=default_registry();backend=registry.checkers["lean4.free_fall"].backend
    if not backend.status()["available"]:raise SystemExit("Requires actual Lean: "+str(backend.status()))
    model,program,probability,library=(module(n)for n in("typed_model","certificate_program","probability","library"))
    residual=module("poisson1d","build_residual.py")
    rows=[]
    def run(name,bundle,expected="pass",guarantee="pass",replay_check=False):
        r=evaluate(bundle,registry)
        if r["overall"]["verdict"]!=expected or r["guarantee"]["verdict"]!=guarantee:
            raise AssertionError((name,r["overall"],[c["result"]["details"].get("diagnostic")for c in r["theorem_certificates"]]))
        cs=r["theorem_certificates"]
        kernel=bool(cs)and all(c["result"]["details"].get("audit",{}).get("kernel_checked")is True for c in cs)
        if guarantee=="pass"and not kernel:raise AssertionError("Actual kernel checks required: "+name)
        row={"name":name,"request_ref":r["request_ref"],"bundle_digest":bundle.semantic_digest,
            "overall":expected,"guarantee":guarantee,"acceptance":r["acceptance"],"kernel_checked":kernel,
            "assessment_digest":r["assessment_digest"],"theorem_certificate_digests":[c["certificate_digest"]for c in cs],
            "bounds":[{"observable":c["observable"],"unit":c["unit"],"upper_bound":c["upper_bound"]}for c in r["contracts"]]}
        for key in("solver_evidence","model_semantics","probabilistic_contracts","certificate_program"):
            if key in r:row[key]=r[key]
        if replay_check:
            row["replay"]=replay(bundle,r,registry)["verdict"]
            if row["replay"]!="pass":raise AssertionError("Replay mismatch: "+name)
        rows.append(row);print(name+": "+str(expected),flush=True)
        return r
    run("semantic_metatheorems_19",library.build_library(sorted(set(THEOREMS)-set(DEFAULT_THEOREMS))),replay_check=True)
    for speed in("-3/2","0","7/3"):
        run("typed_model_speed="+speed,model.build_model(speed=speed,duration="3/2"),replay_check=speed=="7/3")
    b=model.build_model();cp=b.get("context").payload;cp["facts"].pop()
    unknown=run("context_unknown",revise_bundle(b,{"context":cp})[0],None,None)
    assert unknown["overall"]["execution_state"]=="pending"
    cp=b.get("context").payload;cp["facts"][0]["value"]=False
    run("context_refuted",revise_bundle(b,{"context":cp})[0],"fail","fail")
    vp=b.get("model").payload;vp["laws"][0]["rhs"]["value"]="3"
    run("false_law_not_certified",revise_bundle(b,{"model":vp})[0],"inconclusive","inconclusive")
    run("triangle_restrict_cubic",program.build_program(),replay_check=True)
    run("shared_domain_cover_cubic",program.build_program(cover=True),replay_check=True)
    run("quartic_observable",program.build_program(observable=("0","0","0","0","1")))
    run("three_step_affine_dynamics",program.build_program(observable=("0","1"),steps=program.evolution_steps()),replay_check=True)
    for slope in("-3/2","0"):
        run("correlated_probability_slope="+slope,probability.build_probability(postprocess={
            "slope":slope,"offset":"7","input_unit":"m","output_unit":"m/s"}),replay_check=True)
    # This guard is an experiment about verifier dependencies, not proof evidence.
    with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("Reference solver must not run")):
        run("residual_bubble_without_reference",residual.build_residual(),replay_check=True)
        run("residual_exact_bernstein_without_reference",residual.build_residual(
            module("poisson1d").bernstein_candidate(["0","1/3","2/3","0"])),replay_check=True)
        run("loose_residual_cannot_certify_tolerance",residual.build_residual(limits={"value":"1/100","gradient":"1/100"}),"inconclusive")
        # Preserve the venv symlink path: resolving it bypasses pyvenv.cfg.
        solver=ROOT/args.solver_python
        if not solver.is_file():raise SystemExit("Install optional producer dependencies: "+str(solver))
        for order in(1,2,3):
            process=subprocess.run([str(solver),str(ROOT/"tools/candidates/sympy_galerkin.py"),"--order",str(order)],
                capture_output=True,text=True,check=True,timeout=60)
            candidate=json.loads(process.stdout)
            destination=ROOT/f"examples/poisson1d/sympy_order{order}.candidate.json"
            destination.write_text(json.dumps(candidate,ensure_ascii=False,indent=2)+"\n")
            bundle=residual.build_residual(candidate,limits={"value":"1/100","gradient":"1/100"})
            (ROOT/f"examples/poisson1d/sympy_order{order}.bundle.json").write_text(json.dumps(bundle.to_dict(),ensure_ascii=False,indent=2)+"\n")
            run("external_sympy_order="+str(order),bundle,"inconclusive"if order==1 else "pass",replay_check=True)
    rejections=[]
    for name,identity,fn in (("unknown_predicate","scenario",lambda p:p["assertions"][0]["formula"].update(predicate="undeclared")),
                             ("wrong_entity_sort","scenario",lambda p:p["entities"][0].update(sort="frame")),
                             ("wrong_law_unit","model",lambda p:p["laws"][0]["rhs"].update(unit="kg"))):
        payload=b.get(identity).payload;fn(payload)
        try:evaluate(revise_bundle(b,{identity:payload})[0],registry)
        except ValidationError as error:rejections.append({"name":name,"error_code":error.code})
        else:raise AssertionError("Expected rejection: "+name)
    missing=[]
    for name,bundle in(("model",model.build_model()),("program",program.build_program()),("residual",residual.build_residual())):
        r=evaluate(bundle,default_registry(lean=False))
        assert r["overall"]["execution_state"]=="pending"and r["dimensions"]["model_consistency"]["verdict"]=="pass"
        missing.append(name)
    body={"schema_version":"0.1","runtime":{"implementation_digest":implementation_digest(),"capabilities":registry.capabilities()},
        "lean":backend.status(),"experiments":rows,"rejections":rejections,"backend_absence_preserves_results":missing,
        "reference_solver_guard":"solve_exact raises if called during all residual evaluations"}
    result=dict(body,experiment_digest=digest(body))
    (ROOT/args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    report=["# 四项创新点语义与认证实验","","由 `python3 tools/experiment_semantics.py` 生成；每个通过的保证均含实际 Lean 内核证书。",
        "","| 实验 | 保证 | 总体 | 精确界 |","|---|---|---|---|"]
    for row in rows:
        bounds="; ".join(c["observable"]+" ≤ "+c["upper_bound"]+" "+c["unit"]for c in row["bounds"])
        report.append(f"| {row['name']} | {row['guarantee']} | {row['overall']} | {bounds} |")
    report += ["","前三项：多类型关系语言与量纲项、场景编译保语义、模型实现/行为语义、关系近似和统一演算 soundness。证书 DAG 的实际实例通过 Derivation.sound 与模型行为定理验收。",
        "","第四项：SymPy 1.14.0 独立解 Galerkin 线性系统，认证端只读候选系数并重建导数、边界、残差；连续解存在性和残差稳定性由 Lean 证明。认证期间禁止调用参考解构造器。",
        "","一阶候选残差界为 3，不能据此通过调用方的 1/100 规格，故验收 inconclusive；二/三阶候选残差为零并通过。高于阈值的宽松上界不作实际误差超限反证。",
        "","概率分布属于显式模型，相关事件共用空间；通用测度传播定理另含完整量词。场景前端是形式化 JSON，尚无自然语言解析。运行时模型/观测为受限标量多项式；向量/任意状态空间的元定理不表示已有所有物理方言适配器。",
        "","无后端保留独立结果；错误谓词、实体类型和单位被拒绝。未知上下文保留 pending，已被显式事实反驳的上下文 fail。",
        "","[完整实验数据](semantics.json) · [候选生成器](../../tools/candidates/sympy_galerkin.py)","",
        "实验摘要：`"+result["experiment_digest"]+"`",""]
    (ROOT/args.report).write_text("\n".join(report))
    print(f"Completed {len(rows)} semantic/computation experiments and {len(rejections)} rejections.")


if __name__=="__main__":main()
