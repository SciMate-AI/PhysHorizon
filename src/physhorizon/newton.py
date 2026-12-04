"""First textbook model instances: fixed-mass particles in inertial SI frames."""
from fractions import Fraction as F

from .acceptance import PROFILES, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import validate_evidence_closure
from .errors import ValidationError
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .geometry import lean_vector
from .plugins import Capability, check_claims
from .quantities import QuantityValue, unit_dimension
from .intervals import rational
from .theory_catalog import package_payload as catalog_package
from .profiles import newtonian_conventions

DIALECT = "physhorizon.newton_particle/0.1"
PLUGIN_ID = "mechanics.newton_constant_force"
CHECKER_ID = "lean4.newton_particle"
STATEMENT_ID = "newton_constant_force_model.v1"


def package_payload():
    return dict(catalog_package("mechanics.newton_particle"), statement_id=STATEMENT_ID,
        context="inertial_cartesian_fixed_mass_SI", state="differentiable_position_velocity_acceleration",
        law="SecondLaw m q force := forall t i, m*q.acceleration t i=force t i",
        interpretation="SI_numeric_coordinates", domain="explicit_closed_time_interval")


def quantities(values,unit):
    return [dict(kind="Exact",value=x,unit=unit,epistemic_role="model_specification") for x in values]


def build_newton(mass="2",position=("0","1","-1"),velocity=("1","0","2"),force=("4","0","-2"),duration="3",boost=("1/2","-1","0")):
    conventions = newtonian_conventions(len(position))
    items={}
    def add(key,kind,p,refs=()):
        items[key]=Artifact.create(key,kind,DIALECT,p,[items[r].ref for r in refs]);return items[key]
    add("source","source",dict(text="A particle with fixed positive mass and specified constant net force in an inertial Cartesian frame.",
        source_kind="explicit_model_specification"))
    add("scenario","scenario",dict(source_refs=["source"],entities=[{"id":"particle","sort":"point_particle"}],
        parameter_slots={"mass":{"kind":"Unknown"},"initial_state":{"kind":"Unknown"},"external_force":{"kind":"Unknown"}}),["source"])
    add("context","model_context",dict(scenario_ref="scenario",source_refs=["source"],dimension=len(position),
        frame=conventions["frame"],unit_system=conventions["unit_system"],assumptions=["point_particle","fixed_positive_mass","constant_net_force"],
        mass=quantities([mass],"kg")[0],initial_position=quantities(position,"m"),initial_velocity=quantities(velocity,"m/s"),
        net_force=quantities(force,"N")),["scenario","source"])
    add("package","theory_package",package_payload())
    add("domain","domain",dict(context_ref="context",time={"lower":"0","upper":duration,"unit":"s"}),["context"])
    add("horizon","horizon",dict(context_ref="context",domain_ref="domain",package_ref="package",law_id="second_law",
        retained_state=["position","velocity","acceleration"],modeling_scope="fixed_mass_point_particle_inertial_frame"),["context","domain","package"])
    m=F(mass);qs=list(map(F,position));vs=list(map(F,velocity));fs=list(map(F,force))
    coeffs=[[str(q),str(v),str(f/(2*m))] for q,v,f in zip(qs,vs,fs)] if m else [["0"] for _ in qs]
    add("model","model_view",dict(context_ref="context",horizon_ref="horizon",package_ref="package",representation="constant_force_motion",
        position_coefficients=coeffs,galilean_origin=quantities(["0"]*len(qs),"m"),galilean_boost=quantities(boost,"m/s")),["context","horizon","package"])
    add("claim","claim",dict(context_ref="context",model_ref="model",package_ref="package",domain_ref="domain",theorem_id="constant_force_instance",
        checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),["context","model","package","domain"])
    add("acceptance","acceptance_spec",dict(context_ref="context",evidence_profile="formal_theorems",required_dimensions=sorted(PROFILES["formal_theorems"]),
        error_limits={},interval_rule="contained_disjoint_overlap",aggregation_rule="all_required_pass"),["context"])
    req=add("request","evaluation_request",dict(plugin_id=PLUGIN_ID,context_ref="context",model_ref="model",package_ref="package",claim_ref="claim",
        acceptance_ref="acceptance",observables=[]),["context","model","package","claim","acceptance"])
    return Bundle(tuple(items.values()),req.ref)


