"""Exact finite instances of admitted textbook theories, through one protocol.

The builder supplies examples. Validation requires every physical parameter,
context and analytical model relation. Lean constructs real differentiable
motions, checks the laws, and proves the requested conserved observables.
"""
from fractions import Fraction as F

from .acceptance import PROFILES, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import validate_evidence_closure
from .errors import ValidationError
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .newton import quantities
from .plugins import Capability, check_claims
from .quantities import QuantityValue
from .theory_catalog import package_payload as catalogue

DIALECT = "physhorizon.textbook_models/0.1"
PLUGIN_ID = "mechanics.textbook_models"
CHECKER_ID = "lean4.textbook_models"
STATEMENT_ID = "exact_textbook_law_and_observables.v1"
I = "PhysHorizon.MechanicsInstances"
O = "PhysHorizon.Oscillations"
R = "PhysHorizon.RigidDynamics"
K = "PhysHorizon.Orbits"
J = "PhysHorizon.HamiltonJacobi"
C = "PhysHorizon.Canonical"
L = "PhysHorizon.Lagrangian"

MODELS = {
    "coupled_pair": dict(
        parameters={"mass":"kg", "stiffness":"N/m", "coupling":"N/m",
                    "omega_symmetric":"s^-1", "omega_antisymmetric":"s^-1",
                    "cos_symmetric":"m", "sin_symmetric":"m",
                    "cos_antisymmetric":"m", "sin_antisymmetric":"m"},
        laws=["M*q_ddot+K*q=0", "K=[[k+c,-c],[-c,k+c]]", "m*w1^2=k", "m*w2^2=k+2*c"],
        representation="symmetric_antisymmetric_sin_cos", catalog="mechanics.coupled_oscillations"),
    "symmetric_top": dict(
        parameters={"equatorial_inertia":"kg*m^2", "axial_inertia":"kg*m^2",
                    "precession_rate":"s^-1", "transverse_spin":"s^-1", "axial_spin":"s^-1"},
        laws=["I=diag(a,a,c)", "I*omega_dot+omega_cross_Iomega=0", "a*rate=(c-a)*axial"],
        representation="body_spin_cos_sin_constant", catalog="mechanics.rigid_dynamics"),
    "circular_kepler": dict(
        parameters={"radius":"m", "angular_frequency":"s^-1", "gravitational_parameter":"m^3/s^2"},
        laws=["q_ddot=-mu*q/abs(q)^3", "mu=R^3*w^2"],
        representation="q=(R*cos(w*t),R*sin(w*t),0)", catalog="mechanics.kepler"),
    "free_hamilton_jacobi": dict(
        parameters={"mass":"kg", "momentum":"kg*m/s", "initial_position":"m"},
        laws=["H=p^2/(2*m)", "S=P*q-P^2*t/(2*m)", "S_t+H(q,S_q)=0", "q_dot=P/m"],
        representation="principal_and_affine_characteristic", catalog="mechanics.hamilton_jacobi"),
    "noether_oscillator": dict(
        parameters={"mass":"kg", "stiffness":"N/m", "angular_frequency":"s^-1",
                    "cos_amplitude":"m", "sin_amplitude":"m"},
        laws=["L=m*v^2/2-k*q^2/2", "m*w^2=k", "time_generator=1", "space_generator=0", "gauge=0"],
        representation="natural_jet_and_harmonic_motion", catalog="mechanics.lagrangian"),
}


def package_payload(model_id):
    if type(model_id) is not str or model_id not in MODELS:
        raise ValidationError("unsupported_textbook_model", "Select an installed exact textbook model")
    spec = MODELS[model_id]
    return dict(package_id=PLUGIN_ID, version="0.1.0", model_id=model_id, statement_id=STATEMENT_ID,
                theory_package=catalogue(spec["catalog"]), laws=spec["laws"],
                representation=spec["representation"], interpretation="SI_numeric_coordinates")


