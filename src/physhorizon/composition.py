"""Execute an ordered model path and compose freshly checked evidence.

The input contains pinned requests, never accepted result records. Local budgets
are retained independently from the proof/enclosure evidence needed by the path.
"""

from fractions import Fraction
from dataclasses import replace

from .assessment import CheckResult, aggregate
from .acceptance import assess_budgets, validate_acceptance
from .canonical import digest, require_fields
from .contracts import ErrorContract, compose_chain
from .errors import ValidationError
from .intervals import Interval
from .ir import ArtifactRef, Bundle
from .plugins import Capability
from .uniform_gravity import OBSERVABLES, UNITS, validate_observables

DIALECT = "physhorizon.link_chain/0.1"
PLUGIN_ID = "horizon.scalar_triangle_chain"
CHECKER_ID = "lean4.scalar_chain"


def _result(value):
    if isinstance(value, CheckResult):
        return value
    require_fields(value, ("execution_state", "verdict", "details", "evidence_refs"))
    return CheckResult(value["execution_state"], value["verdict"], value["details"], tuple(value["evidence_refs"]))


def _certificate(kind, subject, result, inputs=(), evidence=(), checker=None):
    body = {"schema_version": "0.1", "kind": kind, "subject": subject,
            "input_refs": list(inputs), "premise_evidence_refs": sorted(set(evidence)),
            "checker": checker, "result": result.to_dict()}
    return dict(body, certificate_digest=digest(body))


def validate_evidence_closure(certificates, roots):
    """Integrity/closure check only; hashes alone never establish proof validity."""
    roots = tuple(roots)
    index = {}
    if any(type(root) is not str for root in roots):
        raise ValidationError("invalid_evidence", "Evidence roots must be digest strings")
    for root in roots:
        ArtifactRef("evidence", root)
    for certificate in certificates:
        if type(certificate) is not dict or "certificate_digest" not in certificate:
            raise ValidationError("invalid_evidence", "Certificates need a content digest")
        body = {key: value for key, value in certificate.items() if key != "certificate_digest"}
        if ("result" not in body or type(body.get("premise_evidence_refs")) is not list
                or any(type(parent) is not str for parent in body["premise_evidence_refs"])):
            raise ValidationError("invalid_evidence", "Evidence must declare result and dependency digest strings")
        for parent in body["premise_evidence_refs"]:
            ArtifactRef("evidence", parent)
        identity = digest(body)
        if certificate["certificate_digest"] != identity:
            raise ValidationError("evidence_tampered", "Certificate content differs from digest")
        if identity in index and index[identity] != certificate:
            raise ValidationError("evidence_conflict", "Conflicting evidence for one identity")
        index[identity] = certificate
    visiting, visited = set(), set()

    def visit(identity):
        if identity not in index:
            raise ValidationError("missing_evidence", "Certificate dependency is missing: " + str(identity))
        if identity in visiting:
            raise ValidationError("evidence_cycle", "Evidence dependencies contain a cycle")
        if identity in visited:
            return
        visiting.add(identity)
        certificate = index[identity]
        _result(certificate["result"])
        for parent in certificate["premise_evidence_refs"]:
            visit(parent)
        visiting.remove(identity)
        visited.add(identity)

    for root in roots:
        visit(root)
    return {"root_refs": sorted(set(roots)), "certificate_refs": sorted(visited)}


class ScalarChainLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("ordered_link_execution", "evidence_composition", "conditional_error_contract"),
            ("python_runtime", "pinned_step_plugins", "scalar_triangle_rule"))

    def validate(self, bundle):
        request = bundle.resolve(bundle.request_ref)
        p = request.payload
        require_fields(p, ("plugin_id", "context_ref", "domain_ref", "source_view_ref", "target_view_ref",
                           "chain_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        if request.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID:
            raise ValidationError("unsupported_dialect", "Unsupported chain request")
        validate_observables(p["observables"], UNITS)
        chain = bundle.get(p["chain_ref"], "horizon_link_chain")
        cp = chain.payload
        require_fields(cp, ("plugin_id", "context_ref", "domain_ref", "source_view_ref", "target_view_ref",
                            "step_request_refs", "rule", "checker_id"))
        if (chain.dialect != DIALECT or cp["plugin_id"] != PLUGIN_ID or cp["rule"] != "scalar_triangle"
                or cp["checker_id"] != CHECKER_ID
                or any(cp[name] != p[name] for name in ("context_ref", "domain_ref", "source_view_ref", "target_view_ref"))):
            raise ValidationError("chain_mismatch", "Chain rule or scope differs from request")
        steps = cp["step_request_refs"]
        if (type(steps) is not list or len(steps) < 2 or any(type(step) is not str for step in steps)
                or len(set(steps)) != len(steps)):
            raise ValidationError("invalid_chain", "Declare at least two distinct ordered step requests")
        context = bundle.get(p["context_ref"], "model_context")
        domain = bundle.get(p["domain_ref"], "domain")
        bundle.get(p["source_view_ref"], "model_view")
        bundle.get(p["target_view_ref"], "model_view")
        previous = p["source_view_ref"]
        requests = []
        for identity in steps:
            step = bundle.get(identity, "evaluation_request")
            sp = step.payload
            if sp.get("plugin_id") == PLUGIN_ID:
                raise ValidationError("nested_chain_unsupported", "Flatten nested chains into their leaf requests")
            if sp.get("context_ref") != context.id:
                raise ValidationError("contract_mismatch", "All steps must use the same modeling context")
            validate_observables(sp.get("observables"), UNITS)
            if set(sp["observables"]) != set(p["observables"]):
                raise ValidationError("observable_mismatch", "Each step must compare the requested observables")
            link = bundle.get(sp.get("link_ref"), "horizon_link")
            if link.payload.get("domain_ref") != domain.id:
                raise ValidationError("contract_mismatch", "All steps must use the identical pinned domain")
            if sp.get("source_view_ref") != previous:
                raise ValidationError("intermediate_mismatch", "Ordered steps do not share the same intermediate model")
            previous = sp.get("target_view_ref")
            bundle.get(previous, "model_view")
            requests.append(step)
        if previous != p["target_view_ref"]:
            raise ValidationError("intermediate_mismatch", "Last step does not reach the requested target")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, p["observables"], UNITS)
        return {"request": request, "chain": chain, "context": context, "domain": domain,
                "steps": requests, "acceptance": acceptance}

    def validate_steps(self, bundle, registry):
        for request in self.validate(bundle)["steps"]:
            plugin = registry.negotiate(request.payload["plugin_id"])
            if plugin is not None and request.dialect in plugin.capability.dialects:
                plugin.validate(Bundle(bundle.artifacts, request.ref))

    def instantiate_and_check(self, bundle, checkers, precision=60):
        if type(precision) is not int or not 20 <= precision <= 500:
            raise ValidationError("invalid_precision", "Use 20..500 decimal digits")
        objects = self.validate(bundle)
        dimensions, step_outputs, evidence, theorem_certificates, leaves = {}, [], [], {}, []
        claim_refs = {}
        for request in objects["steps"]:
            step_bundle = Bundle(bundle.artifacts, request.ref)
            plugin = checkers.negotiate(request.payload["plugin_id"])
            if plugin is None or request.dialect not in plugin.capability.dialects:
                output = {"dimensions": {name: CheckResult("unsupported", details={"reason": "step_plugin_unavailable"})
                           for name in ("model_consistency", "law_instantiation", "derivation", "horizon_link", "numeric_enclosure")},
                          "contracts": [], "theorem_certificates": [], "enclosures": {}}
            else:
                if "plugin_requirements" in request.payload:
                    negotiated = checkers.requirements(request.payload["plugin_requirements"])
                    if negotiated.verdict != "pass":
                        output = {"dimensions": {name: negotiated for name in ("model_consistency", "law_instantiation", "derivation", "horizon_link", "numeric_enclosure")},
                                  "contracts": [], "theorem_certificates": [], "enclosures": {}}
                        step_outputs.append(output)
                        leaves.append({})
                        continue
                output = plugin.instantiate_and_check(step_bundle, checkers, precision)
            step_outputs.append(output)
            for item in output["theorem_certificates"]:
                theorem_certificates[item["certificate_digest"]] = item
                claim_refs[item["claim"]["id"]] = item["claim"]
            by_observable = {}
            for raw in output["contracts"]:
                contract = ErrorContract.from_dict(raw)
                if contract.observable in by_observable:
                    raise ValidationError("invalid_plugin_result", "Step emitted duplicate observables")
                if (contract.source != bundle.get(request.payload["source_view_ref"]).ref
                        or contract.target != bundle.get(request.payload["target_view_ref"]).ref
                        or contract.context != objects["context"].ref or contract.domain != objects["domain"].ref):
                    raise ValidationError("contract_mismatch", "Step output differs from requested pinned models/scope")
                by_observable[contract.observable] = contract
            leaves.append(by_observable)
        evidence.extend(theorem_certificates[key] for key in sorted(theorem_certificates))
        # A step's own acceptance budget need not pass for a broader final budget.
        # Its model checks, proof and numeric enclosure remain separate facts.
        for name in ("model_consistency", "law_instantiation", "derivation", "numeric_enclosure"):
            checks = {step.id: _result(output["dimensions"].get(name, CheckResult.pending("dimension_not_executed")))
                      for step, output in zip(objects["steps"], step_outputs)}
            summary = aggregate(checks, sorted(checks))
            dimensions[name] = CheckResult(summary.execution_state, summary.verdict,
                                           {"steps": {key: item.to_dict() for key, item in checks.items()}})
        composed, bound_roots, leaf_checks, chains = [], [], {}, {}
        for name in objects["request"].payload["observables"]:
            observable = OBSERVABLES[name]
            if any(observable not in leaf for leaf in leaves):
                continue
            path = [leaf[observable] for leaf in leaves]
            if any(contract.unit != UNITS[name] for contract in path):
                raise ValidationError("unit_mismatch", "Step contract has the wrong observation unit")
            roots = []
            for step, output, contract in zip(objects["steps"], step_outputs, path):
                facts = {key: _result(output["dimensions"].get(key, CheckResult.pending("dimension_not_executed")))
                         for key in ("model_consistency", "law_instantiation", "derivation", "horizon_link", "numeric_enclosure")}
                state = aggregate(facts, sorted(facts))
                leaf_checks[step.id + ":" + name] = state
                node = _certificate("checked_error_contract", {"request_ref": step.ref.to_dict(), "contract": contract.to_dict()},
                    state, [bundle.get(key).ref.to_dict() for key in bundle.closure(step.id)], contract.evidence_refs,
                    checkers.negotiate(step.payload["plugin_id"]).capability.to_dict())
                evidence.append(node)
                roots.append(node["certificate_digest"])
            total = compose_chain(path)
            # Child evidence is kept in the DAG; root refs make each budget traceable.
            composed.append(total)
            chains[name] = {"steps": [contract.to_dict() for contract in path], "leaf_evidence_refs": roots}
            bound_roots.extend(roots)
        validate_evidence_closure(evidence, bound_roots)
        checker = checkers.checkers.get(objects["chain"].payload["checker_id"])
        if not composed or len(composed) != len(objects["request"].payload["observables"]):
            unavailable = aggregate({key: dimensions[key] for key in ("derivation", "numeric_enclosure")},
                                    ("derivation", "numeric_enclosure"))
            if unavailable.execution_state == "unsupported":
                composition = CheckResult("unsupported", details={"reason": "step_plugin_unavailable"})
            else:
                composition = CheckResult.pending("step_contract_unavailable")
        elif any(result.verdict != "pass" for result in leaf_checks.values()):
            summary = aggregate(leaf_checks, sorted(leaf_checks))
            if summary.execution_state != "completed":
                composition = CheckResult(summary.execution_state, details={"reason": "step_evidence_not_discharged"})
            else:
                composition = CheckResult.pending("step_evidence_not_discharged")
        elif checker is None:
            composition = CheckResult.pending("composition_checker_not_registered")
        elif "formal_composition" not in checker.capability.produces or DIALECT not in checker.capability.dialects:
            composition = CheckResult("unsupported", details={"reason": "composition_checker_capability_mismatch"})
        else:
            composition = checker.check_composition(bundle, objects, composed, precision)
        if not isinstance(composition, CheckResult):
            raise ValidationError("invalid_plugin_result", "Composition checker must return CheckResult")
        composition_node = _certificate("scalar_triangle_composition", {"chain_ref": objects["chain"].ref.to_dict(),
            "contracts": [contract.to_dict() for contract in composed]}, composition,
            [bundle.get(key).ref.to_dict() for key in bundle.closure(objects["request"].id)], bound_roots,
            checker.capability.to_dict() if checker else None)
        evidence.append(composition_node)
        root = composition_node["certificate_digest"]
        closure = validate_evidence_closure(evidence, [root])
        dimensions["horizon_link"] = CheckResult(composition.execution_state, composition.verdict,
            dict(composition.details, composition_certificate_ref=root), (root,))
        # The certificate contains the input contracts; published contracts cite
        # that root in addition to their leaf evidence, without a digest cycle.
        published = [replace(contract, evidence_refs=tuple(sorted(set(contract.evidence_refs + (root,)))))
                     for contract in composed]
        intervals, enclosures = {}, {}
        for contract in composed:
            name = next(key for key, value in OBSERVABLES.items() if value == contract.observable)
            intervals[name] = Interval(Fraction(0), contract.upper_bound)
            enclosures[name + "_composed_error_bound"] = Interval.point(contract.upper_bound).to_dict(contract.unit, precision)
        dimensions.update(assess_budgets(intervals, objects["acceptance"], UNITS, composition, precision))
        return {"dimensions": dimensions, "enclosures": enclosures, "contracts": [contract.to_dict() for contract in published],
                "theorem_certificates": [theorem_certificates[key] for key in sorted(theorem_certificates)],
                "composition_certificates": evidence[len(theorem_certificates):], "evidence_closure": closure,
                "obligation_plan": {"request_ref": objects["request"].ref.to_dict(), "observables": objects["request"].payload["observables"],
                                    "claim_refs": [claim_refs[key] for key in sorted(claim_refs)],
                                    "step_request_refs": [step.ref.to_dict() for step in objects["steps"]]},
                "steps": [{"request_ref": step.ref.to_dict(), "dimensions": {name: _result(value).to_dict() for name, value in output["dimensions"].items()},
                           "contracts": output["contracts"], "theorem_certificate_refs": [item["certificate_digest"] for item in output["theorem_certificates"]]}
                          for step, output in zip(objects["steps"], step_outputs)], "composition_paths": chains}
