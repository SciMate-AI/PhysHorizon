"""Trusted local contest submission adapter, explicitly registered by run.py.

The JSON envelope names and hashes four allowlisted local Lean files. It never
selects a path, imports a plugin, or supplies executable Lean. Scenario.lean and Model.lean separate source representation and selected dynamics;
Problem.lean is the reviewed formal question; Submission.lean is developer-owned proof code.
This is an example extension of the existing Registry and LeanBackend, not a
new built-in dialect or a sandbox for untrusted contest submissions.
"""

import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.acceptance import PROFILES
from physhorizon.assessment import CheckResult
from physhorizon.canonical import digest, loads, require_fields
from physhorizon.composition import validate_evidence_closure
from physhorizon.errors import ValidationError
from physhorizon.intervals import rational
from physhorizon.ir import Artifact, Bundle
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import audit, literal
from physhorizon.plugins import Capability, Registry, check_claims
from physhorizon.provenance import StatementLedger

HERE = Path(__file__).resolve().parent
DIALECT = "example.contest_collision/0.2"
PLUGIN_ID = "example.contest_collision"
CHECKER_ID = "example.lean4.contest_collision"


def file_digest(filename):
    return "sha256:" + hashlib.sha256((HERE / filename).read_bytes()).hexdigest()


def read_answer():
    return loads((HERE / "answer.json").read_text(encoding="utf-8"))


def answer_coefficient(answer):
    require_fields(answer, ("form", "coefficient", "unit"))
    if answer["form"] != "coefficient_sqrt3_l_over_v0" or answer["unit"] != "s":
        raise ValidationError("answer_shape_mismatch", "Submit a time k*sqrt(3)*l/v0 in seconds")
    if type(answer["coefficient"]) is not str:
        raise ValidationError("inexact_answer", "The coefficient must be an exact rational string")
    return rational(answer["coefficient"])



def statement_ledger():
    def row(key, role, text, deps=(), sources=(), evidence=()):
        return dict(id=key,role=role,statement=text,dependencies=list(deps),source_ids=list(sources),evidence_ids=list(evidence))
    return StatementLedger.from_dict(dict(schema_version="0.1",context_id="contest_selected_model",sources=["user_problem"],statements=[
        row("scene","given","Four equal masses, given geometry and incoming motion",sources=["user_problem"]),
        row("elastic","given","B-D impact is elastic; strings sever immediately after impact",sources=["user_problem"]),
        row("parameters","unknown","Numerical values m,l,v0 are unspecified"),
        row("newton","model_assumption","Fixed positive masses and Newtonian impulse balance",["scene"]),
        row("impact_model","model_assumption","Instantaneous planar normal impact, tension nonnegativity, nonextension and impulse-rate complementarity",["scene","elastic"]),
        row("post_model","model_assumption","Severing gives no impulse; projected post-impact motion is force-free",["scene","elastic"]),
        row("state_variables","unknown","Outgoing velocities, contact and string impulses"),
        row("proposed_state","candidate","Submission.collision proposes outgoing velocities and impulses"),
        row("impact_result","derived","Selected impact laws have the submitted unique solution",["newton","impact_model"],evidence=["impact_claim"]),
        row("answer","derived","All admissible post-impact motions have the submitted closest-approach time",["impact_result","post_model"],evidence=["answer_claim"]),
    ]))

