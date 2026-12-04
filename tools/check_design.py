#!/usr/bin/env python3
"""Check documentation, archived fixture and runnable interface consistency."""

import importlib.util
import json
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OPTIONAL_REFERENCES = {
    "docs/textbooks/local-mechanics.sources.json",
    "docs/textbooks/mechanics.sources.json",
    "docs/textbooks/mechanics.toc.json",
    "docs/textbooks/mechanics.coverage.json",
    "docs/textbooks/mechanics.inventory.json",
    "docs/textbooks/mechanics.evidence.json",
}


def project_files(pattern):
    # Dependency checkouts and build caches have their own schemas and docs.
    excluded = {".physhorizon", ".lake", ".git", ".venv", "__pycache__", "site", "build", "dist"}
    return (path for path in ROOT.rglob(pattern)
            if not excluded.intersection(path.relative_to(ROOT).parts)
            and not any(part.startswith(".venv-") for part in path.relative_to(ROOT).parts)
            and path.relative_to(ROOT).as_posix() not in OPTIONAL_REFERENCES)


def example_builder(name, filename="build_bundle.py"):
    spec = importlib.util.spec_from_file_location("design_builder_" + name,
                                                ROOT / "examples" / name / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module



def check_reuse_archive(expected_environment, contest):
    """Check recorded input/source bindings; actual Lean runs remain separate."""
    from physhorizon.canonical import digest
    from physhorizon.discovery import installed_index
    from physhorizon.engine import implementation_digest
    from physhorizon.ir import Bundle
    from physhorizon.lean_scalar import HEADER, audit
    from physhorizon.provenance import StatementLedger
    from physhorizon.theory_catalog import build_catalog
    from physhorizon.composition import validate_evidence_closure

    r = json.loads((ROOT / "docs/experiments/reuse.json").read_text())
    def signed(row, key):
        if digest({k:v for k,v in row.items() if k != key}) != row.get(key):
            raise ValueError("Reuse archive digest changed: " + key)
    signed(r, "experiment_digest")
    index = installed_index()
    if (r["runtime_digest"] != implementation_digest() or
            r["lean"]["environment_digest"] != expected_environment or
            r["resource_index"] != index.snapshot() or
            r["experiment_digest"] not in (ROOT / "docs/experiments/reuse.md").read_text()):
        raise ValueError("Reuse resource/runtime/environment archive changed; rerun actual experiment")
    theorem_keys = [x["resource_id"] for x in index.snapshot()["resources"] if x["kind"] == "theorem"]
    seen = []
    for export in r["type_exports"]:
        signed(export, "export_digest")
        source = HEADER + "open Matrix\n"
        for i, row in enumerate(export["rows"]):
            key = row["key"]; resource = index.get(key)
            statement, proof = index.template(key)
            source += (f"theorem reusable{i} : {statement} := {proof}\n"
                       f"physhorizon_describe reusable{i} key {json.dumps(key,ensure_ascii=False)}\n")
            if (not row["kernel_checked"] or not row["type"] or not row["conclusion"] or
                    row["resource_digest"] != resource.digest or row["package"] != resource.to_dict()["package"] or
                    set(row["axioms"]) - {"propext", "Classical.choice", "Quot.sound"} or
                    any(set(b) != {"name", "type", "binder_kind", "is_proposition"} for b in row["binders"])):
                raise ValueError("Reuse theorem descriptor differs from installed resource: " + key)
            seen.append(key)
        if (export["reason"] != "checked" or export["execution_state"] != "completed" or
                export["environment_digest"] != expected_environment or export["source_digest"] != digest({"source":source})):
            raise ValueError("Reuse actual type export source/environment mismatch")
    if seen != theorem_keys:
        raise ValueError("Actual type exports do not cover all installed theorems exactly once")

    scalar = "core.certified_theorems/scalar_triangle"
    physical = "mechanics.newton_particle/inertial_motion"
    physical_goal = index.template(physical)[0]
    complete = (ROOT / "examples/reuse/complete.goal.lean").read_text()
    missing = (ROOT / "examples/reuse/missing-premise.goal.lean").read_text()
    cases = [("complete_application",scalar,complete,True),
             ("incomplete_application",scalar,missing,False),
             ("physical_complete_application",physical,physical_goal,True),
             ("physical_missing_premise",physical,physical_goal.replace("(∀ t i, force t i=0) → ",""),False)]
    def check_application(row, key, goal, is_complete):
        signed(row, "application_digest")
        binding = digest(dict(resource_digest=index.get(key).digest,goal=goal,context_source=""))
        statement, proof = index.template(key)
        source = HEADER + "open Matrix\n" + f"\ntheorem reusable : {statement} := {proof}\ndef ReuseGoal : Prop := {goal}\n"
        if (row["application_binding"] != binding or row["resource_id"] != key or not row["matched"] or
                row["complete"] != is_complete or row["kernel_checked"] != is_complete or
                row["environment_digest"] != expected_environment or
                row["source_digest"] != digest({"source":source+"physhorizon_match reusable goal ReuseGoal\n"})):
            raise ValueError("Reuse theorem application input/source binding differs")
        if is_complete:
            cert = row["certificate"]; details = cert["details"]
            wrapper = audit(source,"ReuseGoal","by intros; apply reusable <;> assumption",binding)
            if (row["remaining_obligations"] or cert["verdict"] != "pass" or
                    not details["audit"]["kernel_checked"] or details["audit"]["binding_digest"] != binding or
                    details["wrapper_source"] != wrapper or details["wrapper_source_digest"] != digest({"source":wrapper}) or
                    details["environment_digest"] != expected_environment):
                raise ValueError("Reuse complete application lacks its exact theorem certificate")
        elif not row["remaining_obligations"] or "certificate" in row:
            raise ValueError("Reuse incomplete application was treated as a proof")
    for field, key, goal, done in cases:
        check_application(r[field],key,goal,done)
    fresh = r["fresh_application_replay"]
    if fresh["verdict"] != "pass":
        raise ValueError("Reuse actual application replay did not pass")
    check_application(fresh["fresh_application"],scalar,complete,True)
    signed(r["wrong_goal"],"application_digest")
    if r["wrong_goal"]["matched"] or r["wrong_goal"]["complete"]:
        raise ValueError("Reuse wrong conclusion matched")

    bundle = Bundle.from_dict(r["behavior_bundle"])
    expected = build_catalog("semantics.admissible_observations")
    a = r["behavior_assessment"]; signed(a,"assessment_digest")
    if (bundle.to_dict() != expected.to_dict() or a["overall"]["verdict"] != "pass" or
            a["runtime"]["implementation_digest"] != implementation_digest() or
            a["request_ref"] != bundle.request_ref.to_dict() or
            a["input_refs"] != [bundle.get(k).ref.to_dict() for k in bundle.closure(bundle.request_ref.id)]):
        raise ValueError("Behavior theorem bundle/assessment binding differs")
    for cert in a["theorem_certificates"]:
        signed(cert,"certificate_digest")
        claim = bundle.get(cert["claim"]["id"],"claim"); details = cert["result"]["details"]
        statement, proof = index.template("semantics.admissible_observations/"+claim.payload["theorem_id"])
        wrapper = audit(HEADER,statement,proof,claim.digest)
        if (cert["claim"] != claim.ref.to_dict() or cert["result"]["verdict"] != "pass" or
                details["audit"]["binding_digest"] != claim.digest or not details["audit"]["kernel_checked"] or
                details["wrapper_source"] != wrapper or details["wrapper_source_digest"] != digest({"source":wrapper}) or
                details["environment_digest"] != expected_environment):
            raise ValueError("Behavior theorem certificate source differs")
    if len(a["theorem_certificates"]) != 6 or validate_evidence_closure(a["theorem_certificates"],a["evidence_closure"]["root_refs"]) != a["evidence_closure"]:
        raise ValueError("Behavior theorem evidence closure incomplete")
    probe_expected = {
        "empty_solution_cannot_certify": ("¬ PhysHorizon.Behavior.Identifies (fun _ : ℝ => False) id 0", "by intro h; obtain ⟨s,hs⟩ := h.nonempty; exact hs"),
        "two_distinct_outputs_prevent_identification": ("¬∃ answer : ℝ, PhysHorizon.Behavior.Identifies (fun _ : ℝ => True) id answer", "by exact PhysHorizon.Behavior.distinguishable_not_identified 0 1 trivial trivial (by norm_num)"),
        "two_laws_same_observation": ("PhysHorizon.Behavior.Identifies (fun s : ℝ × ℝ => ∃ law : Bool, (if law then s.2=1 else s.2=0) ∧ s.1=5) Prod.fst 5", "by constructor; exact ⟨(5,0),false,by norm_num,rfl⟩; rintro s ⟨l,_,h⟩; exact h"),
        "two_laws_different_prediction": ("¬ ∃ answer : ℝ, PhysHorizon.Behavior.Identifies (fun s : ℝ => ∃ law : Bool, s = if law then 1 else 0) id answer", "by apply PhysHorizon.Behavior.distinguishable_not_identified 0 1; exact ⟨false,rfl⟩; exact ⟨true,rfl⟩; norm_num")}
    if {p["name"] for p in r["mathematical_probes"]} != set(probe_expected):
        raise ValueError("Behavior mathematical probe coverage changed")
    for probe in r["mathematical_probes"]:
        binding = digest(dict(experiment=probe["name"])); statement, proof = probe_expected[probe["name"]]
        wrapper = audit(HEADER,statement,proof,binding); result = probe["result"]; d = result["details"]
        if (result["verdict"] != "pass" or not d["audit"]["kernel_checked"] or
                d["audit"]["binding_digest"] != binding or d["environment_digest"] != expected_environment or
                d["wrapper_source"] != wrapper or d["wrapper_source_digest"] != digest({"source":wrapper})):
            raise ValueError("Behavior actual mathematical refutation source changed")
    ledger = StatementLedger.from_dict(r["statement_ledger"])
    if (ledger.to_dict() != contest.statement_ledger().to_dict() or
            ledger.require_supported_inputs("answer") != r["modeling_support"] or
            r["modeling_support"]["evidence_checked"] is not False or
            {x["role"] for x in r["rejections"]} != {"given","observed","model_assumption"}):
        raise ValueError("Reuse source-role audit differs from actual contest inputs")
    return dict(resources=len(index.snapshot()["resources"]),actual_type_exports=len(seen),
                behavior_certificates=len(a["theorem_certificates"]),mathematical_probes=len(r["mathematical_probes"]))


def check_core_models_archive(expected_environment):
    """Check recorded shared-model evidence bindings; never infer proofs from hashes."""
    from physhorizon.canonical import digest
    from physhorizon.engine import implementation_digest
    from physhorizon.ir import Bundle
    from physhorizon.mechanical_models import MechanicalModel,CoreModelsLink,mechanical_source
    path=ROOT/"docs/experiments/core_models.json"
    report=json.loads(path.read_text())
    if (report["experiment_digest"]!=digest({k:v for k,v in report.items()if k!="experiment_digest"})
            or report["runtime_digest"]!=implementation_digest()
            or report["lean"]["environment_digest"]!=expected_environment
            or report["experiment_digest"]not in(ROOT/"docs/experiments/core_models.md").read_text()):
        raise ValueError("Shared-model archive changed; re-execute the actual experiments")
    if len(report["experiments"])!=3 or len(report["rejections"])!=4:
        raise ValueError("Shared-model experiment coverage changed")
    for row in report["experiments"]+report["rejections"]:
        bundle=Bundle.from_dict(row["bundle"])
        o=CoreModelsLink("design_check").validate(bundle)
        a=row["assessment"]
        if (a["assessment_digest"]!=digest({k:v for k,v in a.items()if k!="assessment_digest"})
                or a["runtime"]["implementation_digest"]!=implementation_digest()
                or a["request_ref"]!=bundle.request_ref.to_dict()
                or a["input_refs"]!=[bundle.get(k).ref.to_dict()for k in bundle.closure(bundle.request_ref.id)]
                or a["dimensions"]["model_consistency"]["verdict"]!="pass"
                or a["acceptance"]is not None or len(a["theorem_certificates"])!=1):
            raise ValueError("Shared-model assessment differs from its exact inputs")
        certificate=a["theorem_certificates"][0];details=certificate["result"]["details"]
        if (certificate["certificate_digest"]!=digest({k:v for k,v in certificate.items()if k!="certificate_digest"})
                or certificate["claim"]!=o["claim"].ref.to_dict()
                or certificate["input_refs"]!=[r.to_dict()for r in o["claim"].input_refs]):
            raise ValueError("Shared-model certificate binding changed")
        if row in report["experiments"]:
            definition=MechanicalModel.from_dict(row["definition"])
            wrapper=mechanical_source(o,o["claim"].digest)
            if (definition.request(duration="3").to_dict()!=bundle.to_dict()
                    or a["overall"]["verdict"]!="pass" or row["replay"]["verdict"]!="pass"
                    or not details["audit"]["kernel_checked"]
                    or set(details["audit"]["axioms"])-{"propext","Classical.choice","Quot.sound"}
                    or details["wrapper_source"]!=wrapper
                    or details["wrapper_source_digest"]!=digest(dict(source=wrapper))
                    or details["environment_digest"]!=expected_environment):
                raise ValueError("Shared-model proof source, environment or replay changed")
        elif (certificate["result"]["execution_state"]!="completed"
                or details.get("reason")!="lean_rejected_candidate"
                or certificate["result"]["verdict"]=="pass"):
            raise ValueError("Shared-model wrong candidate was not an actual completed rejection")
    unknown=MechanicalModel.from_dict(report["unknown_definition"])
    stored=json.loads((ROOT/"examples/mechanical_models/unknown.definition.json").read_text())
    if (unknown.to_dict()!=stored or list(unknown.missing_parameters)!=report["missing_parameters"]
            or any(a.kind=="candidate_solution"for a in unknown.artifacts)
            or report["fresh_replay"]["verdict"]!="pass"
            or report["changed_profile_replay"]["execution_state"]!="stale"):
        raise ValueError("Shared-model unresolved definition or replay semantics changed")
    return dict(experiments=3,actual_rejections=4)


def check_composed_models_archive(expected_environment):
    """Inspect exact archived composition inputs and actual-check bindings."""
    from physhorizon.canonical import digest
    from physhorizon.engine import implementation_digest
    from physhorizon.ir import Bundle
    from physhorizon.composed_mechanics import definition_from_dict
    from physhorizon.mechanical_models import CoreModelsLink,mechanical_source
    report=json.loads((ROOT/"docs/experiments/composed_mechanics.json").read_text())
    if (report["experiment_digest"]!=digest({k:v for k,v in report.items() if k!="experiment_digest"})
            or report["runtime_digest"]!=implementation_digest()
            or report["lean"]["environment_digest"]!=expected_environment
            or report["experiment_digest"]not in(ROOT/"docs/experiments/composed_mechanics.md").read_text()):
        raise ValueError("Composition archive changed; re-execute actual experiments")
    if len(report["experiments"])!=6 or len(report["rejections"])!=10:
        raise ValueError("Composition experiment coverage changed")
    for good,rows in ((True,report["experiments"]),(False,report["rejections"])):
        for row in rows:
            b=Bundle.from_dict(row["bundle"]);o=CoreModelsLink("design_check").validate(b);a=row["assessment"]
            if (a["assessment_digest"]!=digest({k:v for k,v in a.items() if k!="assessment_digest"})
                    or a["runtime"]["implementation_digest"]!=implementation_digest()
                    or a["request_ref"]!=b.request_ref.to_dict()
                    or a["input_refs"]!=[b.get(k).ref.to_dict() for k in b.closure(b.request_ref.id)]
                    or a["dimensions"]["model_consistency"]["verdict"]!="pass"
                    or a["acceptance"]is not None or len(a["theorem_certificates"])!=1):
                raise ValueError("Composition assessment lost exact inputs or independent results")
            cert=a["theorem_certificates"][0];result=cert["result"];d=result["details"]
            if (cert["certificate_digest"]!=digest({k:v for k,v in cert.items() if k!="certificate_digest"})
                    or cert["claim"]!=o["claim"].ref.to_dict()
                    or cert["input_refs"]!=[r.to_dict() for r in o["claim"].input_refs]):
                raise ValueError("Composition certificate binding changed")
            if good:
                wrapper=mechanical_source(o,o["claim"].digest)
                if (definition_from_dict(row["definition"]).request(duration="3").to_dict()!=b.to_dict()
                        or a["overall"]["verdict"]!="pass" or row["replay"]["verdict"]!="pass"
                        or not d["audit"]["kernel_checked"] or d["audit"]["binding_digest"]!=o["claim"].digest
                        or set(d["audit"]["axioms"])-{"propext","Classical.choice","Quot.sound"}
                        or d["wrapper_source"]!=wrapper or d["wrapper_source_digest"]!=digest(dict(source=wrapper))
                        or d["environment_digest"]!=expected_environment):
                    raise ValueError("Composition proof source, environment or replay differs")
            elif result["execution_state"]!="completed" or d.get("reason")!="lean_rejected_candidate" or result["verdict"]=="pass":
                raise ValueError("Incorrect composition candidate lacks an actual completed rejection")
    if report["fresh_replay"]["verdict"]!="pass" or report["changed_observer_replay"]["execution_state"]!="stale":
        raise ValueError("Composition replay semantics changed")
    return dict(experiments=6,actual_rejections=10)


def check_electromagnetism_archive(expected_environment):
    """Inspect recorded exact inputs; fresh mathematical replay is separate."""
    from physhorizon.canonical import digest
    from physhorizon.discovery import installed_index
    from physhorizon.electromagnetism_catalog import CATALOGS
    from physhorizon.engine import implementation_digest
    from physhorizon.lean_scalar import HEADER, audit
    from physhorizon.theory_catalog import build_catalog, CHECKER_ID
    from physhorizon.lean_backend import _file_digest
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from electromagnetism_probes import probes
    report = json.loads((ROOT / "docs/experiments/electromagnetism.json").read_text())
    if (report["experiment_digest"] != digest({k:v for k,v in report.items() if k != "experiment_digest"})
            or report["runtime_digest"] != implementation_digest()
            or report["lean"]["environment_digest"] != expected_environment
            or report["experiment_digest"] not in (ROOT / "docs/experiments/electromagnetism.md").read_text()):
        raise ValueError("Electromagnetic archive changed; rerun actual experiments")
    expected_checker = digest({"source": _file_digest(ROOT / "src/physhorizon/theory_catalog.py"),
                               "environment": report["lean"]})
    def checked(result):
        details = result["details"]
        if (result["execution_state"] != "completed" or result["verdict"] != "pass"
                or not details.get("audit", {}).get("kernel_checked")
                or set(details["audit"]["axioms"]) - {"propext", "Classical.choice", "Quot.sound"}
                or details.get("environment_digest") != expected_environment):
            raise ValueError("Electromagnetic kernel evidence differs")
    if [r["catalog"] for r in report["catalogs"]] != list(CATALOGS):
        raise ValueError("Electromagnetic catalog coverage differs")
    for row in report["catalogs"]:
        bundle = build_catalog(row["catalog"])
        assessment = row["assessment"]
        if (row["bundle"] != bundle.to_dict()
                or assessment["assessment_digest"] != digest({k:v for k,v in assessment.items() if k != "assessment_digest"})
                or assessment["runtime"]["implementation_digest"] != implementation_digest()
                or assessment["request_ref"] != bundle.request_ref.to_dict()
                or assessment["input_refs"] != [bundle.get(k).ref.to_dict() for k in bundle.closure(bundle.request_ref.id)]
                or assessment["guarantee"]["verdict"] != "pass"
                or assessment["acceptance"] is not None or row["replay"]["verdict"] != "pass"):
            raise ValueError("Electromagnetic request/assessment binding differs")
        certs = assessment["theorem_certificates"]
        claims = bundle.get("request").payload["claim_refs"]
        if len(certs) != len(claims) or {c["claim"]["id"] for c in certs} != set(claims):
            raise ValueError("Electromagnetic theorem certificates incomplete")
        for cert in certs:
            claim = bundle.get(cert["claim"]["id"]); payload = claim.payload
            expected, proof = CATALOGS[row["catalog"]][0][payload["theorem_id"]]
            source = audit(HEADER, expected, proof, claim.digest)
            checked(cert["result"])
            if (cert["certificate_digest"] != digest({k:v for k,v in cert.items() if k != "certificate_digest"})
                    or cert["claim"] != claim.ref.to_dict()
                    or cert["input_refs"] != [r.to_dict() for r in claim.input_refs]
                    or cert["checker"]["plugin_id"] != CHECKER_ID
                    or cert["checker"]["implementation_digest"] != expected_checker
                    or cert["result"]["details"]["wrapper_source"] != source
                    or cert["result"]["details"]["wrapper_source_digest"] != digest(dict(source=source))):
                raise ValueError("Electromagnetic theorem source/checker binding differs")
    if len(report["concrete_probes"]) != len(probes()):
        raise ValueError("Electromagnetic probe coverage differs")
    for row, (name, header, statement, proof, positive) in zip(report["concrete_probes"], probes()):
        binding = digest(dict(experiment=name, statement=statement, proof=proof))
        source = audit(header, statement, proof, binding)
        if (row["name"] != name or row["statement"] != statement or row["proof"] != proof
                or row["source"] != source or row["binding"] != binding
                or row["expected_proof_success"] != positive):
            raise ValueError("Electromagnetic probe source differs")
        if positive:
            checked(row["result"])
            if row["result"]["details"]["wrapper_source"] != source:
                raise ValueError("Electromagnetic concrete proof binding differs")
        elif (row["result"]["execution_state"] != "completed"
                or row["result"]["details"].get("reason") != "lean_rejected_candidate"):
            raise ValueError("Electromagnetic invalid proof was not rejected")
    exported = report["type_export"]; index = installed_index()
    keys = [catalog+"/"+name for catalog,(items,_,_) in CATALOGS.items() for name in items]
    if (exported["reason"] != "checked" or exported["environment_digest"] != expected_environment
            or exported["export_digest"] != digest({k:v for k,v in exported.items() if k != "export_digest"})
            or [r["key"] for r in exported["rows"]] != keys):
        raise ValueError("Electromagnetic type export binding differs")
    for row in exported["rows"]:
        if (not row["kernel_checked"] or row["resource_digest"] != index.get(row["key"]).digest
                or set(row["axioms"]) - {"propext", "Classical.choice", "Quot.sound"}):
            raise ValueError("Electromagnetic actual type audit differs")
    return dict(theorems=len(keys), concrete_probes=len(probes()))


def main():
    for path in project_files("*.json"):
        json.loads(path.read_text())
    for path in project_files("*.jsonl"):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            try:
                json.loads(line)
            except ValueError as error:
                raise ValueError(f"{path}:{number}: {error}") from error
    checked_links = 0
    for path in project_files("*.md"):
        text = path.read_text()
        if len(re.findall(r"^```", text, re.M)) % 2:
            raise ValueError(f"Unbalanced code fences: {path}")
        for target in re.findall(r"\[[^\]]*\]\(((?:[^()\s]|\([^()\s]*\))+)\)", text):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            relative = target.split("#", 1)[0]
            if relative and (path.parent / relative).resolve() in {ROOT / p for p in OPTIONAL_REFERENCES}:
                continue
            if relative and not (path.parent / relative).exists():
                raise ValueError(f"Missing local link in {path}: {target}")
            checked_links += 1

    fixture = json.loads((ROOT / "examples/free_fall/design_fixture.json").read_text())
    ids = set()

    def collect(value):
        if isinstance(value, dict):
            if "id" in value:
                if value["id"] in ids:
                    raise ValueError(f"Duplicate fixture ID: {value['id']}")
                ids.add(value["id"])
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)

    collect(fixture)

    def check_references(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key.endswith("_ref") and isinstance(item, str) and item not in ids:
                    raise ValueError(f"Unknown fixture reference {key}={item}")
                if key.endswith("_refs") and isinstance(item, list):
                    for reference in item:
                        if isinstance(reference, str) and reference not in ids:
                            raise ValueError(f"Unknown fixture reference {key}={reference}")
                if key == "requires":
                    for reference in item:
                        if reference not in ids:
                            raise ValueError(f"Unknown dependency {reference}")
                check_references(item)
        elif isinstance(value, list):
            for item in value:
                check_references(item)

    check_references(fixture)
    slots = fixture["scenario"]["parameter_slots"]
    if not all(item["value"] == {"kind": "Unknown"} for item in slots):
        raise ValueError("The original scenario's missing parameters must remain unknown")
    if fixture["evidence"] or any(item["state"] != "pending" for item in fixture["obligations"]):
        raise ValueError("A design fixture must not claim completed evidence")
    if fixture["assessment"]["execution_state"] != "pending":
        raise ValueError("The fixture records pending theorem/link checks separately")

    script = ROOT / "examples/free_fall/recompute.py"
    spec = importlib.util.spec_from_file_location("free_fall_recompute", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = module.calculate(60)
    from physhorizon.canonical import digest
    from physhorizon.engine import check
    from physhorizon.ir import Bundle
    from build_chain import build_chain
    from physhorizon.engine import default_registry, evaluate, implementation_digest
    from physhorizon.composition import validate_evidence_closure
    from physhorizon.acceptance import policy
    from physhorizon.migration import with_acceptance
    from physhorizon.poisson import bernstein_candidate
    stored = Bundle.load(ROOT / "examples/free_fall/bundle.json")
    if stored.to_dict() != module.build().to_dict():
        raise ValueError("Executable bundle differs from the design-fixture translation")
    acceleration = Bundle.load(ROOT / "examples/free_fall/acceleration.bundle.json")
    if acceleration.to_dict() != module.build(observables=("acceleration",)).to_dict():
        raise ValueError("Acceleration bundle differs from its builder")
    if check(acceleration)["verdict"] != "pass":
        raise ValueError("The acceleration bundle failed structural/dialect checks")
    if check(stored)["verdict"] != "pass":
        raise ValueError("The executable bundle failed structural/dialect checks")
    chain = Bundle.load(ROOT / "examples/free_fall/chain.bundle.json")
    if chain.to_dict() != build_chain().to_dict() or check(chain)["verdict"] != "pass":
        raise ValueError("Chain bundle differs from builder or fails dialect checks")
    # Keep this document check usable without Lean; real composition is verified
    # by the required-backend integration suite and the explicit CLI replay.
    chain_results = evaluate(chain, default_registry(lean=False))
    if chain_results["dimensions"]["error_budget_given_dependency_claims"]["verdict"] != "pass":
        raise ValueError("Composed numeric budgets differ from the documented example")
    if validate_evidence_closure(chain_results["theorem_certificates"] + chain_results["composition_certificates"],
                                 chain_results["evidence_closure"]["root_refs"]) != chain_results["evidence_closure"]:
        raise ValueError("Chain evidence dependency closure differs")
    chain_bounds = {contract["unit"]: Decimal(contract["upper_bound"].split("/")[0]) /
                    Decimal(contract["upper_bound"].split("/")[1] if "/" in contract["upper_bound"] else "1")
                    for contract in chain_results["contracts"]}
    if not Decimal("0.00364") < chain_bounds["m"] < Decimal("0.00366") or not Decimal("0.0000823") < chain_bounds["s"] < Decimal("0.0000825"):
        raise ValueError("Chain bounds differ from architecture.md")
    if results["assessment_digest"] != digest({key: value for key, value in results.items() if key != "assessment_digest"}):
        raise ValueError("The numerical result is not bound to the assessment digest")
    schema = json.loads((ROOT / "schemas/bundle.schema.json").read_text())
    if schema["properties"]["schema_version"]["const"] != stored.to_dict()["schema_version"]:
        raise ValueError("Schema and implementation versions differ")
    values = {key: Decimal(value) for key, value in results["values"].items()}
    if not Decimal("0.00313") < values["position_bound_expression_at_T0_m"] < Decimal("0.00315"):
        raise ValueError("Position illustration differs from architecture.md")
    if not Decimal("0.0000708") < values["impact_delay_bound_expression_s"] < Decimal("0.0000710"):
        raise ValueError("Time illustration differs from architecture.md")
    if results["dimensions"]["numeric_enclosure"]["verdict"] != "pass":
        raise ValueError("Numeric enclosure checks failed")
    if results["dimensions"]["error_budget_given_dependency_claims"]["verdict"] != "pass":
        raise ValueError("The example's numeric bound expressions do not meet its limits")
    claims = results["dimensions"]["derivation"]["details"]["claims"]
    all_proved = all(item["execution_state"] == "completed" and item["verdict"] == "pass"
                     for item in claims.values())
    if all_proved:
        if results["overall"]["verdict"] != "pass" or len(results["theorem_certificates"]) != 4:
            raise ValueError("Completed proof chain must retain four certificates and pass scoped acceptance")
    elif results["overall"]["verdict"] == "pass":
        raise ValueError("Numeric checks cannot silently discharge incomplete theorem checks")

    scalar, poisson, probability, library = (example_builder(name) for name in
        ("scalar_pipeline", "poisson1d", "probability", "library"))
    builders = {
        "free_fall/guarantees.bundle.json": with_acceptance(module.build(),
            policy("context:vacuum_radial", {"position": "m", "impact_time": "s"})),
        "scalar_pipeline/bundle.json": scalar.example(),
        "poisson1d/fem.bundle.json": poisson.build_poisson(),
        "poisson1d/surrogate.bundle.json": poisson.build_poisson(
            candidate=bernstein_candidate(["0", "1/3", "2/3", "0"])),
        "probability/bundle.json": probability.build_probability(),
        "library/bundle.json": library.build_library(),
    }
    typed,program=(example_builder(name)for name in("typed_model","certificate_program"))
    residual=example_builder("poisson1d","build_residual.py")
    from physhorizon.library import THEOREMS,DEFAULT_THEOREMS
    builders.update({
        "typed_model/bundle.json":typed.build_model(),
        "certificate_program/bundle.json":program.build_program(),
        "certificate_program/cover.bundle.json":program.build_program(cover=True),
        "certificate_program/dynamics.bundle.json":program.build_program(observable=("0","1"),steps=program.evolution_steps()),
        "library/semantics.bundle.json":library.build_library(sorted(set(THEOREMS)-set(DEFAULT_THEOREMS))),
        "probability/transport.bundle.json":probability.build_probability(postprocess={
            "slope":"-3/2","offset":"7","input_unit":"m","output_unit":"m/s"}),
        "poisson1d/residual.bundle.json":residual.build_residual(),
        "poisson1d/residual_exact.bundle.json":residual.build_residual(bernstein_candidate(["0","1/3","2/3","0"])),
    })
    for order in(1,2,3):
        candidate=json.loads((ROOT/f"examples/poisson1d/sympy_order{order}.candidate.json").read_text())
        builders[f"poisson1d/sympy_order{order}.bundle.json"]=residual.build_residual(candidate,
            limits={"value":"1/100","gradient":"1/100"})
    geometry,mesh=(example_builder(name)for name in("geometry","mesh"))
    mesh_external=json.loads((ROOT/"examples/mesh/sympy.candidate.json").read_text())
    builders.update({
        "geometry/bundle.json":geometry.build_geometry(),
        "mesh/bundle.json":mesh.build_mesh(),
        "mesh/nonuniform.bundle.json":mesh.build_mesh(("0","1/5","1/2","4/5","1")),
        "mesh/sympy.bundle.json":mesh.build_mesh(("0","1/5","1/2","4/5","1"),candidate=mesh_external),
    })
    from physhorizon.theory_catalog import build_catalog
    from physhorizon.newton import build_newton
    electromagnetic_builder = example_builder("electromagnetism")
    builders.update({"electromagnetism/" + name: bundle
                     for name, bundle in electromagnetic_builder.examples().items()})
    computation_builder=example_builder("computation")
    builders.update({
        "computation/bundle.json":computation_builder.build_computation(),
        "computation/weak.bundle.json":build_catalog("analysis.coercive_weak"),
        "newton/bundle.json":build_newton(),
        "newton/theorems.bundle.json":build_catalog("mechanics.newton_particle"),
    })
    mechanics_builder = example_builder("mechanics")
    builders.update({"mechanics/" + name: bundle for name, bundle in mechanics_builder.examples().items()})
    objects_builder = example_builder("objects")
    builders.update({"objects/" + name: bundle for name, bundle in objects_builder.examples().items()})
    textbooks_builder = example_builder("textbook_mechanics")
    builders.update({"textbook_mechanics/" + name: bundle for name, bundle in textbooks_builder.examples().items()})
    moment_builder = example_builder("coarse_graining")
    builders.update({"coarse_graining/" + name: bundle for name, bundle in moment_builder.examples().items()})
    core_models_builder=example_builder("mechanical_models")
    builders.update({"mechanical_models/"+name+".bundle.json":build()
        for name,build in (("uniform",core_models_builder.build_uniform),("spring",core_models_builder.build_spring),("particles",core_models_builder.build_particles))})
    if json.loads((ROOT/"examples/mechanical_models/unknown.definition.json").read_text())!=core_models_builder.unknown_model().to_dict():
        raise ValueError("Stored unknown mechanical definition differs from builder")
    composed_builder=example_builder("composable_mechanics")
    builders.update({"composable_mechanics/"+name+".bundle.json":definition.request(duration="3")
        for name,definition in composed_builder.definitions().items()})
    reuse_builder = example_builder("reuse")
    builders["reuse/behavior.bundle.json"] = reuse_builder.build()
    if json.loads((ROOT / "examples/reuse/statement-ledger.json").read_text()) != reuse_builder.ledger_payload():
        raise ValueError("Stored source-role example differs from builder")
    contest_builder = example_builder("contest_collision")
    builders["contest_collision/bundle.json"] = contest_builder.build()
    independent = default_registry(lean=False)
    # This extension is deliberately installed only by the local caller.
    independent.register_link(contest_builder.local_plugin.ContestSubmissionLink())
    new_results, artifact_counts = {}, {}
    for relative, expected in builders.items():
        bundle = Bundle.load(ROOT / "examples" / relative)
        if bundle.to_dict() != expected.to_dict():
            raise ValueError("Stored bundle differs from builder: " + relative)
        if check(bundle, independent)["verdict"] != "pass":
            raise ValueError("Stored bundle fails dialect validation: " + relative)
        request = bundle.resolve(bundle.request_ref)
        acceptance = bundle.get(request.payload["acceptance_ref"]).payload
        budget_example="sympy_order"in relative
        if acceptance["error_limits"]and not budget_example:
            raise ValueError("Guarantee-only fixture invents numeric limits: " + relative)
        assessment = evaluate(bundle, independent)
        if not budget_example and (assessment["acceptance"] is not None or assessment["conditional_numeric_verdict"] is not None
                or assessment["evaluation_mode"] != "guarantees"
                or any(key.startswith("error_budget") for key in assessment["dimensions"])):
            raise ValueError("Guarantee-only fixture incorrectly requires a budget: " + relative)
        if (assessment["overall"]["execution_state"] != "pending"
                or assessment["dimensions"]["model_consistency"]["verdict"] != "pass"):
            raise ValueError("Missing proof backend must preserve independent checks: " + relative)
        if "numeric_enclosure" in assessment["dimensions"] and assessment["dimensions"]["numeric_enclosure"]["verdict"] != "pass":
            raise ValueError("Exact numerical enclosure failed: " + relative)
        if "evidence_closure" in assessment:
            certificates = assessment["theorem_certificates"] + assessment.get("composition_certificates", [])
            if validate_evidence_closure(certificates, assessment["evidence_closure"]["root_refs"]) != assessment["evidence_closure"]:
                raise ValueError("Evidence closure differs: " + relative)
        new_results[relative], artifact_counts[relative] = assessment, len(bundle.artifacts)

    scalar_bound = new_results["scalar_pipeline/bundle.json"]["contracts"][0]
    if Fraction(scalar_bound["upper_bound"]) != Fraction("0.001001") or scalar_bound["unit"] != "J/kg":
        raise ValueError("Scalar sensitivity guarantee differs from documented example")
    for relative, bounds in (("poisson1d/fem.bundle.json", (Fraction(1), Fraction(5, 2))),
                             ("poisson1d/surrogate.bundle.json", (Fraction(0), Fraction(0)))):
        assessment = new_results[relative]
        if tuple(Fraction(item["upper_bound"]) for item in assessment["contracts"]) != bounds:
            raise ValueError("Poisson guarantee differs: " + relative)
        if not assessment["solver_evidence"]["boundary_checked"]:
            raise ValueError("Poisson example did not check candidate boundary values")
    probabilistic = new_results["probability/bundle.json"]["probabilistic_contracts"][0]
    if tuple(Fraction(probabilistic[key]) for key in
            ("error_bound", "failure_probability_bound", "actual_failure_probability")) != (
                Fraction(1, 50), Fraction(1, 5), Fraction(1, 10)):
        raise ValueError("Shared-event probability example differs from documented guarantees")

    contest = contest_builder.local_plugin
    contest_bundle = builders["contest_collision/bundle.json"]
    contest_report = json.loads((ROOT / "docs/experiments/contest_collision.json").read_text())
    contest_assessment = json.loads((ROOT / "examples/contest_collision/assessment.json").read_text())
    contest_wrong = json.loads((ROOT / "examples/contest_collision/wrong-answer.assessment.json").read_text())
    for recorded, digest_key in ((contest_report, "experiment_digest"),
                                 (contest_assessment, "assessment_digest"),
                                 (contest_wrong, "assessment_digest")):
        if digest({k: v for k, v in recorded.items() if k != digest_key}) != recorded[digest_key]:
            raise ValueError("Local contest evidence content changed")
    expected_inputs = [contest_bundle.get(k).ref.to_dict() for k in contest_bundle.closure("request")]
    if (contest_report["bundle_digest"] != contest_bundle.semantic_digest or
            contest_report["runner_digest"] != contest.file_digest("run.py") or
            contest_assessment["request_ref"] != contest_bundle.request_ref.to_dict() or
            contest_assessment["input_refs"] != expected_inputs or
            contest_assessment["runtime"]["implementation_digest"] != implementation_digest() or
            contest_report["correct_submission"]["assessment_digest"] != contest_assessment["assessment_digest"] or
            contest_report["fresh_process_replay"]["verdict"] != "pass" or
            contest_report["experiment_digest"] not in (ROOT / "docs/experiments/contest_collision.md").read_text()):
        raise ValueError("Local contest input/runtime/report binding differs; rerun its actual experiment")
    local_caps = {row["plugin_id"]: row for row in contest_assessment["runtime"]["capabilities"]}
    if local_caps[contest.PLUGIN_ID] != contest.ContestSubmissionLink().capability.to_dict():
        raise ValueError("Local contest plugin source changed")
    for certificate in contest_assessment["theorem_certificates"]:
        claim = contest_bundle.get(certificate["claim"]["id"], "claim")
        details = certificate["result"]["details"]
        if claim.id == "impact_claim":
            statement, proof = contest.IMPACT_EXPECTED, contest.IMPACT_PROOF
        else:
            statement, proof = contest.answer_expected(contest.answer_coefficient(
                contest_bundle.get("submission").payload["answer"])), contest.ANSWER_PROOF
        from physhorizon.lean_scalar import audit
        wrapper = audit(contest.submission_source(), statement, proof, claim.digest)
        if (certificate["claim"] != claim.ref.to_dict() or certificate["result"]["verdict"] != "pass" or
                not details["audit"]["kernel_checked"] or details["audit"]["binding_digest"] != claim.digest or
                details["wrapper_source"] != wrapper or details["wrapper_source_digest"] != digest({"source": wrapper}) or
                details["environment_digest"] != contest_report["lean"]["environment_digest"]):
            raise ValueError("Local contest theorem/source certificate differs")
    if validate_evidence_closure(contest_assessment["theorem_certificates"],
            contest_assessment["evidence_closure"]["root_refs"]) != contest_assessment["evidence_closure"]:
        raise ValueError("Local contest theorem dependencies differ")
    if (contest_wrong["overall"]["verdict"] != "inconclusive" or
            contest_wrong["dimensions"]["law_instantiation"]["verdict"] != "pass" or
            not contest_report["mathematical_refutations"]["details"]["audit"]["kernel_checked"] or
            len(contest_report["semantic_rejections"]) != 3 or len(contest_report["proof_rejections"]) != 3 or
            contest_report["stale_answer_replay"]["execution_state"] != "stale"):
        raise ValueError("Local contest refutation/rejection results differ")
    counter_details = contest_report["mathematical_refutations"]["details"]
    counter_binding = digest({"bundle": contest_bundle.semantic_digest,
        "counterexamples": contest.file_digest("Counterexamples.lean"), "experiment": "refuted_alternatives"})
    counter_sources = contest.submission_source() + "\n" + (ROOT / "examples/contest_collision/Counterexamples.lean").read_text()
    if (counter_details["audit"]["binding_digest"] != counter_binding or
            not counter_details["wrapper_source"].startswith(counter_sources) or
            counter_details["wrapper_source_digest"] != digest({"source": counter_details["wrapper_source"]}) or
            counter_details["environment_digest"] != contest_report["lean"]["environment_digest"]):
        raise ValueError("Local contest mathematical refutation source changed")
    if any(row["result"]["verdict"] != "inconclusive" or
            row["result"]["details"].get("reason") != "lean_rejected_candidate"
            for row in contest_report["proof_rejections"]):
        raise ValueError("Local contest invalid proofs were accepted")

    # Integrity/freshness checks of the archived experiment report are not a
    # substitute for rerunning its actual Lean proofs.
    experiment = json.loads((ROOT / "docs/experiments/foundations.json").read_text())
    experiment_body = {key: value for key, value in experiment.items() if key != "experiment_digest"}
    if digest(experiment_body) != experiment["experiment_digest"]:
        raise ValueError("Experiment report digest mismatch")
    if experiment["runtime"]["implementation_digest"] != implementation_digest():
        raise ValueError("Experiment report was produced by different runtime source; regenerate it")
    if len(experiment["experiments"]) != 22 or len(experiment["rejections"]) != 4:
        raise ValueError("Experiment counts differ from architecture progress")
    expected_results = {"caller_tolerance=1/100000": "inconclusive", "probability_strict_rejection": "fail"}
    for row in experiment["experiments"]:
        if (row["guarantee"] != "pass" or not row["kernel_checked"] or not row["theorem_certificate_digests"]
                or row["overall"] != expected_results.get(row["name"], "pass")):
            raise ValueError("Experiment result differs from documented validation: " + row["name"])
        if "replay" in row and row["replay"] != "pass":
            raise ValueError("Experiment deterministic replay did not pass")
    if {row["error_code"] for row in experiment["rejections"]} != {
            "domain_not_covered", "dimension_mismatch", "boundary_mismatch", "invalid_probability"}:
        raise ValueError("Experiment rejection cases differ from progress")
    report_text = (ROOT / "docs/experiments/foundations.md").read_text()
    if experiment["experiment_digest"] not in report_text:
        raise ValueError("Experiment Markdown/JSON reports differ")
    semantic=json.loads((ROOT/"docs/experiments/semantics.json").read_text())
    semantic_body={k:v for k,v in semantic.items()if k!="experiment_digest"}
    if digest(semantic_body)!=semantic["experiment_digest"]or semantic["runtime"]["implementation_digest"]!=implementation_digest():
        raise ValueError("Semantic experiment integrity/source mismatch; rerun the actual experiment")
    if len(semantic["experiments"])!=19 or len(semantic["rejections"])!=3:
        raise ValueError("Semantic experiment counts differ from progress")
    special={"context_unknown":(None,None),"context_refuted":("fail","fail"),
        "false_law_not_certified":("inconclusive","inconclusive"),
        "loose_residual_cannot_certify_tolerance":("inconclusive","pass"),
        "external_sympy_order=1":("inconclusive","pass")}
    for row in semantic["experiments"]:
        if (row["overall"],row["guarantee"])!=special.get(row["name"],("pass","pass")):
            raise ValueError("Semantic experiment outcome mismatch: "+row["name"])
        if row["guarantee"]=="pass"and (not row["kernel_checked"]or not row["theorem_certificate_digests"]):
            raise ValueError("Semantic guarantee lacks recorded kernel checks")
        if "replay"in row and row["replay"]!="pass":raise ValueError("Semantic replay mismatch")
        if "solver_evidence"in row:
            e=row["solver_evidence"]
            if e["reference_solution_used"]or "exact_solution_coefficients"in e:
                raise ValueError("Residual experiment used a reference solution")
    if semantic["experiment_digest"]not in(ROOT/"docs/experiments/semantics.md").read_text():
        raise ValueError("Semantic Markdown/JSON reports differ")
    from hashlib import sha256
    producer_digest="sha256:"+sha256((ROOT/"tools/candidates/sympy_galerkin.py").read_bytes()).hexdigest()
    for order in(1,2,3):
        candidate=json.loads((ROOT/f"examples/poisson1d/sympy_order{order}.candidate.json").read_text())
        if candidate["producer"]["script_digest"]!=producer_digest:
            raise ValueError("Stored external candidate was produced by different source")
    extension=json.loads((ROOT/"docs/experiments/geometry_mesh.json").read_text())
    extension_body={k:v for k,v in extension.items()if k!="experiment_digest"}
    if digest(extension_body)!=extension["experiment_digest"]or extension["runtime"]["implementation_digest"]!=implementation_digest():
        raise ValueError("Geometry/mesh experiment integrity/source mismatch; rerun actual experiments")
    if len(extension["experiments"])!=10 or len(extension["rejections"])!=9:
        raise ValueError("Geometry/mesh experiment counts differ")
    for row in extension["experiments"]:
        expected="inconclusive"if row["name"]=="caller_strict_tolerance"else"pass"
        if row["overall"]!=expected or row["guarantee"]!="pass"or not row["kernel_checked"]or not row["theorem_certificate_digests"]or row["replay"]!="pass":
            raise ValueError("Geometry/mesh experiment result mismatch: "+row["name"])
        if "solver_evidence"in row:
            e=row["solver_evidence"]
            if e["reference_solution_used"]or not e["boundary_checked"]or e["cell_count"]<2:
                raise ValueError("Mesh certificate scope/reference mismatch")
            if e["discrete_equations_satisfied"]!=(row["name"]!="inexact_discrete_candidate_actual_continuous_bound"):
                raise ValueError("Mesh algebraic defect incorrectly reported")
    mesh_producer_digest="sha256:"+sha256((ROOT/"tools/candidates/sympy_mesh.py").read_bytes()).hexdigest()
    if mesh_external["producer"]["script_digest"]!=mesh_producer_digest:
        raise ValueError("External mesh candidate producer changed; regenerate it")
    if extension["experiment_digest"]not in(ROOT/"docs/experiments/geometry_mesh.md").read_text():
        raise ValueError("Geometry/mesh Markdown/JSON reports differ")
    computation=json.loads((ROOT/"docs/experiments/computation.json").read_text())
    computation_body={k:v for k,v in computation.items()if k!="experiment_digest"}
    if digest(computation_body)!=computation["experiment_digest"]or computation["runtime"]["implementation_digest"]!=implementation_digest():
        raise ValueError("Computation experiment integrity/source mismatch; rerun actual experiments")
    if len(computation["experiments"])!=12 or len(computation["rejections"])!=12:
        raise ValueError("Computation/textbook experiment counts differ")
    for row in computation["experiments"]:
        expected="inconclusive"if row["name"]=="trained_relu_caller_strict"else"pass"
        if row["overall"]!=expected or row["guarantee"]!="pass"or not row["kernel_checked"]or not row["theorem_certificate_digests"]or row["replay"]!="pass":
            raise ValueError("Computation/textbook experiment outcome mismatch: "+row["name"])
        if "computation_evidence"in row:
            evidence=row["computation_evidence"]
            if evidence["producer_success_is_proof"]or evidence["provenance_status"]!="bound_record_not_execution_attestation":
                raise ValueError("Producer provenance cannot replace mathematical proof")
            if row["solver_evidence"]["reference_solution_used"]:
                raise ValueError("Network certification used a reference solution")
    computation_producer_digest="sha256:"+sha256((ROOT/"tools/candidates/train_relu.py").read_bytes()).hexdigest()
    capture=json.loads((ROOT/"examples/computation/trained.candidate.json").read_text())
    if (capture["output"]["producer"]["script_digest"]!=computation_producer_digest or
            capture["producer_source"]["text"]!=(ROOT/"tools/candidates/train_relu.py").read_text()):
        raise ValueError("Stored trained candidate producer changed; retrain with the experiment")
    if computation["experiment_digest"]not in(ROOT/"docs/experiments/computation.md").read_text():
        raise ValueError("Computation Markdown/JSON reports differ")
    mechanics = json.loads((ROOT / "docs/experiments/mechanics.json").read_text())
    mechanics_body = {k:v for k,v in mechanics.items() if k != "experiment_digest"}
    if digest(mechanics_body) != mechanics["experiment_digest"] or mechanics["runtime"]["implementation_digest"] != implementation_digest():
        raise ValueError("Mechanics experiment integrity/source mismatch; rerun actual experiments")
    if len(mechanics["experiments"]) != 11 or len(mechanics["rejections"]) != 18:
        raise ValueError("Mechanics experiment counts differ")
    for row in mechanics["experiments"]:
        if (row["overall"] != "pass" or row["guarantee"] != "pass" or row["acceptance"] is not None
                or not row["kernel_checked"] or not row["theorem_certificate_digests"] or row["replay"] != "pass"):
            raise ValueError("Mechanics experiment result mismatch: " + row["name"])
        if "textbook_model" in row:
            model = row["textbook_model"]
            if model["solution_semantics"] != "exact_real_trigonometric_functions" or model["certificate_result"] != {
                    "execution_state":"completed", "verdict":"pass"}:
                raise ValueError("Mechanics analytic result lacks completed proof")
    if mechanics["experiment_digest"] not in (ROOT / "docs/experiments/mechanics.md").read_text():
        raise ValueError("Mechanics Markdown/JSON reports differ")
    objects = json.loads((ROOT / "docs/experiments/objects.json").read_text())
    objects_body = {k:v for k,v in objects.items() if k != "experiment_digest"}
    if digest(objects_body) != objects["experiment_digest"] or objects["runtime"]["implementation_digest"] != implementation_digest():
        raise ValueError("Objects experiment integrity/source mismatch; rerun actual experiments")
    if len(objects["experiments"]) != 16 or len(objects["rejections"]) != 24:
        raise ValueError("Object experiment counts differ")
    for row in objects["experiments"]:
        if row["acceptance"] is not None or not row["kernel_checked"] or not row["theorem_certificate_digests"] or row["replay"] != "pass":
            raise ValueError("Object experiment proof/replay mismatch: " + row["name"])
        unknown = row["name"].startswith("unknown_inventory_")
        if unknown:
            model = row["mechanical_objects"]
            if (row["overall"]["execution_state"] != "pending" or model["free_particle"] is not None
                    or model["zero_net_external_force"] is not None or model["law_result"]["execution_state"] != "pending"
                    or model["construction_result"]["verdict"] != "pass"):
                raise ValueError("Unknown interaction status was not independently preserved")
        elif row["overall"]["verdict"] != "pass" or row["guarantee"]["verdict"] != "pass":
            raise ValueError("Object experiment did not pass: " + row["name"])
    if objects["stale_source_replay"] != "stale" or objects["experiment_digest"] not in (ROOT / "docs/experiments/objects.md").read_text():
        raise ValueError("Object evidence staleness/Markdown mismatch")
    textbooks = json.loads((ROOT / "docs/experiments/textbooks.json").read_text())
    textbooks_body = {k:v for k,v in textbooks.items() if k != "experiment_digest"}
    if (digest(textbooks_body) != textbooks["experiment_digest"] or
            textbooks["runtime"]["implementation_digest"] != implementation_digest()):
        raise ValueError("Mechanics experiments changed; rerun actual experiments")
    from physhorizon.mechanics_extended_catalog import CATALOGS as EXTENDED_CATALOGS
    if len(textbooks["experiments"]) != len(EXTENDED_CATALOGS)+14 or len(textbooks["rejections"]) < 74:
        raise ValueError("Textbook experiment counts differ")
    from physhorizon.lean_scalar import audit
    catalog_experiments = {"universal_" + name for name in EXTENDED_CATALOGS}
    actual_catalogs = {row["name"] for row in textbooks["experiments"]
                       if row["name"].startswith("universal_")}
    if actual_catalogs != catalog_experiments:
        raise ValueError("Installed mechanics catalogues lack actual experiments")
    probe_spec = importlib.util.spec_from_file_location("mechanics_probes", ROOT / "tools/mechanics_probes.py")
    probe_module = importlib.util.module_from_spec(probe_spec)
    probe_spec.loader.exec_module(probe_module)
    expected_probes = {name: (header, statement, proof)
                       for name, header, statement, proof, expected in probe_module.probes() if expected}
    if {row["name"] for row in textbooks.get("kernel_instances", [])} != set(expected_probes):
        raise ValueError("Mechanics kernel instance coverage differs")
    for row in textbooks["kernel_instances"]:
        result = row["result"]
        details = result.get("details", {})
        header, statement, proof = expected_probes[row["name"]]
        expected_binding = digest({"experiment": row["name"]})
        expected_wrapper = audit(header, statement, proof, expected_binding)
        if (result["execution_state"] != "completed" or result["verdict"] != "pass" or
                not row["kernel_checked"] or not details.get("audit", {}).get("kernel_checked") or
                row["binding_digest"] != expected_binding or
                details["audit"]["binding_digest"] != row["binding_digest"] or
                details.get("environment_digest") != textbooks["lean"]["environment_digest"] or
                details.get("wrapper_source") != expected_wrapper or
                details.get("wrapper_source_digest") != digest({"source": details["wrapper_source"]})):
            raise ValueError("Mechanics kernel instance evidence mismatch: " + row["name"])
    for row in textbooks["experiments"]:
        if (row["overall"]["verdict"] != "pass" or row["guarantee"]["verdict"] != "pass" or
                row["acceptance"] is not None or not row["kernel_checked"] or
                not row["theorem_certificate_digests"] or row["replay"] != "pass"):
            raise ValueError("Textbook actual proof/replay mismatch: " + row["name"])
        if "textbook_model" in row and row["textbook_model"]["certificate_result"] != {
                "execution_state":"completed","verdict":"pass"}:
            raise ValueError("Textbook analytic constants lack proof")
    if (textbooks["stale_source_replay"] != "stale" or
            textbooks["missing_checker_dimensions"]["model_consistency"]["verdict"] != "pass" or
            textbooks["missing_checker_dimensions"]["derivation"]["execution_state"] != "pending" or
            textbooks["experiment_digest"] not in (ROOT/"docs/experiments/textbooks.md").read_text()):
        raise ValueError("Textbook independent result/staleness/Markdown mismatch")
    moments = json.loads((ROOT / "docs/experiments/coarse_graining.json").read_text())
    if (digest({k:v for k,v in moments.items() if k != "experiment_digest"}) != moments["experiment_digest"] or
            moments["runtime_digest"] != implementation_digest() or len(moments["experiments"]) != 9 or
            len(moments["rejections"]) != 10 or
            moments["experiment_digest"] not in (ROOT / "docs/experiments/coarse_graining.md").read_text()):
        raise ValueError("Cross-horizon experiment integrity/source mismatch")
    from physhorizon.coarse_graining import FiniteMomentLink, projection_source
    for row in moments["experiments"]:
        b = Bundle.from_dict(row["bundle"])
        o = FiniteMomentLink("design_check").validate(b)
        a = row["assessment"]
        if (digest({k:v for k,v in a.items() if k != "assessment_digest"}) != a["assessment_digest"] or
                a["runtime"]["implementation_digest"] != implementation_digest() or
                a["guarantee"]["verdict"] != "pass" or row["replay"] != "pass" or
                a["request_ref"] != b.request_ref.to_dict() or
                a["input_refs"] != [b.get(k).ref.to_dict() for k in b.closure(b.request_ref.id)]):
            raise ValueError("Cross-horizon experiment lost its bound inputs")
        for cert in a["theorem_certificates"]:
            details = cert["result"]["details"]
            if (not details.get("audit", {}).get("kernel_checked") or
                    details.get("wrapper_source") != projection_source(o,o["claim"].digest) or
                    details.get("environment_digest") != moments["lean"]["environment_digest"] or
                    digest({k:v for k,v in cert.items() if k != "certificate_digest"}) != cert["certificate_digest"]):
                raise ValueError("Cross-horizon theorem evidence differs from its actual statement")
    reuse_counts = check_reuse_archive(contest_report["lean"]["environment_digest"], contest)
    core_model_counts=check_core_models_archive(contest_report["lean"]["environment_digest"])
    composition_counts=check_composed_models_archive(contest_report["lean"]["environment_digest"])
    electromagnetic_counts=check_electromagnetism_archive(contest_report["lean"]["environment_digest"])
    catalog = json.loads((ROOT / "docs/research/catalog.json").read_text())
    if len(catalog["entries"]) != catalog["curated_entry_count"]:
        raise ValueError("Catalog count mismatch")
    print(json.dumps({
        "result": "documentation_and_fixture_checks_passed",
        "electromagnetism": electromagnetic_counts,
        "local_links_checked": checked_links,
        "fixture_ids": len(ids),
        "executable_artifacts": len(stored.artifacts),
        "chain_artifacts": len(chain.artifacts),
        "additional_bundle_artifacts": artifact_counts,
        "stored_bundles_checked": 3 + len(builders),
        "recorded_actual_lean_experiments": len(experiment["experiments"]),
        "recorded_rejection_cases": len(experiment["rejections"]),
        "recorded_semantic_computation_experiments":len(semantic["experiments"]),
        "recorded_semantic_rejections":len(semantic["rejections"]),
        "recorded_geometry_mesh_experiments":len(extension["experiments"]),
        "recorded_geometry_mesh_rejections":len(extension["rejections"]),
        "recorded_computation_textbook_experiments":len(computation["experiments"]),
        "recorded_computation_rejections":len(computation["rejections"]),
        "recorded_mechanics_experiments":len(mechanics["experiments"]),
        "recorded_mechanics_rejections":len(mechanics["rejections"]),
        "recorded_objects_experiments":len(objects["experiments"]),
        "recorded_objects_rejections":len(objects["rejections"]),
        "recorded_textbook_experiments":len(textbooks["experiments"]),
        "recorded_mechanics_kernel_instances":len(textbooks["kernel_instances"]),
        "recorded_textbook_rejections":len(textbooks["rejections"]),
        "recorded_coarse_graining_experiments":len(moments["experiments"]),
        "recorded_coarse_graining_rejections":len(moments["rejections"]),
        "recorded_contest_theorem_certificates":len(contest_assessment["theorem_certificates"]),
        "recorded_contest_mathematical_refutation_certificates":1,
        "recorded_contest_semantic_rejections":len(contest_report["semantic_rejections"]),
        "recorded_contest_proof_rejections":len(contest_report["proof_rejections"]),
        "curated_entries": catalog["curated_entry_count"],
        "recorded_reuse_audit": reuse_counts,
        "recorded_core_models":core_model_counts,
        "recorded_compositions":composition_counts,
        "scope": "Documentation, rebuildable bundles, exact guarantees/policies, evidence integrity, independent candidate source and actual-experiment source freshness; archived digests are not proofs",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
