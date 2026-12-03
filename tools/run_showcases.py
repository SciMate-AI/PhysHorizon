#!/usr/bin/env python3
"""Run the published physics examples and save reproducible teaching data."""
import argparse
from contextlib import redirect_stdout
from fractions import Fraction as F
import io
import json
import os
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.engine import implementation_digest
from physhorizon.lean_backend import LeanBackend


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-lean", action="store_true")
    parser.add_argument("--closure-counterexample", action="store_true",
                        help="Also check the Chinese brief's non-closed center projection and all-time witness")
    parser.add_argument("--output", type=Path, default=ROOT / ".physhorizon/tutorial-showcases/results.json")
    args = parser.parse_args()
    status = LeanBackend().status()
    if args.require_lean and not status["available"]:
        raise RuntimeError("An explicitly configured actual Lean backend is required")
    previous = Path.cwd()
    cases = {}
    try:
        os.chdir(ROOT)
        for name in ("free_fall", "micro_macro"):
            with redirect_stdout(io.StringIO()):
                case = runpy.run_path(str(ROOT / "examples/tutorials" / (name + ".py")))
            assessment, bundle = case["assessment"], case["bundle"]
            if args.require_lean:
                assert assessment["guarantee"]["verdict"] == "pass", name
                assert assessment["theorem_certificates"], name
                assert case["replayed"]["verdict"] == "pass", name
            out = dict(bundle_digest=bundle.semantic_digest, assessment_digest=assessment["assessment_digest"],
                       guarantee=assessment["guarantee"], acceptance=assessment["acceptance"],
                       dimensions=assessment["dimensions"], enclosures=assessment["enclosures"],
                       replay=case["replayed"], certificate_count=len(assessment["theorem_certificates"]))
            if name == "micro_macro":
                moments = assessment["moment_projection"]["moments"]
                # Independent arithmetic with the printed physical inputs.
                masses, xs, vs = list(map(F, ["1", "3"])), list(map(F, ["-1", "1"])), list(map(F, ["2", "-2"]))
                total = sum(masses)
                center = sum(m*x for m,x in zip(masses,xs))/total
                variance = sum(m*(x-center)**2 for m,x in zip(masses,xs))/total
                assert F(moments["closure"]) == 3*variance == F("9/4")
                assert F(moments["micro_energy"]) == sum(m*v*v/2 for m,v in zip(masses,vs))
                assert F(moments["micro_energy"]) == F(moments["bulk_energy"]) + F(moments["internal_energy"])
                strict = case["strict_assessment"]
                assert strict["acceptance"] is None or strict["acceptance"]["verdict"] in (None, "fail")
                if args.require_lean:
                    assert strict["guarantee"]["verdict"] == "pass"
                    assert strict["acceptance"]["verdict"] == "fail"
                out.update(moments=moments, strict_guarantee=strict["guarantee"], strict_acceptance=strict["acceptance"],
                           inputs=dict(masses=["1","3"],positions=["-1","1"],velocities=["2","-2"],field=["1","2","3"]),
                           caller_limits=dict(acceleration="2",kinetic_energy="5"))
            else:
                out["parameters"] = bundle.get("context:vacuum_radial").payload["parameters"]
            cases[name] = out
            archive = ROOT / ".physhorizon/tutorial-showcases" / name
            archive.mkdir(parents=True, exist_ok=True)
            (archive / "assessment.json").write_text(json.dumps(assessment, ensure_ascii=False, indent=2) + "\n")
            (archive / "bundle.json").write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
            if "strict_assessment" in case:
                (archive / "strict-assessment.json").write_text(json.dumps(case["strict_assessment"], ensure_ascii=False, indent=2) + "\n")
            print(name + ": example, replay, and arithmetic cross-check completed", flush=True)
        if args.closure_counterexample:
            helper = runpy.run_path(str(ROOT / "docs/brief/zh/counterexample.py"))
            cases["closure_counterexample"] = helper["run"](args.require_lean)
    finally:
        os.chdir(previous)
    report = dict(schema_version="documentation_examples/0.1", runtime_digest=implementation_digest(),
                  backend=status, cases=cases,
                  scope="Re-executed examples; this teaching summary is not a replacement for checking the bound certificates")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("Saved", args.output)


if __name__ == "__main__":
    main()