def build_bundle(answer=None):
    answer = read_answer() if answer is None else answer
    answer_coefficient(answer)  # Any rational coefficient; no answer key here.
    items = {}

    def add(key, kind, payload, refs=()):
        items[key] = Artifact.create(key, kind, DIALECT, payload,
                                     [items[ref].ref for ref in refs])

    add("source", "source", {
        "source_kind": "user_problem",
        "text": (HERE / "problem.txt").read_text(encoding="utf-8").strip(),
        "transcription": "reviewed_from_user_image",
    })
    add("scenario", "scenario", {
        "source_refs": ["source"],
        "entities": [{"id": ball, "sort": "rigid_small_ball"} for ball in "ABCD"],
        "connections": [{"id": "AB", "kind": "flexible_massless_inextensible_string"},
                        {"id": "BC", "kind": "flexible_massless_inextensible_string"}],
        "assertions": ["four_equal_masses", "A_B_C_initially_at_rest", "AB_BC_equal_lengths",
                       "angle_positive_x_to_BC_is_pi_over_3", "D_incoming_along_negative_y",
                       "elastic_head_on_B_D_impact", "strings_sever_immediately_after_impact"],
        "parameter_slots": {key: {"kind": "Unknown"} for key in ("m", "l", "v0")},
        "question": {"observable": "time_of_closest_approach", "moving_entity": "D",
                     "center_of_mass_members": ["A", "B", "C"]},
    }, ["source"])
    add("context", "model_context", {
        "scenario_ref": "scenario", "source_refs": ["source"],
        "frame": "inertial_cartesian_horizontal_plane", "dimension": 2, "unit_system": "SI",
        "parameters": {key: {"role": "universally_quantified", "domain": "positive_real", "unit": unit}
                       for key, unit in (("m", "kg"), ("l", "m"), ("v0", "m/s"))},
        "interpretation": "translational_point_center_contest_model",
        "impact_geometry": {"A": ["-l", "0"], "B": ["0", "0"],
                            "C": ["l/2", "sqrt(3)*l/2"], "D": ["0", "0"]},
        "incoming_velocities": {"A": ["0", "0"], "B": ["0", "0"],
                                "C": ["0", "0"], "D": ["0", "-v0"]},
    }, ["scenario", "source"])
    add("domain", "domain", {
        "context_ref": "context", "parameters": "all_m_l_v0_strictly_positive",
        "post_impact_time": {"lower": "0", "upper": "unbounded", "unit": "s"},
    }, ["context"])
    add("horizon", "horizon", {
        "context_ref": "context", "domain_ref": "domain",
        "spacetime": "galilean_time_euclidean_plane",
        "phases": ["instantaneous_velocity_jump", "force_free_smooth_post_impact_motion"],
        "impact_laws": ["newton_impulse", "frictionless_contact_impulse_along_y",
                        "nonnegative_contact_and_tension_impulses", "string_nonextension",
                        "string_impulse_rate_complementarity", "normal_restitution_e_equals_1"],
        "cut_timing": "after_impact_without_impulse", "post_impact_law": "m_acceleration_equals_zero",
        "center_of_mass_members": ["A", "B", "C"],
    }, ["context", "domain"])
    add("provenance", "statement_ledger", statement_ledger().to_dict(), ["source", "scenario", "context", "horizon"])
    add("formal_problem", "formal_problem", {
        "context_ref": "context", "horizon_ref": "horizon",
        "local_file": "Problem.lean", "file_digest": file_digest("Problem.lean"),
        "law_declarations": ["ContestCollision.ImpactLaws", "ContestCollision.FreeFlight"],
        "scenario_file_digest": file_digest("Scenario.lean"), "model_file_digest": file_digest("Model.lean"),
        "provenance_ref": "provenance", "selected_dynamics": "ContestCollision.textbookDynamics",
        "general_goal_declaration": "ContestCollision.ObservationSpec",
        "grading_declaration": "ContestCollision.SubmissionSpec",
        "goal": "existence_unique_impact_and_unique_global_minimum_for_every_admissible_motion",
    }, ["context", "horizon", "provenance"])
    add("submission", "proof_submission", {
        "problem_ref": "formal_problem", "local_file": "Submission.lean",
        "file_digest": file_digest("Submission.lean"), "answer": answer,
        "answer_declaration": "ContestCollision.Submission.answerTime",
        "proof_declaration": "ContestCollision.Submission.correct",
    }, ["formal_problem"])
    add("impact_claim", "claim", {
        "context_ref": "context", "problem_ref": "formal_problem", "submission_ref": "submission",
        "checker_id": CHECKER_ID, "theorem_id": "impact_determined_and_conservative",
        "statement_id": "contest_collision.impact.v1", "premise_refs": [],
    }, ["context", "formal_problem", "submission"])
    add("answer_claim", "claim", {
        "context_ref": "context", "problem_ref": "formal_problem", "submission_ref": "submission",
        "checker_id": CHECKER_ID, "theorem_id": "answer_meets_independent_problem_spec",
        "statement_id": "contest_collision.answer.v1", "premise_refs": ["impact_claim"],
    }, ["context", "formal_problem", "submission", "impact_claim"])
    add("acceptance", "acceptance_spec", {
        "context_ref": "context", "evidence_profile": "formal_theorems",
        "required_dimensions": sorted(PROFILES["formal_theorems"]), "error_limits": {},
        "interval_rule": "contained_disjoint_overlap", "aggregation_rule": "all_required_pass",
    }, ["context"])
    add("request", "evaluation_request", {
        "plugin_id": PLUGIN_ID, "context_ref": "context", "problem_ref": "formal_problem",
        "submission_ref": "submission", "claim_refs": ["impact_claim", "answer_claim"],
        "acceptance_ref": "acceptance", "observables": [],
    }, ["context", "formal_problem", "submission", "impact_claim", "answer_claim", "acceptance"])
    return Bundle(tuple(items.values()), items["request"].ref)


def local_fingerprint():
    return digest({name: file_digest(name) for name in
                   ("local_plugin.py", "Scenario.lean", "Model.lean", "Problem.lean", "Submission.lean", "problem.txt")})


