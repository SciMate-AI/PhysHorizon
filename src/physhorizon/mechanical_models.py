"""Small mechanics model definitions and an exact, explicitly requested compiler.

Profiles and definitions are immutable input objects. Candidate trajectories are
created only by request(); a definition can retain unknown or symbolic inputs.
The compiler certifies only the implemented force families, via shared Lean
model builders and existing solution theorems.
"""
from dataclasses import dataclass
from fractions import Fraction

from .acceptance import PROFILES, validate_acceptance
from .bodies import _lean_string
from .assessment import CheckResult
from .canonical import canonical_bytes, digest, loads, require_fields, require_text
from .composition import validate_evidence_closure
from .errors import MissingParameter, ValidationError
from .geometry import lean_vector
from .intervals import rational
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .plugins import Capability, check_claims
from .profiles import TheoryProfile
from .quantities import QuantityValue

DIALECT = "physhorizon.mechanical_model/0.1"
PLUGIN_ID = "mechanics.core_models"
CHECKER_ID = "lean4.mechanical_model"
STATEMENT_ID = "mechanical_model_realization_views_projection.v1"


def _quantity(value, unit):
    if value is None:
        return dict(kind="Unknown")
    if isinstance(value, Fraction):
        value = str(value)
    if type(value) is str:
        return dict(kind="Exact", value=str(rational(value)), unit=unit,
                    epistemic_role="model_specification")
    if type(value) is dict and value.get("kind") == "Symbolic":
        require_fields(value, ("kind", "name", "unit"))
        require_text(value["name"], "symbol.name")
        if value["unit"] != unit:
            raise ValidationError("unit_mismatch", "Symbol requires " + unit)
        return loads(canonical_bytes(value))
    parsed = QuantityValue.from_dict(value)
    if parsed.kind != "Unknown" and parsed.unit != unit:
        raise ValidationError("unit_mismatch", "Quantity requires " + unit)
    return loads(canonical_bytes(value))


def _vector(value, unit, n):
    if value is None or value == {"kind": "Unknown"}:
        return dict(kind="Unknown")
    if type(value) not in (tuple, list) or len(value) != n:
        raise ValidationError("vector_shape_mismatch", "Vector must match the profile dimension")
    return [_quantity(v, unit) for v in value]


def _exact(value, unit, path):
    if value.get("kind") == "Symbolic":
        raise MissingParameter(path)
    return QuantityValue.from_dict(value).require_exact(path, unit)


def _values(value, unit, n, path):
    if type(value) is not list:
        raise MissingParameter(path)
    return tuple(_exact(x, unit, path+"."+str(i)) for i,x in enumerate(value))


@dataclass(frozen=True)
class MechanicalScene:
    """Sourced entities and quantity slots; text is retained without parsing it."""
    _data: bytes

    @classmethod
    def create(cls, text, entity_ids=("body",), parameters=None):
        require_text(text, "source.text")
        if (type(entity_ids) not in (list,tuple) or not entity_ids
                or any(type(x) is not str or not x for x in entity_ids)
                or len(set(entity_ids)) != len(entity_ids)):
            raise ValidationError("invalid_entity", "Declare distinct physical entities")
        if parameters is None:
            parameters = {entity+"."+name:dict(kind="Unknown")
                          for entity in entity_ids for name in ("mass","position","velocity","force")}
        if type(parameters) is not dict:
            raise ValidationError("invalid_scenario", "Scenario parameters must be a sourced mapping")
        source = Artifact.create("source","source",DIALECT,
            dict(source_type="user_description",text=text))
        scene = Artifact.create("scenario","scenario",DIALECT,dict(source_refs=[source.id],
            entities=[dict(id=x,sort="physical_body") for x in entity_ids],assertions=[],
            parameter_slots=parameters),[source.ref])
        return cls.from_dict(dict(source=source.to_dict(),scenario=scene.to_dict()))

    @classmethod
    def from_dict(cls, value):
        require_fields(value,("source","scenario"))
        source=Artifact.from_dict(value["source"]); scene=Artifact.from_dict(value["scenario"])
        if (source.id!="source" or source.kind!="source" or source.dialect!=DIALECT or source.input_refs
                or scene.id!="scenario" or scene.kind!="scenario" or scene.dialect!=DIALECT
                or scene.input_refs!=(source.ref,)):
            raise ValidationError("invalid_scenario", "Scenario must pin its original source")
        require_fields(source.payload,("source_type","text"))
        if source.payload["source_type"]!="user_description":
            raise ValidationError("invalid_source", "Keep the source role explicit")
        require_text(source.payload["text"],"source.text")
        p=scene.payload
        require_fields(p,("source_refs","entities","assertions","parameter_slots"))
        if p["source_refs"]!=[source.id] or p["assertions"]!=[] or type(p["entities"])is not list or not p["entities"]:
            raise ValidationError("unsupported_scenario", "This compiler supports sourced entities and quantity slots")
        ids=[]
        for entity in p["entities"]:
            require_fields(entity,("id","sort"));require_text(entity["id"],"entity.id")
            if entity["sort"]!="physical_body" or entity["id"]in ids:
                raise ValidationError("invalid_entity", "Use distinct physical-body identities")
            ids.append(entity["id"])
        if type(p["parameter_slots"])is not dict:
            raise ValidationError("invalid_scenario", "Scenario slots must be a mapping")
        for key, slot in p["parameter_slots"].items():
            require_text(key,"slot.name")
            for q in slot if type(slot)is list else [slot]:
                QuantityValue.from_dict(q)
        return cls(canonical_bytes(value))

    def to_dict(self): return loads(self._data)

    @property
    def artifacts(self):
        p=self.to_dict()
        return (Artifact.from_dict(p["source"]),Artifact.from_dict(p["scenario"]))


