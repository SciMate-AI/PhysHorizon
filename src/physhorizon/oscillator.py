"""Textbook isotropic oscillator: exact analytic views and checked laws.

No trigonometric floating-point evaluation enters the certificate. Physical
numbers are exact SI specifications; all-real sin/cos semantics belong to Lean.
"""
from fractions import Fraction as F

from .acceptance import PROFILES, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import validate_evidence_closure
from .errors import ValidationError
from .geometry import lean_vector
from .intervals import rational
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .newton import quantities
from .plugins import Capability, check_claims
from .quantities import QuantityValue, unit_dimension
from .theory_catalog import package_payload as catalog_package
from .profiles import newtonian_conventions

DIALECT = "physhorizon.harmonic_motion/0.1"
PLUGIN_ID = "mechanics.harmonic_motion"
CHECKER_ID = "lean4.harmonic_motion"
STATEMENT_ID = "harmonic_initial_value_conservation_views.v1"


def package_payload():
    return dict(package_id="mechanics.harmonic_motion", version="0.1.0", statement_id=STATEMENT_ID,
        harmonic_package=catalog_package("mechanics.harmonic_oscillator"),
        angular_package=catalog_package("mechanics.central_force"),
        analytical_package=catalog_package("mechanics.analytical_1d"),
        context="inertial_cartesian_isotropic_spring_SI", law="F_i=-k*q_i; k=m*omega^2",
        representation="A_i*cos(omega*t)+B_i*sin(omega*t)",
        analytical_scope="one_cartesian_degree_of_freedom", interpretation="SI_numeric_coordinates")


def build_oscillator(mass="2", stiffness="8", frequency="2", position=("1",), velocity=("0",), duration="3"):
    """A sample builder; the validator never supplies absent physical parameters."""
    conventions = newtonian_conventions(len(position))
    items = {}
    def add(key, kind, p, refs=()):
        items[key] = Artifact.create(key, kind, DIALECT, p, [items[r].ref for r in refs]); return items[key]
    add("source", "source", dict(source_kind="explicit_model_specification", text="A fixed-mass particle with isotropic Hooke restoring force about a fixed origin in an inertial SI frame."))
    add("scenario", "scenario", dict(source_refs=["source"], entities=[dict(id="particle", sort="point_particle")],
        parameter_slots={k:dict(kind="Unknown") for k in ("mass", "stiffness", "initial_state")}), ["source"])
    add("context", "model_context", dict(scenario_ref="scenario", source_refs=["source"], dimension=len(position),
        frame=conventions["frame"], unit_system=conventions["unit_system"], assumptions=["point_particle", "fixed_positive_mass", "isotropic_positive_hooke_stiffness", "fixed_force_center"],
        mass=quantities([mass],"kg")[0], stiffness=quantities([stiffness],"N/m")[0], frequency=quantities([frequency],"s^-1")[0],
        initial_position=quantities(position,"m"), initial_velocity=quantities(velocity,"m/s")), ["scenario","source"])
    add("package", "theory_package", package_payload())
    add("domain", "domain", dict(context_ref="context", time=dict(lower="0", upper=duration, unit="s")), ["context"])
    add("horizon", "horizon", dict(context_ref="context", domain_ref="domain", package_ref="package", law_id="isotropic_hooke_force",
        retained_state=["position","velocity","acceleration"], modeling_scope="fixed_origin_isotropic_spring"), ["context","domain","package"])
    omega = F(frequency)
    coeffs = [[q,str(F(v)/omega)] for q,v in zip(position,velocity)] if omega else [[q,"0"] for q in position]
    add("model", "model_view", dict(context_ref="context", horizon_ref="horizon", package_ref="package", representation="harmonic_trigonometric",
        position_coefficients=coeffs, coefficient_unit="m", phase="omega_times_SI_time", time_origin="0", frequency_ref="context",
        views=["newton","lagrange","hamilton"] if len(position)==1 else ["newton"]), ["context","horizon","package"])
    add("claim", "claim", dict(context_ref="context", model_ref="model", package_ref="package", domain_ref="domain",
        theorem_id="harmonic_instance", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[]), ["context","model","package","domain"])
    add("acceptance", "acceptance_spec", dict(context_ref="context", evidence_profile="formal_theorems", required_dimensions=sorted(PROFILES["formal_theorems"]),
        error_limits={}, interval_rule="contained_disjoint_overlap", aggregation_rule="all_required_pass"), ["context"])
    request = add("request", "evaluation_request", dict(plugin_id=PLUGIN_ID, context_ref="context", model_ref="model", package_ref="package",
        claim_ref="claim", acceptance_ref="acceptance", observables=[]), ["context","model","package","claim","acceptance"])
    return Bundle(tuple(items.values()), request.ref)


class HarmonicMotionLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,),
            ("physical_model_construction","law_instance_check","initial_condition_check","exact_model_views"),
            ("exact_trigonometric_semantics","explicit_hooke_law","natural_analytical_mechanics_1d"))

    def validate(self, bundle):
        req = bundle.resolve(bundle.request_ref); p = req.payload
        require_fields(p,("plugin_id","context_ref","model_ref","package_ref","claim_ref","acceptance_ref","observables"),("plugin_requirements",))
        if req.dialect!=DIALECT or p["plugin_id"]!=PLUGIN_ID or p["observables"]!=[]:
            raise ValidationError("unsupported_request","Expected an exact harmonic model request")
        ctx = bundle.get(p["context_ref"],"model_context"); c = ctx.payload
        require_fields(c,("scenario_ref","source_refs","dimension","frame","unit_system","assumptions","mass","stiffness","frequency","initial_position","initial_velocity"))
        n = c["dimension"]
        if type(n)is not int or not 1<=n<=4 or c["frame"]!="inertial_cartesian" or c["unit_system"]!="SI" or c["assumptions"]!=["point_particle","fixed_positive_mass","isotropic_positive_hooke_stiffness","fixed_force_center"]:
            raise ValidationError("context_mismatch","Specify this adapter's inertial isotropic spring context")
        scenario = bundle.get(c["scenario_ref"],"scenario")
        if type(scenario.payload.get("parameter_slots"))is not dict or type(scenario.payload.get("source_refs"))is not list:
            raise ValidationError("invalid_scenario","Preserve unknown slots and source references")
        if type(c["source_refs"])is not list or not c["source_refs"]:
            raise ValidationError("invalid_source","Model specifications need a source")
        for key in c["source_refs"]: bundle.get(key,"source")
        m = QuantityValue.from_dict(c["mass"]).require_exact("mass","kg")
        k = QuantityValue.from_dict(c["stiffness"]).require_exact("stiffness","N/m")
        omega = QuantityValue.from_dict(c["frequency"]).require_exact("angular_frequency","s^-1")
        if m<=0 or k<=0 or omega<=0:
            raise ValidationError("invalid_oscillator_parameters","Mass, stiffness and angular frequency must be positive")
        if k!=m*omega**2:
            raise ValidationError("frequency_law_mismatch","Require k=m*omega^2 for the supplied model")
        def vector(raw,unit):
            if type(raw)is not list or len(raw)!=n:
                raise ValidationError("vector_shape_mismatch","Initial vectors must match the coordinate dimension")
            return tuple(QuantityValue.from_dict(x).require_exact("component",unit)for x in raw)
        q0 = vector(c["initial_position"],"m"); v0 = vector(c["initial_velocity"],"m/s")
        pkg = bundle.get(p["package_ref"],"theory_package")
        if pkg.payload!=package_payload():raise ValidationError("package_mismatch","Spring and analytical semantics differ")
        model = bundle.get(p["model_ref"],"model_view"); mp = model.payload
        require_fields(mp,("context_ref","horizon_ref","package_ref","representation","position_coefficients","coefficient_unit","phase","time_origin","frequency_ref","views"))
        if (mp["context_ref"]!=ctx.id or mp["frequency_ref"]!=ctx.id or mp["package_ref"]!=pkg.id or mp["representation"]!="harmonic_trigonometric" or
                mp["coefficient_unit"]!="m" or mp["phase"]!="omega_times_SI_time" or mp["time_origin"]!="0" or
                mp["views"]!=(["newton","lagrange","hamilton"] if n==1 else ["newton"])):
            raise ValidationError("model_mismatch","Bind actual phase, time, frame, units and implemented model views")
        raw = mp["position_coefficients"]
        if type(raw)is not list or len(raw)!=n or any(type(row)is not list or len(row)!=2 for row in raw):
            raise ValidationError("vector_shape_mismatch","Supply cosine and sine coefficients for every component")
        coefficients = tuple(tuple(rational(x)for x in row)for row in raw)
        if coefficients!=tuple((q,v/omega)for q,v in zip(q0,v0)):
            raise ValidationError("trajectory_mismatch","Stored sinusoidal coefficients do not match both initial conditions")
        horizon = bundle.get(mp["horizon_ref"],"horizon"); h = horizon.payload
        require_fields(h,("context_ref","domain_ref","package_ref","law_id","retained_state","modeling_scope"))
        if h!=dict(context_ref=ctx.id, domain_ref=h["domain_ref"], package_ref=pkg.id, law_id="isotropic_hooke_force",
                retained_state=["position","velocity","acceleration"], modeling_scope="fixed_origin_isotropic_spring"):
            raise ValidationError("horizon_mismatch","Spring law, retained state or force center differs")
        domain = bundle.get(h["domain_ref"],"domain"); d = domain.payload
        require_fields(d,("context_ref","time"));require_fields(d["time"],("lower","upper","unit"))
        if d["context_ref"]!=ctx.id or d["time"]["unit"]!="s" or rational(d["time"]["lower"])!=0 or rational(d["time"]["upper"])<0:
            raise ValidationError("invalid_domain","Specify a nonempty time interval [0,T] in seconds")
        claim = bundle.get(p["claim_ref"],"claim")
        if claim.payload!=dict(context_ref=ctx.id,model_ref=model.id,package_ref=pkg.id,domain_ref=domain.id,
                theorem_id="harmonic_instance",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]):
            raise ValidationError("claim_mismatch","Harmonic theorem binding differs")
        acceptance = validate_acceptance(bundle,p["acceptance_ref"],ctx.id,[],{})
        if acceptance.payload["evidence_profile"]!="formal_theorems":
            raise ValidationError("evidence_profile_mismatch","Exact analytic models require proofs, with no numeric budget")
        if any(bundle.get(key).dialect!=DIALECT for key in bundle.closure(req.id)):
            raise ValidationError("dialect_mismatch","Exact harmonic-motion dialect required")
        return dict(context=ctx,model=model,package=pkg,horizon=horizon,domain=domain,claim=claim,n=n,mass=m,stiffness=k,
                    omega=omega,q0=q0,v0=v0,coefficients=coefficients,T=rational(d["time"]["upper"]))

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o = self.validate(bundle)
        _,checked,certs = check_claims(bundle,[o["claim"].id],checkers)
        energy = o["mass"]*sum((v*v for v in o["v0"]),F(0))/2+o["stiffness"]*sum((x*x for x in o["q0"]),F(0))/2
        return dict(dimensions={"model_consistency":CheckResult.passed(method="SI_harmonic_context_law_initial_data"),"law_instantiation":checked,"derivation":checked},
            contracts=[],enclosures={},theorem_certificates=certs,evidence_closure=validate_evidence_closure(certs,[x["certificate_digest"]for x in certs]),
            textbook_model=dict(package_id="mechanics.harmonic_motion",model_ref=o["model"].ref.to_dict(),horizon_ref=o["horizon"].ref.to_dict(),domain_ref=o["domain"].ref.to_dict(),
                views=o["model"].payload["views"],solution_semantics="exact_real_trigonometric_functions",initial_energy=dict(value=str(energy),unit="J"),
                angular_components=[[str(o["mass"]*(a*d-b*c))for b,d in zip(o["q0"],o["v0"])]for a,c in zip(o["q0"],o["v0"])],
                angular_unit="kg*m^2/s",certificate_result=dict(execution_state=checked.execution_state,verdict=checked.verdict)),
            obligation_plan=dict(claim_refs=[o["claim"].ref.to_dict()],rules=["frequency_stiffness_mass","exact_sin_cos_motion","hooke_law","both_initial_conditions","solution_uniqueness","energy_conservation","angular_conservation"]+(["lagrange_hamilton_partials","exact_view_equivalence"]if o["n"]==1 else [])))


