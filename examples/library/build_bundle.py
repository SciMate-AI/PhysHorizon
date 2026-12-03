#!/usr/bin/env python3
"""Universal theorem admission without physical parameter values or tolerances."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.acceptance import PROFILES
from physhorizon.ir import Artifact, Bundle
from physhorizon.library import DIALECT, PLUGIN_ID, CHECKER_ID, THEOREMS, DEFAULT_THEOREMS, package_payload


def build_library(names=None):
    names = DEFAULT_THEOREMS if names is None else tuple(names)
    artifacts = {}

    def add(identity, kind, payload, inputs=()):
        item = Artifact.create(identity, kind, DIALECT, payload, [artifacts[key].ref for key in inputs])
        artifacts[identity] = item
        return item

    add("context", "model_context", {"mode": "universal_theorems", "assumptions": "quantified_in_theorem_types"})
    add("package", "theory_package", package_payload())
    claims = []
    for name in names:
        identity = "claim:" + name
        add(identity, "claim", {"context_ref": "context", "package_ref": "package", "theorem_id": name,
            "checker_id": CHECKER_ID, "statement_id": name + ".universal.v1", "premise_refs": []}, ["context", "package"])
        claims.append(identity)
    add("acceptance", "acceptance_spec", {"context_ref": "context", "evidence_profile": "formal_theorems",
        "required_dimensions": sorted(PROFILES["formal_theorems"]), "error_limits": {},
        "interval_rule": "contained_disjoint_overlap", "aggregation_rule": "all_required_pass"}, ["context"])
    request = add("request", "evaluation_request", {"plugin_id": PLUGIN_ID, "context_ref": "context", "package_ref": "package",
        "claim_refs": claims, "acceptance_ref": "acceptance", "observables": []}, ["context", "package", "acceptance"] + claims)
    return Bundle(tuple(artifacts.values()), request.ref)


if __name__ == "__main__":
    for filename,names in (("bundle.json",None),("semantics.bundle.json",sorted(set(THEOREMS)-set(DEFAULT_THEOREMS)))):
        bundle = build_library(names)
        path = Path(__file__).with_name(filename)
        path.write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
        print(f"Wrote {path.name}: {len(bundle.artifacts)} artifacts, {bundle.semantic_digest}")