def build_textbook_model(model_id, parameters, duration="3"):
    """Require a complete caller-supplied exact parameter dictionary."""
    package = package_payload(model_id)
    spec = MODELS[model_id]
    if type(parameters) is not dict or set(parameters) != set(spec["parameters"]):
        raise ValidationError("missing_parameter", "Supply exactly the installed model's parameter fields")
    items = {}
    def add(key, kind, payload, refs=()):
        items[key] = Artifact.create(key, kind, DIALECT, payload, [items[r].ref for r in refs])
        return items[key]
    add("source", "source", dict(source_kind="explicit_model_specification", model_id=model_id))
    add("scenario", "scenario", dict(source_refs=["source"], entities=[dict(id="system", sort="physical_system")],
        parameter_slots={key:dict(kind="Unknown") for key in spec["parameters"]}), ["source"])
    add("context", "model_context", dict(scenario_ref="scenario", source_refs=["source"], model_id=model_id,
        unit_system="SI", reference_structure="inertial_euclidean_time",
        parameters={key:quantities([parameters[key]], unit)[0] for key,unit in spec["parameters"].items()}), ["scenario","source"])
    add("package", "theory_package", package)
    add("domain", "domain", dict(context_ref="context", time=dict(lower="0", upper=duration, unit="s")), ["context"])
    add("horizon", "horizon", dict(context_ref="context", domain_ref="domain", package_ref="package",
        model_id=model_id, laws=spec["laws"], scope="exact_specified_model"), ["context","domain","package"])
    add("model", "model_view", dict(context_ref="context", horizon_ref="horizon", package_ref="package",
        representation=spec["representation"], parameters_ref="context", time_origin="0"), ["context","horizon","package"])
    add("claim", "claim", dict(context_ref="context", model_ref="model", domain_ref="domain", package_ref="package",
        theorem_id="exact_model_instance", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[]), ["context","model","domain","package"])
    add("acceptance", "acceptance_spec", dict(context_ref="context", evidence_profile="formal_theorems",
        required_dimensions=sorted(PROFILES["formal_theorems"]), error_limits={},
        interval_rule="contained_disjoint_overlap", aggregation_rule="all_required_pass"), ["context"])
    req = add("request", "evaluation_request", dict(plugin_id=PLUGIN_ID, context_ref="context", model_ref="model", package_ref="package",
        claim_ref="claim", acceptance_ref="acceptance", observables=[]), ["context","model","package","claim","acceptance"])
    return Bundle(tuple(items.values()), req.ref)


class TextbookModelsLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,),
            ("physical_model_construction","law_instance_check","exact_conservation","exact_characteristic"),
            tuple(sorted(MODELS)))

    def validate(self,bundle):
        req=bundle.resolve(bundle.request_ref); p=req.payload
        require_fields(p,("plugin_id","context_ref","model_ref","package_ref","claim_ref","acceptance_ref","observables"),("plugin_requirements",))
        if req.dialect!=DIALECT or p["plugin_id"]!=PLUGIN_ID or p["observables"]!=[]:
            raise ValidationError("unsupported_request","Expected an exact textbook model request")
        ctx=bundle.get(p["context_ref"],"model_context"); c=ctx.payload
        require_fields(c,("scenario_ref","source_refs","model_id","unit_system","reference_structure","parameters"))
        model_id=c["model_id"]; installed=package_payload(model_id); spec=MODELS[model_id]
        if c["unit_system"]!="SI" or c["reference_structure"]!="inertial_euclidean_time":
            raise ValidationError("context_mismatch","Bind this model's SI reference structure")
        scene=bundle.get(c["scenario_ref"],"scenario"); s=scene.payload
        require_fields(s,("source_refs","entities","parameter_slots"))
        if s["entities"]!=[dict(id="system",sort="physical_system")] or type(s["parameter_slots"]) is not dict or set(s["parameter_slots"])!=set(spec["parameters"]):
            raise ValidationError("scenario_mismatch","Keep original system and independently sourced parameter slots")
        for raw in s["parameter_slots"].values(): QuantityValue.from_dict(raw)
        if type(c["source_refs"]) is not list or not c["source_refs"] or c["source_refs"]!=s["source_refs"]:
            raise ValidationError("invalid_source","Model and original scene must bind explicit source records")
        for ref in c["source_refs"]:bundle.get(ref,"source")
        raw=c["parameters"]
        if type(raw) is not dict or set(raw)!=set(spec["parameters"]):
            raise ValidationError("missing_parameter","All physical parameters must be explicit")
        values={k:QuantityValue.from_dict(raw[k]).require_exact(k,u) for k,u in spec["parameters"].items()}
        def positive(*keys):
            if any(values[key]<=0 for key in keys):
                raise ValidationError("invalid_parameter","Require positive "+", ".join(keys))
        v=values
        if model_id=="coupled_pair":
            positive("mass","stiffness","omega_symmetric","omega_antisymmetric")
            if v["coupling"]<0: raise ValidationError("invalid_parameter","This installed pair has nonnegative coupling")
            valid=(v["mass"]*v["omega_symmetric"]**2==v["stiffness"] and v["mass"]*v["omega_antisymmetric"]**2==v["stiffness"]+2*v["coupling"])
        elif model_id=="symmetric_top":
            positive("equatorial_inertia","axial_inertia")
            if v["axial_inertia"]>2*v["equatorial_inertia"]:
                raise ValidationError("invalid_inertia","Require the principal-inertia triangle inequality c<=2*a")
            valid=v["equatorial_inertia"]*v["precession_rate"]==(v["axial_inertia"]-v["equatorial_inertia"])*v["axial_spin"]
        elif model_id=="circular_kepler":
            positive("radius","gravitational_parameter")
            valid=v["gravitational_parameter"]==v["radius"]**3*v["angular_frequency"]**2
        elif model_id=="noether_oscillator":
            positive("mass","stiffness","angular_frequency")
            valid=v["mass"]*v["angular_frequency"]**2==v["stiffness"]
        else:
            positive("mass");valid=True
        if not valid:raise ValidationError("law_mismatch","Exact parameters do not satisfy the specified model relation")
        pkg=bundle.get(p["package_ref"],"theory_package")
        if pkg.payload!=installed:raise ValidationError("package_mismatch","Installed textbook theory differs")
        model=bundle.get(p["model_ref"],"model_view"); mp=model.payload
        require_fields(mp,("context_ref","horizon_ref","package_ref","representation","parameters_ref","time_origin"))
        if mp!=dict(context_ref=ctx.id,horizon_ref=mp["horizon_ref"],package_ref=pkg.id,representation=spec["representation"],parameters_ref=ctx.id,time_origin="0"):
            raise ValidationError("model_mismatch","Model expression, parameters or time origin differ")
        horizon=bundle.get(mp["horizon_ref"],"horizon"); h=horizon.payload
        require_fields(h,("context_ref","domain_ref","package_ref","model_id","laws","scope"))
        if h!=dict(context_ref=ctx.id,domain_ref=h["domain_ref"],package_ref=pkg.id,model_id=model_id,laws=spec["laws"],scope="exact_specified_model"):
            raise ValidationError("horizon_mismatch","Bind the exact physical law and effective context")
        domain=bundle.get(h["domain_ref"],"domain"); d=domain.payload
        require_fields(d,("context_ref","time"));require_fields(d["time"],("lower","upper","unit"))
        from .intervals import rational
        if d["context_ref"]!=ctx.id or d["time"]["unit"]!="s" or rational(d["time"]["lower"])!=0 or rational(d["time"]["upper"])<0:
            raise ValidationError("invalid_domain","Require a nonempty SI time interval [0,T]")
        claim=bundle.get(p["claim_ref"],"claim")
        if claim.payload!=dict(context_ref=ctx.id,model_ref=model.id,domain_ref=domain.id,package_ref=pkg.id,theorem_id="exact_model_instance",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]):
            raise ValidationError("claim_mismatch","Exact instance claim differs")
        acc=validate_acceptance(bundle,p["acceptance_ref"],ctx.id,[],{})
        if acc.payload["evidence_profile"]!="formal_theorems":raise ValidationError("evidence_profile_mismatch","Require actual proofs")
        if any(bundle.get(key).dialect!=DIALECT for key in bundle.closure(req.id)):
            raise ValidationError("dialect_mismatch","Exact textbook-model dialect required")
        return dict(model_id=model_id,parameters=values,T=rational(d["time"]["upper"]),context=ctx,model=model,horizon=horizon,domain=domain,claim=claim)

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o=self.validate(bundle); _,checked,certs=check_claims(bundle,[o["claim"].id],checkers)
        constants=observables(o)
        return dict(dimensions={"model_consistency":CheckResult.passed(method="exact_SI_context_and_parameter_relations"),
            "law_instantiation":checked,"derivation":checked},contracts=[],enclosures={},theorem_certificates=certs,
            evidence_closure=validate_evidence_closure(certs,[x["certificate_digest"]for x in certs]),
            textbook_model=dict(model_id=o["model_id"],model_ref=o["model"].ref.to_dict(),horizon_ref=o["horizon"].ref.to_dict(),domain_ref=o["domain"].ref.to_dict(),
                solution_semantics="exact_real_functions_with_derivative_witnesses",conserved_observables=constants,
                certificate_result=dict(execution_state=checked.execution_state,verdict=checked.verdict)),
            obligation_plan=dict(claim_refs=[o["claim"].ref.to_dict()],rules=["explicit_parameters_and_SI","actual_derivative_witnesses","specified_law","exact_observable_values"]))