class NewtonParticleLink:
    def __init__(self,implementation_digest):
        self.capability=Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,),
            ("physical_model_construction","law_instance_check","initial_condition_check"),("explicit_newton_second_law","SI_coordinates"))

    def validate(self,bundle):
        req=bundle.resolve(bundle.request_ref);p=req.payload
        require_fields(p,("plugin_id","context_ref","model_ref","package_ref","claim_ref","acceptance_ref","observables"),("plugin_requirements",))
        if req.dialect!=DIALECT or p["plugin_id"]!=PLUGIN_ID or p["observables"]!=[]:
            raise ValidationError("unsupported_request","Expected exact Newton model construction")
        ctx=bundle.get(p["context_ref"],"model_context");c=ctx.payload
        require_fields(c,("scenario_ref","source_refs","dimension","frame","unit_system","assumptions","mass","initial_position","initial_velocity","net_force"))
        if type(c["dimension"])is not int or not 1<=c["dimension"]<=4 or c["frame"]!="inertial_cartesian" or c["unit_system"]!="SI" or c["assumptions"]!=["point_particle","fixed_positive_mass","constant_net_force"]:
            raise ValidationError("context_mismatch","Explicit inertial fixed-mass model required")
        scenario=bundle.get(c["scenario_ref"],"scenario")
        if type(scenario.payload.get("parameter_slots"))is not dict or type(scenario.payload.get("source_refs"))is not list:
            raise ValidationError("invalid_scenario","Preserve unknown values and sources independently")
        for key in c["source_refs"]:bundle.get(key,"source")
        mass=QuantityValue.from_dict(c["mass"]).require_exact("mass","kg")
        if mass<=0:raise ValidationError("invalid_mass","Fixed mass must be positive")
        n=c["dimension"]
        def vector(raw,unit):
            if type(raw)is not list or len(raw)!=n:raise ValidationError("vector_shape_mismatch","Every vector must match the frame dimension")
            return tuple(QuantityValue.from_dict(x).require_exact("component",unit)for x in raw)
        q0=vector(c["initial_position"],"m");v0=vector(c["initial_velocity"],"m/s");force=vector(c["net_force"],"N")
        pkg=bundle.get(p["package_ref"],"theory_package")
        if pkg.payload!=package_payload():raise ValidationError("package_mismatch","Newton law semantics differ")
        model=bundle.get(p["model_ref"],"model_view");mp=model.payload
        require_fields(mp,("context_ref","horizon_ref","package_ref","representation","position_coefficients","galilean_origin","galilean_boost"))
        if mp["context_ref"]!=ctx.id or mp["package_ref"]!=pkg.id or mp["representation"]!="constant_force_motion":
            raise ValidationError("model_mismatch","Model must instantiate the same context and package")
        coefficients=mp["position_coefficients"]
        if type(coefficients)is not list or len(coefficients)!=n or any(type(row)is not list or len(row)!=3 for row in coefficients):
            raise ValidationError("vector_shape_mismatch","Provide constant/linear/quadratic position coefficients")
        coefficients=tuple(tuple(rational(x)for x in row)for row in coefficients)
        if coefficients!=tuple((q,v,f/(2*mass))for q,v,f in zip(q0,v0,force)):
            raise ValidationError("trajectory_mismatch","Submitted trajectory differs from the law and initial state")
        origin=vector(mp["galilean_origin"],"m");boost=vector(mp["galilean_boost"],"m/s")
        horizon=bundle.get(mp["horizon_ref"],"horizon");h=horizon.payload
        require_fields(h,("context_ref","domain_ref","package_ref","law_id","retained_state","modeling_scope"))
        if h!=dict(context_ref=ctx.id,domain_ref=h["domain_ref"],package_ref=pkg.id,law_id="second_law",retained_state=["position","velocity","acceleration"],
                modeling_scope="fixed_mass_point_particle_inertial_frame"):
            raise ValidationError("horizon_mismatch","Physical law and retained state differ")
        domain=bundle.get(h["domain_ref"],"domain");d=domain.payload
        require_fields(d,("context_ref","time"));require_fields(d["time"],("lower","upper","unit"))
        if d["context_ref"]!=ctx.id or d["time"]["unit"]!="s" or rational(d["time"]["lower"])!=0 or rational(d["time"]["upper"])<0:
            raise ValidationError("invalid_domain","Declare a nonempty [0,T] time interval in seconds")
        claim=bundle.get(p["claim_ref"],"claim")
        if claim.payload!=dict(context_ref=ctx.id,model_ref=model.id,package_ref=pkg.id,domain_ref=domain.id,theorem_id="constant_force_instance",
                checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]):
            raise ValidationError("claim_mismatch","Newton claim binding differs")
        acceptance=validate_acceptance(bundle,p["acceptance_ref"],ctx.id,[],{})
        if acceptance.payload["evidence_profile"]!="formal_theorems":raise ValidationError("evidence_profile_mismatch","Exact model requires formal_theorems")
        if any(bundle.get(k).dialect!=DIALECT for k in bundle.closure(req.id)):raise ValidationError("dialect_mismatch","Exact Newton dialect required")
        return dict(context=ctx,model=model,domain=domain,horizon=horizon,package=pkg,claim=claim,n=n,mass=mass,q0=q0,v0=v0,force=force,
                    origin=origin,boost=boost,coefficients=coefficients,T=rational(d["time"]["upper"]))

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o=self.validate(bundle)
        _,checked,certs=check_claims(bundle,[o["claim"].id],checkers)
        return dict(dimensions={"model_consistency":CheckResult.passed(method="SI_inertial_model_and_initial_data"),
                "law_instantiation":checked,"derivation":checked},contracts=[],enclosures={},theorem_certificates=certs,
            evidence_closure=validate_evidence_closure(certs,[x["certificate_digest"]for x in certs]),
            textbook_model=dict(package_id="mechanics.newton_particle",model_ref=o["model"].ref.to_dict(),horizon_ref=o["horizon"].ref.to_dict(),
                domain_ref=o["domain"].ref.to_dict(),physical_law="explicit_predicate_instantiated_by_checked_motion",empirical_validation="not_requested"),
            obligation_plan=dict(claim_refs=[o["claim"].ref.to_dict()],rules=["positive_mass","kinematic_derivatives","second_law","initial_state","power_energy","galilean_invariance"]))


