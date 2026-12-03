#!/usr/bin/env python3
"""Run admitted mechanics catalogues and instances through the actual kernel."""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon.canonical import digest
from physhorizon.engine import default_registry, evaluate, implementation_digest, replay
from physhorizon.errors import ValidationError
from physhorizon.lean_scalar import HEADER, audit, literal
from physhorizon.migration import revise_bundle
from physhorizon.oscillator import build_oscillator, HarmonicMotionLink, harmonic_source
from physhorizon.theory_catalog import build_catalog, CATALOGS


def main():
    registry = default_registry()
    backend = registry.checkers["lean4.harmonic_motion"].backend
    if not backend.status()["available"]:
        raise SystemExit(backend.status())
    rows, rejections = [], []

    def run(name, bundle):
        result = evaluate(bundle, registry)
        certs = result["theorem_certificates"]
        if (result["overall"]["verdict"] != "pass" or result["guarantee"]["verdict"] != "pass" or
                not certs or not all(c["result"]["details"].get("audit", {}).get("kernel_checked") for c in certs)):
            raise AssertionError((name, result["overall"], [c["result"] for c in certs]))
        if replay(bundle, result, registry)["verdict"] != "pass":
            raise AssertionError("Replay failed: " + name)
        row = dict(name=name, request_ref=result["request_ref"], bundle_digest=bundle.semantic_digest,
            overall="pass", guarantee="pass", acceptance=result["acceptance"], kernel_checked=True,
            replay="pass", assessment_digest=result["assessment_digest"],
            theorem_certificate_digests=[c["certificate_digest"] for c in certs])
        if "textbook_model" in result:
            row["textbook_model"] = result["textbook_model"]
        rows.append(row)
        print(name + ": pass", flush=True)

    for key in ("central_force", "harmonic_oscillator", "analytical_1d"):
        run("universal_" + key, build_catalog("mechanics." + key))
    for n in range(1, 5):
        run("oscillator_dimension=" + str(n), build_oscillator(position=[str(i-1) for i in range(n)],
            velocity=[str(2-i) for i in range(n)]))
    run("fractional_parameters_and_initial_state", build_oscillator(mass="3/2", stiffness="2/3", frequency="2/3",
        position=("-1/3",), velocity=("5/7",), duration="7/3"))
    run("nonzero_planar_angular_momentum", build_oscillator(position=("1", "0"), velocity=("0", "2")))
    run("zero_state", build_oscillator(position=("0",), velocity=("0",)))
    run("singleton_time_domain", build_oscillator(duration="0"))

    bundle = build_oscillator()
    changes = [
        ("nonpositive_mass", "context", lambda p: p["mass"].update(value="0")),
        ("wrong_frequency_law", "context", lambda p: p["frequency"].update(value="3")),
        ("angular_frequency_given_in_hertz", "context", lambda p: p["frequency"].update(unit="Hz")),
        ("missing_initial_velocity", "context", lambda p: p["initial_velocity"].clear()),
        ("wrong_frame", "context", lambda p: p.update(frame="rotating")),
        ("wrong_cosine_initial_state", "model", lambda p: p["position_coefficients"][0].__setitem__(0, "2")),
        ("wrong_sine_initial_state", "model", lambda p: p["position_coefficients"][0].__setitem__(1, "1")),
        ("shifted_phase", "model", lambda p: p.update(phase="omega_times_time_plus_pi")),
        ("unsupported_views", "model", lambda p: p.update(views=["newton"])),
        ("negative_time_domain", "domain", lambda p: p["time"].update(upper="-1")),
        ("different_force_law", "horizon", lambda p: p.update(law_id="damped_hooke_force")),
        ("changed_package_semantics", "package", lambda p: p.update(law="other")),
    ]
    for name, key, mutate in changes:
        payload = bundle.get(key).payload
        mutate(payload)
        changed = revise_bundle(bundle, {key: payload})[0]
        try:
            evaluate(changed, registry)
        except ValidationError as error:
            rejections.append(dict(name=name, error_code=error.code))
        else:
            raise AssertionError("Expected semantic rejection: " + name)

    def reject(name, source, binding):
        result = backend.check_source(source, binding)
        if result.verdict != "inconclusive" or result.details.get("reason") != "lean_rejected_candidate":
            raise AssertionError((name, result.to_dict()))
        rejections.append(dict(name=name, error_code="lean_rejected_candidate"))
        print(name + ": rejected", flush=True)

    for key in ("coefficients", "stiffness"):
        o = HarmonicMotionLink("experiment").validate(bundle)
        if key == "coefficients":
            o[key] = ((F(1), F(1)),)
        else:
            o[key] += 1
        reject("kernel_wrong_" + key, harmonic_source(o, o["claim"].digest), o["claim"].digest)
    planar = build_oscillator(position=("1", "0"), velocity=("0", "2"))
    o = HarmonicMotionLink("experiment").validate(planar)
    source = harmonic_source(o, o["claim"].digest)
    for name, fragment in (("energy", f"springPotential spring motion t={literal(8)}"),
                           ("angular", f"angular mass motion t 0 1={literal(4)}")):
        if fragment not in source:
            raise AssertionError("Missing target of proof mutation")
        reject("kernel_wrong_" + name, source.replace(fragment, fragment[:fragment.index("=")+1] + literal(0)), o["claim"].digest)
    for catalogue, theorem, premise in (
            ("mechanics.harmonic_oscillator", "harmonic_uniqueness", "q.velocity 0=r.velocity 0 → "),
            ("mechanics.central_force", "angular_conservation", "PhysHorizon.Mechanics.Central q force → ")):
        statement, proof = CATALOGS[catalogue][0][theorem]
        if premise not in statement:
            raise AssertionError("Missing target hypothesis")
        binding = build_catalog(catalogue, [theorem]).get("claim:" + theorem).digest
        reject("kernel_missing_premise_" + theorem, audit(HEADER, statement.replace(premise, ""), proof, binding), binding)

    body = dict(schema_version="0.1", runtime=dict(implementation_digest=implementation_digest(), capabilities=registry.capabilities()),
        lean=backend.status(), experiments=rows, rejections=rejections,
        scope="Sixteen complete universal mechanics types; exact harmonic motion, SI, initial data, uniqueness, energy, angular momentum and one-dimensional natural analytical views; no tolerance or floating-point trigonometry")
    report = dict(body, experiment_digest=digest(body))
    (ROOT / "docs/experiments/mechanics.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    md = ["# 教材续章实际实验", "", "由 `python3 tools/experiment_mechanics.py` 执行真实 Lean 检查与确定性重放。", "",
        "| 实验 | 保证 | 重放 | 认证结果 |", "|---|---|---|---|"]
    for row in rows:
        model = row.get("textbook_model")
        detail = "全称量词、定律前提与结论完整检查" if model is None else "E=" + model["initial_energy"]["value"] + " J；视图=" + ",".join(model["views"])
        md.append("| " + row["name"] + " | pass | pass | " + detail + " |")
    md += ["", "11 项实际实验均通过；12 项语义错配和 6 项绕过 Python 检查的错误证明尝试被拒绝。后者包括错误初速度、质量／刚度／频率关系、低报能量或角动量，以及删除唯一性初速度条件或中心力条件的全称命题。Lean 拒绝候选证明记为 inconclusive，不以此冒充物理命题反证。",
        "", "谐振子采用 Lean 实数 sin/cos 函数，证明两级导数、定律、两初态、存在的解析解及同初态唯一性。总能量与反对称角动量的数值为输入参数推出的精确有理数，定理覆盖整个显式时间区间；未引入误差容差或以采样替代全域证明。",
        "", "一维的 L/H 视图限于固定质量、时间无显含的自然系统，审核真实偏导、方程等价和 Legendre 关系；一般广义坐标仍继续扩展；多维自然系统、线性约束与二次势作用量驻值已由独立对象／分析目录和对象实验提供。",
        "", "[完整实验记录](mechanics.json) · [章节语义](../textbooks/mechanics.md) · [教材 PDF 清单](../textbooks/materials.md)",
        "", "实验摘要：`" + report["experiment_digest"] + "`", ""]
    (ROOT / "docs/experiments/mechanics.md").write_text("\n".join(md))
    print(f"Completed {len(rows)} experiments and {len(rejections)} rejections.", flush=True)


if __name__ == "__main__":
    main()