class ContestSubmissionLink:
    def __init__(self):
        self.capability = Capability(PLUGIN_ID, "0.1.0", local_fingerprint(), (DIALECT,),
                                     ("local_physics_submission_verification",),
                                     ("reviewed_formal_problem", "explicit_local_developer_registration"))

    def validate(self, bundle):
        candidate = bundle.get("submission", "proof_submission").payload.get("answer")
        coefficient = answer_coefficient(candidate)
        expected = build_bundle(candidate)
        if set(bundle.index) != set(expected.index) or bundle.request_ref != expected.request_ref:
            raise ValidationError("contest_binding_mismatch", "Submission graph differs from the reviewed question")
        for key in expected.index:
            if bundle.get(key).digest != expected.get(key).digest:
                raise ValidationError("contest_binding_mismatch", "Changed physical semantics or local source: " + key)
        return {"coefficient": coefficient, "claim_ids": ["impact_claim", "answer_claim"]}

    def instantiate_and_check(self, bundle, checkers, precision=60):
        objects = self.validate(bundle)
        provenance = statement_ledger().require_supported_inputs("answer")
        results, _, certificates = check_claims(bundle, objects["claim_ids"], checkers)
        return {
            "dimensions": {
                "model_consistency": CheckResult.passed(method="reviewed_problem_horizon_and_local_source_binding"),
                "law_instantiation": results["impact_claim"], "derivation": results["answer_claim"],
            },
            "enclosures": {}, "contracts": [], "theorem_certificates": certificates,
            "evidence_closure": validate_evidence_closure(certificates,
                [item["certificate_digest"] for item in certificates]),
            "submitted_answer": bundle.get("submission").payload["answer"],
            "modeling_support": provenance,
            "obligation_plan": {
                "claim_refs": [bundle.get(key).ref.to_dict() for key in objects["claim_ids"]],
                "rules": ["unilateral_string_constraints", "impact_existence_and_uniqueness",
                          "total_momentum_and_energy", "post_impact_motion_existence",
                          "all_admissible_free_motions", "unique_global_distance_minimum",
                          "submitted_expression_equals_proved_answer"],
            },
        }


def submission_source():
    return "\n".join((HERE / name).read_text(encoding="utf-8")
                     for name in ("Scenario.lean", "Model.lean", "Problem.lean", "Submission.lean"))


IMPACT_EXPECTED = """∀ p : ContestCollision.Parameters,
  ContestCollision.ImpactLaws p (ContestCollision.Submission.collision p) ∧
  (∀ s, ContestCollision.ImpactLaws p s → s = ContestCollision.Submission.collision p) ∧
  ContestCollision.totalMomentum p (ContestCollision.Submission.collision p) =
    ![0, -p.mass * p.speed] ∧
  ContestCollision.totalKinetic p (ContestCollision.Submission.collision p) =
    p.mass * p.speed ^ 2 / 2"""
IMPACT_PROOF = """by
  intro p
  exact ⟨ContestCollision.Submission.collision_laws p,
    fun s h => ContestCollision.Submission.collision_unique p s h,
    ContestCollision.Submission.conservation p⟩"""


def answer_expected(coefficient):
    # The rational comes only from the exact numeric encoder, never raw source.
    return f"""ContestCollision.SubmissionSpec ContestCollision.Submission.answerTime ∧
  ContestCollision.ObservationSpec ContestCollision.textbookDynamics ContestCollision.Submission.answerTime ∧
  (∀ p : ContestCollision.Parameters,
    ContestCollision.Submission.answerTime p =
      {literal(coefficient)} * ContestCollision.rootThree * p.length / p.speed)"""


ANSWER_PROOF = """by
  refine ⟨ContestCollision.Submission.correct,
    ContestCollision.observation_of_submission _ ContestCollision.Submission.correct, ?_⟩
  intro p
  dsimp [ContestCollision.Submission.answerTime]
  ring"""


class LeanContestSubmissionChecker:
    def __init__(self, backend=None):
        self.backend = LeanBackend() if backend is None else backend
        self.capability = Capability(CHECKER_ID, "0.1.0",
            digest({"local": local_fingerprint(), "environment": self.backend.status()}),
            (DIALECT,), ("formal_proof",),
            ("lean_kernel", "pinned_mathlib", "axiom_allowlist", "trusted_local_Lean_source"))

    def check(self, claim, bundle, premise_results):
        objects = ContestSubmissionLink().validate(bundle)
        if claim.id not in objects["claim_ids"] or set(premise_results) != set(claim.payload["premise_refs"]):
            raise ValidationError("claim_mismatch", "The claim must belong to the checked contest submission")
        if any(result.verdict != "pass" for result in premise_results.values()):
            return CheckResult.pending("premise_not_discharged")
        if claim.id == "impact_claim":
            expected, proof = IMPACT_EXPECTED, IMPACT_PROOF
        else:
            expected, proof = answer_expected(objects["coefficient"]), ANSWER_PROOF
        return self.backend.check_source(audit(submission_source(), expected, proof, claim.digest), claim.digest)


def make_registry(lean=True, backend=None):
    registry = Registry()
    registry.register_link(ContestSubmissionLink())
    if lean:
        registry.register_checker(LeanContestSubmissionChecker(backend))
    return registry
