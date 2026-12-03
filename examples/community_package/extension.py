"""A separately registered theorem package; no edits to the built-in catalogue."""
from pathlib import Path
import hashlib

from physhorizon import Artifact, Bundle, ResourceDescriptor, ResourceIndex
from physhorizon.assessment import CheckResult
from physhorizon.canonical import digest
from physhorizon.composition import validate_evidence_closure
from physhorizon.errors import ValidationError
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.plugins import Capability, Registry, check_claims

PACKAGE_ID = "community.impulse"
RESOURCE_ID = PACKAGE_ID + "/velocity_change"
DIALECT = "community.impulse/0.1"
PLUGIN_ID = "community.impulse.theorems"
CHECKER_ID = "community.lean4.impulse"
STATEMENT = """∀ (v0 v1 impulse mass : ℝ), 0 < mass →
  mass * (v1-v0) = impulse → |v1-v0| = |impulse| / mass"""
PROOF = """by
  intro v0 v1 impulse mass hm balance
  have change : v1-v0 = impulse/mass := (eq_div_iff (ne_of_gt hm)).2 (by
    calc (v1-v0)*mass = mass*(v1-v0) := mul_comm _ _
         _ = impulse := balance)
  rw [change, abs_div, abs_of_pos hm]"""
PACKAGE = dict(package_id=PACKAGE_ID, version="0.1.0", semantics="one_dimensional_fixed_mass_impulse",
               statement=STATEMENT, proof=PROOF)


def fingerprint():
    return "sha256:" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def build(arguments=None):
    if arguments not in (None, {}):
        raise ValidationError("community_arguments", "This universal theorem takes no numeric inputs")
    items = {}
    def add(key, kind, payload, refs=()):
        items[key] = Artifact.create(key, kind, DIALECT, payload, [items[k].ref for k in refs])
    add("context", "model_context", dict(mode="universal_theorems", assumptions="quantified_in_theorem_types"))
    add("package", "theory_package", PACKAGE)
    add("claim", "claim", dict(context_ref="context", package_ref="package", theorem_id="velocity_change",
        checker_id=CHECKER_ID, statement_id="velocity_change.universal.v1", premise_refs=[]), ["context", "package"])
    add("acceptance", "acceptance_spec", dict(context_ref="context", evidence_profile="formal_theorems",
        required_dimensions=["derivation", "law_instantiation", "model_consistency"], error_limits={},
        interval_rule="contained_disjoint_overlap", aggregation_rule="all_required_pass"), ["context"])
    add("request", "evaluation_request", dict(plugin_id=PLUGIN_ID, context_ref="context", package_ref="package",
        claim_refs=["claim"], acceptance_ref="acceptance", observables=[]), ["context", "package", "claim", "acceptance"])
    return Bundle(tuple(items.values()), items["request"].ref)


class ImpulseTheoremLink:
    def __init__(self):
        self.capability = Capability(PLUGIN_ID, "0.1.0", fingerprint(), (DIALECT,),
            ("universal_theorem_plan",), ("explicit_community_registration",))

    def validate(self, bundle):
        if bundle.to_dict() != build().to_dict():
            raise ValidationError("community_binding", "The request must match this package's exact theorem and inputs")

    def instantiate_and_check(self, bundle, checkers, precision=60):
        self.validate(bundle)
        _, result, certificates = check_claims(bundle, ["claim"], checkers)
        return dict(dimensions={
            "model_consistency": CheckResult.passed(method="community_package_contract"),
            "law_instantiation": CheckResult.passed(method="explicit_quantified_impulse_premise"),
            "derivation": result}, enclosures={}, contracts=[], theorem_certificates=certificates,
            evidence_closure=validate_evidence_closure(certificates,[c["certificate_digest"] for c in certificates]))


class ImpulseTheoremChecker:
    def __init__(self, backend=None):
        self.backend = backend or LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest(dict(source=fingerprint(),environment=self.backend.status())),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "explicit_quantified_impulse_premise"))

    def check(self, claim, bundle, premise_results):
        ImpulseTheoremLink().validate(bundle)
        if claim.ref != bundle.get("claim").ref or premise_results:
            raise ValidationError("community_claim", "Unexpected theorem or inference premise")
        return self.backend.check_source(audit(HEADER,STATEMENT,PROOF,claim.digest),claim.digest)


def register(index=None, registry=None, backend=None, lean=True):
    index = index if index is not None else ResourceIndex()
    registry = registry if registry is not None else Registry()
    index.register(ResourceDescriptor.from_dict(dict(resource_id=RESOURCE_ID,kind="theorem",
        package=dict(id=PACKAGE_ID,digest=digest(PACKAGE)),title="Velocity change from impulse balance",
        summary="One-dimensional fixed-mass impulse balance; mass positivity and the balance remain premises.",
        tags=["impulse","mechanics","community"],input_contract=STATEMENT,
        output_contract="Absolute velocity change equals absolute impulse divided by positive mass",
        entrypoint=dict(mode="lean_template",name=RESOURCE_ID),
        implementation_digest=digest(dict(statement=STATEMENT,proof=PROOF)))),(STATEMENT,PROOF))
    index.register_builder(RESOURCE_ID,build)
    registry.register_link(ImpulseTheoremLink())
    if lean:
        registry.register_checker(ImpulseTheoremChecker(backend))
    return index, registry