def observables(o):
    v=o["parameters"]; key=o["model_id"]
    def val(x,u):return dict(value=str(x),unit=u)
    if key=="coupled_pair":
        x,y=v["cos_symmetric"]+v["cos_antisymmetric"],v["cos_symmetric"]-v["cos_antisymmetric"]
        vx=v["omega_symmetric"]*v["sin_symmetric"]+v["omega_antisymmetric"]*v["sin_antisymmetric"]
        vy=v["omega_symmetric"]*v["sin_symmetric"]-v["omega_antisymmetric"]*v["sin_antisymmetric"]
        return dict(energy=val(v["mass"]*(vx*vx+vy*vy)/2+v["stiffness"]*(x*x+y*y)/2+v["coupling"]*(x-y)**2/2,"J"))
    if key=="symmetric_top":
        a,c,u,z=(v[k]for k in("equatorial_inertia","axial_inertia","transverse_spin","axial_spin"))
        return dict(rotational_energy=val((a*u*u+c*z*z)/2,"J"),angular_momentum_squared=val(a*a*u*u+c*c*z*z,"kg^2*m^4/s^2"))
    if key=="circular_kepler":
        r,w=v["radius"],v["angular_frequency"]
        return dict(angular_momentum_per_mass_z=val(r*r*w,"m^2/s"),runge_lenz_x=val(F(0),"m^3/s^2"),runge_lenz_y=val(F(0),"m^3/s^2"),runge_lenz_z=val(F(0),"m^3/s^2"))
    if key=="noether_oscillator":
        e=v["stiffness"]*(v["cos_amplitude"]**2+v["sin_amplitude"]**2)/2
        return dict(energy=val(e,"J"),noether_time_charge=val(-e,"J"))
    return dict(momentum=val(v["momentum"],"kg*m/s"),hamiltonian=val(v["momentum"]**2/(2*v["mass"]),"J"))