def harmonic_source(o,binding):
    n = o["n"]
    source = HEADER+"open PhysHorizon.Newton PhysHorizon.Mechanics\n"
    for name,key in (("mass","mass"),("spring","stiffness"),("omega","omega")):
        source+=f"def {name} : ℝ := {literal(o[key])}\n"
    for name in ("q0","v0"):
        source+=f"def {name} : Vec {n} := {lean_vector(o[name])}\n"
    source+=f"def B : Vec {n} := {lean_vector(tuple(row[1]for row in o['coefficients']))}\n"
    source+=f"def A : Vec {n} := {lean_vector(tuple(row[0]for row in o['coefficients']))}\n"
    source+=f"def motion : Motion {n} := harmonic omega A B\ndef force (t : ℝ) (i : Fin {n}) : ℝ := -spring*motion.position t i\n"
    source+="theorem omegaNe : omega ≠ 0 := by norm_num [omega]\ntheorem massPos : 0 < mass := by norm_num [mass]\ntheorem springPos : 0 < spring := by norm_num [spring]\ntheorem frequencyLaw : spring=mass*omega^2 := by norm_num [spring,mass,omega]\n"
    source+="theorem initial : motion.position 0=q0 ∧ motion.velocity 0=v0 := by constructor <;> ext i <;> fin_cases i <;> norm_num [motion,harmonic,omega,A,B,q0,v0]\n"
    source+="theorem law : Hooke mass spring motion := harmonic_law mass spring omega A B frequencyLaw\ntheorem central : Central motion force := ⟨fun _ => -spring,fun _ _ => rfl⟩\n"
    energy = o["mass"]*sum((v*v for v in o["v0"]),F(0))/2+o["stiffness"]*sum((x*x for x in o["q0"]),F(0))/2
    expected=["0<mass ∧ 0<spring ∧ 0<omega ∧ spring=mass*omega^2","Hooke mass spring motion","motion.position 0=q0 ∧ motion.velocity 0=v0"]
    proofs=["⟨massPos,springPos,by norm_num [omega],frequencyLaw⟩","law","initial"]
    for i,row in enumerate(o["coefficients"]):
        expected.append(f"∀ t : ℝ, motion.position t {i}={literal(row[0])}*Real.cos (omega*t)+{literal(row[1])}*Real.sin (omega*t)")
        proofs.append("by intro t; norm_num [motion,harmonic,A,B]")
    T = literal(o["T"])
    expected+= [f"∀ t ∈ Set.Icc (0 : ℝ) {T}, kinetic mass motion t+springPotential spring motion t={literal(energy)}",
        f"∀ q : Motion {n}, Hooke mass spring q → q.position 0=q0 → q.velocity 0=v0 → ∀ t ∈ Set.Icc (0 : ℝ) {T}, q.position t=motion.position t ∧ q.velocity t=motion.velocity t",
        "∀ t i j, HasDerivAt (fun s => angular mass motion s i j) (torque motion force t i j) t",
        "∀ t i j, torque motion force t i j=0"]
    proofs+= [f"by intro t ht; rw [harmonic_energy mass spring motion law {T} t ht]; norm_num [kinetic,springPotential,initial.1,initial.2,mass,spring,q0,v0,Fin.sum_univ_succ]",
        f"by intro q hq hpos hvel; exact harmonic_unique mass spring massPos springPos q motion hq law (hpos.trans initial.1.symm) (hvel.trans initial.2.symm) {T}",
        "angular_derivative mass motion force law","central_torque motion force central"]
    for i in range(n):
        for j in range(n):
            value = o["mass"]*(o["q0"][i]*o["v0"][j]-o["q0"][j]*o["v0"][i])
            expected.append(f"∀ t ∈ Set.Icc (0 : ℝ) {T}, angular mass motion t {i} {j}={literal(value)}")
            proofs.append(f"by intro t ht; rw [angular_conservation mass motion force law central {T} t ht {i} {j}]; norm_num [angular,momentum,initial.1,initial.2,mass,q0,v0]")
    # Exact SI expression types are audited alongside real-valued semantics.
    dim=lambda unit:"!["+",".join(str(int(x))for x in unit_dimension(unit))+"]"
    units=("kg","m","m/s","s^-1","N/m","s")
    env=dim("1")
    for i,u in reversed(list(enumerate(units))):env=f"if i={i} then {dim(u)} else ({env})"
    source+=f"def SI : Nat → PhysHorizon.Typed.Dimension := fun i => {env}\n"
    for name,term,unit in (("springForceType",".mul (.var 4) (.var 1)","N"),
            ("angularType",".mul (.var 1) (.mul (.var 0) (.var 2))","kg*m^2/s"),
            ("springEnergyType",".mul (.var 4) (.mul (.var 1) (.var 1))","J"),
            ("phaseType",".mul (.var 3) (.var 5)","1"),
            ("frequencyLawType",".mul (.var 0) (.mul (.var 3) (.var 3))","N/m")):
        statement=f"PhysHorizon.Typed.HasType SI ({term}) {dim(unit)}"
        expected.append(statement);proofs.append(f"PhysHorizon.Typed.infer_sound SI _ _ (by decide)")
    if n==1:
        source+="def U (x : ℝ) : ℝ := spring/2*x^2\ndef dU (x : ℝ) : ℝ := spring*x\ntheorem UDerivative (x : ℝ) : HasDerivAt U (dU x) x := by\n  convert ((hasDerivAt_id x).pow 2).const_mul (spring/2) using 1 <;> first | (funext z; rfl) | (simp [dU]; ring)\n"
        source+="theorem naturalLaw : SecondLaw mass motion (fun t _ => -dU (motion.position t 0)) := by\n  intro t i\n  fin_cases i\n  simpa [dU] using law t 0\n"
        expected+=["EulerLagrange mass motion dU","HamiltonEquations mass motion dU",
            "∀ x v : ℝ, HasDerivAt (fun z => lagrangian mass U x z) (mass*v) v ∧ HasDerivAt (fun z => lagrangian mass U z v) (-dU x) x",
            "∀ x p : ℝ, HasDerivAt (fun z => hamiltonian mass U z p) (dU x) x ∧ HasDerivAt (fun z => hamiltonian mass U x z) (p/mass) p",
            "∀ x v : ℝ, (mass*v)*v-lagrangian mass U x v=hamiltonian mass U x (mass*v)"]
        proofs+=["(newton_euler_lagrange mass motion dU).mp naturalLaw","(newton_hamilton mass massPos.ne' motion dU).mp naturalLaw",
            "lagrangian_partials mass U dU UDerivative","hamiltonian_partials mass massPos.ne' U dU UDerivative","legendre_energy mass massPos.ne' U"]
    source+="def sharedProblem : PhysHorizon.MechanicalModels.Particle "+str(n)+" := ⟨mass,massPos,Set.univ,fun q t i => -spring*q.position t i⟩\ndef sharedContext := PhysHorizon.MechanicalModels.initialContext q0 v0\n"
    expected.append("(sharedProblem.model sharedContext).realizes motion")
    proofs.append("⟨trivial,initial,trivial,fun t _ i => law t i⟩")
    return audit(source," ∧ ".join("("+x+")"for x in expected),"⟨"+",".join(proofs)+"⟩",binding)


class LeanHarmonicChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest({"source":_file_digest(__file__),"environment":self.backend.status()}),
            (DIALECT,),("formal_proof",),("lean_kernel","exact_trigonometric_solution","conservation_uniqueness","natural_analytical_views"))

    def check(self,claim,bundle,premise_results):
        o=HarmonicMotionLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected harmonic model theorem")
        return self.backend.check_source(harmonic_source(o,claim.digest),claim.digest)
