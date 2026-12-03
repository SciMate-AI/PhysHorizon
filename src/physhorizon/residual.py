"""Reference-free Poisson certificates from reconstruction and residual stability.

This is a separate dialect: the existing direct-reference check stays reproducible.
Candidate producer code is never a proof premise. No exact solution is computed.
"""

from fractions import Fraction

from .acceptance import assess_budgets
from .assessment import CheckResult
from .canonical import digest
from .composition import _certificate, validate_evidence_closure
from .contracts import ErrorContract
from .errors import ValidationError
from .intervals import Interval
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, absolute_range, audit, derivative_proof, literal, range_proof
from .plugins import Capability, check_claims
from .polynomial import add, derivative, enclosure, magnitude
from . import poisson

DIALECT = "physhorizon.poisson_residual/0.1"
PLUGIN_ID = "pde.poisson1d.residual_certificate"
CHECKER_ID = "lean4.poisson_residual"
STATEMENT_ID = "poisson_reference_free_residual_stability.v1"


def package_payload():
    return dict(poisson.package_payload(),package_id="pde.poisson1d.residual",version="0.1.0",
                statement_id=STATEMENT_ID,certification="residual_stability_without_reference",
                stability_constants={"value":"1","gradient":"1"})


def convert_bundle(bundle, to_residual=True):
    """Rebind the shared problem schema; conversion never computes a solution."""
    new=DIALECT if to_residual else poisson.DIALECT
    source_dialect=poisson.DIALECT if to_residual else DIALECT
    rebuilt={}
    for identity in bundle.closure(bundle.request_ref.id):
        item=bundle.get(identity)
        if item.dialect!=source_dialect:
            raise ValidationError("dialect_mismatch","Poisson objects must share an exact dialect")
        p=item.payload
        if item.kind=="theory_package":p=package_payload()if to_residual else poisson.package_payload()
        if item.kind in("evaluation_request","horizon_link"):
            p["plugin_id"]=PLUGIN_ID if to_residual else poisson.PLUGIN_ID
        if item.kind=="claim":
            p.update(theorem_id="poisson_residual"if to_residual else "poisson_candidate",
                     checker_id=CHECKER_ID if to_residual else poisson.CHECKER_ID,
                     statement_id=STATEMENT_ID if to_residual else poisson.STATEMENT_ID)
        rebuilt[identity]=Artifact.create(identity,item.kind,new,p,[rebuilt[r.id].ref for r in item.input_refs],item.to_dict().get("metadata"))
    return Bundle(tuple(rebuilt.values()),rebuilt[bundle.request_ref.id].ref)


class ResidualPoissonLink:
    def __init__(self,implementation_digest):
        self.capability=Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,),
            ("law_instance_check","validated_enclosure","solver_output_validation","residual_error_certificate"),
            ("exact_candidate_reconstruction","poisson_stability_theorem"))

    def validate(self,bundle):
        req=bundle.resolve(bundle.request_ref)
        if req.dialect!=DIALECT or req.payload.get("plugin_id")!=PLUGIN_ID:
            raise ValidationError("unsupported_request","Expected a Poisson residual request")
        original_package=bundle.get(bundle.get(req.payload["link_ref"]).payload["package_ref"])
        if original_package.payload!=package_payload():
            raise ValidationError("package_mismatch","Residual stability semantics differ")
        if bundle.get(req.payload["link_ref"]).payload.get("plugin_id")!=PLUGIN_ID:
            raise ValidationError("link_mismatch","Residual link plugin differs")
        converted=convert_bundle(bundle,False)
        data=poisson.PoissonLink(self.capability.implementation_digest).validate(converted,reference=False)
        for key in("request","context","source","target","link","package","domain","claim","acceptance"):
            data[key]=bundle.get(data[key].id)
        expected=data["link"].payload.copy()
        expected.pop("plugin_id");expected.pop("claim_ref")
        expected.update(theorem_id="poisson_residual",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[])
        if data["claim"].payload!=expected:raise ValidationError("claim_mismatch","Residual theorem binding differs")
        return data

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o=self.validate(bundle);n=calculate(o)
        _,checked,certificates=check_claims(bundle,[o["claim"].id],checkers)
        contracts=[ErrorContract(o["source"].ref,o["target"].ref,o["context"].ref,o["domain"].ref,
            "poisson:"+name,"1","absolute_difference",n["bound"],(o["claim"].ref,),
            tuple(c["certificate_digest"]for c in certificates),contribution_ids=(o["target"].digest+":"+name,))
            for name in o["request"].payload["observables"]]
        root=_certificate("poisson_residual_stability",{"request_ref":o["request"].ref.to_dict(),
            "residual_coefficients":[str(x)for x in n["residual"]],"residual_bound":str(n["bound"]),
            "stability_constants":{"value":"1","gradient":"1"},"reference_solution_used":False},checked,
            [bundle.get(k).ref.to_dict()for k in bundle.closure(o["request"].id)],
            [c["certificate_digest"]for c in certificates],self.capability.to_dict())
        from dataclasses import replace
        published=[replace(c,evidence_refs=c.evidence_refs+(root["certificate_digest"],)).to_dict()for c in contracts]
        intervals={name:Interval(Fraction(0),n["bound"])for name in o["request"].payload["observables"]}
        dimensions={"model_consistency":CheckResult.passed(method="problem_and_candidate_boundary"),
            "law_instantiation":CheckResult.passed(method="continuous_poisson_residual_obligations"),
            "derivation":checked,"horizon_link":checked,"numeric_enclosure":CheckResult.passed(method="exact_residual_interval")}
        dimensions.update(assess_budgets(intervals,o["acceptance"],{k:"1"for k in intervals},checked,precision))
        return {"dimensions":dimensions,"contracts":published,"theorem_certificates":certificates,
            "composition_certificates":[root],"evidence_closure":validate_evidence_closure(certificates+[root],[root["certificate_digest"]]),
            "enclosures":{name+"_error_bound":Interval.point(n["bound"]).to_dict("1",precision)for name in intervals},
            "solver_evidence":{"candidate_ref":o["target"].ref.to_dict(),"producer":o["target"].payload["producer"],
                "residual_coefficients":[str(x)for x in n["residual"]],"residual_bound":str(n["bound"]),
                "reference_solution_used":False,"boundary_checked":True,"stability_constants":{"value":"1","gradient":"1"}},
            "obligation_plan":{"claim_refs":[o["claim"].ref.to_dict()],"rules":["continuous_solution_existence",
                "candidate_derivatives","residual_identity","uniform_residual_bound","residual_stability"]}}