def textbook_source(o,binding):
    """Only exact rationals enter Lean syntax; names and proof routes are fixed."""
    key=o["model_id"]; v=o["parameters"]; T=literal(o["T"])
    source=HEADER+"open Matrix PhysHorizon.Newton PhysHorizon.Frames\n"
    names={"coupled_pair":["mass","spring","coupling","w1","w2","A1","B1","A2","B2"],
        "symmetric_top":["equatorial","axial","rate","amplitude","axialSpin"],
        "circular_kepler":["radius","omega","mu"],
        "free_hamilton_jacobi":["mass","momentumValue","origin"],
        "noether_oscillator":["mass","spring","omega","A","B"]}[key]
    for name,field in zip(names,MODELS[key]["parameters"]):source+=f"def {name} : ℝ := {literal(v[field])}\n"
    constants=observables(o); expected=[]; proofs=[]
    definitions=",".join(names)
    if key=="coupled_pair":
        source+=f"def motion := {I}.pairMotion w1 w2 A1 B1 A2 B2\ndef M := {I}.massPair mass mass\ndef K := {I}.stiffnessPair spring coupling\n"
        source+="theorem relation1 : mass*w1^2=spring := by norm_num ["+definitions+"]\ntheorem relation2 : mass*w2^2=spring+2*coupling := by norm_num ["+definitions+"]\n"
        source+=f"theorem law : {O}.Law M K motion := {I}.pair_dynamics mass spring coupling w1 w2 A1 B1 A2 B2 relation1 relation2\n"
        expected=[f"{O}.Law M K motion",f"∀ t ∈ Set.Icc (0 : ℝ) {T}, {O}.energy M K motion t={literal(constants['energy']['value'])}"]
        proofs=["law",f"by intro t ht; rw [{O}.energy_conservation M K (by ext i j; fin_cases i <;> fin_cases j <;> norm_num [M,{I}.massPair,Matrix.diagonal]) (by ext i j; fin_cases i <;> fin_cases j <;> norm_num [K,{I}.stiffnessPair]) motion law 0 {T} t ht]; norm_num [{O}.energy,{O}.quadratic,motion,{I}.pairMotion,{O}.superposition,{O}.mode,M,K,{I}.massPair,{I}.stiffnessPair,dotProduct,mulVec,Fin.sum_univ_succ,{definitions}]"]
    elif key=="symmetric_top":
        source+=f"def motion := {I}.symmetricSpin equatorial axial rate amplitude axialSpin\ndef inertia : PhysHorizon.Frames.Mat 3 := Matrix.diagonal ![equatorial,equatorial,axial]\ntheorem relation : equatorial*rate=(axial-equatorial)*axialSpin := by norm_num [{definitions}]\n"
        source+=f"theorem law : {R}.EulerLaw inertia motion (fun _ => 0) := {I}.symmetric_top equatorial axial rate amplitude axialSpin relation\n"
        expected=[f"{R}.EulerLaw inertia motion (fun _ => 0)",f"∀ t ∈ Set.Icc (0 : ℝ) {T}, {R}.rotationalEnergy inertia motion t={literal(constants['rotational_energy']['value'])}",f"∀ t ∈ Set.Icc (0 : ℝ) {T}, squared ({R}.angularMomentum inertia motion t)={literal(constants['angular_momentum_squared']['value'])}"]
        simp=f"motion,inertia,{I}.symmetricSpin,{R}.rotationalEnergy,{R}.angularMomentum,squared,dotProduct,mulVec,Fin.sum_univ_succ,{definitions}"
        proofs=["law",f"by intro t ht; rw [{R}.free_energy inertia (by ext i j; fin_cases i <;> fin_cases j <;> simp [inertia,Matrix.diagonal]) motion law 0 {T} t ht]; norm_num [{simp}]",f"by intro t ht; rw [{R}.free_momentum_norm inertia motion law 0 {T} t ht]; norm_num [{simp}]"]
    elif key=="circular_kepler":
        source+=f"def motion := {I}.circular radius omega\ntheorem radiusPos : 0<radius := by norm_num [radius]\ntheorem relation : mu=radius^3*omega^2 := by norm_num [{definitions}]\n"
        source+=f"theorem law : {K}.KeplerOn mu motion Set.univ := {I}.circular_kepler radius omega mu radiusPos relation\ntheorem radiusInitial : {K}.radius (motion.position 0)=radius := by\n  rw [{K}.radius, show motion={I}.circular radius omega from rfl, {I}.circular_radius, Real.sqrt_sq (le_of_lt radiusPos)]\n"
        expected=[f"{K}.KeplerOn mu motion Set.univ",f"∀ t ∈ Set.Icc (0 : ℝ) {T}, {K}.hvec motion t=(![0,0,{literal(constants['angular_momentum_per_mass_z']['value'])}]:Vec 3)",f"∀ t ∈ Set.Icc (0 : ℝ) {T}, {K}.lrl mu motion t=(0:Vec 3)"]
        simp=f"motion,{I}.circular,PhysHorizon.Mechanics.harmonic,{K}.hvec,{K}.lrl,{K}.radius,PhysHorizon.Bodies.cross,squared,dotProduct,Fin.sum_univ_succ,{definitions}"
        proofs=["law",f"by intro t ht; rw [{K}.angular_conservation mu motion 0 {T} (fun t _ => law t (Set.mem_univ t)) t ht]; ext i; fin_cases i <;> norm_num [{simp}]",f"by intro t ht; rw [{K}.lrl_conservation mu motion 0 {T} (fun t _ => law t (Set.mem_univ t)) t ht]; unfold {K}.lrl; rw [radiusInitial]; ext i; fin_cases i <;> norm_num [{simp}]"]
    elif key=="free_hamilton_jacobi":
        source+=f"def H := {I}.freeHamiltonian mass\ndef S := {I}.freePrincipal mass momentumValue\ndef path := PhysHorizon.Newton.constantForce mass (fun _ : Fin 1 => origin) (fun _ : Fin 1 => momentumValue/mass) (fun _ => 0)\n"
        # A genuine moving characteristic, not just a PDE with a named solution.
        expected=[f"{J}.HJ H S",f"{C}.HamiltonOn H ({J}.lift S path) Set.univ",f"∀ t : ℝ, (path.position t 0)=origin+momentumValue/mass*t",f"∀ t : ℝ, H.value (({J}.lift S path).point t)={literal(constants['hamiltonian']['value'])}"]
        proofs=[f"{I}.free_hj mass momentumValue",f"{J}.characteristic_hamilton H S ({I}.free_hj mass momentumValue) path Set.univ (by intro t ht; ext i; fin_cases i; simp [path,PhysHorizon.Newton.constantForce,H,S,{I}.freeHamiltonian,{I}.freePrincipal])",f"by intro t; simp [path,PhysHorizon.Newton.constantForce] <;> ring",f"by intro t; norm_num [H,S,{I}.freeHamiltonian,{I}.freePrincipal,{J}.lift,{definitions}]"]
    else:
        source+=f"def lagrangian := {I}.naturalJet1 mass spring\ndef motion := PhysHorizon.Mechanics.harmonic omega (fun _ : Fin 1 => A) (fun _ : Fin 1 => B)\n"
        source+=f"theorem relation : spring=mass*omega^2 := by norm_num [{definitions}]\ntheorem law : {L}.EulerLagrangeOn lagrangian motion Set.univ := by\n  change {L}.EulerLagrangeOn ({I}.naturalJet1 mass spring) motion Set.univ\n  rw [{I}.natural_el]\n  intro t ht\n  exact PhysHorizon.Mechanics.harmonic_law mass spring omega (fun _ => A) (fun _ => B) relation t 0\n"
        source+=f"theorem symmetry : {L}.InfinitesimalSymmetryOn lagrangian motion (fun _ => 0) (fun _ => 0) (fun _ => 1) (fun _ => 0) (fun _ => 0) Set.univ := {I}.natural_noether_time mass spring motion Set.univ\n"
        expected=[f"{L}.EulerLagrangeOn lagrangian motion Set.univ",f"∀ t ∈ Set.Icc (0 : ℝ) {T}, {L}.noetherCharge lagrangian motion (fun _ => 0) (fun _ => 1) (fun _ => 0) t={literal(constants['noether_time_charge']['value'])}"]
        proofs=["law",f"by intro t ht; rw [{L}.noether_conservation lagrangian motion (fun _ => 0) (fun _ => 0) (fun _ => 1) (fun _ => 0) (fun _ => 0) (fun _ => 0) 0 {T} (by intro t i; exact hasDerivAt_const t 0) (by intro t; exact hasDerivAt_const t 1) (by intro t; exact hasDerivAt_const t 0) (fun t _ => law t (Set.mem_univ t)) (fun t _ => symmetry t (Set.mem_univ t)) t ht]; norm_num [{L}.noetherCharge,{L}.energy,{L}.p,{L}.state,lagrangian,{I}.naturalJet1,motion,PhysHorizon.Mechanics.harmonic,{definitions}]"]
    if key=="coupled_pair":
        conditions="0<mass ∧ 0<spring ∧ 0≤coupling ∧ 0<w1 ∧ 0<w2 ∧ mass*w1^2=spring ∧ mass*w2^2=spring+2*coupling"
    elif key=="symmetric_top":
        conditions="0<equatorial ∧ 0<axial ∧ axial≤2*equatorial ∧ equatorial*rate=(axial-equatorial)*axialSpin"
    elif key=="circular_kepler":
        conditions="0<radius ∧ 0<mu ∧ mu=radius^3*omega^2"
    elif key=="noether_oscillator":
        conditions="0<mass ∧ 0<spring ∧ 0<omega ∧ spring=mass*omega^2"
        expected.append(f"∀ t ∈ Set.Icc (0 : ℝ) {T}, {L}.energy lagrangian motion t={literal(constants['energy']['value'])}")
        proofs.append(f"by intro t ht; rw [{L}.autonomous_energy lagrangian motion 0 {T} (fun t _ => law t (Set.mem_univ t)) (by intro t ht; rfl) t ht]; norm_num [{L}.energy,{L}.p,{L}.state,lagrangian,{I}.naturalJet1,motion,PhysHorizon.Mechanics.harmonic,{definitions}]")
    else:
        conditions="0<mass"
        expected.append(f"∀ t : ℝ, S.scalar.grad (t,path.position t) 0=momentumValue")
        proofs.append("by intro t; rfl")
    expected.extend([conditions,f"(0 : ℝ)≤{T}"])
    proofs.extend([f"by norm_num [{definitions}]","by norm_num"])
    # Unit inference and real semantics are audited in the same proposition.
    from .quantities import unit_dimension
    def dim(unit): return "!["+",".join(str(int(x))for x in unit_dimension(unit))+"]"
    unit_env=dim("1")
    for index,unit in reversed(list(enumerate(MODELS[key]["parameters"].values()))):
        unit_env=f"if i={index} then {dim(unit)} else ({unit_env})"
    source+=f"def SI : Nat → PhysHorizon.Typed.Dimension := fun i => {unit_env}\n"
    # (term, desired unit) are fixed installed expressions, never input code.
    expressions={
        "coupled_pair":[(".mul (.var 0) (.mul (.var 3) (.var 3))","N/m"),(".mul (.var 1) (.var 5)","N")],
        "symmetric_top":[(".mul (.var 0) (.mul (.var 2) (.var 4))","N*m"),(".mul (.var 1) (.mul (.var 4) (.var 4))","J")],
        "circular_kepler":[(".mul (.var 0) (.mul (.var 0) (.mul (.var 0) (.mul (.var 1) (.var 1))))","m^3/s^2")],
        "free_hamilton_jacobi":[(".mul (.var 1) (.var 2)","J*s"),(".mul (.var 1) (.var 1)","kg^2*m^2/s^2")],
        "noether_oscillator":[(".mul (.var 0) (.mul (.var 2) (.var 2))","N/m"),(".mul (.var 1) (.mul (.var 3) (.var 3))","J")],
    }[key]
    for term,unit in expressions:
        expected.append(f"PhysHorizon.Typed.HasType SI ({term}) {dim(unit)}")
        proofs.append("PhysHorizon.Typed.infer_sound SI _ _ (by decide)")
    return audit(source," ∧ ".join("("+x+")"for x in expected),"⟨"+",".join(proofs)+"⟩",binding)


class LeanTextbookModelsChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest({"source":_file_digest(__file__),"environment":self.backend.status()}),
            (DIALECT,),("formal_proof",),("lean_kernel","exact_textbook_models"))

    def check(self,claim,bundle,premise_results):
        o=TextbookModelsLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected instance proof")
        return self.backend.check_source(textbook_source(o,claim.digest),claim.digest)
