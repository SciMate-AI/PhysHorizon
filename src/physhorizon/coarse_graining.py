"""Finite particle to moment projection with an actual Lean closure certificate.

The JSON dialect checks one specified microstate. Trajectory/closure bounds
for all compatible dynamics are separate universal theorems in the catalogue.
"""
from fractions import Fraction as F

from .acceptance import assess_budgets, policy, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import validate_evidence_closure
from .contracts import ErrorContract
from .errors import ValidationError
from .intervals import Interval
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .newton import quantities
from .plugins import Capability, check_claims
from .quantities import QuantityValue

DIALECT = "physhorizon.finite_moment_projection/0.1"
PLUGIN_ID = "mechanics.finite_moment_projection"
CHECKER_ID = "lean4.finite_moment_projection"
STATEMENT_ID = "mass_moments_and_quadratic_closure.v1"
UNITS = {"acceleration": "m/s^2", "kinetic_energy": "J"}
ASSUMPTIONS = ["positive_fixed_masses", "inertial_cartesian_1d", "quadratic_external_acceleration"]


def package_payload():
    return dict(package_id=PLUGIN_ID, version="0.1.0", statement_id=STATEMENT_ID,
        projection="mass_weighted_position_velocity", field="a+b*x+c*x^2",
        closure="mean(field)-field(mean)=c*variance(position)",
        energy="micro_kinetic=bulk_kinetic+total_mass*variance(velocity)/2",
        semantics="one_specified_microstate_not_time_evolution")


def build_projection(masses, positions, velocities, field, limits=None):
    """All values, units and any thresholds are explicitly caller supplied."""
    if type(field) is not list or len(field) != 3:
        raise ValidationError("field_shape", "Supply three acceleration-field coefficients")
    items = {}
    def add(key, kind, payload, refs=()):
        items[key] = Artifact.create(key, kind, DIALECT, payload, [items[r].ref for r in refs])
        return items[key]
    add("source", "source", dict(source_kind="explicit_model_specification", text="A finite mechanical system and two moment horizons"))
    add("scenario", "scenario", dict(source_refs=["source"], entities=[dict(id="system", sort="physical_system")],
        parameter_slots={k:dict(kind="Unknown") for k in ("masses", "positions", "velocities", "external_field")}), ["source"])
    add("context", "model_context", dict(scenario_ref="scenario", source_refs=["source"], entity_id="system",
        frame="inertial_cartesian_1d", unit_system="SI", assumptions=ASSUMPTIONS), ["scenario", "source"])
    add("package", "theory_package", package_payload())
    add("state", "physical_state", dict(context_ref="context", masses=quantities(masses,"kg"),
        positions=quantities(positions,"m"), velocities=quantities(velocities,"m/s")), ["context"])
    add("field", "physical_field", dict(context_ref="context", coefficients=[
        quantities([v],u)[0] for v,u in zip(field,("m/s^2","s^-2","m^-1*s^-2"))]), ["context"])
    add("domain", "domain", dict(context_ref="context", state_ref="state", semantics="specified_microstate"), ["context","state"])
    for key, retained in (("micro",["all_particle_positions","all_particle_velocities"]),
                          ("macro",["center_position","center_velocity"])):
        add(key+"_horizon", "horizon", dict(context_ref="context", package_ref="package", domain_ref="domain",
            retained_state=retained), ["context","package","domain"])
        add(key, "model_view", dict(context_ref="context", horizon_ref=key+"_horizon", state_ref="state", field_ref="field",
            entity_id="system", representation="finite_particles" if key=="micro" else "mass_center_point"),
            ["context",key+"_horizon","state","field"])
    shared=dict(context_ref="context",source_view_ref="micro",target_view_ref="macro",package_ref="package",domain_ref="domain")
    add("claim","claim",dict(shared,theorem_id="moment_projection",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),list(shared.values()))
    add("link","horizon_link",dict(shared,plugin_id=PLUGIN_ID,claim_ref="claim",observable_alignment="same_entity_state_mass_weighted"),list(shared.values())+["claim"])
    add("acceptance","acceptance_spec",policy("context",UNITS,limits),["context"])
    req=add("request","evaluation_request",dict(plugin_id=PLUGIN_ID,context_ref="context",source_view_ref="micro",target_view_ref="macro",
        link_ref="link",acceptance_ref="acceptance",observables=list(UNITS)),["context","micro","macro","link","acceptance"])
    return Bundle(tuple(items.values()),req.ref)


