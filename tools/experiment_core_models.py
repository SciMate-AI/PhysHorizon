#!/usr/bin/env python3
"""Run the shared-model examples and preserve actual input/proof/replay evidence."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.canonical import digest
from physhorizon.engine import default_registry,evaluate,implementation_digest,replay
from physhorizon.errors import ValidationError
from physhorizon.mechanical_models import MechanicalModel,CoreModelsLink,mechanical_source
from physhorizon.profiles import newtonian


def main():
    spec=importlib.util.spec_from_file_location("core_model_examples",ROOT/"examples/mechanical_models/build_bundle.py")
    examples=importlib.util.module_from_spec(spec);spec.loader.exec_module(examples)
    registry=default_registry();backend=registry.checkers["lean4.mechanical_model"].backend
    if not backend.status()["available"]:raise SystemExit(backend.status())
    rows=[];rejections=[]
    def run(name,definition):
        b=definition.request(duration="3");a=evaluate(b,registry)
        if a["overall"]["verdict"]!="pass" or a["acceptance"]is not None:raise AssertionError(a)
        result=replay(b,a,registry)
        if result["verdict"]!="pass":raise AssertionError(result)
        rows.append(dict(name=name,definition=definition.to_dict(),bundle=b.to_dict(),assessment=a,replay=result))
        print(name+": actual proof and replay passed",flush=True)
        return b,a
    for name,definition in (("uniform_force",examples.uniform_model()),("irrational_spring_frequency",examples.spring_model()),("three_particle_center",examples.particles_model())):
        last_b,last_a=run(name,definition)
    fresh=replay(last_b,last_a,default_registry())
    if fresh["verdict"]!="pass":raise AssertionError(fresh)
    for name,definition,field,value in (("wrong_acceleration",examples.uniform_model(),"acceleration",["9","0","-1"]),
            ("wrong_initial_position",examples.uniform_model(),"position",["8","1","-1"]),
            ("wrong_spring_frequency",examples.spring_model(),"frequency_squared","2"),
            ("wrong_particle_acceleration",examples.particles_model(),"acceleration",["9","0"])):
        candidate=definition.request(duration="3").get("candidate").payload
        candidate["bodies"][0][field]=value
        b=definition.request(duration="3",candidate=dict(bodies=candidate["bodies"]));a=evaluate(b,registry)
        result=a["theorem_certificates"][0]["result"]
        if result["execution_state"]!="completed" or result["details"].get("reason")!="lean_rejected_candidate" or result["verdict"]=="pass":raise AssertionError(a)
        rejections.append(dict(name=name,bundle=b.to_dict(),assessment=a))
        print(name+": actual Lean candidate rejection",flush=True)
    unknown=examples.unknown_model()
    if not unknown.missing_parameters or any(a.kind=="candidate_solution"for a in unknown.artifacts):raise AssertionError("Unknowns were solved")
    changed=examples.uniform_model().to_dict();changed["profile"]=newtonian(reference_frame_id="another-laboratory").to_dict()
    changed=MechanicalModel.from_dict(changed).request(duration="3")
    stale=replay(changed,rows[0]["assessment"],registry)
    if stale["execution_state"]!="stale":raise AssertionError(stale)
    body=dict(schema_version="0.1",runtime_digest=implementation_digest(),lean=backend.status(),experiments=rows,
        rejections=rejections,fresh_replay=fresh,changed_profile_replay=stale,unknown_definition=unknown.to_dict(),
        missing_parameters=list(unknown.missing_parameters),scope="Shared model constructors, explicit profiles and supported analytic candidates; no agent or inferred source facts")
    report=dict(body,experiment_digest=digest(body))
    (ROOT/"docs/experiments/core_models.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    md="# 公共力学模型与理论配置实验\n\n实际运行 `python3 tools/experiment_core_models.py`。\n\n"
    md+="- 常力质点、二维弹簧（频率平方为3/2）和三个不等质量粒子的质心联络均完成实际Lean证明及重放；后者另用新后端重放。\n"
    md+="- 质点证明包含合法解存在、所有合法轨迹的区间唯一性、Newton／Lagrange／Hamilton模型实现的双向对应及能量守恒；复用已有物理对象与定理。\n"
    md+="- 四个错误候选均由Lean完成后拒绝，分别改变加速度、初态、弹簧频率和单个粒子加速度；结构检查的pass仍保留。\n"
    md+="- 未知／符号模型只保存定义，不生成候选或完成证据；改参考配置令旧证据stale。\n\n"
    md+="[完整输入与证书](core_models.json)。实验摘要：`"+report["experiment_digest"]+"`。\n"
    (ROOT/"docs/experiments/core_models.md").write_text(md)
    print("Completed core-model experiments",flush=True)


if __name__=="__main__":main()
