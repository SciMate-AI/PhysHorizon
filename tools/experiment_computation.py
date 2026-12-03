#!/usr/bin/env python3
"""Replay fourth-innovation acceptance and first textbook package with real Lean.

Training runs as an explicitly invoked independent process. Verification is
executed with project solvers and all producer execution guarded against use.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.canonical import digest
from physhorizon.engine import default_registry,evaluate,implementation_digest,replay
from physhorizon.errors import ValidationError
from physhorizon.learned import ReluComputationLink,relu_source
from physhorizon.migration import revise_bundle
from physhorizon.newton import build_newton,NewtonParticleLink,newton_source
from physhorizon.theory_catalog import build_catalog


def builder():
    s=importlib.util.spec_from_file_location("experiment_computation_builder",ROOT/"examples/computation/build_bundle.py")
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m


def train(raw):
    script=ROOT/"tools/candidates/train_relu.py"
    process=subprocess.run([sys.executable,str(script)],input=json.dumps(raw),text=True,capture_output=True,check=True,timeout=60)
    return dict(input=raw,output=json.loads(process.stdout),stdout=process.stdout,exit_code=process.returncode,stderr=process.stderr,
        stdout_digest="sha256:"+hashlib.sha256(process.stdout.encode()).hexdigest(),
        producer_source=dict(language="python",text=script.read_text(),content_digest="sha256:"+hashlib.sha256(script.read_bytes()).hexdigest()))


def main():
    m=builder();reg=default_registry();backend=reg.checkers["lean4.free_fall"].backend
    if not backend.status()["available"]:raise SystemExit(backend.status())
    rows=[];rejections=[]
    actual_subprocess_run=subprocess.run
    def proof_process_only(args,*positional,**kwargs):
        if str(args[0]) not in (str(backend.lake),backend._environment["lean"]):
            raise AssertionError("Verification may only invoke the fixed Lean backend")
        return actual_subprocess_run(args,*positional,**kwargs)
    def run(name,b,expected="pass"):
        with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("No reference solver")),patch("physhorizon.mesh.solve_p1",side_effect=AssertionError("No candidate solver")),patch("subprocess.run",side_effect=proof_process_only):
            result=evaluate(b,reg)
            if result["overall"]["verdict"]!=expected or result["guarantee"]["verdict"]!="pass":
                raise AssertionError((name,result["overall"],[c["result"]for c in result["theorem_certificates"]]))
            certs=result["theorem_certificates"]
            if not certs or not all(c["result"]["details"]["audit"]["kernel_checked"] for c in certs):raise AssertionError("Actual kernel proof required")
            if replay(b,result,reg)["verdict"]!="pass":raise AssertionError("Replay differs")
        row=dict(name=name,request_ref=result["request_ref"],bundle_digest=b.semantic_digest,overall=expected,guarantee="pass",
            acceptance=result["acceptance"],kernel_checked=True,replay="pass",assessment_digest=result["assessment_digest"],
            theorem_certificate_digests=[c["certificate_digest"]for c in certs],
            bounds=[dict(observable=c["observable"],upper_bound=c["upper_bound"],unit=c["unit"])for c in result["contracts"]])
        if "solver_evidence"in result:row["solver_evidence"]=result["solver_evidence"]
        if "computation_evidence"in result:row["computation_evidence"]=result["computation_evidence"]
        rows.append(row);print(name+": "+expected,flush=True);return result
    run("general_coercive_hilbert_theorems",build_catalog("analysis.coercive_weak"))
    captured={}
    for name,cells,steps in (("trained_relu_2_cells",2,2000),("trained_relu_4_cells",4,2000),("undertrained_relu_4_cells",4,1),("trained_relu_8_cells",8,4000)):
        c=train(m.input_spec(cells,steps));captured[name]=c
        run(name,m.build_computation(c))
    primary=captured["trained_relu_4_cells"]
    for file,obj in (("trained.candidate.json",primary),("bundle.json",m.build_computation(primary).to_dict()),
                     ("weak.bundle.json",build_catalog("analysis.coercive_weak").to_dict())):
        (ROOT/"examples/computation"/file).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
    # This threshold belongs only to this explicit experimental request.
    run("trained_relu_caller_strict",m.build_computation(primary,limits={"value":"1/1000","gradient":"1/1000"}),"inconclusive")
    run("newton_textbook_universal",build_catalog("mechanics.newton_particle"))
    for n in (1,2,3,4):
        kw=dict(position=[str(i)for i in range(n)],velocity=[str(1-i)for i in range(n)],force=[str(i-2)for i in range(n)],boost=["1/3"]*n)
        run("newton_model_dimension="+str(n),build_newton(**kw))
    run("newton_zero_force",build_newton(force=("0","0","0")))
    for file,obj in (("bundle.json",build_newton().to_dict()),("theorems.bundle.json",build_catalog("mechanics.newton_particle").to_dict())):
        (ROOT/"examples/newton"/file).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
    trained=m.build_computation(primary);newton=build_newton()
    edits=[("wrong_weight",trained,"weights",lambda p:p["neurons"][0].update(weight="10")),
        ("uncovered_knot",trained,"weights",lambda p:p["neurons"][0].update(knot="1/7")),
        ("different_run_problem",trained,"input",lambda p:p.update(problem_ref="candidate")),
        ("changed_producer_source",trained,"producer",lambda p:p.update(text=p["text"]+"\n")),
        ("changed_raw_output",trained,"output",lambda p:p.update(raw_stdout="{}")),
        ("failed_run_exit",trained,"log",lambda p:p.update(exit_code=1)),
        ("wrong_output_reconstruction",trained,"output",lambda p:p.update(smooth_reconstruction=["0"])),
        ("wrong_newton_force_unit",newton,"context",lambda p:p["net_force"][0].update(unit="J")),
        ("noninertial_frame",newton,"context",lambda p:p.update(frame="rotating")),
        ("wrong_newton_trajectory",newton,"model",lambda p:p["position_coefficients"][0].__setitem__(2,"100"))]
    for name,b,key,fn in edits:
        p=b.get(key).payload;fn(p)
        try:evaluate(revise_bundle(b,{key:p})[0],reg)
        except ValidationError as error:rejections.append(dict(name=name,error_code=error.code))
        else:raise AssertionError("Expected semantic rejection: "+name)
    # Bypass Python's checks to make the kernel reject a false network identity
    # and a false textbook trajectory. These are failed proof attempts, not proofs.
    for name,b,link,emit in (("kernel_wrong_network_weight",trained,ReluComputationLink,relu_source),
                             ("kernel_wrong_newton_coefficient",newton,NewtonParticleLink,newton_source)):
        o=link("experiment").validate(b)
        if name.startswith("kernel_wrong_network"):
            bias,slope,neurons=o["weights"];bad=list(neurons);bad[0]=(bad[0][0]+1,bad[0][1]);o["weights"]=(bias,slope,tuple(bad))
        else:
            cs=list(o["coefficients"]);cs[0]=(cs[0][0],cs[0][1],cs[0][2]+1);o["coefficients"]=tuple(cs)
        checked=backend.check_source(emit(o,o["claim"].digest),o["claim"].digest)
        if checked.verdict!="inconclusive" or checked.details.get("reason")!="lean_rejected_candidate":raise AssertionError(checked)
        rejections.append(dict(name=name,error_code="lean_rejected_candidate"))
    body=dict(schema_version="0.1",runtime=dict(implementation_digest=implementation_digest(),capabilities=reg.capabilities()),
        lean=backend.status(),experiments=rows,rejections=rejections,
        scope="Actual captured independent training, all-cell stored network proof, conditional Hilbert theorems, first Newton chapter; no reference solver in certification")
    report=dict(body,experiment_digest=digest(body));(ROOT/"docs/experiments/computation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    md=["# 带证据计算与首批教材实验","","由 `python3 tools/experiment_computation.py` 实际训练、Lean 检查并重放生成。","",
        "| 实验 | 保证 | 总体 | 误差上界 |","|---|---|---|---|"]
    for row in rows:
        md.append("| "+row["name"]+" | pass | "+row["overall"]+" | "+"; ".join(c["observable"]+" ≤ "+c["upper_bound"]for c in row["bounds"])+" |")
    md += ["","网络采用固定 knot 的单隐层 ReLU，最小化中点积分的 Dirichlet Ritz 能量，执行真实全批梯度下降。以六位十进制保存权重并代数满足边界；认证解释这些存储权重为精确有理数。训练损失/梯度仅为诊断，数学证书重新证明网络在全部单元的函数恒等、内部导数及连续误差。折点梯度使用显式单侧约定。",
        "","输入、输出原文、权重、生成器源码、离散化和日志均用精确工件引用绑定。记录并非不可伪造的执行证明；结果可靠性依赖重新检查的数学契约，不能由退出码或日志替代。",
        "","通用弱形式包实际证明任意实 Hilbert 空间上连续强制双线性型的解存在唯一性、残差/观测界和重构转移；具体 PDE 的空间、强制性及残差对偶范数必须由相应实例提供，未宣称已有一般高维 Sobolev 后端。",
        "","牛顿首章节有八项全称命题；1–4 维实例含正质量、显式惯性 SI 参考系、定律、初态、时间域、功率/总能量守恒和 Galilei 变换。物理定律以谓词/前提表达，没有添加物理公理。",
        "",str(len(rejections))+" 项错配/虚假证明尝试被拒绝。严格阈值是本实验调用方的选择；只有上界时超出预算返回 inconclusive。",
        "","[完整实验数据](computation.json) · [独立训练器](../../tools/candidates/train_relu.py) · [教材章节](../textbooks/newton-particle.md)",
        "","实验摘要：`"+report["experiment_digest"]+"`",""]
    (ROOT/"docs/experiments/computation.md").write_text("\n".join(md))
    print(f"Completed {len(rows)} experiments and {len(rejections)} rejections.",flush=True)


if __name__=="__main__":main()
