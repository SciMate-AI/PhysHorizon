#!/usr/bin/env python3
"""Translate the archived design fixture into the executable 0.1 dialect."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.canonical import loads
from physhorizon.free_fall import ASSUMPTIONS, DIALECT, PLUGIN_ID, THEOREMS, law_templates, package_payload, theorem_templates, variable_types
from physhorizon.ir import Artifact, Bundle


def build(fixture=None, observables=("position", "impact_time")):
    fixture = fixture if fixture is not None else loads(Path(__file__).with_name("design_fixture.json").read_text(encoding="utf-8"))
    artifacts = {}

    def add(artifact_id, kind, payload, inputs=()):
        artifact = Artifact.create(artifact_id, kind, DIALECT, payload, [artifacts[key].ref for key in inputs])
        artifacts[artifact_id] = artifact
        return artifact

    for source in fixture["sources"]:
        add(source["id"], "source", {key: value for key, value in source.items() if key != "id"})
    scenario = fixture["scenario"]
    add(scenario["id"], "scenario", {"source_refs": ["source:question"], "entities": scenario["entities"],
        "assertions": scenario["assertions"], "parameter_slots": {slot["id"]: slot["value"] for slot in scenario["parameter_slots"]}}, ["source:question"])
    parameters = {}
    for name, value in fixture["conditional_context"]["parameters"].items():
        if value["kind"] == "Unknown":
            parameters[name] = {"kind": "Unknown"}
        else:
            parameters[name] = {"kind": value["kind"], "value": value["decimal"], "unit": value["unit"], "epistemic_role": value["epistemic_role"]}
    context_id = fixture["conditional_context"]["id"]
    add(context_id, "model_context", {"scenario_ref": scenario["id"], "source_refs": ["source:illustration"],
        "parameters": parameters, "assumptions": list(ASSUMPTIONS), "frame": "radial_inertial",
        "coordinate": "outward_altitude_above_spherical_surface"}, [scenario["id"], "source:illustration"])
    add("package:classical.particle", "theory_package", package_payload())
    add("domain:radial_comparison", "domain", {"context_ref": context_id, "altitude": {"lower": "0", "upper_parameter": "H"},
        "time_window": "common_preimpact_including_T0", "parameter_predicates": ["H>0", "R>0", "g0>0"]}, [context_id])
    for suffix, law in (("constant_gravity", "constant_gravity_particle"), ("inverse_square", "spherical_gravity_particle")):
        add("horizon:" + suffix, "horizon", {"context_ref": context_id, "domain_ref": "domain:radial_comparison",
            "package_ref": "package:classical.particle", "law_id": law, "retained_state": ["z", "v"]},
            [context_id, "domain:radial_comparison", "package:classical.particle"])
        add("view:" + suffix, "model_view", {"scenario_ref": scenario["id"], "context_ref": context_id,
            "package_ref": "package:classical.particle", "horizon_ref": "horizon:" + suffix, "law_id": law,
            "interpretation": {"particle_entity_id": "entity:body", "source_entity_id": "entity:earth"},
            "variables": variable_types(), "mathematical_problem": law_templates()[law]},
            [scenario["id"], context_id, "package:classical.particle", "horizon:" + suffix])
    shared = {"package_ref": "package:classical.particle", "context_ref": context_id, "domain_ref": "domain:radial_comparison",
              "source_view_ref": "view:inverse_square", "target_view_ref": "view:constant_gravity"}
    for theorem in THEOREMS:
        template = theorem_templates()[theorem]
        premises = ["claim:" + name for name in template["premises"]]
        add("claim:" + theorem, "claim", dict(shared, theorem_id=theorem, checker_id=template["checker_id"],
            statement_id=template["statement_id"], premise_refs=premises,
            binding={"H": "context.parameters.H", "R": "context.parameters.R", "g0": "context.parameters.g0"}),
            list(shared.values()) + premises)
    claim_ids = ["claim:" + name for name in THEOREMS]
    add("link:inverse_to_constant", "horizon_link", dict(shared, plugin_id=PLUGIN_ID, claim_refs=claim_ids,
        observable_alignment={"position": "same_z_at_T0", "impact_time": "same_first_surface_crossing"}), list(shared.values()) + claim_ids)
    acceptance = fixture["acceptance_spec"]
    limits = {name: {"kind": "Exact", "value": value["decimal"], "unit": value["unit"], "epistemic_role": "acceptance_threshold"}
              for name, value in acceptance["error_limits"].items() if name in observables}
    if "acceleration" in observables:
        limits["acceleration"] = {"kind": "Exact", "value": "0.0004", "unit": "m/s^2", "epistemic_role": "acceptance_threshold"}
    add(acceptance["id"], "acceptance_spec", {"context_ref": context_id, "evidence_profile": acceptance["evidence_profile"],
        "required_dimensions": acceptance["required_dimensions"], "error_limits": limits,
        "interval_rule": "contained_disjoint_overlap", "aggregation_rule": "all_required_pass"}, [context_id])
    request = add("request:free_fall", "evaluation_request", {"plugin_id": PLUGIN_ID, "context_ref": context_id,
        "source_view_ref": "view:inverse_square", "target_view_ref": "view:constant_gravity", "link_ref": "link:inverse_to_constant",
        "acceptance_ref": acceptance["id"], "observables": list(observables)},
        [context_id, "view:inverse_square", "view:constant_gravity", "link:inverse_to_constant", acceptance["id"]])
    return Bundle(tuple(artifacts.values()), request.ref)


if __name__ == "__main__":
    from physhorizon.acceptance import policy
    from physhorizon.migration import with_acceptance
    for filename, observables in (("bundle.json", ("position", "impact_time")), ("acceleration.bundle.json", ("acceleration",))):
        target = Path(__file__).with_name(filename)
        bundle = build(observables=observables)
        target.write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {target.name}: {len(bundle.artifacts)} artifacts, {bundle.semantic_digest}")
    bundle = with_acceptance(build(), policy("context:vacuum_radial", {"position": "m", "impact_time": "s"}))
    target = Path(__file__).with_name("guarantees.bundle.json")
    target.write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {target.name}: {len(bundle.artifacts)} artifacts, {bundle.semantic_digest}")
