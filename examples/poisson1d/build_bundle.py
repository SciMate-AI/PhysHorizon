#!/usr/bin/env python3
"""The same continuous problem and checker accept two independent reconstructions."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.acceptance import policy
from physhorizon.ir import Artifact, Bundle
from physhorizon.poisson import DIALECT, PLUGIN_ID, CHECKER_ID, STATEMENT_ID, package_payload, fem_bubble, bernstein_candidate
from physhorizon.polynomial import polynomial


def build_poisson(forcing=("0", "6"), candidate=None, limits=None, boundary=("0", "0")):
    if candidate is None:
        candidate = fem_bubble(polynomial(list(forcing)))
    artifacts = {}

    def add(identity, kind, payload, inputs=()):
        item = Artifact.create(identity, kind, DIALECT, payload, [artifacts[key].ref for key in inputs])
        artifacts[identity] = item
        return item

    add("source", "source", {"text": "Dimensionless Poisson verification experiment with explicitly reconstructed candidates"})
    add("scenario", "scenario", {"source_refs": ["source"], "description": "A one-dimensional static field on the unit interval",
        "parameter_slots": {"dimensional_interpretation": {"kind": "Unknown"}}}, ["source"])
    add("context", "model_context", {"scenario_ref": "scenario", "source_refs": ["source"],
        "assumptions": ["classical_scalar_poisson", "closed_unit_interval"], "coordinate": "x", "unit_system": "dimensionless"}, ["scenario", "source"])
    add("package", "theory_package", package_payload())
    add("domain", "domain", {"context_ref": "context", "interval": {"lower": "0", "upper": "1"}, "coordinate": "x", "unit": "1"}, ["context"])
    add("problem", "model_view", {"context_ref": "context", "law_id": "negative_second_derivative", "forcing": list(forcing),
        "domain": {"lower": "0", "upper": "1"}, "boundary": {"kind": "dirichlet", "left": boundary[0], "right": boundary[1]}}, ["context"])
    add("candidate", "model_view", dict(candidate, context_ref="context", problem_ref="problem"), ["context", "problem"])
    shared = {"context_ref": "context", "source_view_ref": "problem", "target_view_ref": "candidate", "package_ref": "package", "domain_ref": "domain"}
    add("claim", "claim", dict(shared, theorem_id="poisson_candidate", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[]), list(shared.values()))
    add("link", "horizon_link", dict(shared, plugin_id=PLUGIN_ID, claim_ref="claim"), list(shared.values()) + ["claim"])
    add("acceptance", "acceptance_spec", policy("context", {"value": "1", "gradient": "1"}, limits), ["context"])
    request = add("request", "evaluation_request", {"plugin_id": PLUGIN_ID, "context_ref": "context", "source_view_ref": "problem",
        "target_view_ref": "candidate", "link_ref": "link", "acceptance_ref": "acceptance", "observables": ["value", "gradient"]},
        ["context", "problem", "candidate", "link", "acceptance"])
    return Bundle(tuple(artifacts.values()), request.ref)


if __name__ == "__main__":
    for name, candidate in (("fem.bundle.json", None), ("surrogate.bundle.json", bernstein_candidate(["0", "1/3", "2/3", "0"]))):
        bundle = build_poisson(candidate=candidate)
        path = Path(__file__).with_name(name)
        path.write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
        print(f"Wrote {name}: {len(bundle.artifacts)} artifacts, {bundle.semantic_digest}")