def _consistent(sourced, chosen, path):
    """Conflicts are checked only for supported quantity facts, never NLP text."""
    if type(sourced)is list or type(chosen)is list:
        if sourced=={"kind":"Unknown"} or chosen=={"kind":"Unknown"}: return
        if type(sourced)is not list or type(chosen)is not list or len(sourced)!=len(chosen):
            raise ValidationError("scenario_conflict","Scenario/model vector shapes differ",path)
        for i,(s,c) in enumerate(zip(sourced,chosen)):_consistent(s,c,path+"."+str(i))
        return
    if sourced["kind"]=="Unknown" or chosen["kind"]in ("Unknown","Symbolic"):return
    a=QuantityValue.from_dict(sourced); b=QuantityValue.from_dict(chosen)
    if a.unit!=b.unit:
        raise ValidationError("scenario_conflict","Scenario and model use different units",path)
    def bounds(q):return (q.value,q.value) if q.kind=="Exact" else (q.value.lower,q.value.upper)
    alo,ahi=bounds(a);blo,bhi=bounds(b)
    if max(alo,blo)>min(ahi,bhi):
        raise ValidationError("scenario_conflict","Model contradicts a sourced quantity",path)


def _particle(profile, scene, entity_id, mass=None, position=None, velocity=None, law=None):
    n=profile.choices["dimension"];p=scene.artifacts[1].payload
    if entity_id not in [x["id"]for x in p["entities"]]:
        raise ValidationError("entity_mapping_mismatch","The modeled entity must exist in Scenario")
    values={};origins={}
    for name,value,unit,vector in (("mass",mass,"kg",False),("position",position,"m",True),("velocity",velocity,"m/s",True)):
        slot=p["parameter_slots"].get(entity_id+"."+name,{"kind":"Unknown"})
        selected=slot if value is None else value
        values[name]=_vector(selected,unit,n) if vector else _quantity(selected,unit)
        _consistent(slot,values[name],entity_id+"."+name)
        origins[name]="scenario" if value is None and slot!={"kind":"Unknown"} else "unresolved" if value is None else "model_specification"
    if values["mass"]["kind"]=="Exact" and rational(values["mass"]["value"])<=0:
        raise ValidationError("invalid_mass","Particle mass must be positive")
    if law is None:law=dict(kind="Unknown")
    if type(law)is not dict:raise ValidationError("unsupported_law","Declare a force family or Unknown")
    kind=law.get("kind")
    if kind=="Unknown":require_fields(law,("kind",));force=law
    elif kind=="constant":
        require_fields(law,("kind","force"))
        force=dict(kind=kind,force=_vector(law["force"],"N",n))
        _consistent(p["parameter_slots"].get(entity_id+".force",{"kind":"Unknown"}),force["force"],entity_id+".force")
    elif kind=="hooke":
        require_fields(law,("kind","stiffness"))
        force=dict(kind=kind,stiffness=_quantity(law["stiffness"],"N/m"))
        _consistent(p["parameter_slots"].get(entity_id+".stiffness",{"kind":"Unknown"}),force["stiffness"],entity_id+".stiffness")
        if force["stiffness"]["kind"]=="Exact" and rational(force["stiffness"]["value"])<=0:
            raise ValidationError("invalid_stiffness","This spring model requires positive stiffness")
    else:raise ValidationError("unsupported_law","Installed force families are constant and hooke")
    return dict(entity_id=entity_id,**values,law=force,binding_origins=origins)