def calculate(o):
    r=add(o["forcing"],derivative(derivative(o["candidate"])))
    return {"residual":r,"bound":magnitude(enclosure(r,Interval(Fraction(0),Fraction(1))))}


class LeanResidualPoissonChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest({"source":_file_digest(__file__),"environment":self.backend.status()}),
            (DIALECT,),("formal_proof",),("lean_kernel","uniform_residual_stability","continuous_load_existence"))

    def check(self,claim,bundle,premise_results):
        o=ResidualPoissonLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected residual claim")
        return self.backend.check_source(residual_source(o,claim.digest),claim.digest)


def residual_source(o,binding):
    n=calculate(o);D=Interval(Fraction(0),Fraction(1))
    source=HEADER+"open PhysHorizon.Poisson\nabbrev DOMAIN_LO : ℝ := (0 : ℝ)/1\nabbrev DOMAIN_HI : ℝ := (1 : ℝ)/1\n"
    for name,values in (("v",o["candidate"]),("dv",derivative(o["candidate"])),("ddv",derivative(derivative(o["candidate"]))),
                        ("forcing",o["forcing"]),("dforcing",derivative(o["forcing"])),("resid",n["residual"])):
        code,I=range_proof(name,values,D);source+=code
        if name=="resid":source+=absolute_range(name,I,n["bound"],"residualBound")
    for name,values,dname in (("v",o["candidate"],"dv"),("dv",derivative(o["candidate"]),"ddv"),("forcing",o["forcing"],"dforcing")):
        source+=derivative_proof(name,values,dname)
    l,r,R=literal(o["left"]),literal(o["right"]),literal(n["bound"])
    source+=f"theorem boundary : v 0 = {l} ∧ v 1 = {r} := by constructor <;> norm_num [v]\n"
    source+="theorem residualIdentity (x : ℝ) : forcing x+ddv x = resid x := by simp only [forcing,ddv,resid] <;> ring\n"
    source+=f"theorem existence : ∃ u du, Solution forcing u du {l} {r} :=\n  exists_solution forcing (continuous_iff_continuousAt.mpr (fun x => (forcingDerivative x).continuousAt)) {l} {r}\n"
    source+=f"theorem allErrors : ∀ u du, Solution forcing u du {l} {r} → ∀ x ∈ Set.Icc (0 : ℝ) 1, |u x-v x| ≤ {R} ∧ |du x-dv x| ≤ {R} := by\n  intro u du hu\n  apply residual_stability forcing u du v dv ddv {l} {r} {R} hu boundary (fun x _ => vDerivative x) (fun x _ => dvDerivative x) (by norm_num)\n  intro x hx\n  rw [residualIdentity]\n  exact residualBound x (by simpa only [DOMAIN_LO,DOMAIN_HI,div_one,Set.mem_Icc] using hx)\n"
    expected=f"(∃ u du, Solution forcing u du {l} {r}) ∧ (v 0 = {l} ∧ v 1 = {r}) ∧ (∀ x : ℝ, HasDerivAt v (dv x) x ∧ HasDerivAt dv (ddv x) x) ∧ (∀ x ∈ Set.Icc (0 : ℝ) 1, |forcing x+ddv x| ≤ {R}) ∧ (∀ u du, Solution forcing u du {l} {r} → ∀ x ∈ Set.Icc (0 : ℝ) 1, |u x-v x| ≤ {R} ∧ |du x-dv x| ≤ {R})"
    proof="⟨existence,boundary,fun x => ⟨vDerivative x,dvDerivative x⟩,fun x hx => by rw [residualIdentity]; exact residualBound x (by simpa only [DOMAIN_LO,DOMAIN_HI,div_one,Set.mem_Icc] using hx),allErrors⟩"
    return audit(source,expected,proof,binding)
