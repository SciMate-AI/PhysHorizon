"""Run the brief's same-center/different-acceleration example with real checkers."""
from fractions import Fraction as F
import json
from pathlib import Path

from physhorizon import evaluate, replay
from physhorizon.coarse_graining import build_projection
from physhorizon.theory_catalog import build_catalog


def run(require_lean=False):
    # [start:closure-pair]
    cloud = build_projection(
        masses=["1", "1"], positions=["-1", "1"],
        velocities=["0", "0"], field=["-1", "0", "1"],
    )
    point = build_projection(
        masses=["1", "1"], positions=["0", "0"],
        velocities=["0", "0"], field=["-1", "0", "1"],
    )
    cloud_report, point_report = evaluate(cloud), evaluate(point)
    # [end:closure-pair]
    root = Path(__file__).resolve().parents[3]
    results = {}
    for name, bundle, assessment in (
        ("cloud", cloud, cloud_report), ("point", point, point_report),
    ):
        checked_replay = replay(bundle, assessment)
        moments = assessment["moment_projection"]["moments"]
        # Independent mass-weighted sums, computed from the submitted inputs.
        state = bundle.get("state").payload
        masses = [F(q["value"]) for q in state["masses"]]
        xs = [F(q["value"]) for q in state["positions"]]
        vs = [F(q["value"]) for q in state["velocities"]]
        total = sum(masses)
        center = sum(m*x for m, x in zip(masses, xs))/total
        mean_acceleration = sum(m*(x*x-1) for m, x in zip(masses, xs))/total
        variance = sum(m*(x-center)**2 for m, x in zip(masses, xs))/total
        independent = dict(total_mass=total, center_position=center,
            center_velocity=sum(m*v for m, v in zip(masses, vs))/total,
            position_variance=variance, micro_acceleration=mean_acceleration,
            macro_acceleration=center*center-1, closure=variance)
        for key, value in independent.items():
            assert F(moments[key]) == value, (name, key)
        if require_lean:
            assert assessment["guarantee"]["verdict"] == "pass", name
            assert checked_replay["verdict"] == "pass", name
            assert assessment["theorem_certificates"], name
            assert all(c["result"]["details"]["audit"]["kernel_checked"]
                       for c in assessment["theorem_certificates"]), name
        results[name] = dict(moments=moments, guarantee=assessment["guarantee"],
            replay=checked_replay, bundle_digest=bundle.semantic_digest,
            assessment_digest=assessment["assessment_digest"],
            certificate_count=len(assessment["theorem_certificates"]),
            inputs=dict(masses=[str(x) for x in masses], positions=[str(x) for x in xs],
                        velocities=[str(x) for x in vs], field=["-1", "0", "1"]))
        archive = root / ".physhorizon/tutorial-showcases/closure-counterexample" / name
        archive.mkdir(parents=True, exist_ok=True)
        (archive/"bundle.json").write_text(json.dumps(bundle.to_dict(), indent=2)+"\n")
        (archive/"assessment.json").write_text(json.dumps(assessment, indent=2)+"\n")
    for key in ("total_mass", "center_position", "center_velocity"):
        assert F(results["cloud"]["moments"][key]) == F(results["point"]["moments"][key])
    assert F(results["cloud"]["moments"]["micro_acceleration"]) != F(results["point"]["moments"]["micro_acceleration"])

    names = ["quadratic_closure", "center_dynamics", "center_flow_bound",
             "nonlinear_closure_not_identifiable", "equilibrium_cloud_laws"]
    theory = build_catalog("mechanics.coarse_graining", names)
    assessment = evaluate(theory)
    checked_replay = replay(theory, assessment)
    if require_lean:
        assert assessment["guarantee"]["verdict"] == "pass"
        assert checked_replay["verdict"] == "pass"
        assert len(assessment["theorem_certificates"]) == len(names)
        assert all(c["result"]["details"]["audit"]["kernel_checked"]
                   for c in assessment["theorem_certificates"])
    archive = root / ".physhorizon/tutorial-showcases/closure-counterexample/theorems"
    archive.mkdir(parents=True, exist_ok=True)
    (archive/"bundle.json").write_text(json.dumps(theory.to_dict(), indent=2)+"\n")
    (archive/"assessment.json").write_text(json.dumps(assessment, indent=2)+"\n")
    results["theorems"] = dict(names=names, guarantee=assessment["guarantee"],
        replay=checked_replay, bundle_digest=theory.semantic_digest,
        assessment_digest=assessment["assessment_digest"],
        certificate_count=len(assessment["theorem_certificates"]))
    print("closure counterexample: two states, all-time witness, universal bounds and replay completed", flush=True)
    return results
