#!/usr/bin/env python3
"""Reproducible scalar experiment; thresholds are supplied only by callers."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.acceptance import policy
from physhorizon.ir import Artifact, Bundle
from physhorizon.quantities import dimension_unit, unit_dimension
from physhorizon.scalar import DIALECT, PLUGIN_ID, CHECKER_ID, STATEMENT_ID, package_payload


def build_scalar(source, target, proof_domain, requested_domain, observable, input_unit="1", state_unit="1", output_unit="1", limits=None):
    artifacts = {}

    def add(identity, kind, payload, inputs=()):
        item = Artifact.create(identity, kind, DIALECT, payload, [artifacts[key].ref for key in inputs])
        artifacts[identity] = item
        return item

    add("source", "source", {"text": "Explicit polynomial model comparison; exact coefficients supplied by the caller"})
    add("scenario", "scenario", {"source_refs": ["source"], "description": "Compare two scalar response models on a requested interval",
                                 "parameter_slots": {"experimental_calibration": {"kind": "Unknown"}}}, ["source"])
    add("context", "model_context", {"scenario_ref": "scenario", "source_refs": ["source"],
        "assumptions": ["single_scalar_coordinate", "declared_polynomial_maps"], "coordinate": "x",
        "input_unit": input_unit, "output_unit": state_unit}, ["scenario", "source"])
    add("package", "theory_package", package_payload())
    for name, interval in (("proof_domain", proof_domain), ("domain", requested_domain)):
        add(name, "domain", {"context_ref": "context", "coordinate": "x", "unit": input_unit,
                             "interval": {"lower": interval[0], "upper": interval[1]}}, ["context"])
    for name, coefficients in (("f", source), ("g", target)):
        xdim, ydim = unit_dimension(input_unit), unit_dimension(state_unit)
        add(name, "model_view", {"context_ref": "context", "law_id": "polynomial_map", "coefficients": list(coefficients),
            "coefficient_units": [dimension_unit(tuple(y - i*x for x, y in zip(xdim, ydim))) for i in range(len(coefficients))]}, ["context"])
    xdim, ydim = unit_dimension(state_unit), unit_dimension(output_unit)
    add("observable", "observable", {"context_ref": "context", "input_unit": state_unit, "output_unit": output_unit,
        "coefficients": list(observable), "coefficient_units": [dimension_unit(tuple(y - i*x for x, y in zip(xdim, ydim)))
                                                                 for i in range(len(observable))]}, ["context"])
    shared = {"context_ref": "context", "source_view_ref": "f", "target_view_ref": "g", "package_ref": "package",
              "proof_domain_ref": "proof_domain", "domain_ref": "domain", "observable_ref": "observable"}
    add("claim", "claim", dict(shared, theorem_id="polynomial_pipeline", checker_id=CHECKER_ID,
        statement_id=STATEMENT_ID, premise_refs=[]), list(shared.values()))
    add("link", "horizon_link", dict(shared, plugin_id=PLUGIN_ID, claim_ref="claim"), list(shared.values()) + ["claim"])
    add("acceptance", "acceptance_spec", policy("context", {"value": output_unit}, limits), ["context"])
    request = add("request", "evaluation_request", {"plugin_id": PLUGIN_ID, "context_ref": "context", "source_view_ref": "f",
        "target_view_ref": "g", "link_ref": "link", "acceptance_ref": "acceptance", "observables": ["value"]},
        ["context", "f", "g", "link", "acceptance"])
    return Bundle(tuple(artifacts.values()), request.ref)


def example():
    return build_scalar(["0", "1"], ["1/1000", "1"], ["0", "1"], ["1/4", "3/4"],
                        ["0", "0", "1/2"], input_unit="s", state_unit="m/s", output_unit="J/kg")


if __name__ == "__main__":
    bundle = example()
    path = Path(__file__).with_name("bundle.json")
    path.write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
    print(f"Wrote {path.name}: {len(bundle.artifacts)} artifacts, {bundle.semantic_digest}")