class FiniteMomentLink:
    def __init__(self, implementation_digest):
        self.capability=Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,),
            ("moment_projection","closure_error","kinetic_decomposition"),("exact_rational_encoder","lean_kernel"))

    def validate(self,bundle):
        req=bundle.resolve(bundle.request_ref);p=req.payload
        require_fields(p,("plugin_id","context_ref","source_view_ref","target_view_ref","link_ref","acceptance_ref","observables"),("plugin_requirements",))
        if p["plugin_id"]!=PLUGIN_ID or p["observables"]!=list(UNITS):
            raise ValidationError("unsupported_request","Select the installed moment projection observables")
        if any(bundle.get(k).dialect!=DIALECT for k in bundle.closure(req.id)):
            raise ValidationError("dialect_mismatch","Use the finite moment dialect")
        context=bundle.get(p["context_ref"],"model_context");c=context.payload
        require_fields(c,("scenario_ref","source_refs","entity_id","frame","unit_system","assumptions"))
        if c["entity_id"]!="system" or c["frame"]!="inertial_cartesian_1d" or c["unit_system"]!="SI" or c["assumptions"]!=ASSUMPTIONS:
            raise ValidationError("context_mismatch","Bind the selected mechanical reference structure and assumptions")
        scene=bundle.get(c["scenario_ref"],"scenario");s=scene.payload
        require_fields(s,("source_refs","entities","parameter_slots"))
        if s["entities"]!=[dict(id="system",sort="physical_system")] or s["source_refs"]!=c["source_refs"] or not c["source_refs"]:
            raise ValidationError("scenario_mismatch","Preserve the same original system and sources")
        require_fields(s["parameter_slots"],("masses","positions","velocities","external_field"))
        for raw in s["parameter_slots"].values():QuantityValue.from_dict(raw)
        for ref in c["source_refs"]:bundle.get(ref,"source")
        source=bundle.get(p["source_view_ref"],"model_view");target=bundle.get(p["target_view_ref"],"model_view")
        state=field=domain=package=None
        for view,representation,retained in ((source,"finite_particles",["all_particle_positions","all_particle_velocities"]),
                (target,"mass_center_point",["center_position","center_velocity"])):
            v=view.payload
            require_fields(v,("context_ref","horizon_ref","state_ref","field_ref","entity_id","representation"))
            if v["context_ref"]!=context.id or v["entity_id"]!=c["entity_id"] or v["representation"]!=representation:
                raise ValidationError("observable_alignment_mismatch","Both views must represent the same entity and state")
            horizon=bundle.get(v["horizon_ref"],"horizon");h=horizon.payload
            require_fields(h,("context_ref","package_ref","domain_ref","retained_state"))
            if h["context_ref"]!=context.id or h["retained_state"]!=retained:
                raise ValidationError("horizon_mismatch","Keep each horizon's declared degrees of freedom")
            current=(bundle.get(v["state_ref"],"physical_state"),bundle.get(v["field_ref"],"physical_field"),
                bundle.get(h["domain_ref"],"domain"),bundle.get(h["package_ref"],"theory_package"))
            if state is None:state,field,domain,package=current
            elif tuple(x.ref for x in current)!=tuple(x.ref for x in (state,field,domain,package)):
                raise ValidationError("observable_alignment_mismatch","Views must bind identical state, field, package and domain digests")
        if source.ref==target.ref:raise ValidationError("view_mismatch","Select two distinct representations")
        if package.payload!=package_payload():raise ValidationError("package_mismatch","Moment semantics differ")
        if domain.payload!=dict(context_ref=context.id,state_ref=state.id,semantics="specified_microstate"):
            raise ValidationError("domain_mismatch","This dialect certifies the specified state")
        raw=state.payload;require_fields(raw,("context_ref","masses","positions","velocities"))
        count=len(raw["masses"]) if type(raw["masses"])is list else 0
        if raw["context_ref"]!=context.id or not 1<=count<=16:
            raise ValidationError("invalid_state","Supply 1..16 particles in the bound context")
        def vector(key,unit):
            if type(raw[key])is not list or len(raw[key])!=count:raise ValidationError("state_shape","Particle arrays differ")
            return tuple(QuantityValue.from_dict(v).require_exact(key,unit) for v in raw[key])
        masses=vector("masses","kg");positions=vector("positions","m");velocities=vector("velocities","m/s")
        if any(m<=0 for m in masses):raise ValidationError("invalid_mass","Each mass must be positive")
        f=field.payload;require_fields(f,("context_ref","coefficients"))
        if f["context_ref"]!=context.id or type(f["coefficients"])is not list or len(f["coefficients"])!=3:
            raise ValidationError("field_shape","Bind a quadratic acceleration field in the same context")
        coefficients=tuple(QuantityValue.from_dict(v).require_exact("coefficient",u)
            for v,u in zip(f["coefficients"],("m/s^2","s^-2","m^-1*s^-2")))
        link=bundle.get(p["link_ref"],"horizon_link");l=link.payload
        shared=dict(context_ref=context.id,source_view_ref=source.id,target_view_ref=target.id,package_ref=package.id,domain_ref=domain.id)
        require_fields(l,tuple(shared)+("plugin_id","claim_ref","observable_alignment"))
        if l!=dict(shared,plugin_id=PLUGIN_ID,claim_ref=l["claim_ref"],observable_alignment="same_entity_state_mass_weighted"):
            raise ValidationError("link_mismatch","Link changed its models, context or observable alignment")
        claim=bundle.get(l["claim_ref"],"claim")
        if claim.payload!=dict(shared,theorem_id="moment_projection",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]):
            raise ValidationError("claim_mismatch","Claim must bind this exact projection")
        acceptance=validate_acceptance(bundle,p["acceptance_ref"],context.id,list(UNITS),UNITS)
        return dict(request=req,context=context,source=source,target=target,state=state,field=field,domain=domain,
            package=package,link=link,claim=claim,acceptance=acceptance,m=masses,x=positions,v=velocities,f=coefficients)

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o=self.validate(bundle);n=calculate(o)
        _,checked,certs=check_claims(bundle,[o["claim"].id],checkers)
        dimensions={"model_consistency":CheckResult.passed(method="same_entity_state_field_and_units"),
            "law_instantiation":checked,"derivation":checked,"horizon_link":checked,
            "numeric_enclosure":CheckResult.passed(method="exact_rational_moments")}
        errors={"acceleration":abs(n["closure"]),"kinetic_energy":n["internal_energy"]}
        contracts=[ErrorContract(o["source"].ref,o["target"].ref,o["context"].ref,o["domain"].ref,key,UNITS[key],
            "absolute_difference",value,(o["claim"].ref,),tuple(c["certificate_digest"]for c in certs),
            contribution_ids=(o["link"].digest+":"+key,)).to_dict() for key,value in errors.items()]
        dimensions.update(assess_budgets({k:Interval.point(v)for k,v in errors.items()},o["acceptance"],UNITS,checked,precision))
        return dict(dimensions=dimensions,contracts=contracts,theorem_certificates=certs,
            enclosures={k+"_error":Interval.point(v).to_dict(UNITS[k],precision)for k,v in errors.items()},
            evidence_closure=validate_evidence_closure(certs,[c["certificate_digest"]for c in certs]),
            moment_projection=dict(semantics="specified_microstate",certificate_result=checked.to_dict(),
                moments={k:str(v)for k,v in n.items()},retained_observables=["center_position","center_velocity"],
                conditional_dynamics="center_dynamics_and_center_flow_bound_in_mechanics.coarse_graining"),
            obligation_plan=dict(claim_refs=[o["claim"].ref.to_dict()],rules=["positive_masses","mass_weighted_projection",
                "variance_nonnegative","quadratic_closure","kinetic_decomposition"]))


