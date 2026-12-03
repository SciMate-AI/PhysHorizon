#!/usr/bin/env python3
"""Verify, independently replay, and challenge the local Lean submission."""
import argparse
import json
from pathlib import Path

from local_plugin import (HERE, ROOT, make_registry, build_bundle, submission_source,
                          file_digest)
from physhorizon.canonical import digest, loads
from physhorizon.engine import check, evaluate, replay
from physhorizon.errors import ValidationError
from physhorizon.ir import Bundle
from physhorizon.lean_scalar import audit
from physhorizon.migration import revise_bundle

DEFAULT_OUTPUT = ROOT / ".physhorizon/contest-collision"


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def brief(assessment):
    return {
        "overall": assessment["overall"], "answer": assessment["submitted_answer"],
        "kernel_checked_certificates": sum(
            item["result"]["details"].get("audit", {}).get("kernel_checked") is True
            for item in assessment["theorem_certificates"]),
        "assessment_digest": assessment["assessment_digest"],
    }


def run_experiments(bundle, output):
    registry = make_registry()
    backend = registry.checkers["example.lean4.contest_collision"].backend
    assessment = evaluate(bundle, registry)
    if assessment["overall"]["verdict"] != "pass":
        raise AssertionError(brief(assessment))
    # A new backend means replay must actually launch Lean again.
    repeated = replay(bundle, assessment, make_registry())
    if repeated["verdict"] != "pass":
        raise AssertionError(repeated)

    counter_source = submission_source() + "\n" + (HERE / "Counterexamples.lean").read_text()
    counter_expected = """(¬ ContestCollision.SubmissionSpec ContestCollision.Counterexamples.wrongTime) ∧
      (∀ p : ContestCollision.Parameters,
        ContestCollision.separation p
          (ContestCollision.Submission.motion p (ContestCollision.Submission.collision p))
          (ContestCollision.Submission.answerTime p) <
        ContestCollision.separation p
          (ContestCollision.Submission.motion p (ContestCollision.Submission.collision p))
          (ContestCollision.Counterexamples.wrongTime p)) ∧
      (∀ p : ContestCollision.Parameters,
        ¬ ContestCollision.ImpactLaws p (ContestCollision.Counterexamples.velocitySwap p))"""
    counter_proof = """⟨ContestCollision.Counterexamples.wrong_answer_refuted,
      ContestCollision.Counterexamples.wrong_time_strictly_worse,
      ContestCollision.Counterexamples.velocity_swap_refuted⟩"""
    counter_binding = digest({"bundle": bundle.semantic_digest,
        "counterexamples": file_digest("Counterexamples.lean"), "experiment": "refuted_alternatives"})
    refutations = backend.check_source(audit(counter_source, counter_expected, counter_proof,
                                           counter_binding), counter_binding)
    if refutations.verdict != "pass":
        raise AssertionError(refutations.to_dict())

    # Changing the answer is permitted input. It must be proved, not looked up.
    wrong = build_bundle({"form": "coefficient_sqrt3_l_over_v0", "coefficient": "1/2", "unit": "s"})
    wrong_assessment = evaluate(wrong, registry)
    if (wrong_assessment["dimensions"]["derivation"]["verdict"] != "inconclusive" or
            wrong_assessment["dimensions"]["law_instantiation"]["verdict"] != "pass"):
        raise AssertionError(brief(wrong_assessment))
    stale = replay(wrong, assessment, registry)
    if stale["execution_state"] != "stale":
        raise AssertionError(stale)

    changed_semantics = []
    for name, key, field, value in (
            ("wrong_center_members", "horizon", "center_of_mass_members", ["A", "B", "C", "D"]),
            ("cut_before_impact", "horizon", "cut_timing", "before_impact_without_impulse"),
            ("changed_submission_digest", "submission", "file_digest", "sha256:" + "0" * 64)):
        payload = dict(bundle.get(key).payload, **{field: value})
        edited, _ = revise_bundle(bundle, {key: payload})
        try:
            check(edited, make_registry(lean=False))
        except ValidationError as error:
            if error.code != "contest_binding_mismatch":
                raise
            changed_semantics.append({"name": name, "error": error.to_dict()})
        else:
            raise AssertionError("Altered problem/source was accepted: " + name)

    rejected_proofs = []
    independent_goal = "ContestCollision.SubmissionSpec ContestCollision.Submission.answerTime"
    for name, extra, proof in (
            ("proof_of_true_instead_of_question", "", "True.intro"),
            ("sorry_in_submission", "", "by sorry"),
            ("custom_axiom_in_submission",
             "\naxiom contestInventedAnswer : " + independent_goal + "\n", "contestInventedAnswer")):
        binding = digest({"bundle": bundle.semantic_digest, "rejected_proof": name})
        result = backend.check_source(audit(submission_source() + extra, independent_goal, proof, binding), binding)
        if (result.execution_state != "completed" or result.verdict != "inconclusive" or
                result.details.get("reason") != "lean_rejected_candidate"):
            raise AssertionError(result.to_dict())
        rejected_proofs.append({"name": name, "result": result.to_dict()})

    missing = evaluate(bundle, make_registry(lean=False))
    if (missing["dimensions"]["model_consistency"]["verdict"] != "pass" or
            missing["dimensions"]["derivation"]["execution_state"] != "pending"):
        raise AssertionError(missing)
    report = {
        "schema_version": "0.1", "bundle_digest": bundle.semantic_digest,
        "runner_digest": file_digest("run.py"), "lean": backend.status(),
        "correct_submission": brief(assessment), "fresh_process_replay": repeated,
        "mathematical_refutations": refutations.to_dict(),
        "wrong_answer_submission": brief(wrong_assessment),
        "wrong_answer_dimensions": wrong_assessment["dimensions"],
        "stale_answer_replay": stale, "semantic_rejections": changed_semantics,
        "proof_rejections": rejected_proofs, "missing_checker_dimensions": missing["dimensions"],
    }
    report["experiment_digest"] = digest(report)
    write_json(output / "assessment.json", assessment)
    write_json(output / "wrong-answer.assessment.json", wrong_assessment)
    write_json(output / "experiments.json", report)
    return {"correct_submission": brief(assessment), "fresh_process_replay": repeated["verdict"],
            "refutation_certificate": refutations.verdict, "wrong_answer": wrong_assessment["overall"]["verdict"],
            "semantic_rejections": len(changed_semantics), "proof_rejections": len(rejected_proofs),
            "experiment_digest": report["experiment_digest"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "replay", "experiments"), nargs="?", default="verify")
    parser.add_argument("--bundle", type=Path, default=HERE / "bundle.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    bundle = Bundle.load(args.bundle)
    if args.mode == "verify":
        assessment = evaluate(bundle, make_registry())
        write_json(args.output / "assessment.json", assessment)
        result = brief(assessment)
    elif args.mode == "replay":
        assessment = loads((args.output / "assessment.json").read_text(encoding="utf-8"))
        result = replay(bundle, assessment, make_registry())
    else:
        result = run_experiments(bundle, args.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    verdict = (result["correct_submission"]["overall"]["verdict"]
               if args.mode == "experiments" else result.get("overall", result).get("verdict"))
    if verdict != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
