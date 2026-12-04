#!/usr/bin/env python3
"""Actually verify composed models, replay evidence, and reject bad proposals."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon import AffineConstraint, RigidModel
from physhorizon.canonical import digest
from physhorizon.engine import default_registry,evaluate,replay,implementation_digest


def main():
    spec=importlib.util.spec_from_file_location("composed_examples",ROOT/"examples/composable_mechanics/build_bundle.py")
    examples=importlib.util.module_from_spec(spec);spec.loader.exec_module(examples)
    registry=default_registry();status=registry.checkers["lean4.mechanical_model"].backend.status()
    if not status["available"]:raise SystemExit(status)
    experiments=[];rejections=[]
    definitions=examples.definitions()
    for name,d in definitions.items():
        b=d.request(duration="3");a=evaluate(b,registry)
        if a["overall"]["verdict"]!="pass" or a["acceptance"]is not None:raise AssertionError(a)
        r=replay(b,a,registry)
        if r["verdict"]!="pass":raise AssertionError(r)
        experiments.append(dict(name=name,definition=d.to_dict(),bundle=b.to_dict(),assessment=a,replay=r))
        print(name+": actual proof and replay passed",flush=True)
    fresh=replay(b,a,default_registry())
    if fresh["verdict"]!="pass":raise AssertionError(fresh)
    def reject(name,d,candidate=None):
        b=d.request(duration="3",candidate=candidate);a=evaluate(b,registry)
        result=a["theorem_certificates"][0]["result"]
        if result["execution_state"]!="completed" or result["details"].get("reason")!="lean_rejected_candidate" or result["verdict"]=="pass":raise AssertionError(a)
        if a["dimensions"]["model_consistency"]["verdict"]!="pass":raise AssertionError(a)
        rejections.append(dict(name=name,bundle=b.to_dict(),assessment=a))
        print(name+": actual Lean rejection",flush=True)
    edits=[("omitted_origin_acceleration","spring_observer",lambda c:c.update(observer_acceleration_at_zero=["-3/2"]*3)),
        ("omitted_rotation_terms","rotating_observer",lambda c:c.update(observer_acceleration_at_zero=["2"]*3)),
        ("wrong_multiplier","affine_constraint",lambda c:c.update(multipliers=["0"])),
        ("wrong_inverse","affine_constraint",lambda c:c.update(gram_inverse=[["1"]])),
        ("wrong_constrained_acceleration","constraint_observer",lambda c:c["bodies"][0].update(acceleration=["2"]*3)),
        ("wrong_spin","rigid",lambda c:c["body"].update(angular_rate="0")),
        ("wrong_rigid_acceleration","rigid_observer",lambda c:c["body"].update(acceleration=["0"]*3))]
    for name,key,edit in edits:
        d=definitions[key];c={k:v for k,v in d.request(duration="3").get("candidate").payload.items() if k!="model_ref"}
        edit(c);reject(name,d,c)
    reject("incompatible_position_constraint",examples.particle().constrained(AffineConstraint.create([["1","1","0"]],["4"],position=["999"])))
    reject("incompatible_velocity_constraint",examples.particle().constrained(AffineConstraint.create([["1","1","0"]],["0"])))
    raw=examples.rigid_model().to_dict()
    raw["body"]["torque"]=[dict(kind="Exact",value="0",unit="N*m",epistemic_role="model_specification")]*3
    reject("omitted_steady_spin_torque",RigidModel.from_dict(raw))
    stale=replay(examples.particle().observed_by(examples.observer()).request(duration="3"),experiments[1]["assessment"],registry)
    if stale["execution_state"]!="stale":raise AssertionError(stale)
    body=dict(schema_version="0.1",runtime_digest=implementation_digest(),lean=status,
        experiments=experiments,rejections=rejections,fresh_replay=fresh,changed_observer_replay=stale,
        scope="Generic Lean refinements; finite exact affine constraints, analytic Newtonian candidates, steady axial rigid spin. No agent or general ODE solver.")
    report=dict(body,experiment_digest=digest(body))
    (ROOT/"docs/experiments/composed_mechanics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    text="""# 可组合力学模型实验

由 `python3 tools/experiment_composed_mechanics.py` 实际执行，完整记录输入、独立候选、Lean源码、内核审计和重放结果。

- 六个模型：加速系中的无理频率弹簧、旋转系中的质点、移动仿射约束、约束与旋转系组合、非零稳态力矩的有限刚体、刚体—质心—旋转观察系组合。
- 约束反力乘子由定律推出；检查Gram逆、合法行为非空、全部合法轨迹的区间唯一性、d’Alembert对应、反力功率和能量平衡。给出位置约束时保留积分常数。
- 刚体检查实际惯量、姿态与角速度兼容、欧拉方程、基准系角动量导数和质心闭合；仅对质心观测建立联络。
- 十个反例均在结构检查通过后，由实际Lean拒绝。篡改观察系令原证据失效；另以新后端重放组合证据。
- 通用构造支持更一般的Lean定律；此JSON编译器不声明支持一般刚体接触约束或任意转动的求解。

"""
    text+="[完整工件与证书](composed_mechanics.json)。实验摘要：`"+report["experiment_digest"]+"`。\n"
    (ROOT/"docs/experiments/composed_mechanics.md").write_text(text)
    print("Completed six compositions and ten actual rejection checks",flush=True)


if __name__=="__main__":main()
