#!/usr/bin/env python3
"""A correlated two-edge path; no independence assumption or default tolerance."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.acceptance import policy
from physhorizon.ir import Artifact, Bundle
from physhorizon.probability import DIALECT, PLUGIN_ID, CHECKER_ID, package_payload


def build_probability(weights=None, values=None, edges=None, limits=None,postprocess=None):
    weights = weights if weights is not None else {"ordinary": "9/10", "tail": "1/10"}
    values = values if values is not None else [{"ordinary": "0", "tail": "0"},
        {"ordinary": "1/100", "tail": "1"}, {"ordinary": "1/50", "tail": "2"}]
    edges = edges if edges is not None else [{"upper_bound": "1/100", "failure_limit": "1/10", "contribution_id": str(i)}
                                            for i in range(len(values)-1)]
    artifacts = {}

    def add(identity, kind, payload, inputs=()):
        item = Artifact.create(identity, kind, DIALECT, payload, [artifacts[key].ref for key in inputs])
        artifacts[identity] = item
        return item

    add("source", "source", {"text": "Exact finite distribution supplied as a model; both errors share the same tail outcome"})
    add("scenario", "scenario", {"source_refs": ["source"], "description": "A coupled finite stochastic model comparison",
        "parameter_slots": {"empirical_calibration": {"kind": "Unknown"}}}, ["source"])
    add("context", "model_context", {"scenario_ref": "scenario", "source_refs": ["source"],
        "assumptions": ["declared_finite_distribution", "shared_outcome_coupling"]}, ["source", "scenario"])
    add("package", "theory_package", package_payload())
    add("space", "probability_space", {"context_ref": "context", "probabilities": weights, "semantics": "exact_model_probabilities"}, ["context"])
    refs = []
    for i, table in enumerate(values):
        refs.append("view:" + str(i))
        add(refs[-1], "model_view", {"context_ref": "context", "space_ref": "space", "unit": "m", "values": table}, ["context", "space"])
    shared = {"context_ref": "context", "source_view_ref": refs[0], "target_view_ref": refs[-1],
              "package_ref": "package", "space_ref": "space", "view_refs": refs, "edges": edges}
    if postprocess is not None:shared["postprocess"]=postprocess
    inputs = ["context", "package", "space"] + refs
    add("claim", "claim", dict(shared, theorem_id="finite_error_path", checker_id=CHECKER_ID,
        statement_id=package_payload()["statement_id"], premise_refs=[]), inputs)
    add("link", "horizon_link", dict(shared, plugin_id=PLUGIN_ID, claim_ref="claim"), inputs + ["claim"])
    add("acceptance", "acceptance_spec", policy("context", {"failure_probability": "1"}, limits), ["context"])
    request = add("request", "evaluation_request", {"plugin_id": PLUGIN_ID, "context_ref": "context", "source_view_ref": refs[0],
        "target_view_ref": refs[-1], "link_ref": "link", "acceptance_ref": "acceptance", "observables": ["failure_probability"]},
        ["context", refs[0], refs[-1], "link", "acceptance"])
    return Bundle(tuple(artifacts.values()), request.ref)


if __name__ == "__main__":
    for filename,postprocess in (("bundle.json",None),("transport.bundle.json",{"slope":"-3/2","offset":"7","input_unit":"m","output_unit":"m/s"})):
        bundle = build_probability(postprocess=postprocess)
        path = Path(__file__).with_name(filename)
        path.write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
        print(f"Wrote {path.name}: {len(bundle.artifacts)} artifacts, {bundle.semantic_digest}")