@dataclass(frozen=True)
class MechanicalModel:
    _data: bytes

    @classmethod
    def particle(cls, profile, scene, entity_id, **parameters):
        if not isinstance(profile,TheoryProfile) or not isinstance(scene,MechanicalScene):
            raise ValidationError("model_input","Select a theory profile and a sourced scene")
        particle=_particle(profile,scene,entity_id,**parameters)
        return cls(canonical_bytes(dict(schema_version="0.1",profile=profile.to_dict(),scene=scene.to_dict(),
            representation="particle",particles=[particle])))

    @classmethod
    def particles(cls,profile,scene,particles):
        if not isinstance(profile,TheoryProfile) or not isinstance(scene,MechanicalScene):
            raise ValidationError("model_input","Select a theory profile and a sourced scene")
        if type(particles)not in (tuple,list) or not 1<=len(particles)<=16:
            raise ValidationError("invalid_particles","Declare 1..16 finite particles")
        result=[]
        for item in particles:
            require_fields(item,("entity_id",),("mass","position","velocity","law"))
            result.append(_particle(profile,scene,**item))
        if len({p["entity_id"]for p in result})!=len(result):
            raise ValidationError("entity_mapping_mismatch","Distinct particles require distinct source entities")
        return cls(canonical_bytes(dict(schema_version="0.1",profile=profile.to_dict(),scene=scene.to_dict(),
            representation="finite_particles",particles=result)))

    @classmethod
    def from_dict(cls,value):
        require_fields(value,("schema_version","profile","scene","representation","particles"))
        if value["schema_version"]!="0.1" or value["representation"]not in ("particle","finite_particles"):
            raise ValidationError("model_input","Unsupported model definition version or representation")
        profile=TheoryProfile.from_dict(value["profile"]);scene=MechanicalScene.from_dict(value["scene"])
        if type(value["particles"])is not list:raise ValidationError("model_input","Particles must be a list")
        rebuilt=[]
        for p in value["particles"]:
            require_fields(p,("entity_id","mass","position","velocity","law","binding_origins"))
            # Preserve whether bindings came from Scenario or explicit model choices.
            require_fields(p["binding_origins"],("mass","position","velocity"))
            kwargs={k:(None if p["binding_origins"][k]in ("scenario","unresolved") else p[k])
                    for k in ("mass","position","velocity")}
            q=_particle(profile,scene,p["entity_id"],law=p["law"],**kwargs)
            if q!=p:raise ValidationError("model_input","Model bindings or their origins differ")
            rebuilt.append(q)
        if not 1<=len(rebuilt)<=16 or (value["representation"]=="particle" and len(rebuilt)!=1) or len({p["entity_id"]for p in rebuilt})!=len(rebuilt):
            raise ValidationError("model_input","Invalid finite model membership")
        return cls(canonical_bytes(value))

    def to_dict(self): return loads(self._data)

    @property
    def digest(self): return digest(self.to_dict())

    @property
    def artifacts(self):
        p=self.to_dict();scene=MechanicalScene.from_dict(p["scene"]);source,scenario=scene.artifacts
        profile=Artifact.create("profile","theory_profile",DIALECT,p["profile"])
        context=Artifact.create("context","model_context",DIALECT,dict(scenario_ref=scenario.id,source_refs=[source.id],
            profile_ref=profile.id,choices=p["profile"]["choices"],particles=p["particles"]),[source.ref,scenario.ref,profile.ref])
        horizon=Artifact.create("horizon","horizon",DIALECT,dict(context_ref=context.id,law_domain="all_real_time",
            retained_state=["position","velocity"],modeling_scope=p["representation"],time_origin="0"),[context.ref])
        model=Artifact.create("model","model_view",DIALECT,dict(scenario_ref=scenario.id,context_ref=context.id,horizon_ref=horizon.id,
            representation=p["representation"],state_semantics="all_twice_differentiable_motions",candidate_required=False),[scenario.ref,context.ref,horizon.ref])
        return (source,scenario,profile,context,horizon,model)

    @property
    def missing_parameters(self):
        missing=[];p=self.to_dict();n=p["profile"]["choices"]["dimension"]
        for j,body in enumerate(p["particles"]):
            for key,unit in (("mass","kg"),("position","m"),("velocity","m/s")):
                try:
                    if key=="mass":_exact(body[key],unit,key)
                    else:_values(body[key],unit,n,key)
                except MissingParameter:missing.append(str(j)+"."+key)
            law=body["law"]
            if law["kind"]=="Unknown":missing.append(str(j)+".law")
            else:
                name,unit=("force","N")if law["kind"]=="constant"else("stiffness","N/m")
                try:
                    if name=="force":_values(law[name],unit,n,name)
                    else:_exact(law[name],unit,name)
                except MissingParameter:missing.append(str(j)+"."+name)
        return tuple(missing)

    def request(self, *, duration, candidate=None):
        """Create a separate analytic candidate and a request for actual checking."""
        if self.missing_parameters:raise MissingParameter(self.missing_parameters[0])
        p=self.to_dict();n=p["profile"]["choices"]["dimension"]
        if p["representation"]=="finite_particles" and any(b["law"]["kind"]!="constant"for b in p["particles"]):
            raise ValidationError("unsupported_closure","The finite-system compiler currently supports constant external forces")
        T=rational(duration)
        if T<0:raise ValidationError("invalid_domain","Observation duration must be nonnegative")
        if candidate is None:
            bodies=[]
            for b in p["particles"]:
                q0=_values(b["position"],"m",n,"position");v0=_values(b["velocity"],"m/s",n,"velocity");m=_exact(b["mass"],"kg","mass")
                common=dict(position=[str(x)for x in q0],velocity=[str(x)for x in v0])
                if b["law"]["kind"]=="constant":
                    force=_values(b["law"]["force"],"N",n,"force")
                    bodies.append(dict(kind="constant_acceleration",**common,acceleration=[str(f/m)for f in force]))
                else:bodies.append(dict(kind="harmonic",**common,frequency_squared=str(_exact(b["law"]["stiffness"],"N/m","stiffness")/m)))
            candidate=dict(bodies=bodies)
        require_fields(candidate,("bodies",))
        items={a.id:a for a in self.artifacts}
        def add(key,kind,payload,refs):
            items[key]=Artifact.create(key,kind,DIALECT,payload,[items[r].ref for r in refs]);return items[key]
        add("domain","domain",dict(context_ref="context",time=dict(lower="0",upper=str(T),unit="s")),["context"])
        add("candidate","candidate_solution",dict(model_ref="model",**candidate),["model"])
        add("claim","claim",dict(context_ref="context",model_ref="model",candidate_ref="candidate",domain_ref="domain",profile_ref="profile",
            checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),["context","model","candidate","domain","profile"])
        add("acceptance","acceptance_spec",dict(context_ref="context",evidence_profile="formal_theorems",required_dimensions=sorted(PROFILES["formal_theorems"]),
            error_limits={},interval_rule="contained_disjoint_overlap",aggregation_rule="all_required_pass"),["context"])
        request=add("request","evaluation_request",dict(plugin_id=PLUGIN_ID,context_ref="context",model_ref="model",candidate_ref="candidate",domain_ref="domain",
            profile_ref="profile",claim_ref="claim",acceptance_ref="acceptance",observables=[]),["context","model","candidate","domain","profile","claim","acceptance"])
        bundle=Bundle(tuple(items.values()),request.ref)
        CoreModelsLink("sha256:"+"0"*64).validate(bundle)
        return bundle

    def constrained(self, constraint):
        from .composed_mechanics import ComposedModel
        return ComposedModel.create(self,constraint=constraint)

    def observed_by(self, observer):
        from .composed_mechanics import ComposedModel
        return ComposedModel.create(self,observer=observer)