def calculate(o):
    M=sum(o["m"],F(0))
    def mean(xs):return sum((m*x for m,x in zip(o["m"],xs)),F(0))/M
    X,V=mean(o["x"]),mean(o["v"])
    sx=mean([(x-X)**2 for x in o["x"]]);sv=mean([(v-V)**2 for v in o["v"]])
    a,b,c=o["f"];micro_a=mean([a+b*x+c*x*x for x in o["x"]]);macro_a=a+b*X+c*X*X
    return dict(total_mass=M,center_position=X,center_velocity=V,position_variance=sx,velocity_variance=sv,
        micro_acceleration=micro_a,macro_acceleration=macro_a,closure=micro_a-macro_a,
        micro_energy=sum((m*v*v/2 for m,v in zip(o["m"],o["v"])),F(0)),bulk_energy=M*V*V/2,internal_energy=M*sv/2)


def projection_source(o,binding):
    """Independent full statement includes the concrete output, not just a hash."""
    n=calculate(o);count=len(o["m"])
    vector=lambda xs:"!["+",".join(literal(x)for x in xs)+"]"
    code=HEADER+"open Matrix PhysHorizon.Newton PhysHorizon.Bodies PhysHorizon.CoarseGraining\n"
    code+=f'''def d : MassDistribution 1 {count} where
  mass := {vector(o['m'])}
  positive j := by fin_cases j <;> norm_num
  total := {literal(n['total_mass'])}
  total_eq := by norm_num [Fin.sum_univ_succ]
  total_positive := by norm_num
def xs : Fin {count} → ℝ := {vector(o['x'])}
def vs : Fin {count} → ℝ := {vector(o['v'])}
'''
    a,b,c=map(literal,o["f"]);L=lambda key:literal(n[key])
    expected=f'''average d xs={L('center_position')} ∧ average d vs={L('center_velocity')} ∧
variance d xs={L('position_variance')} ∧ variance d vs={L('velocity_variance')} ∧
average d (fun j => {a}+{b}*xs j+{c}*(xs j)^2)={L('micro_acceleration')} ∧
({a}+{b}*(average d xs)+{c}*(average d xs)^2)={L('macro_acceleration')} ∧
(∑ j, d.mass j*(vs j)^2/2)={L('micro_energy')} ∧
d.total*(average d vs)^2/2={L('bulk_energy')} ∧ d.total*variance d vs/2={L('internal_energy')} ∧
average d (fun j => {a}+{b}*xs j+{c}*(xs j)^2)-
  ({a}+{b}*(average d xs)+{c}*(average d xs)^2)={c}*variance d xs ∧
(∑ j, d.mass j*(vs j)^2/2)=d.total*(average d vs)^2/2+d.total*variance d vs/2 ∧
average d (fun j => {a}+{b}*xs j+{c}*(xs j)^2)-
  ({a}+{b}*(average d xs)+{c}*(average d xs)^2)={L('closure')} ∧
|average d (fun j => {a}+{b}*xs j+{c}*(xs j)^2)-
  ({a}+{b}*(average d xs)+{c}*(average d xs)^2)|={literal(abs(n['closure']))}'''
    proof=f'''by
  have hc := quadratic_closure d {a} {b} {c} xs
  have he := kinetic_decomposition d vs
  refine ⟨?_,?_,?_,?_,?_,?_,?_,?_,?_,hc,he,?_,?_⟩ <;>
    norm_num [average,variance,d,xs,vs,Fin.sum_univ_succ]'''
    return audit(code,expected,proof,binding)


class LeanFiniteMomentChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest(dict(source=_file_digest(__file__),environment=self.backend.status())),
            (DIALECT,),("formal_proof",),("lean_kernel","exact_rational_encoder","si_quantity_checker"))

    def check(self,claim,bundle,premise_results):
        o=FiniteMomentLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected projection claim")
        return self.backend.check_source(projection_source(o,claim.digest),claim.digest)
