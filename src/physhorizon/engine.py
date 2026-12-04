"""Deterministic evaluation and whole-run replay, without implicit proof trust."""

import hashlib
import platform
from pathlib import Path

from .assessment import CheckResult, aggregate
from .acceptance import summarize
from .canonical import digest, require_fields
from .errors import ValidationError
from .free_fall import FreeFallLink
from .intervals import decimal_endpoint, rational
from .plugins import Registry


def implementation_digest():
    root = Path(__file__).parent
    return digest({str(path.relative_to(root)): "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in sorted(root.rglob("*.py"))})


def default_registry(lean=True):
    registry = Registry()
    from .uniform_gravity import UniformGravityLink
    from .composition import ScalarChainLink
    from .scalar import ScalarPolynomialLink
    from .poisson import PoissonLink
    from .probability import FiniteProbabilityLink
    from .library import LibraryTheoremLink
    from .modeling import TypedModelLink
    from .calculus import CertificateProgramLink
    from .residual import ResidualPoissonLink
    from .geometry import AffineTensorLink
    from .mesh import PoissonMeshLink
    from .learned import ReluComputationLink
    from .theory_catalog import InstalledTheoryLink
    from .newton import NewtonParticleLink
    from .oscillator import HarmonicMotionLink
    from .bodies import MechanicalObjectsLink
    from .textbook_models import TextbookModelsLink
    from .coarse_graining import FiniteMomentLink
    from .mechanical_models import CoreModelsLink
    core = implementation_digest()
    registry.register_link(FreeFallLink(core))
    registry.register_link(UniformGravityLink(core))
    registry.register_link(ScalarChainLink(core))
    registry.register_link(ScalarPolynomialLink(core))
    registry.register_link(PoissonLink(core))
    registry.register_link(FiniteProbabilityLink(core))
    registry.register_link(LibraryTheoremLink(core))
    registry.register_link(TypedModelLink(core))
    registry.register_link(CertificateProgramLink(core))
    registry.register_link(ResidualPoissonLink(core))
    registry.register_link(AffineTensorLink(core))
    registry.register_link(PoissonMeshLink(core))
    registry.register_link(ReluComputationLink(core))
    registry.register_link(InstalledTheoryLink(core))
    registry.register_link(NewtonParticleLink(core))
    registry.register_link(HarmonicMotionLink(core))
    registry.register_link(MechanicalObjectsLink(core))
    registry.register_link(TextbookModelsLink(core))
    registry.register_link(FiniteMomentLink(core))
    registry.register_link(CoreModelsLink(core))
    if lean:
        from .lean_backend import LeanFreeFallChecker
        from .lean_composition import LeanScalarChainChecker, LeanUniformChecker
        checker = LeanFreeFallChecker()
        registry.register_checker(checker)
        registry.register_checker(LeanUniformChecker(checker.backend))
        registry.register_checker(LeanScalarChainChecker(checker.backend))
        from .scalar import LeanScalarPolynomialChecker
        registry.register_checker(LeanScalarPolynomialChecker(checker.backend))
        from .poisson import LeanPoissonChecker
        registry.register_checker(LeanPoissonChecker(checker.backend))
        from .probability import LeanFiniteProbabilityChecker
        registry.register_checker(LeanFiniteProbabilityChecker(checker.backend))
        from .library import LeanLibraryChecker
        registry.register_checker(LeanLibraryChecker(checker.backend))
        from .modeling import LeanTypedModelChecker
        registry.register_checker(LeanTypedModelChecker(checker.backend))
        from .calculus import LeanCertificateProgramChecker
        registry.register_checker(LeanCertificateProgramChecker(checker.backend))
        from .residual import LeanResidualPoissonChecker
        registry.register_checker(LeanResidualPoissonChecker(checker.backend))
        from .geometry import LeanAffineTensorChecker
        from .mesh import LeanPoissonMeshChecker
        registry.register_checker(LeanAffineTensorChecker(checker.backend))
        registry.register_checker(LeanPoissonMeshChecker(checker.backend))
        from .learned import LeanReluChecker
        from .theory_catalog import LeanInstalledTheoryChecker
        registry.register_checker(LeanReluChecker(checker.backend))
        registry.register_checker(LeanInstalledTheoryChecker(checker.backend))
        from .newton import LeanNewtonChecker
        registry.register_checker(LeanNewtonChecker(checker.backend))
        from .oscillator import LeanHarmonicChecker
        registry.register_checker(LeanHarmonicChecker(checker.backend))
        from .bodies import LeanMechanicalObjectsChecker
        registry.register_checker(LeanMechanicalObjectsChecker(checker.backend))
        from .textbook_models import LeanTextbookModelsChecker
        registry.register_checker(LeanTextbookModelsChecker(checker.backend))
        from .coarse_graining import LeanFiniteMomentChecker
        registry.register_checker(LeanFiniteMomentChecker(checker.backend))
        from .mechanical_models import LeanMechanicalModelChecker
        registry.register_checker(LeanMechanicalModelChecker(checker.backend))
    return registry


def inspect(bundle):
    request = bundle.resolve(bundle.request_ref)
    return {"schema_version": "0.1", "bundle_digest": bundle.semantic_digest,
            "request_ref": bundle.request_ref.to_dict(), "artifact_count": len(bundle.artifacts),
            "dependency_order": list(bundle.closure(request.id)),
            "kinds": {key: bundle.get(key).kind for key in sorted(bundle.index)}}


def check(bundle, registry=None):
    registry = registry if registry is not None else default_registry(lean=False)
    request = bundle.resolve(bundle.request_ref)
    plugin_id = request.payload.get("plugin_id")
    if type(plugin_id) is not str:
        raise ValidationError("invalid_plugin_id", "An evaluation_request must select plugin_id")
    plugin = registry.negotiate(plugin_id)
    if plugin is None or request.dialect not in plugin.capability.dialects:
        return {"execution_state": "unsupported", "verdict": None, "plugin_id": plugin_id, "dialect": request.dialect}
    if "plugin_requirements" in request.payload:
        result = registry.requirements(request.payload["plugin_requirements"])
        if result.verdict != "pass":
            return result.to_dict()
    plugin.validate(bundle)
    if hasattr(plugin, "validate_steps"):
        plugin.validate_steps(bundle, registry)
    return {"execution_state": "completed", "verdict": "pass", "method": "structural_and_dialect_validation",
            "bundle_digest": bundle.semantic_digest, "plugin": plugin.capability.to_dict()}


def evaluate(bundle, registry=None, precision=60):
    if type(precision) is not int or not 20 <= precision <= 500:
        raise ValidationError("invalid_precision", "Use 20..500 decimal digits")
    registry = registry if registry is not None else default_registry()
    validation = check(bundle, registry)
    request = bundle.resolve(bundle.request_ref)
    fingerprint = {"implementation_digest": implementation_digest(), "python_version": platform.python_version(),
                   "capabilities": registry.capabilities()}
    basis = {"schema_version": "0.1", "request_ref": bundle.request_ref.to_dict(),
             "input_refs": [bundle.get(key).ref.to_dict() for key in bundle.closure(request.id)],
             "runtime": fingerprint, "options": {"precision": precision}}
    if validation["execution_state"] == "unsupported":
        result = {"dimensions": {}, "enclosures": {}, "contracts": [], "theorem_certificates": [],
                  "overall": CheckResult("unsupported", details=dict(validation, accepted=False)).to_dict(), "scope_ref": None,
                  "evidence_profile": None, "conditional_numeric_verdict": None, "guarantee": None,
                  "acceptance": None, "evaluation_mode": "unsupported"}
    else:
        plugin = registry.negotiate(request.payload["plugin_id"])
        output = plugin.instantiate_and_check(bundle, registry, precision=precision)
        dimensions = output.pop("dimensions")
        acceptance = bundle.get(request.payload["acceptance_ref"], "acceptance_spec")
        required = acceptance.payload["required_dimensions"]
        for dimension in required:
            if dimension not in dimensions:
                dimensions[dimension] = CheckResult("unsupported", details={"reason": "no_registered_checker_for_dimension"})
        result = dict(output, dimensions={key: value.to_dict() for key, value in sorted(dimensions.items())},
                      overall=aggregate(dimensions, required).to_dict(), scope_ref=request.payload["context_ref"],
                      evidence_profile=acceptance.payload["evidence_profile"],
                      conditional_numeric_verdict=dimensions.get("error_budget_given_dependency_claims", CheckResult.pending("not_requested")).verdict)
        guarantee, acceptance_result = summarize(dimensions, required)
        result.update(guarantee=guarantee, acceptance=acceptance_result,
                      evaluation_mode="guarantees" if acceptance_result is None else "acceptance")
    # Midpoint decimal views are for display only; decisions already used exact intervals.
    result["values"] = {name: decimal_endpoint(sum((rational(endpoint) for endpoint in enclosure["exact_rational_endpoints"]), start=rational("0")) / 2, precision)
                        for name, enclosure in result["enclosures"].items()}
    body = dict(basis, **result)
    return dict(body, assessment_digest=digest(body))


def replay(bundle, assessment, registry=None):
    if type(assessment) is not dict or "assessment_digest" not in assessment:
        raise ValidationError("invalid_assessment", "Assessment digest is required")
    body = {key: value for key, value in assessment.items() if key != "assessment_digest"}
    if digest(body) != assessment["assessment_digest"]:
        raise ValidationError("assessment_tampered", "Assessment content does not match its digest")
    current_refs = [bundle.get(key).ref.to_dict() for key in bundle.closure(bundle.request_ref.id)]
    if assessment.get("request_ref") != bundle.request_ref.to_dict() or assessment.get("input_refs") != current_refs:
        return CheckResult("stale", details={"reason": "semantic_inputs_changed"}).to_dict()
    options = assessment.get("options", {})
    require_fields(options, ("precision",))
    fresh = evaluate(bundle, registry, precision=options["precision"])
    if fresh["runtime"] != assessment.get("runtime"):
        return CheckResult("stale", details={"reason": "checker_or_runtime_changed"}).to_dict()
    if fresh != assessment:
        raise ValidationError("replay_mismatch", "Re-executed assessment differs despite matching inputs/runtime")
    return CheckResult.passed(method="deterministic_reexecution", assessment_digest=fresh["assessment_digest"]).to_dict()
