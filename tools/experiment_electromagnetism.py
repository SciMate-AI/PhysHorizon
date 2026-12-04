#!/usr/bin/env python3
"""Actually check electromagnetic foundations, candidates and invalid claims."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.canonical import digest
from physhorizon.discovery import installed_index, describe_theorems
from physhorizon.electromagnetism_catalog import CATALOGS, E
from physhorizon.engine import default_registry, evaluate, replay, implementation_digest
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog
from electromagnetism_probes import probes


def main():
    registry = default_registry()
    backend = registry.checkers["lean4.installed_theory"].backend
    status = backend.status()
    if not status["available"]:
        raise SystemExit(status)
    catalogs = []
    for catalog in CATALOGS:
        bundle = build_catalog(catalog)
        assessment = evaluate(bundle, registry)
        repeated = replay(bundle, assessment, default_registry())
        if assessment["overall"]["verdict"] != "pass" or repeated["verdict"] != "pass":
            raise AssertionError(assessment)
        catalogs.append(dict(catalog=catalog, bundle=bundle.to_dict(), assessment=assessment, replay=repeated))
        print(catalog + ": actual full-type proofs and fresh replay passed", flush=True)
    checked = []
    for name, header, statement, proof, positive in probes():
        binding = digest(dict(experiment=name, statement=statement, proof=proof))
        source = audit(header, statement, proof, binding)
        result = backend.check_source(source, binding)
        if result.execution_state != "completed":
            raise AssertionError(result.to_dict())
        if positive:
            if result.verdict != "pass" or not result.details["audit"]["kernel_checked"]:
                raise AssertionError(result.to_dict())
        elif result.details.get("reason") != "lean_rejected_candidate":
            raise AssertionError(result.to_dict())
        checked.append(dict(name=name, statement=statement, proof=proof, source=source,
            binding=binding, expected_proof_success=positive, result=result.to_dict()))
        print(name + ": " + ("proved" if positive else "invalid submission rejected"), flush=True)
    index = installed_index()
    keys = [catalog + "/" + name for catalog, (items, _, _) in CATALOGS.items() for name in items]
    exported = describe_theorems(index, keys, backend)
    if exported["reason"] != "checked":
        raise AssertionError(exported)
    body = dict(schema_version="0.1", runtime_digest=implementation_digest(), lean=status,
        catalogs=catalogs, concrete_probes=checked, type_export=exported,
        scope="Smooth fixed Cartesian fields; constant isotropic SI medium; prescribed sources and external-field particles. Interface laws use explicit one-sided traces. No agent, general PDE solver or implicit tolerance.")
    report = dict(body, experiment_digest=digest(body))
    (ROOT / "docs/experiments/electromagnetism.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    lines = ["# 电动力学基础与视域联络实验", "",
        "由 `python3 tools/experiment_electromagnetism.py` 实际执行，记录完整输入与真实 Lean 检查。", "",
        f"- {len(keys)} 项独立完整命题经过内核、传递公理和实际类型检查，五个目录均以新后端重放。",
        "- 证明 Maxwell 电荷连续性、Poynting 局域能量平衡、势的齐次方程、规范不变性、静态双向联络和受控感应误差。",
        "- 非零平面波、表面电荷跳跃、牛顿带电质点及精确感应误差作为具体实例。",
        "- 用实际不等式证明拒绝把感应项精确丢掉；错误提交与反驳定理分开记录。",
        "- 错误波速、错误场值和错误静态替换的候选证明被 Lean 拒绝；不把编译失败本身称为命题的数学反证。",
        "- 无系统默认容差；感应拆分的误差在指定势／规范表示内成立，不宣称近似目标自动满足完整静态 Maxwell 方程。",
        "", "[完整输入、证明及证书](electromagnetism.json)。实验摘要：`" + report["experiment_digest"] + "`。", ""]
    (ROOT / "docs/experiments/electromagnetism.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
