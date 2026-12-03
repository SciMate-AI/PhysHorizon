#!/usr/bin/env python3
"""A typed free-particle model; all physical parameters are explicit caller inputs."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon.acceptance import PROFILES
from physhorizon.ir import Artifact, Bundle
from physhorizon.modeling import DIALECT, PLUGIN_ID, CHECKER_ID, STATEMENT_ID, package_payload


def build_model(speed="2", duration="1"):
    artifacts = {}

    def add(identity, kind, payload, inputs=()):
        item = Artifact.create(identity, kind, DIALECT, payload, [artifacts[key].ref for key in inputs])
        artifacts[identity] = item
        return item

    add("source", "source", {"text": "A free particle in a declared inertial frame; exact initial position 0 and constant velocity supplied by caller."})
    add("package", "theory_package", package_payload({"sorts": ["particle", "frame"],
        "predicates": {"in_frame": ["particle", "frame"], "inertial": ["frame"]}}))
    def atom(name, *args):
        return {"op": "atom", "predicate": name, "arguments": list(args)}
    def assertion(identity, formula):
        return {"id": identity, "formula": formula, "source_refs": ["source"], "epistemic_role": "model_specification"}
    add("scenario", "scenario", {"package_ref": "package", "source_refs": ["source"],
        "entities": [{"id": "body", "sort": "particle"}, {"id": "lab", "sort": "frame"}],
        "assertions": [assertion("location", atom("in_frame", "body", "lab"))],
        "parameter_slots": {"experimental_calibration": {"kind": "Unknown"}}}, ["package", "source"])
    add("context", "model_context", {"scenario_ref": "scenario", "package_ref": "package", "source_refs": ["source"],
        "entities": [{"id": "particle:0", "sort": "particle"}, {"id": "frame:0", "sort": "frame"}],
        "interpretation": {"body": "particle:0", "lab": "frame:0"},
        "facts": [{"predicate": "in_frame", "arguments": ["particle:0", "frame:0"], "value": True, "source_refs": ["source"]},
                  {"predicate": "inertial", "arguments": ["frame:0"], "value": True, "source_refs": ["source"]}],
        "assumptions": [assertion("frame_assumption", atom("inertial", "frame:0"))]}, ["scenario", "package", "source"])
    add("domain", "domain", {"context_ref": "context", "coordinate": "t", "unit": "s",
        "interval": {"lower": "0", "upper": duration}}, ["context"])
    add("horizon", "horizon", {"context_ref": "context", "domain_ref": "domain",
        "constraints": [{"term": {"var": "state_derivative"}, "lower": speed, "upper": speed, "unit": "m/s"}]}, ["context", "domain"])
    add("model", "model_view", {"context_ref": "context", "horizon_ref": "horizon",
        "coordinate": {"name": "t", "unit": "s"},
        "state": {"name": "position", "unit": "m", "coefficients": ["0", speed], "coefficient_units": ["m", "m/s"]},
        "laws": [{"lhs": {"var": "state_derivative"}, "rhs": {"value": speed, "unit": "m/s"}}],
        "observable": {"var": "position"}}, ["context", "horizon"])
    shared = {"context_ref": "context", "scenario_ref": "scenario", "model_ref": "model", "package_ref": "package"}
    add("claim", "claim", dict(shared, theorem_id="typed_model", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[]), list(shared.values()))
    add("link", "horizon_link", dict(shared, plugin_id=PLUGIN_ID, claim_ref="claim"), list(shared.values())+["claim"])
    add("acceptance", "acceptance_spec", {"context_ref": "context", "evidence_profile": "formal_theorems",
        "required_dimensions": sorted(PROFILES["formal_theorems"]), "error_limits": {},
        "interval_rule": "contained_disjoint_overlap", "aggregation_rule": "all_required_pass"}, ["context"])
    request = add("request", "evaluation_request", {"plugin_id": PLUGIN_ID, "context_ref": "context",
        "source_view_ref": "scenario", "target_view_ref": "model", "link_ref": "link", "acceptance_ref": "acceptance", "observables": []},
        ["context", "scenario", "model", "link", "acceptance"])
    return Bundle(tuple(artifacts.values()), request.ref)


if __name__ == "__main__":
    result = build_model()
    Path(__file__).with_name("bundle.json").write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2)+"\n")
    print(result.semantic_digest)
