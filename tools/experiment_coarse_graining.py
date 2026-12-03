#!/usr/bin/env python3
"""Audit concrete cross-horizon projections, counterexamples and replays."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.canonical import digest
from physhorizon.coarse_graining import build_projection, calculate, FiniteMomentLink, projection_source
from physhorizon.engine import default_registry, evaluate, replay, implementation_digest
from physhorizon.errors import ValidationError
from physhorizon.migration import revise_bundle


def main():
    registry=default_registry();backend=registry.checkers["lean4.finite_moment_projection"].backend
    if not backend.status()["available"]:raise SystemExit(backend.status())
    experiments=[];rejections=[]
    cases=[
        ("quadratic_closure",["1","3"],["-1","1"],["2","-2"],["1","2","3"],None,"pass"),
        ("affine_exact_acceleration",["1","3"],["-1","1"],["2","-2"],["1","2","0"],None,"pass"),
        ("coincident_cold_particles",["1","1"],["0","0"],["2","2"],["0","0","3"],None,"pass"),
        ("caller_budget_fails_link_still_proved",["1","3"],["-1","1"],["2","-2"],["1","2","3"],
            {"acceleration":"2","kinetic_energy":"5"},"fail"),
        ("caller_budget_endpoint",["1","3"],["-1","1"],["2","-2"],["1","2","3"],
            {"acceleration":"9/4","kinetic_energy":"6"},"pass"),
        ("nonclosure_equilibrium_microstate",["1","1"],["-1","1"],["0","0"],["-1","0","1"],None,"pass"),
        ("same_center_different_variance",["1","1"],["0","0"],["0","0"],["-1","0","1"],None,"pass"),
        ("single_particle_exact_limit",["3/7"],["2/3"],["5/11"],["-2/5","3/7","-5/13"],None,"pass"),
        ("negative_curvature_preserves_signed_closure",["2","5","7"],["-2","1/3","5/2"],
            ["1/3","-4","2"],["3/5","-1","-2/7"],None,"pass"),
    ]
    for name,m,x,v,f,limits,expected in cases:
        b=build_projection(m,x,v,f,limits);a=evaluate(b,registry)
        if (a["overall"]["verdict"]!=expected or a["guarantee"]["verdict"]!="pass" or
            replay(b,a,registry)["verdict"]!="pass" or
            not all(c["result"]["details"].get("audit",{}).get("kernel_checked")for c in a["theorem_certificates"])):
            raise AssertionError(a)
        experiments.append(dict(name=name,bundle=b.to_dict(),assessment=a,replay="pass"))
        print(name+": "+expected,flush=True)
    b=build_projection(["1","3"],["-1","1"],["2","-2"],["1","2","3"])
    for name,key,fn in [
        ("different_entity","macro",lambda p:p.update(entity_id="other")),
        ("changed_observable_alignment","link",lambda p:p.update(observable_alignment="names_only")),
        ("different_field_units","field",lambda p:p["coefficients"][2].update(unit="s^-2")),
        ("invalid_mass","state",lambda p:p["masses"][0].update(value="0")),
        ("erased_retained_state","macro_horizon",lambda p:p.update(retained_state=[])),
        ("snapshot_claims_all_times","domain",lambda p:p.update(semantics="all_times")),
    ]:
        payload=b.get(key).payload;fn(payload)
        try:evaluate(revise_bundle(b,{key:payload})[0],registry)
        except ValidationError as e:rejections.append(dict(name=name,error_code=e.code))
        else:raise AssertionError(name)
    o=FiniteMomentLink("experiment").validate(b);n=calculate(o)
    for key in ("closure","micro_energy","position_variance","internal_energy"):
        wrong=dict(n);wrong[key]+=1
        with patch("physhorizon.coarse_graining.calculate",return_value=wrong):source=projection_source(o,o["claim"].digest)
        result=backend.check_source(source,o["claim"].digest)
        if result.details.get("reason")!="lean_rejected_candidate":raise AssertionError(result.to_dict())
        rejections.append(dict(name="forged_"+key,result=result.to_dict()))
    missing=evaluate(b,default_registry(lean=False))
    if missing["dimensions"]["horizon_link"]["execution_state"]!="pending":raise AssertionError(missing)
    body=dict(schema_version="0.1",runtime_digest=implementation_digest(),lean=backend.status(),
        experiments=experiments,rejections=rejections,missing_checker_dimensions=missing["dimensions"])
    result=dict(body,experiment_digest=digest(body))
    (ROOT/"docs/experiments/coarse_graining.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"docs/experiments/coarse_graining.md").write_text(
        "# 微观—宏观联络实际实验\n\n通过 `python3 tools/experiment_coarse_graining.py` 执行真实 Lean 审核及重放。\n\n"+
        "| 实验 | 判定 |\n|---|---|\n"+"\n".join("| "+r["name"]+" | "+r["assessment"]["overall"]["verdict"]+" |"for r in experiments)+
        "\n\n9 项请求保留已证明联络；调用方严格阈值一例 fail。6 项语义错误与4项伪造数值被拒绝。\n\n"+
        "方言认证指定微观状态的观测约化，完整 Assessment 保存在[JSON](coarse_graining.json)。全时间动力学约化、真实静止粒子反例与带条件的轨迹误差另由[力学目录](../textbooks/textbook-mechanics.md)审核。\n\n"+
        "实验摘要：`"+result["experiment_digest"]+"`\n")
    print("Completed 9 projection experiments and 10 rejections.",flush=True)


if __name__=="__main__":main()