class CoreModelsLink:
    def __init__(self,implementation_digest):
        self.capability=Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,"physhorizon.mechanical_composition/0.1"),
            ("physical_model_construction","shared_model_semantics","exact_model_views","representation_bridge"),
            ("explicit_theory_profile","shared_mechanics_builders","lean_kernel"))

    def validate(self,bundle):
        if bundle.resolve(bundle.request_ref).dialect=="physhorizon.mechanical_composition/0.1":
            from .composed_mechanics import validate_composed
            return validate_composed(bundle)
        req=bundle.resolve(bundle.request_ref);p=req.payload
        require_fields(p,("plugin_id","context_ref","model_ref","candidate_ref","domain_ref","profile_ref","claim_ref","acceptance_ref","observables"))
        expected=dict(plugin_id=PLUGIN_ID,context_ref="context",model_ref="model",candidate_ref="candidate",domain_ref="domain",profile_ref="profile",claim_ref="claim",acceptance_ref="acceptance",observables=[])
        if req.id!="request" or p!=expected or any(a.dialect!=DIALECT for a in bundle.artifacts):
            raise ValidationError("unsupported_request","Use the installed core-model request")
        choices=bundle.get("context","model_context").payload
        require_fields(choices,("scenario_ref","source_refs","profile_ref","choices","particles"))
        raw=dict(schema_version="0.1",profile=bundle.get("profile","theory_profile").payload,
            scene=dict(source=bundle.get("source","source").to_dict(),scenario=bundle.get("scenario","scenario").to_dict()),
            particles=choices["particles"],representation=bundle.get("model","model_view").payload.get("representation"))
        model=MechanicalModel.from_dict(raw)
        if model.missing_parameters:raise MissingParameter(model.missing_parameters[0])
        for artifact in model.artifacts:
            if bundle.get(artifact.id).to_dict()!=artifact.to_dict():
                raise ValidationError("profile_expansion_mismatch","Model artifacts differ from their pinned profile and definition")
        if raw["representation"]=="finite_particles" and any(b["law"]["kind"]!="constant" for b in raw["particles"]):
            raise ValidationError("unsupported_closure","Finite-system force closure is not installed for this family")
        d=bundle.get("domain","domain").payload
        require_fields(d,("context_ref","time"));require_fields(d["time"],("lower","upper","unit"))
        if d["context_ref"]!="context" or d["time"]["lower"]!="0" or d["time"]["unit"]!="s" or rational(d["time"]["upper"])<0:
            raise ValidationError("invalid_domain","Declare an SI observation interval [0,T]")
        candidate=bundle.get("candidate","candidate_solution").payload
        require_fields(candidate,("model_ref","bodies"))
        if candidate["model_ref"]!="model" or type(candidate["bodies"])is not list or len(candidate["bodies"])!=len(raw["particles"]):
            raise ValidationError("candidate_shape","Candidate membership differs from the model")
        n=raw["profile"]["choices"]["dimension"]; bodies=[];candidates=[]
        for body,c in zip(raw["particles"],candidate["bodies"]):
            mass=_exact(body["mass"],"kg","mass");q0=_values(body["position"],"m",n,"position");v0=_values(body["velocity"],"m/s",n,"velocity")
            spring=body["law"]["kind"]=="hooke"
            require_fields(c,("kind","position","velocity","frequency_squared"if spring else"acceleration"))
            if c["kind"]!=("harmonic"if spring else"constant_acceleration"):
                raise ValidationError("candidate_shape","Candidate constructor must match the installed family")
            def cv(key):
                if type(c[key])is not list or len(c[key])!=n:raise ValidationError("vector_shape_mismatch","Candidate dimension differs")
                return tuple(rational(x)for x in c[key])
            witness=dict(position=cv("position"),velocity=cv("velocity"))
            if spring:
                witness["frequency_squared"]=rational(c["frequency_squared"])
                if witness["frequency_squared"]<=0:raise ValidationError("invalid_frequency","Harmonic candidate needs positive frequency squared")
                force=_exact(body["law"]["stiffness"],"N/m","stiffness")
            else:witness["acceleration"]=cv("acceleration");force=_values(body["law"]["force"],"N",n,"force")
            bodies.append(dict(mass=mass,position=q0,velocity=v0,law=body["law"]["kind"],force=force,entity_id=body["entity_id"]))
            candidates.append(witness)
        claim=bundle.get("claim","claim")
        if claim.payload!=dict(context_ref="context",model_ref="model",candidate_ref="candidate",domain_ref="domain",profile_ref="profile",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]):
            raise ValidationError("claim_mismatch","The claim must bind the definition, candidate and profile")
        policy=validate_acceptance(bundle,"acceptance","context",[],{})
        if policy.payload["evidence_profile"]!="formal_theorems":raise ValidationError("evidence_profile_mismatch","This adapter checks formal model claims")
        return dict(model=model,claim=claim,n=n,bodies=bodies,candidates=candidates,T=rational(d["time"]["upper"]),representation=raw["representation"])

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o=self.validate(bundle);_,result,certs=check_claims(bundle,[o["claim"].id],checkers)
        return dict(dimensions=dict(model_consistency=CheckResult.passed(method="pinned_profile_expansion_and_sourced_entity_binding"),law_instantiation=result,derivation=result),
            enclosures={},contracts=[],theorem_certificates=certs,evidence_closure=validate_evidence_closure(certs,[c["certificate_digest"]for c in certs]),
            mechanical_model=dict(definition_digest=o["model"].digest,profile_ref=bundle.get("profile").ref.to_dict(),representation=o["representation"],
                scenario_ref=bundle.get("scenario").ref.to_dict(),model_ref=bundle.get("model").ref.to_dict(),candidate_ref=bundle.get("candidate").ref.to_dict(),
                result=result.to_dict(),observation="position_velocity_trajectory",views=o.get("views",["newton","lagrange","hamilton"]if o["representation"]=="particle"else["particles","center_of_mass"])),
            obligation_plan=dict(claim_refs=[o["claim"].ref.to_dict()],rules=["profile_expansion","source_consistency","positive_masses","initial_conditions","model_realization","nonempty_behavior",
                *o.get("obligations",["representation_equivalence"if o["representation"]=="particle"else"center_force_closure"])]))


class LeanMechanicalModelChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest(dict(source=_file_digest(__file__),environment=self.backend.status())),
            (DIALECT,"physhorizon.mechanical_composition/0.1"),("formal_proof",),("lean_kernel","shared_model_builders"))

    def check(self,claim,bundle,premise_results):
        o=CoreModelsLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected core model claim")
        return self.backend.check_source(mechanical_source(o,claim.digest),claim.digest)


def mechanical_source(o,binding):
    """Strict numeric encoding only; bundle strings never become executable code."""
    if "composition" in o:
        from .composed_mechanics import composed_source
        return composed_source(o,binding)
    return _particle_source(o,binding) if o["representation"]=="particle"else _system_source(o,binding)


def _particle_source(o,binding):
    n=o["n"];b=o["bodies"][0];c=o["candidates"][0]
    source=HEADER+"open PhysHorizon.Newton PhysHorizon.MechanicalModels PhysHorizon.Modeling\n"
    source+=f"def mass : ℝ := {literal(b['mass'])}\ntheorem hm : 0<mass := by norm_num [mass]\n"
    for name,val in (("q0",b["position"]),("v0",b["velocity"]),("cq0",c["position"]),("cv0",c["velocity"])):
        source+=f"def {name} : Vec {n} := {lean_vector(val)}\n"
    if b["law"]=="constant":
        source+=f"def force : Vec {n} := {lean_vector(b['force'])}\ndef ca : Vec {n} := {lean_vector(c['acceleration'])}\n"
        source+="def U := uniformPotential force\ndef g := uniformGradient force\ntheorem gradient : PhysHorizon.Analytical.PotentialGradient U g := uniform_gradient force\n"
        source+=f"def witness : Motion {n} := constantForce 1 cq0 cv0 ca\n"
        prooflaw="by intro t ht i; fin_cases i <;> norm_num [problem,naturalParticle,Particle.law,witness,constantForce,mass,g,uniformGradient,force,ca]"
        unique=f"by intro q h t ht; exact constant_unique mass hm q witness (fun s i => by simpa [problem,naturalParticle,g,uniformGradient] using h.2.2.2 s (Set.mem_univ s) i) (fun s i => by simpa [problem,naturalParticle,g,uniformGradient] using law s (Set.mem_univ s) i) (h.2.1.1.trans initialWitness.1.symm) (h.2.1.2.trans initialWitness.2.symm) {literal(o['T'])} t ht"
    else:
        source+=f"def spring : ℝ := {literal(b['force'])}\ndef omega : ℝ := Real.sqrt {literal(c['frequency_squared'])}\n"
        source+="theorem hw : 0<omega := Real.sqrt_pos.mpr (by norm_num)\n"
        source+=f"def U : Vec {n} → ℝ := hookePotential spring\ndef g : Vec {n} → Vec {n} := hookeGradient spring\ntheorem gradient : PhysHorizon.Analytical.PotentialGradient U g := hooke_gradient spring\n"
        source+=f"def witness : Motion {n} := PhysHorizon.Mechanics.harmonic omega cq0 (fun i => cv0 i/omega)\n"
        prooflaw="by\n  have frequency : spring=mass*omega^2 := by rw [omega,Real.sq_sqrt (by norm_num)]; norm_num [spring,mass]\n  have h := PhysHorizon.Mechanics.harmonic_law mass spring omega cq0 (fun i => cv0 i/omega) frequency\n  intro t ht i\n  simpa [problem,naturalParticle,g,hookeGradient,witness] using h t i"
        unique=f"by intro q h t ht; exact PhysHorizon.Mechanics.harmonic_unique mass spring hm (by norm_num [spring]) q witness (fun s i => by simpa [problem,naturalParticle,g,hookeGradient] using h.2.2.2 s (Set.mem_univ s) i) (fun s i => by simpa [problem,naturalParticle,g,hookeGradient] using law s (Set.mem_univ s) i) (h.2.1.1.trans initialWitness.1.symm) (h.2.1.2.trans initialWitness.2.symm) {literal(o['T'])} t ht"
    source+="def problem := naturalParticle mass hm Set.univ g\ndef context := initialContext q0 v0\ndef model := problem.model context\n"
    if b["law"]=="constant":
        source+="theorem initialWitness : initial 0 q0 v0 witness := by constructor <;> ext i <;> fin_cases i <;> norm_num [initial,witness,constantForce,q0,v0,cq0,cv0]\n"
    else:
        source+="theorem initialWitness : initial 0 q0 v0 witness := by\n  have h := PhysHorizon.Mechanics.harmonic_initial omega hw.ne' cq0 cv0\n  have hp : cq0=q0 := by ext i; fin_cases i <;> norm_num [cq0,q0]\n  have hv : cv0=v0 := by ext i; fin_cases i <;> norm_num [cv0,v0]\n  simpa only [initial,witness,hp,hv] using h\n"
    source+="theorem law : problem.law witness := "+prooflaw+"\n"
    source+="theorem realized : model.realizes witness := ⟨trivial,initialWitness,trivial,law⟩\n"
    source+=f"def entity : PhysHorizon.Bodies.Entity := ⟨{_lean_string(b['entity_id'])}⟩\n"
    source+=f"def baseFrame : PhysHorizon.Frames.Frame {n} := PhysHorizon.Frames.cartesian (constantForce 1 0 0 0) 1 (by simp) (by simp)\ndef object := problem.asObject entity baseFrame witness\n"
    expected=["model.realizes witness","∃ q, model.realizes q",
        f"∀ q, model.realizes q → ∀ t ∈ Set.Icc (0 : ℝ) {literal(o['T'])}, q.position t=witness.position t ∧ q.velocity t=witness.velocity t",
        "∀ q, model.realizes q ↔ (lagrangeModel mass Set.univ U g gradient context).realizes q",
        "∀ q, model.realizes q ↔ (hamiltonModel mass Set.univ U g gradient context).realizes q",
        f"∀ q, model.realizes q → ∀ t ∈ Set.Icc (0 : ℝ) {literal(o['T'])}, kinetic mass q t+U (q.position t)=kinetic mass q 0+U (q.position 0)"]
    proofs=["realized","⟨witness,realized⟩",unique,
        "by intro q; exact ⟨(newtonToLagrange mass hm Set.univ U g gradient context).valid q,(lagrangeToNewton mass hm Set.univ U g gradient context).valid q⟩",
        "by intro q; exact ⟨(newtonToHamilton mass hm Set.univ U g gradient context).valid q,(hamiltonToNewton mass hm Set.univ U g gradient context).valid q⟩",
        f"by intro q h; exact PhysHorizon.Analytical.conservative_energy mass U g gradient q (fun t i => h.2.2.2 t (Set.mem_univ t) i) {literal(o['T'])}"]
    expected.append("object.entity=entity ∧ object.frame=baseFrame ∧ object.mass=mass ∧ object.motion=witness")
    proofs.append("⟨rfl,rfl,rfl,rfl⟩")
    expected.append("baseFrame.IsInertialOn Set.univ")
    proofs.append("PhysHorizon.Frames.cartesian_inertial _ _ _ _ _ (by intro t ht; ext i; simp [constantForce])")
    return audit(source," ∧ ".join("("+x+")"for x in expected),"⟨"+",".join(proofs)+"⟩",binding)


