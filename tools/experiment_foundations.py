#!/usr/bin/env python3
"""Reproduce a foundation-readiness matrix with real Lean and exact parameters."""

import argparse
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "examples/free_fall"))

from build_bundle import build
from build_chain import build_chain
from physhorizon.acceptance import policy
from physhorizon.canonical import digest
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.migration import revise_bundle, with_acceptance
from physhorizon.poisson import bernstein_candidate


def module(name):
    spec = importlib.util.spec_from_file_location(name + "_experiment", ROOT / "examples" / name / "build_bundle.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="docs/experiments/foundations.json")
    parser.add_argument("--report", default="docs/experiments/foundations.md")
    args = parser.parse_args()
    registry = default_registry()
    status = registry.checkers["lean4.free_fall"].backend.status()
    if not status["available"]:
        raise SystemExit("Experiments require actual Lean: " + status["reason"])
    scalar, poisson, probability, library = (module(name) for name in ("scalar_pipeline", "poisson1d", "probability", "library"))
    experiments, rejections = [], []

    def run(name, bundle, expected="pass", replay_check=False):
        assessment = evaluate(bundle, registry)
        result = assessment["overall"]["verdict"]
        if result != expected:
            diagnostics = [item["result"]["details"].get("diagnostic") for item in assessment["theorem_certificates"]]
            raise AssertionError((name, result, expected, diagnostics))
        row = {"name": name, "request_ref": assessment["request_ref"], "input_digest": bundle.semantic_digest,
               "overall": result, "guarantee": assessment["guarantee"]["verdict"] if assessment.get("guarantee") else None,
               "acceptance": assessment["acceptance"]["verdict"] if assessment.get("acceptance") else None,
               "bounds": [{key: contract[key] for key in ("observable", "unit", "upper_bound")} for contract in assessment["contracts"]],
               "probabilistic_contracts": assessment.get("probabilistic_contracts", []),
               "theorem_certificate_digests": [item["certificate_digest"] for item in assessment["theorem_certificates"]],
               "assessment_digest": assessment["assessment_digest"],
               "kernel_checked": all(item["result"]["details"].get("audit", {}).get("kernel_checked") is True for item in assessment["theorem_certificates"])}
        if not row["kernel_checked"] or not assessment["theorem_certificates"]:
            raise AssertionError("Actual Lean certificate required: " + name)
        if replay_check:
            row["replay"] = replay(bundle, assessment, registry)["verdict"]
        experiments.append(row)
        print(name + ": " + str(result), flush=True)
        return assessment

    run("universal_library_no_parameters", library.build_library(), replay_check=True)
    for height in ("1", "100", "10000"):
        bundle = build()
        cp = bundle.get("context:vacuum_radial").payload
        cp["parameters"]["H"]["value"] = height
        bundle = revise_bundle(bundle, {"context:vacuum_radial": cp})[0]
        run("free_fall_report_H=" + height, with_acceptance(bundle, policy("context:vacuum_radial", {"position": "m", "impact_time": "s"})))
    for gravities in (("9.8066",), ("9.80663", "9.8066"), ("9.80665",)):
        bundle = build_chain(gravities=gravities)
        run("gravity_chain=" + ",".join(gravities), with_acceptance(bundle, policy("context:vacuum_radial", {"position": "m", "impact_time": "s"})))
    for delta in ("0", "1/1000000", "1/1000", "1/10"):
        bundle = scalar.build_scalar(["0", "1"], [delta, "1"], ["-1", "1"], ["-1/2", "1/2"], ["0", "0", "1/2"])
        output = run("quadratic_delta=" + delta, bundle)
        bound = Fraction(output["contracts"][0]["upper_bound"])
        for x in (Fraction(-1, 2), Fraction(0), Fraction(1, 2)):
            assert abs(x*x/2 - (x + Fraction(delta))**2/2) <= bound
    bundle = scalar.example()
    run("scalar_units_and_domain", bundle, replay_check=True)
    for limit, expected in (("1/100", "pass"), ("1/100000", "inconclusive")):
        run("caller_tolerance=" + limit, with_acceptance(bundle, policy("context", {"value": "J/kg"}, {"value": limit})), expected)
    for forcing in (("2",), ("0", "6"), ("2", "-2", "1")):
        run("poisson_fem_f=" + ",".join(forcing), poisson.build_poisson(forcing=forcing), replay_check=forcing == ("0", "6"))
    run("poisson_bernstein_exact", poisson.build_poisson(candidate=bernstein_candidate(["0", "1/3", "2/3", "0"])), replay_check=True)
    run("poisson_nonzero_boundaries", poisson.build_poisson(forcing=("2",), candidate=bernstein_candidate(["1", "2", "2"]), boundary=("1", "2")))
    run("probability_correlated", probability.build_probability(), replay_check=True)
    run("probability_strict_rejection", probability.build_probability(limits={"failure_probability": "1/20"}), "fail")
    run("probability_disjoint_failures", probability.build_probability(weights={"a": "1/10", "b": "1/5", "c": "7/10"},
        values=[{"a": "0", "b": "0", "c": "0"}, {"a": "1", "b": "0", "c": "0"}, {"a": "1", "b": "1", "c": "0"}],
        edges=[{"upper_bound": "0", "failure_limit": limit, "contribution_id": str(i)} for i, limit in enumerate(("1/10", "1/5"))]))

    def reject(name, bundle, identity, edit, expected_code):
        payload = bundle.get(identity).payload
        edit(payload)
        try:
            evaluate(revise_bundle(bundle, {identity: payload})[0], registry)
        except ValidationError as error:
            if error.code != expected_code:
                raise
            rejections.append({"name": name, "error_code": error.code})
        else:
            raise AssertionError("Expected rejection: " + name)

    reject("domain_extension", scalar.example(), "domain", lambda p: p["interval"].update(upper="2"), "domain_not_covered")
    reject("coefficient_dimension", scalar.example(), "f", lambda p: p["coefficient_units"].__setitem__(1, "kg"), "dimension_mismatch")
    reject("poisson_boundary", poisson.build_poisson(), "candidate", lambda p: p["coefficients"].__setitem__(0, "1/100"), "boundary_mismatch")
    reject("probability_not_normalized", probability.build_probability(), "space", lambda p: p["probabilities"].update(tail="1/5"), "invalid_probability")

    for bundle in (scalar.example(), poisson.build_poisson(), probability.build_probability(), library.build_library()):
        pending = evaluate(bundle, default_registry(lean=False))
        assert pending["overall"]["execution_state"] == "pending"
        assert pending["dimensions"]["model_consistency"]["verdict"] == "pass"
    body = {"schema_version": "0.1", "runtime": experiments and assessment_runtime(registry), "lean": status,
            "experiments": experiments, "rejections": rejections,
            "backend_absence": "proof_pending_independent_results_preserved"}
    output = dict(body, experiment_digest=digest(body))
    path = ROOT / args.output
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    report = ["# 核心接口实验记录", "", "由 `python3 tools/experiment_foundations.py` 生成。每项均调用真实 Lean；无默认物理容差。",
              "", "表中的 pass 表示请求目标完成；guarantee 与 acceptance 分别保存。概率模型的分布由场景显式声明。",
              "", "| 实验 | 保证 | 验收 | 总体 |", "|---|---|---|---|"]
    report += [f"| {row['name']} | {row['guarantee']} | {row['acceptance'] or '未请求'} | {row['overall']} |" for row in experiments]
    report += ["", "| 故意破坏输入 | 拒绝原因 |", "|---|---|"]
    report += [f"| {row['name']} | {row['error_code']} |" for row in rejections]
    report += ["", "无后端的四类请求保留已完成检查，证明项为 pending。关键请求已确定性重放。",
               "", "Poisson 当前用精确多项式重构与参考解对比认证整区间误差；未声称已完成通用弱形式/FEM 网格或神经网络认证。",
               "", "完整精确参数、界、证书摘要和环境见 [foundations.json](foundations.json)。",
               "", "实验摘要：`" + output["experiment_digest"] + "`", ""]
    (ROOT / args.report).write_text("\n".join(report))
    print(f"Completed {len(experiments)} actual-Lean experiments and {len(rejections)} rejection cases.")


def assessment_runtime(registry):
    from physhorizon.engine import implementation_digest
    return {"implementation_digest": implementation_digest(), "capabilities": registry.capabilities()}


if __name__ == "__main__":
    main()
