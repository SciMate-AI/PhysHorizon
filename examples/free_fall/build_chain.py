#!/usr/bin/env python3
"""Build a real two-step Horizon route without modifying the original example."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_bundle import build
from physhorizon.free_fall import law_templates, variable_types
from physhorizon.ir import Artifact, Bundle
from physhorizon.uniform_gravity import DIALECT, PLUGIN_ID, CHECKER_ID, package_payload
from physhorizon.composition import DIALECT as CHAIN_DIALECT, PLUGIN_ID as CHAIN_PLUGIN, CHECKER_ID as CHAIN_CHECKER


def exact(value, unit):
    return {"kind": "Exact", "value": value, "unit": unit, "epistemic_role": "acceptance_threshold"}


def build_chain(gravities=("9.8066",), observables=("position", "impact_time")):
    base = build(observables=observables)
    artifacts = {artifact.id: artifact for artifact in base.artifacts}

    def add(identity, kind, dialect, payload, inputs):
        artifact = Artifact.create(identity, kind, dialect, payload, [artifacts[key].ref for key in inputs])
        artifacts[identity] = artifact
        return artifact

    context, domain = "context:vacuum_radial", "domain:radial_comparison"
    package = add("package:uniform_parameter", "theory_package", DIALECT, package_payload(), [])
    steps, source = [base.request_ref.id], "view:constant_gravity"
    for index, gravity in enumerate(gravities):
        suffix = str(index + 1)
        target = "view:uniform_parameter:" + suffix
        add(target, "model_view", DIALECT,
            {"base_view_ref": "view:constant_gravity", "scenario_ref": "scenario:free_fall", "context_ref": context,
             "law_id": "constant_gravity_particle", "variables": variable_types(),
             "mathematical_problem": law_templates()["constant_gravity_particle"],
             "gravity": {"kind": "Exact", "value": gravity, "unit": "m/s^2", "epistemic_role": "model_specification"}},
            ["view:constant_gravity", "scenario:free_fall", context])
        shared = {"reference_request_ref": base.request_ref.id, "context_ref": context, "domain_ref": domain,
                  "source_view_ref": source, "target_view_ref": target}
        claim = add("claim:uniform_parameter:" + suffix, "claim", DIALECT,
            dict(shared, theorem_id="uniform_parameter_comparison", checker_id=CHECKER_ID,
                 statement_id=package_payload()["statement_id"], package_ref=package.id, premise_refs=[]),
            list(shared.values()) + [package.id])
        link = add("link:uniform_parameter:" + suffix, "horizon_link", DIALECT,
            dict(shared, plugin_id=PLUGIN_ID, package_ref=package.id, claim_ref=claim.id,
                 observable_alignment={"position": "same_z_at_T0", "impact_time": "same_first_surface_crossing"}),
            list(shared.values()) + [package.id, claim.id])
        acceptance = add("acceptance:uniform_parameter:" + suffix, "acceptance_spec", DIALECT,
            {"context_ref": context, "evidence_profile": "scoped_formal_and_numeric",
             "required_dimensions": artifacts["acceptance:free_fall"].payload["required_dimensions"],
             "error_limits": {name: exact("0.01" if name == "position" else "0.0001", "m" if name == "position" else "s") for name in observables},
             "interval_rule": "contained_disjoint_overlap", "aggregation_rule": "all_required_pass"}, [context])
        request = add("request:uniform_parameter:" + suffix, "evaluation_request", DIALECT,
            dict(shared, plugin_id=PLUGIN_ID, link_ref=link.id, acceptance_ref=acceptance.id, observables=list(observables)),
            list(shared.values()) + [link.id, acceptance.id])
        steps.append(request.id)
        source = target
    shared = {"context_ref": context, "domain_ref": domain, "source_view_ref": "view:inverse_square", "target_view_ref": source}
    chain = add("chain:free_fall", "horizon_link_chain", CHAIN_DIALECT,
        dict(shared, plugin_id=CHAIN_PLUGIN, step_request_refs=steps, rule="scalar_triangle", checker_id=CHAIN_CHECKER),
        list(shared.values()) + steps)
    acceptance = add("acceptance:chain", "acceptance_spec", CHAIN_DIALECT,
        {"context_ref": context, "evidence_profile": "scoped_formal_and_numeric",
         "required_dimensions": artifacts["acceptance:free_fall"].payload["required_dimensions"],
         "error_limits": {name: exact("0.01" if name == "position" else "0.0001", "m" if name == "position" else "s") for name in observables},
         "interval_rule": "contained_disjoint_overlap", "aggregation_rule": "all_required_pass"}, [context])
    request = add("request:chain", "evaluation_request", CHAIN_DIALECT,
        dict(shared, plugin_id=CHAIN_PLUGIN, chain_ref=chain.id, acceptance_ref=acceptance.id, observables=list(observables)),
        list(shared.values()) + [chain.id, acceptance.id])
    return Bundle(tuple(artifacts.values()), request.ref)


if __name__ == "__main__":
    bundle = build_chain()
    target = Path(__file__).with_name("chain.bundle.json")
    target.write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {target.name}: {len(bundle.artifacts)} artifacts, {bundle.semantic_digest}")
