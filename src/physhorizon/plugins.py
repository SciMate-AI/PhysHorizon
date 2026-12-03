"""Explicit in-process plugins; loading a JSON bundle never executes its code."""

from dataclasses import dataclass
from typing import Protocol

from .assessment import CheckResult, aggregate
from .canonical import canonical_bytes, digest
from .errors import ValidationError


@dataclass(frozen=True)
class Capability:
    plugin_id: str
    version: str
    implementation_digest: str
    dialects: tuple
    produces: tuple
    trust_dependencies: tuple

    def to_dict(self):
        return {"plugin_id": self.plugin_id, "version": self.version,
                "implementation_digest": self.implementation_digest, "dialects": list(self.dialects),
                "produces": list(self.produces), "trust_dependencies": list(self.trust_dependencies)}


class HorizonLinkPlugin(Protocol):
    capability: Capability

    def validate(self, bundle): ...

    def instantiate_and_check(self, bundle, checkers, precision=60): ...


class TheoremChecker(Protocol):
    capability: Capability

    def check(self, claim, bundle, premise_results): ...


class Registry:
    def __init__(self):
        self.links = {}
        self.checkers = {}

    def register_link(self, plugin):
        if plugin.capability.plugin_id in self.checkers:
            raise ValidationError("duplicate_plugin", "Plugin IDs share one namespace")
        self._register(self.links, plugin)

    def register_checker(self, checker):
        if checker.capability.plugin_id in self.links:
            raise ValidationError("duplicate_plugin", "Plugin IDs share one namespace")
        self._register(self.checkers, checker)

    @staticmethod
    def _register(target, plugin):
        key = plugin.capability.plugin_id
        from .ir import ArtifactRef
        ArtifactRef(key, plugin.capability.implementation_digest)
        if not plugin.capability.version:
            raise ValidationError("invalid_capability", "Plugins require a version")
        if key in target:
            raise ValidationError("duplicate_plugin", f"Already registered: {key}")
        target[key] = plugin

    def negotiate(self, plugin_id):
        return self.links.get(plugin_id)

    def capabilities(self):
        return [plugin.capability.to_dict() for _, plugin in sorted({**self.links, **self.checkers}.items())]

    def requirements(self, requirements):
        from .packages import requirements_result
        return requirements_result(requirements, self.capabilities())


def check_claims(bundle, claim_ids, registry):
    """Resolve a pinned theorem DAG; never accept a verdict supplied as input."""
    # Semantic inputs may include other requests/theories. Only premise_refs are
    # inference edges: an input's unrelated claims are not automatically premises.
    dependencies, pending = {}, list(claim_ids)
    while pending:
        claim_id = pending.pop()
        if claim_id in dependencies:
            continue
        claim = bundle.get(claim_id, "claim")
        premises = claim.payload.get("premise_refs")
        if type(premises) is not list or any(type(ref) is not str for ref in premises) or len(set(premises)) != len(premises):
            raise ValidationError("invalid_claim", "premise_refs must be a list of unique claim IDs")
        pinned = {ref.id for ref in claim.input_refs}
        if not set(premises) <= pinned:
            raise ValidationError("unpinned_reference", "Claim premises must be direct pinned inputs")
        dependencies[claim_id] = premises
        pending.extend(premises)
    claim_set = set(dependencies)
    from .ir import dependency_order
    results, certificates = {}, []
    for claim_id in dependency_order(dependencies):
        claim = bundle.get(claim_id, "claim")
        premises = {ref: results[ref] for ref in dependencies[claim_id]}
        if premises and any(result.verdict != "pass" for result in premises.values()):
            # A false premise refutes an inference's applicability, not its conclusion.
            results[claim_id] = CheckResult.pending("premise_not_discharged", premise_refs=sorted(premises))
            continue
        checker_id = claim.payload["checker_id"]
        checker = registry.checkers.get(checker_id)
        if checker is None:
            results[claim_id] = CheckResult.pending("checker_not_registered", checker_id=checker_id)
            continue
        if claim.dialect not in checker.capability.dialects or "formal_proof" not in checker.capability.produces:
            results[claim_id] = CheckResult("unsupported", details={"reason": "checker_capability_mismatch", "checker_id": checker_id})
            continue
        result = checker.check(claim, bundle, premises)
        if not isinstance(result, CheckResult):
            raise ValidationError("invalid_plugin_result", f"{checker_id} did not return CheckResult")
        body = {"schema_version": "0.1", "claim": claim.ref.to_dict(),
                "input_refs": [ref.to_dict() for ref in claim.input_refs],
                "premise_evidence_refs": sorted({ref for result in premises.values() for ref in result.evidence_refs}),
                "checker": checker.capability.to_dict(), "result": result.to_dict()}
        canonical_bytes(body)
        certificate = dict(body, certificate_digest=digest(body))
        certificates.append(certificate)
        results[claim_id] = CheckResult(result.execution_state, result.verdict, result.details,
                                        result.evidence_refs + (certificate["certificate_digest"],))
    summary = aggregate(results, sorted(claim_set)) if claim_set else CheckResult.passed()
    return results, summary, certificates
