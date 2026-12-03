#!/usr/bin/env python3
"""Actual Lean experiments for affine tensors and solver-neutral P1 certificates."""

import argparse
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
from physhorizon.migration import revise_bundle
from physhorizon.mesh import candidate_payload,mesh_payload


def builder(name):
    s=importlib.util.spec_from_file_location("experiment_"+name,ROOT/"examples"/name/"build_bundle.py")
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver-python",default=".physhorizon/solver-env/bin/python")
    args=parser.parse_args()
    registry=default_registry();backend=registry.checkers["lean4.free_fall"].backend
    if not backend.status()["available"]:raise SystemExit(backend.status())
    geometry,mesh=builder("geometry"),builder("mesh");rows=[]
    def run(name,bundle,expected="pass"):
        # Neither the direct reference solution nor the built-in solver may run
        # in verification, even when the original candidate came from them.
        with patch("physhorizon.poisson.solve_exact",side_effect=AssertionError("No reference")),patch("physhorizon.mesh.solve_p1",side_effect=AssertionError("No solver")):
            result=evaluate(bundle,registry)
            if result["overall"]["verdict"]!=expected or result["guarantee"]["verdict"]!="pass":
                raise AssertionError((name,result["overall"],result["theorem_certificates"]))
            certs=result["theorem_certificates"]
            if not certs or not all(c["result"]["details"].get("audit",{}).get("kernel_checked")for c in certs):raise AssertionError("Actual kernel evidence required")
            replay_result=replay(bundle,result,registry)
        if replay_result["verdict"]!="pass":raise AssertionError("Replay mismatch")
        row={"name":name,"request_ref":result["request_ref"],"bundle_digest":bundle.semantic_digest,
            "overall":expected,"guarantee":"pass","acceptance":result["acceptance"],"kernel_checked":True,
            "assessment_digest":result["assessment_digest"],"theorem_certificate_digests":[c["certificate_digest"]for c in certs],
            "bounds":[{"observable":c["observable"],"upper_bound":c["upper_bound"],"unit":c["unit"]}for c in result["contracts"]],"replay":"pass"}
        if "geometry_semantics"in result:
            row["geometry_semantics"]={k:v for k,v in result["geometry_semantics"].items()if k!="certificate_result"}
        if "solver_evidence"in result:
            row["solver_evidence"]={k:v for k,v in result["solver_evidence"].items()if k!="certificate_result"}
        rows.append(row);print(name+": "+expected,flush=True)
        return result
    run("three_chart_all_tensor_variances",geometry.build_geometry())
    for count in(2,3,4,6):
        from fractions import Fraction
        nodes=[str(Fraction(i,count))for i in range(count+1)]
        run("uniform_mesh_cells="+str(count),mesh.build_mesh(nodes))
    run("nonuniform_mesh",mesh.build_mesh(("0","1/5","1/2","4/5","1")))
    run("nonzero_dirichlet",mesh.build_mesh(("0","1/3","1"),forcing=("2",),boundary=("1","2")))
    run("caller_strict_tolerance",mesh.build_mesh(limits={"value":"1/100000","gradient":"1/100000"}),"inconclusive")
    candidate=candidate_payload(mesh_payload(["0","1/3","2/3","1"]));candidate["values"][1]="0"
    run("inexact_discrete_candidate_actual_continuous_bound",mesh.build_mesh(candidate=candidate))
    solver=ROOT/args.solver_python
    if not solver.is_file():raise SystemExit("Install the optional SymPy producer environment first")
    raw={"nodes":["0","1/5","1/2","4/5","1"],"forcing":["0","6"],"boundary":["0","0"]}
    process=subprocess.run([str(solver),str(ROOT/"tools/candidates/sympy_mesh.py")],input=json.dumps(raw),
                           text=True,capture_output=True,check=True,timeout=60)
    external=json.loads(process.stdout)
    if external["values"]!=candidate_payload(mesh_payload(raw["nodes"]))["values"]:raise AssertionError("Independent nodal oracle differs")
    bundle=mesh.build_mesh(raw["nodes"],raw["forcing"],raw["boundary"],external)
    for name,value in(("sympy.candidate.json",external),("sympy.bundle.json",bundle.to_dict())):
        (ROOT/"examples/mesh"/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
    run("external_sympy_nonuniform_mesh",bundle)
    rejections=[]
    gb,mb=geometry.build_geometry(),mesh.build_mesh()
    edits=[("wrong_inverse",gb,"atlas",lambda p:p["charts"][1]["inverse"][0].__setitem__(0,"1")),
           ("wrong_transition",gb,"atlas",lambda p:p["transitions"][1]["offset"].__setitem__(0,"0")),
           ("wrong_variance",gb,"transport",lambda p:p["tensors"][0].update(slots=["down"])),
           ("wrong_chart",gb,"transport",lambda p:p["tensors"][0].update(target_chart="lab")),
           ("zero_length_cell",mb,"mesh",lambda p:p["nodes"].__setitem__(1,"0")),
           ("missing_cell",mb,"mesh",lambda p:p["cells"].pop()),
           ("wrong_boundary",mb,"candidate",lambda p:p["values"].__setitem__(0,"1")),
           ("wrong_discretization",mb,"discretization",lambda p:p.update(basis="unknown")),
           ("wrong_run_input",mb,"run",lambda p:p.update(arithmetic="float64"))]
    for name,b,key,fn in edits:
        p=b.get(key).payload;fn(p)
        try:evaluate(revise_bundle(b,{key:p})[0],registry)
        except ValidationError as error:rejections.append({"name":name,"error_code":error.code})
        else:raise AssertionError("Expected rejection "+name)
    body={"schema_version":"0.1","runtime":{"implementation_digest":implementation_digest(),"capabilities":registry.capabilities()},
          "lean":backend.status(),"experiments":rows,"rejections":rejections,
          "reference_solver_guard":"solve_exact and solve_p1 raise during verification and replay"}
    result=dict(body,experiment_digest=digest(body))
    (ROOT/"docs/experiments/geometry_mesh.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    report=["# 张量、仿射坐标图与网格认证实验","","由 `python3 tools/experiment_geometry_mesh.py` 实际运行 Lean 并重放生成。",
            "","| 实验 | 保证 | 验收总体 | 连续误差界 |","|---|---|---|---|"]
    for row in rows:
        bounds="; ".join(c["observable"]+" ≤ "+c["upper_bound"]for c in row["bounds"])
        report.append(f"| {row['name']} | {row['guarantee']} | {row['overall']} | {bounds} |")
    report += ["","张量实例包括向量、协向量、(0,2)/(2,0)/(1,1) 及另一指标顺序，保留 SI 量纲和坐标图。Lean 重查光滑性、Jacobian、逆映射、全部三图复合与变换/收缩不变量。运行时为维数 1–4、秩≤2 的实仿射空间。",
        "","网格证书覆盖闭区间内全部点。P1 单元梯度在顶点按明确左侧单元选择，不宣称顶点处存在经典导数。认证路线为光滑重构的连续残差稳定性，加每个单元的值/梯度重构差；不计算精确参考解。刚度/载荷由精确积分重建，实际积分、装配数字和离散缺陷也进入 Lean 命题。",
        "","单独输出离散缺陷；故意扰动节点后仍可取得相应连续误差保证，但不会被标作离散方程精确解。严格调用方容差返回 inconclusive，上界过大不是反证。",
        "","外部候选由 SymPy 独立组装和解 P1 系统，再从节点插值得到重构；验收期间禁止调用项目内参考求解器及候选求解器。",
        "","两单元三次解问题的光滑重构残差界为 3，实际执行非零残差稳定性＋单元差组合；更多单元可重构出该实例的三次解，残差为零。此行为由候选重构决定，不要求认证器知道参考解。",
        "","9 项语义错配用例均被拒绝；错误张量目标和低报重构界的 Lean 拒绝另由集成测试覆盖。自然语言只保留未来候选 IR 适配入口，当前未开发 Agent。",
        "","[完整实验数据](geometry_mesh.json) · [外部网格候选生成器](../../tools/candidates/sympy_mesh.py)","",
        "实验摘要：`"+result["experiment_digest"]+"`",""]
    (ROOT/"docs/experiments/geometry_mesh.md").write_text("\n".join(report))
    print(f"Completed {len(rows)} experiments and {len(rejections)} rejections.")


if __name__=="__main__":main()