def _system_source(o,binding):
    n=o["n"];k=len(o["bodies"]);source=HEADER+"open PhysHorizon.Newton PhysHorizon.Bodies PhysHorizon.MechanicalModels PhysHorizon.Modeling\n"
    source+=f"def masses : Fin {k} → ℝ := {lean_vector([b['mass']for b in o['bodies']])}\n"
    for name,key,rows in (("q0","position",o["bodies"]),("v0","velocity",o["bodies"]),("force","force",o["bodies"]),("cq0","position",o["candidates"]),("cv0","velocity",o["candidates"]),("ca","acceleration",o["candidates"])):
        source+=f"def {name} : Fin {k} → Vec {n} := !["+",".join(lean_vector(b[key])for b in rows)+"]\n"
    source+=f"def material : MassDistribution {n} {k} := ⟨masses,(by intro j; fin_cases j <;> norm_num [masses]),∑ j, masses j,rfl,(by norm_num [masses,Fin.sum_univ_succ])⟩\n"
    source+="def system : ParticleSystem "+str(n)+" "+str(k)+" := ⟨material,Set.univ,fun _ j _ => force j⟩\n"
    source+="def coarseForce (_q : Motion "+str(n)+") (_t : ℝ) : Vec "+str(n)+" := fun i => ∑ j, force j i\n"
    source+="def context := initialContext (material.center q0) (material.center v0)\ndef micro (qs : Fin "+str(k)+" → Motion "+str(n)+") := ∀ j, initial 0 (q0 j) (v0 j) (qs j)\n"
    source+="def sourceModel := system.model ((context.pullback material.motion).restrict micro)\n"
    source+="def targetModel := (Particle.mk material.total material.total_positive Set.univ coarseForce).model context\n"
    source+="def bridge : Refinement sourceModel targetModel := centerRefinement system coarseForce context micro (by intros; rfl)\n"
    source+="def witness (j : Fin "+str(k)+") := constantForce 1 (cq0 j) (cv0 j) (ca j)\n"
    source+="theorem initialWitness : micro witness := by intro j; constructor <;> ext i <;> fin_cases j <;> fin_cases i <;> norm_num [initial,witness,constantForce,q0,v0,cq0,cv0]\n"
    source+="theorem law : system.law witness := by intro j t ht i; fin_cases j <;> fin_cases i <;> norm_num [system,ParticleSystem.law,material,masses,witness,constantForce,force,ca]\n"
    source+="theorem centerInitial : initial 0 (material.center q0) (material.center v0) (material.motion witness) := by\n  constructor <;> change material.center _ = _\n  · congr 1; funext j; exact (initialWitness j).1\n  · congr 1; funext j; exact (initialWitness j).2\n"
    source+="theorem realized : sourceModel.realizes witness := ⟨trivial,⟨centerInitial,initialWitness⟩,trivial,law⟩\n"
    expected=["sourceModel.realizes witness","∃ qs, sourceModel.realizes qs","targetModel.realizes (material.motion witness)",
        "sourceModel.behavior ⊆ targetModel.behavior",
        "∀ qs, sourceModel.realizes qs → ∀ t i, material.total*(material.motion qs).acceleration t i=∑ j, force j i"]
    proofs=["realized","⟨witness,realized⟩","bridge.valid witness realized","refinement_sound bridge",
        "by intro qs h t i; exact center_law_on system qs h.2.2.2 t (Set.mem_univ t) i"]
    return audit(source," ∧ ".join("("+x+")"for x in expected),"⟨"+",".join(proofs)+"⟩",binding)