def newton_source(o,binding):
    from .lean_scalar import expression
    n=o["n"];m=literal(o["mass"])
    source=HEADER+"open PhysHorizon.Newton\n"
    for key in("q0","v0","force","origin","boost"):
        source+=f"def {key} : Vec {n} := {lean_vector(o[key])}\n"
    source+=f"def mass : ℝ := {m}\ndef motion : Motion {n} := constantForce mass q0 v0 force\n"
    source+="theorem positive : 0 < mass := by norm_num [mass]\ntheorem law : SecondLaw mass motion (fun _ => force) := constant_force_law mass positive q0 v0 force\n"
    source+="def potential (t : ℝ) : ℝ := -∑ i, force i*motion.position t i\n"
    source+="theorem conservative (t : ℝ) : HasDerivAt potential (-power motion (fun _ => force) t) t := by\n  have h := (HasDerivAt.sum (u := Finset.univ) (fun i _ => (motion.position_derivative t i).const_mul (force i))).neg\n  convert h using 1 <;> first | (funext s; simp [potential]) | rfl\n"
    expected=["0 < mass","SecondLaw mass motion (fun _ => force)","motion.position 0=q0 ∧ motion.velocity 0=v0"]
    proofs=["positive","law","constant_force_initial mass q0 v0 force"]
    # SI dimensions are part of the exact audited proposition as well as the
    # input checks. Numeric coordinates use one fixed SI frame without scaling.
    dim=lambda u: "!["+",".join(str(int(x))for x in unit_dimension(u))+"]"
    env=dim("1")
    for i,u in reversed(list(enumerate(("kg","m/s^2","m/s","m","s","N")))):
        env=f"if i={i} then {dim(u)} else ({env})"
    source+=f"def SI : Nat → PhysHorizon.Typed.Dimension := fun i => {env}\n"
    for name,term,unit in (("forceDimension",".mul (.var 0) (.var 1)","N"),
            ("momentumDimension",".mul (.var 0) (.var 2)","kg*m/s"),
            ("energyDimension",".mul (.var 0) (.mul (.var 2) (.var 2))","J"),
            ("workDimension",".mul (.var 5) (.var 3)","J"),
            ("kinematicDimension",".mul (.var 2) (.var 4)","m")):
        statement=f"PhysHorizon.Typed.HasType SI ({term}) {dim(unit)}"
        source+=f"theorem {name} : {statement} := PhysHorizon.Typed.infer_sound SI _ _ (by decide)\n"
        expected.append(statement);proofs.append(name)
    for i,p in enumerate(o["coefficients"]):
        expected.append(f"∀ t : ℝ, motion.position t {i} = {expression(p,'t')}")
        proofs.append("by intro t; norm_num [motion,constantForce,mass,q0,v0,force] <;> ring")
    expected += ["∀ t i, HasDerivAt (fun s => momentum mass motion s i) (force i) t",
        "∀ t, HasDerivAt (kinetic mass motion) (power motion (fun _ => force) t) t",
        f"∀ t ∈ Set.Icc (0 : ℝ) {literal(o['T'])}, kinetic mass motion t+potential t=kinetic mass motion 0+potential 0",
        "SecondLaw mass (galilean motion origin boost) (fun _ => force)"]
    proofs += ["momentum_derivative mass motion (fun _ => force) law","kinetic_derivative mass motion (fun _ => force) law",
        f"energy_conservation mass motion (fun _ => force) law potential {literal(o['T'])} (fun t _ => conservative t)",
        "(galilean_invariance mass motion (fun _ => force) origin boost).mpr law"]
    source+="def sharedProblem : PhysHorizon.MechanicalModels.Particle "+str(n)+" := ⟨mass,positive,Set.univ,fun _ _ => force⟩\ndef sharedContext := PhysHorizon.MechanicalModels.initialContext q0 v0\n"
    expected.append("(sharedProblem.model sharedContext).realizes motion")
    proofs.append("⟨trivial,constant_force_initial mass q0 v0 force,trivial,fun t _ i => law t i⟩")
    return audit(source," ∧ ".join("("+x+")"for x in expected),"⟨"+",".join(proofs)+"⟩",binding)


class LeanNewtonChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest({"source":_file_digest(__file__),"environment":self.backend.status()}),
            (DIALECT,),("formal_proof",),("lean_kernel","explicit_physical_law_semantics"))

    def check(self,claim,bundle,premise_results):
        o=NewtonParticleLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected Newton model claim")
        return self.backend.check_source(newton_source(o,claim.digest),claim.digest)
