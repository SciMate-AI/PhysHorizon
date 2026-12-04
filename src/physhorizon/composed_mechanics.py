"""Composable mechanics specifications and checked analytic realizations.

Observer/constraint components describe models. Multipliers, trajectories and
poses occur only in separately pinned candidate artifacts. This finite compiler
reuses the general Lean model/refinement constructors; it is not an ODE solver.
"""
from dataclasses import dataclass
from fractions import Fraction

from .acceptance import PROFILES
from .bodies import center, _lean_string
from .canonical import canonical_bytes, digest, loads, require_fields
from .errors import MissingParameter, ValidationError
from .geometry import matmul, matvec, transpose, lean_matrix, lean_vector
from .intervals import rational
from .ir import Artifact, Bundle
from .lean_scalar import HEADER, audit, literal
from .mechanical_models import (MechanicalModel, MechanicalScene, _consistent,
    _particle_source, CHECKER_ID, PLUGIN_ID)
from .mechanics_components import (Observer, AffineConstraint, quantity, exact,
    qvector, values, inverse)
from .profiles import TheoryProfile

DIALECT = "physhorizon.mechanical_composition/0.1"
STATEMENT_ID = "composed_mechanics_realization_refinements.v1"


def _vec(value, n, path):
    if type(value) is not list or len(value) != n:
        raise ValidationError("vector_shape_mismatch", "Candidate dimension differs", path)
    return tuple(rational(x) for x in value)


@dataclass(frozen=True)
class RigidModel:
    _data: bytes

    @classmethod
    def create(cls, profile, scene, entity_id, *, masses=None, points=None,
               position=None, velocity=None, angular_velocity=None, force=None, torque=None):
        if not isinstance(profile, TheoryProfile) or not isinstance(scene, MechanicalScene):
            raise ValidationError("model_input", "Select a theory profile and sourced scene")
        if profile.choices["dimension"] != 3:
            raise ValidationError("rigid_dimension", "The rigid compiler uses three dimensions")
        slots=scene.artifacts[1].payload
        if entity_id not in [e["id"] for e in slots["entities"]]:
            raise ValidationError("entity_mapping_mismatch", "Rigid identity must exist in Scenario")
        material=dict(kind="Unknown")
        if masses is not None or points is not None:
            if (type(masses) not in (list,tuple) or type(points) not in (list,tuple)
                    or not 1 <= len(masses) <= 16 or len(masses) != len(points)):
                raise ValidationError("invalid_material", "Declare 1..16 material masses and reference points")
            material=dict(masses=[quantity(m,"kg") for m in masses],
                          points=[qvector(p,"m",3) for p in points])
            for m in material["masses"]:
                if m["kind"]=="Exact" and rational(m["value"])<=0:
                    raise ValidationError("invalid_material", "Each known material mass must be positive")
            try:
                ms=tuple(exact(m,"kg","mass") for m in material["masses"])
                ps=tuple(values(p,"m",3,"reference") for p in material["points"])
                if any(m<=0 for m in ms) or len(set(ps))!=len(ps):
                    raise ValidationError("invalid_material", "Positive masses and distinct reference points required")
                if center(ms,ps) != (0,0,0):
                    raise ValidationError("reference_not_centered", "Declare material coordinates about their mass center")
                _consistent(slots["parameter_slots"].get(entity_id+".mass",dict(kind="Unknown")),
                            quantity(sum(ms,Fraction(0)),"kg"),entity_id+".mass")
            except MissingParameter:
                # Unknown entries remain unresolved, never replaced with a zero.
                pass
        body=dict(entity_id=entity_id,material=material)
        origins={}
        for key,value,unit in (("position",position,"m"),("velocity",velocity,"m/s"),
                ("angular_velocity",angular_velocity,"s^-1"),("force",force,"N"),("torque",torque,"N*m")):
            slot=slots["parameter_slots"].get(entity_id+"."+key,dict(kind="Unknown"))
            body[key]=qvector(slot if value is None else value,unit,3)
            _consistent(slot,body[key],entity_id+"."+key)
            origins[key]="scenario" if value is None and slot!={"kind":"Unknown"} else "unresolved" if value is None else "model_specification"
        body["binding_origins"]=origins
        return cls(canonical_bytes(dict(schema_version="0.1",representation="rigid_body",
            profile=profile.to_dict(),scene=scene.to_dict(),body=body)))

    @classmethod
    def from_dict(cls, data):
        require_fields(data,("schema_version","representation","profile","scene","body"))
        if data["schema_version"]!="0.1" or data["representation"]!="rigid_body":
            raise ValidationError("model_input", "Unsupported rigid model version")
        b=data["body"]
        names=("position","velocity","angular_velocity","force","torque")
        require_fields(b,("entity_id","material","binding_origins",*names))
        require_fields(b["binding_origins"],names)
        kwargs={k:None if b["binding_origins"][k] in ("scenario","unresolved") else b[k] for k in names}
        material=b["material"]
        if material != {"kind":"Unknown"}:
            require_fields(material,("masses","points"));kwargs.update(material)
        result=cls.create(TheoryProfile.from_dict(data["profile"]),MechanicalScene.from_dict(data["scene"]),b["entity_id"],**kwargs)
        if result.to_dict()!=data:
            raise ValidationError("model_input", "Rigid definition or binding origins differ")
        return result

    def to_dict(self): return loads(self._data)
    @property
    def digest(self): return digest(self.to_dict())
    @property
    def artifacts(self): return ComposedModel.create(self).artifacts
    @property
    def missing_parameters(self):
        b=self.to_dict()["body"];missing=[]
        if b["material"]=={"kind":"Unknown"}: missing.append("material")
        else:
            for j,(m,p) in enumerate(zip(b["material"]["masses"],b["material"]["points"])):
                try: exact(m,"kg","mass");values(p,"m",3,"reference")
                except MissingParameter: missing.append("material."+str(j))
        for key,unit in (("position","m"),("velocity","m/s"),("angular_velocity","s^-1"),("force","N"),("torque","N*m")):
            try: values(b[key],unit,3,key)
            except MissingParameter: missing.append(key)
        return tuple(missing)
    def request(self, *, duration, candidate=None):
        return ComposedModel.create(self).request(duration=duration,candidate=candidate)
    def observed_by(self, observer): return ComposedModel.create(self,observer=observer)
    def constrained(self, constraint): return ComposedModel.create(self,constraint=constraint)


def definition_from_dict(data):
    if data.get("representation")=="composition": return ComposedModel.from_dict(data)
    if data.get("representation")=="rigid_body": return RigidModel.from_dict(data)
    return MechanicalModel.from_dict(data)


@dataclass(frozen=True)
class ComposedModel:
    _data: bytes

    @classmethod
    def create(cls, base, *, constraint=None, observer=None):
        if not isinstance(base,(MechanicalModel,RigidModel)):
            raise ValidationError("model_input", "Compose a particle or rigid specification")
        p=base.to_dict();n=p["profile"]["choices"]["dimension"]
        if isinstance(base,MechanicalModel) and p["representation"]!="particle":
            raise ValidationError("unsupported_composition", "Compose individual particles; finite-system projections retain their own interface")
        if constraint is not None:
            if not isinstance(constraint,AffineConstraint) or constraint.to_dict()["dimension"]!=n:
                raise ValidationError("constraint_dimension", "Constraint dimension must match its model")
            if isinstance(base,RigidModel):
                raise ValidationError("unsupported_rigid_constraint", "General rigid contact constraints require a pose-space law, not a particle-center constraint")
            if p["particles"][0]["law"]["kind"] not in ("constant","Unknown"):
                raise ValidationError("unsupported_constraint_force", "The affine candidate compiler currently accepts constant external force")
        if observer is not None and (not isinstance(observer,Observer) or observer.to_dict()["dimension"]!=n):
            raise ValidationError("observer_dimension", "Observer dimension must match its model")
        return cls(canonical_bytes(dict(schema_version="0.1",representation="composition",base=p,
            constraint=None if constraint is None else constraint.to_dict(),observer=None if observer is None else observer.to_dict())))

    @classmethod
    def from_dict(cls,data):
        require_fields(data,("schema_version","representation","base","constraint","observer"))
        if data["schema_version"]!="0.1" or data["representation"]!="composition":
            raise ValidationError("model_input", "Unsupported composition version")
        result=cls.create(definition_from_dict(data["base"]),
            constraint=None if data["constraint"] is None else AffineConstraint.from_dict(data["constraint"]),
            observer=None if data["observer"] is None else Observer.from_dict(data["observer"]))
        if result.to_dict()!=data: raise ValidationError("model_input", "Composition differs from its components")
        return result

    def to_dict(self): return loads(self._data)
    @property
    def digest(self): return digest(self.to_dict())
    def constrained(self,constraint):
        p=self.to_dict()
        if p["constraint"] is not None: raise ValidationError("duplicate_constraint", "Combine constraint rows explicitly")
        return self.create(definition_from_dict(p["base"]),constraint=constraint,
            observer=None if p["observer"] is None else Observer.from_dict(p["observer"]))
    def observed_by(self,observer):
        p=self.to_dict()
        if p["observer"] is not None: raise ValidationError("duplicate_observer", "Declare the observer relative to the base reference explicitly")
        return self.create(definition_from_dict(p["base"]),observer=observer,
            constraint=None if p["constraint"] is None else AffineConstraint.from_dict(p["constraint"]))

    @property
    def missing_parameters(self):
        p=self.to_dict();missing=list(definition_from_dict(p["base"]).missing_parameters)
        for key,kind in (("constraint",AffineConstraint),("observer",Observer)):
            if p[key] is not None: missing.extend(key+"."+s for s in kind.from_dict(p[key]).missing_parameters)
        return tuple(missing)

    @property
    def artifacts(self):
        p=self.to_dict();b=p["base"];source,scenario=MechanicalScene.from_dict(b["scene"]).artifacts
        items={"source":source,"scenario":scenario}
        def add(key,kind,payload,refs=()):
            items[key]=Artifact.create(key,kind,DIALECT,payload,[items[r].ref for r in refs])
        add("profile","theory_profile",b["profile"])
        specification=dict(p,base={k:v for k,v in b.items() if k!="scene"})
        add("context","model_context",dict(definition=specification,scenario_ref="scenario",profile_ref="profile",source_refs=["source"]),["source","scenario","profile"])
        refs=["context"]
        for key,kind in (("constraint","constraint"),("observer","reference_frame")):
            if p[key] is not None: add(key,kind,p[key],["context"]);refs.append(key)
        retained=["position","velocity"]
        if b["representation"]=="rigid_body": retained.extend(("pose","body_angular_velocity"))
        if p["constraint"] is not None: retained.append("reaction_multipliers")
        add("horizon","horizon",dict(context_ref="context",law_domain="all_real_time",retained_state=retained,
            modeling_scope="composed_"+b["representation"],time_origin="0"),refs)
        add("model","model_view",dict(context_ref="context",scenario_ref="scenario",horizon_ref="horizon",representation="composition",
            state_semantics="all_lawful_motions_and_unknown_multipliers_or_poses",candidate_required=False),["context","scenario","horizon"])
        return tuple(items.values())

    def request(self, *, duration, candidate=None):
        if self.missing_parameters: raise MissingParameter(self.missing_parameters[0])
        T=rational(duration)
        if T<0: raise ValidationError("invalid_domain", "Observation duration must be nonnegative")
        if candidate is None: candidate=_default_candidate(self)
        if type(candidate) is not dict: raise ValidationError("candidate_shape", "Declare a separate candidate mapping")
        if "model_ref" in candidate: raise ValidationError("candidate_shape", "The request pins the model reference")
        bundle=_bundle_unchecked(self,T,candidate)
        validate_composed(bundle)
        return bundle


def _default_candidate(model):
    p=model.to_dict();b=p["base"];n=b["profile"]["choices"]["dimension"]
    if b["representation"]=="rigid_body":
        body=b["body"];ms=tuple(exact(m,"kg","mass") for m in body["material"]["masses"])
        q=values(body["position"],"m",3,"position");v=values(body["velocity"],"m/s",3,"velocity")
        force=values(body["force"],"N",3,"force");a=tuple(f/sum(ms) for f in force)
        c=dict(kind="axial_rigid",position=list(map(str,q)),velocity=list(map(str,v)),acceleration=list(map(str,a)),
            angular_rate=str(values(body["angular_velocity"],"s^-1",3,"angular_velocity")[2]))
        candidate=dict(body=c)
    else:
        plain=MechanicalModel.from_dict(b).request(duration="0").get("candidate").payload
        candidate=dict(bodies=plain["bodies"]);c=candidate["bodies"][0]
        q=tuple(map(rational,c["position"]));v=tuple(map(rational,c["velocity"]))
        if p["constraint"] is not None:
            C=p["constraint"];A=tuple(tuple(map(rational,row)) for row in C["coefficients"])
            G=inverse(matmul(A,transpose(A)))
            force=values(b["particles"][0]["law"]["force"],"N",n,"force")
            lam=tuple(-x for x in matvec(G,matvec(A,force)))
            m=exact(b["particles"][0]["mass"],"kg","mass");reaction=matvec(transpose(A),lam)
            c["acceleration"]=[str((f+r)/m) for f,r in zip(force,reaction)]
            candidate.update(multipliers=list(map(str,lam)),gram_inverse=[list(map(str,row)) for row in G])
        a=tuple(map(rational,c["acceleration"])) if c["kind"]=="constant_acceleration" else tuple(-rational(c["frequency_squared"])*x for x in q)
    if p["observer"] is not None:
        f=p["observer"];o=values(f["origin"],"m",n,"origin");ov=values(f["velocity"],"m/s",n,"velocity");oa=values(f["acceleration"],"m/s^2",n,"acceleration")
        acc=tuple(x-y for x,y in zip(a,oa))
        if f["kind"]=="cartesian": acc=matvec(transpose(tuple(tuple(map(rational,row)) for row in f["basis"])),acc)
        else:
            w=exact(f["angular_rate"],"s^-1","angular_rate")
            acc=(acc[0]+2*w*(v[1]-ov[1])-w*w*(q[0]-o[0]),
                 acc[1]-2*w*(v[0]-ov[0])-w*w*(q[1]-o[1]),acc[2])
        candidate["observer_acceleration_at_zero"]=list(map(str,acc))
    return candidate


def validate_composed(bundle):
    raw=bundle.get("context","model_context").payload
    require_fields(raw,("definition","scenario_ref","profile_ref","source_refs"))
    specification=raw["definition"]
    definition=dict(specification,base=dict(specification["base"],scene=dict(
        source=bundle.get("source","source").to_dict(),scenario=bundle.get("scenario","scenario").to_dict())))
    model=ComposedModel.from_dict(definition)
    if model.missing_parameters: raise MissingParameter(model.missing_parameters[0])
    definition=model.to_dict();base=definition["base"];n=base["profile"]["choices"]["dimension"]
    domain=bundle.get("domain","domain").payload
    require_fields(domain,("context_ref","time"));require_fields(domain["time"],("lower","upper","unit"))
    if domain["context_ref"]!="context" or domain["time"]["lower"]!="0" or domain["time"]["unit"]!="s":
        raise ValidationError("invalid_domain", "Declare the SI interval [0,T]")
    T=rational(domain["time"]["upper"])
    if T<0: raise ValidationError("invalid_domain", "Negative observation duration")
    candidate=bundle.get("candidate","candidate_solution").payload
    if candidate.get("model_ref")!="model": raise ValidationError("candidate_shape", "Candidate must reference the composed model")
    proposal={k:v for k,v in candidate.items() if k!="model_ref"}
    # Rebuild every semantic artifact, including refs, policy and request; parsing
    # the candidate is structural only. Its numeric claims are Lean obligations.
    expected=_bundle_unchecked(model,T,proposal)
    if expected.to_dict()!=bundle.to_dict():
        raise ValidationError("composition_binding_mismatch", "Bundle differs from the pinned specification and components")
    o=dict(model=model,claim=bundle.get("claim","claim"),n=n,T=T,composition=definition,
           representation="composition",bodies=[],candidates=[])
    if base["representation"]=="rigid_body":
        require_fields(proposal,("body",),("observer_acceleration_at_zero",))
        b=base["body"];c=proposal["body"]
        require_fields(c,("kind","position","velocity","acceleration","angular_rate"))
        if c["kind"]!="axial_rigid": raise ValidationError("candidate_shape", "Installed rigid candidate is an axial steady spin")
        o["rigid"]=dict(masses=tuple(exact(x,"kg","mass") for x in b["material"]["masses"]),
            points=tuple(values(x,"m",3,"reference") for x in b["material"]["points"]),entity_id=b["entity_id"],
            **{k:values(b[k],u,3,k) for k,u in (("position","m"),("velocity","m/s"),("angular_velocity","s^-1"),("force","N"),("torque","N*m"))})
        o["candidates"]=[dict(**{k:_vec(c[k],3,k) for k in ("position","velocity","acceleration")},angular_rate=rational(c["angular_rate"]))]
        o["views"]=["rigid_euler","base_angular_momentum_balance","center_of_mass"]
    else:
        extra=["multipliers","gram_inverse"] if definition["constraint"] is not None else []
        require_fields(proposal,("bodies",*extra),("observer_acceleration_at_zero",))
        if type(proposal["bodies"]) is not list or len(proposal["bodies"])!=1:
            raise ValidationError("candidate_shape", "One candidate per modeled particle")
        b=base["particles"][0];c=proposal["bodies"][0];spring=b["law"]["kind"]=="hooke"
        require_fields(c,("kind","position","velocity","frequency_squared" if spring else "acceleration"))
        if c["kind"]!=("harmonic" if spring else "constant_acceleration"): raise ValidationError("candidate_shape", "Candidate family differs")
        witness=dict(position=_vec(c["position"],n,"position"),velocity=_vec(c["velocity"],n,"velocity"))
        if spring:
            witness["frequency_squared"]=rational(c["frequency_squared"])
            if witness["frequency_squared"]<=0: raise ValidationError("invalid_frequency", "Positive frequency squared required")
        else: witness["acceleration"]=_vec(c["acceleration"],n,"acceleration")
        o["bodies"]=[dict(mass=exact(b["mass"],"kg","mass"),position=values(b["position"],"m",n,"position"),
            velocity=values(b["velocity"],"m/s",n,"velocity"),entity_id=b["entity_id"],law=b["law"]["kind"],
            force=exact(b["law"]["stiffness"],"N/m","stiffness") if spring else values(b["law"]["force"],"N",n,"force"))]
        o["candidates"]=[witness];o["views"]=["newton","lagrange","hamilton"]
        if definition["constraint"] is not None:
            C=definition["constraint"];A=tuple(tuple(map(rational,row)) for row in C["coefficients"]);r=len(A)
            G=proposal["gram_inverse"]
            if type(G) is not list or len(G)!=r: raise ValidationError("candidate_shape", "Declare a square Gram-inverse candidate")
            o["constraint"]=dict(A=A,b=values(C["velocity"],"m/s",r,"constraint.velocity"),
                position=None if C["position"] is None else values(C["position"],"m",r,"constraint.position"),
                G=tuple(_vec(row,r,"gram_inverse") for row in G),multipliers=_vec(proposal["multipliers"],r,"multipliers"))
            o["views"]=["constrained_newton","lagrange_dalembert"]
    if definition["observer"] is not None:
        if "observer_acceleration_at_zero" not in proposal: raise ValidationError("candidate_shape", "Declare the local acceleration proposal")
        o["observer_acceleration"]=_vec(proposal["observer_acceleration_at_zero"],n,"observer_acceleration_at_zero")
        o["views"].append("observer_coordinates")
    elif "observer_acceleration_at_zero" in proposal:
        raise ValidationError("candidate_shape", "No observer was declared")
    o["obligations"]=["rigid_pose_spin_compatibility","euler_base_momentum_equivalence","center_force_closure"] if "rigid" in o else ["constraint_reaction_balance","gram_inverse","dalembert_equivalence"] if "constraint" in o else ["representation_equivalence"]
    if "constraint" in o and o["constraint"]["position"] is not None:
        o["obligations"].append("position_constraint_preservation")
    if definition["observer"] is not None:
        o["obligations"].extend(("frame_law_transport","frame_observable_alignment","frame_classification","local_acceleration"))
    return o


def _bundle_unchecked(model,T,candidate):
    # One construction path without recursive validation, also used by validator.
    items={a.id:a for a in model.artifacts}
    def add(key,kind,payload,refs):
        items[key]=Artifact.create(key,kind,DIALECT,payload,[items[r].ref for r in refs]);return items[key]
    add("domain","domain",dict(context_ref="context",time=dict(lower="0",upper=str(T),unit="s")),["context"])
    add("candidate","candidate_solution",dict(model_ref="model",**candidate),["model"])
    add("claim","claim",dict(context_ref="context",model_ref="model",candidate_ref="candidate",domain_ref="domain",profile_ref="profile",
        checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),["context","model","candidate","domain","profile"])
    add("acceptance","acceptance_spec",dict(context_ref="context",evidence_profile="formal_theorems",required_dimensions=sorted(PROFILES["formal_theorems"]),
        error_limits={},interval_rule="contained_disjoint_overlap",aggregation_rule="all_required_pass"),["context"])
    req=add("request","evaluation_request",dict(plugin_id=PLUGIN_ID,context_ref="context",model_ref="model",candidate_ref="candidate",domain_ref="domain",
        profile_ref="profile",claim_ref="claim",acceptance_ref="acceptance",observables=[]),["context","model","candidate","domain","profile","claim","acceptance"])
    return Bundle(tuple(items.values()),req.ref)


def composed_source(o,binding):
    return _rigid_source(o,binding) if "rigid" in o else _composed_particle_source(o,binding)


class _Proof:
    def __init__(self,source): self.source=source;self.expected=[];self.proofs=[]
    def add(self,name,statement,proof):
        if "\n" in proof and proof.startswith("by "):
            proof="by\n  "+proof[3:]
        self.source+=f"theorem {name} : {statement} := {proof}\n"
        self.expected.append(statement);self.proofs.append(name)
    def finish(self,binding):
        return audit(self.source," ∧ ".join("("+x+")" for x in self.expected),"⟨"+",".join(self.proofs)+"⟩",binding)


def _observer_source(p,o):
    f=o["composition"]["observer"];n=o["n"]
    if f is None:return
    for name,key,unit in (("op","origin","m"),("ov","velocity","m/s"),("oa","acceleration","m/s^2")):
        p.source+=f"def {name} : Vec {n} := {lean_vector(values(f[key],unit,n,key))}\n"
    p.source+=f"def observerOrigin : Motion {n} := constantForce 1 op ov oa\n"
    if f["kind"]=="cartesian":
        p.source+=f"def Q : PhysHorizon.Frames.Mat {n} := {lean_matrix(f['basis'])}\n"
        calc="by ext i j; fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply,Matrix.transpose_apply] <;> norm_num [Q,Matrix.vecHead,Matrix.vecTail,Fin.sum_univ_succ]"
        p.source+=f"def observer := PhysHorizon.Frames.cartesian observerOrigin Q ({calc}) ({calc})\n"
    else:
        p.source+=f"def observerRate : ℝ := {literal(exact(f['angular_rate'],'s^-1','rate'))}\n"
        p.source+="def observer := PhysHorizon.Frames.spin observerOrigin observerRate\n"
    acc=values(f["acceleration"],"m/s^2",n,"acceleration")
    if any(acc):
        i=next(j for j,x in enumerate(acc) if x)
        proof=f"by apply PhysHorizon.Frames.Frame.noninertial_of_origin observer Set.univ 0 (Set.mem_univ 0); intro h; have hi := congrFun h {i}; norm_num [observer,observerOrigin,PhysHorizon.Frames.cartesian,PhysHorizon.Frames.spin,constantForce,oa] at hi"
        p.add("observerClassification","observer.IsNoninertialOn Set.univ",proof)
    elif f["kind"]=="axial" and exact(f["angular_rate"],"s^-1","rate"):
        p.add("observerClassification","observer.IsNoninertialOn Set.univ",
            "PhysHorizon.Frames.spin_noninertial observerOrigin (by ext i; fin_cases i <;> norm_num [observerOrigin,constantForce,oa]) observerRate (by norm_num [observerRate]) Set.univ (Set.mem_univ 0)")
    else:
        proof="by apply PhysHorizon.Frames.cartesian_inertial; intro t ht; ext i; fin_cases i <;> norm_num [observerOrigin,constantForce,oa]"
        if f["kind"]=="axial":
            proof='''by
  apply PhysHorizon.Frames.Frame.inertial_of_rates
  intro t ht
  refine ⟨?_,?_,?_⟩
  · ext i; fin_cases i <;> norm_num [observer,observerOrigin,PhysHorizon.Frames.spin,constantForce,oa]
  · ext i j; fin_cases i <;> fin_cases j <;> norm_num [observer,PhysHorizon.Frames.spin,PhysHorizon.Frames.spinRate,observerRate]
  · ext i j; fin_cases i <;> fin_cases j <;> norm_num [observer,PhysHorizon.Frames.spin,PhysHorizon.Frames.spinSecond,observerRate]'''
        p.add("observerClassification","observer.IsInertialOn Set.univ",proof)


def _observer_acceleration(p,o,motion):
    harmonic="frequency_squared" in o["candidates"][0]
    extra=",PhysHorizon.Mechanics.harmonic,hw2" if harmonic else ""
    if harmonic:
        p.source+=f"theorem hw2 : omega^2={literal(o['candidates'][0]['frequency_squared'])} := Real.sq_sqrt (by norm_num)\n"
    names="observerRate" if o["composition"]["observer"]["kind"]=="axial" else "Q"
    p.add("localAcceleration",f"(observer.observe {motion}).acceleration 0={lean_vector(o['observer_acceleration'])}",
        f"by ext i; fin_cases i <;> simp only [observer,PhysHorizon.Frames.Frame.observe,PhysHorizon.Frames.cartesian,PhysHorizon.Frames.spin,Matrix.mulVec,Matrix.transpose_apply] <;> norm_num [observerOrigin,PhysHorizon.Frames.relativeDifference,PhysHorizon.Frames.spinBasis,PhysHorizon.Frames.spinRate,PhysHorizon.Frames.spinSecond,{names},op,ov,oa,witness,constantForce,cq0,cv0"+("" if extra else ",ca")+f"{extra},Matrix.vecHead,Matrix.vecTail,dotProduct,Fin.sum_univ_succ]")


def _composed_particle_source(o,binding):
    n=o["n"];C=o.get("constraint")
    plain=dict(o);plain.pop("composition",None)
    if C is not None:
        b=dict(o["bodies"][0]);G=inverse(matmul(C["A"],transpose(C["A"])))
        lam=tuple(-x for x in matvec(G,matvec(C["A"],b["force"])))
        b["force"]=tuple(x+y for x,y in zip(b["force"],matvec(transpose(C["A"]),lam)))
        plain["bodies"]=[b]
    # Reuse the existing candidate/law proof, independently bound in Expected.
    source=_particle_source(plain,binding).split("def Expected : Prop :=",1)[0]
    p=_Proof(source+"open PhysHorizon.Frames PhysHorizon.Nonholonomic Matrix\n")
    if C is None:
        # Retain all the previously checked base-model conclusions.
        original=_particle_source(plain,binding)
        expected=original.split("def Expected : Prop :=",1)[1].split("\ntheorem checked : Expected :=",1)[0]
        proof=original.split("\ntheorem checked : Expected :=",1)[1].split("\nphyshorizon_audit",1)[0]
        p.add("baseGuarantees",expected,proof)
    else:
        r=len(C["A"])
        for name,value,typ,encoder in (("A",C["A"],f"Matrix (Fin {r}) (Fin {n}) ℝ",lean_matrix),
                ("G",C["G"],f"Matrix (Fin {r}) (Fin {r}) ℝ",lean_matrix),
                ("offset",C["b"],f"Vec {r}",lean_vector),("lambda",C["multipliers"],f"Vec {r}",lean_vector),
                ("externalForce",o["bodies"][0]["force"],f"Vec {n}",lean_vector)):
            p.source+=f"def {name} : {typ} := {encoder(value)}\n"
        p.add("gramInverse","G*(A*A.transpose)=1 ∧ (A*A.transpose)*G=1",
            "by constructor <;> ext i j <;> fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply,Matrix.transpose_apply] <;> norm_num [A,G,Fin.sum_univ_succ]")
        p.source+="def externalU := uniformPotential externalForce\ndef externalG := uniformGradient externalForce\ntheorem externalGradient : PhysHorizon.Analytical.PotentialGradient externalU externalG := uniform_gradient externalForce\ndef externalProblem := naturalParticle mass hm Set.univ externalG\ndef constraint := affineConstraint A offset\n"
        if C["position"] is None:
            p.source+="def conContext := context\n"
        else:
            p.source+=f"def anchor : Vec {r} := {lean_vector(C['position'])}\ndef positionRestriction (q : Motion {n}) := A*ᵥq.position 0=anchor\ndef conContext := context.restrict positionRestriction\n"
        p.source+=f"def sourceModel := constrainedModel externalProblem constraint conContext\ndef state : ConstrainedMotion {n} {r} := (witness,fun _ => lambda)\n"
        p.add("constraintLaw","constrainedLaw externalProblem constraint state",
            "by constructor\n  · intro t ht; ext j; fin_cases j <;> norm_num [constraint,affineConstraint,Constraint.Admissible,state,witness,constantForce,A,offset,cv0,ca,Matrix.mulVec,dotProduct,Fin.sum_univ_succ] <;> ring\n  · intro t ht i; fin_cases i <;> simp only [externalProblem,naturalParticle,externalG,uniformGradient,state,constraint,affineConstraint,Constraint.reaction,Matrix.mulVec,Matrix.transpose_apply] <;> norm_num [witness,constantForce,mass,externalForce,A,lambda,ca,dotProduct,Fin.sum_univ_succ]")
        hp="initialWitness" if C["position"] is None else "⟨initialWitness,by ext j; fin_cases j <;> norm_num [positionRestriction,state,witness,constantForce,A,anchor,cq0,Matrix.mulVec,dotProduct,Fin.sum_univ_succ]⟩"
        p.add("sourceRealizes","sourceModel.realizes state",f"⟨trivial,{hp},trivial,constraintLaw⟩")
        p.add("sourceNonempty","∃ s, sourceModel.realizes s","⟨state,sourceRealizes⟩")
        p.add("multipliersDetermined","∀ s, sourceModel.realizes s → ∀ t, s.2 t=affineReaction A G externalForce",
            "by intro s h t; exact affine_multiplier_unique mass hm A G gramInverse.1 offset externalForce s (by simpa [sourceModel,constrainedModel,Context.withLaws,Model.realizes,constrainedLaw,externalProblem,naturalParticle,externalG,uniformGradient,constraint] using h.2.2.2) t")
        p.add("candidateMultiplier","lambda=affineReaction A G externalForce",
            "by ext j; fin_cases j <;> norm_num [lambda,affineReaction,A,G,externalForce,Matrix.mulVec,dotProduct,Fin.sum_univ_succ]")
        init="h.2.1" if C["position"] is None else "h.2.1.1"
        p.add("allTrajectories",f"∀ s, sourceModel.realizes s → ∀ t ∈ Set.Icc (0 : ℝ) {literal(o['T'])}, s.1.position t=witness.position t ∧ s.1.velocity t=witness.velocity t",
            f"by\n  intro s h t ht\n  have hl : SecondLaw mass s.1 (fun _ => force) := by\n    intro u i\n    have hq : mass*s.1.acceleration u i=externalForce i+(A.transpose*ᵥs.2 u) i := by simpa [externalProblem,naturalParticle,externalG,uniformGradient,constraint,affineConstraint,Constraint.reaction] using h.2.2.2.2 u (Set.mem_univ u) i\n    have hm := multipliersDetermined s h u\n    rw [hm,← candidateMultiplier] at hq\n    have he : externalForce+A.transpose*ᵥlambda=force := by ext j; fin_cases j <;> simp only [Pi.add_apply,Matrix.mulVec,Matrix.transpose_apply] <;> norm_num [externalForce,A,lambda,force,dotProduct,Fin.sum_univ_succ]\n    simpa only [← he,Pi.add_apply] using hq\n  exact constant_unique mass hm s.1 witness hl (fun u i => by simpa [problem,naturalParticle,g,uniformGradient] using law u (Set.mem_univ u) i) ({init}.1.trans initialWitness.1.symm) ({init}.2.trans initialWitness.2.symm) {literal(o['T'])} t ht")
        p.add("dalembertCorrespondence","∀ s, sourceModel.realizes s ↔ (constrainedLagrangeModel mass Set.univ externalU externalG externalGradient constraint conContext).realizes s",
            "by intro s; exact ⟨(constrainedNewtonToLagrange mass hm Set.univ externalU externalG externalGradient constraint conContext).valid s,(constrainedLagrangeToNewton mass hm Set.univ externalU externalG externalGradient constraint conContext).valid s⟩")
        p.add("reactionPower","∀ s, sourceModel.realizes s → ∀ t, constraint.reaction t (s.1.position t) (s.2 t) ⬝ᵥs.1.velocity t=s.2 t ⬝ᵥoffset",
            "by intro s h t; exact reaction_power constraint s.1 Set.univ h.2.2.2.1 s.2 t (Set.mem_univ t)")
        p.add("energyBalance","∀ s, sourceModel.realizes s → ∀ t, HasDerivAt (PhysHorizon.Lagrangian.energy (PhysHorizon.Coordinates.naturalJet mass externalU externalG externalGradient) s.1) (s.2 t ⬝ᵥoffset) t",
            "by\n  intro s h t\n  have hd := PhysHorizon.Nonholonomic.energy_balance (PhysHorizon.Coordinates.naturalJet mass externalU externalG externalGradient) constraint s.1 s.2 Set.univ ((dalembertCorrespondence s).mp h).2.2.2 t (Set.mem_univ t)\n  simpa only [PhysHorizon.Coordinates.naturalJet,neg_zero,zero_add,affineConstraint,constraint] using hd")
        if C["position"] is not None:
            p.add("positionPreserved",f"∀ s, sourceModel.realizes s → ∀ t ∈ Set.Icc (0 : ℝ) {literal(o['T'])}, A*ᵥs.1.position t=anchor+t • offset",
                f"by intro s h t ht; have hp := affine_position A offset s.1 h.2.2.2.1 {literal(o['T'])} t ht; rw [h.2.1.2] at hp; exact hp")
    if o["composition"]["observer"] is not None:
        _observer_source(p,o)
        _observer_acceleration(p,o,"witness")
        if C is None:
            p.source+="def localModel := (problem.inFrame observer).model (context.pullback observer.lift)\ndef localWitness := observer.observe witness\n"
            p.add("localRealizes","localModel.realizes localWitness","(baseToFrame problem observer context).valid witness realized")
            p.add("localNonempty","∃ q, localModel.realizes q","⟨localWitness,localRealizes⟩")
            p.add("frameBehaviors","localModel.behavior=model.behavior","Set.Subset.antisymm (refinement_sound (frameToBase problem observer context)) (refinement_sound (baseToFrame problem observer context))")
            p.add("frameLaws","∀ q, (problem.inFrame observer).law q ↔ problem.law (observer.lift q)","frame_law_iff problem observer")
        else:
            p.source+="def localModel := constrainedInFrame externalProblem constraint observer conContext\ndef localState := (observer.observe witness,fun _ : ℝ => lambda)\n"
            p.add("localRealizes","localModel.realizes localState","(constrainedBaseToFrame externalProblem constraint observer conContext).valid state sourceRealizes")
            p.add("localNonempty","∃ s, localModel.realizes s","⟨localState,localRealizes⟩")
            p.add("frameBehaviors","localModel.behavior=sourceModel.behavior","Set.Subset.antisymm (refinement_sound (constrainedFrameToBase externalProblem constraint observer conContext)) (refinement_sound (constrainedBaseToFrame externalProblem constraint observer conContext))")
            p.add("transformedConstraint",f"∀ q : Motion {n}, (constraintInFrame constraint observer).Admissible q Set.univ ↔ constraint.Admissible (observer.lift q) Set.univ","fun q => constraint_frame_iff constraint observer q Set.univ")
            p.add("transformedReaction",f"∀ t (x : Vec {n}) z, (constraintInFrame constraint observer).reaction t x z=(observer.basis t).transpose*ᵥconstraint.reaction t (observer.toBase t x) z","reaction_frame constraint observer")
    return p.finish(binding)


def _rigid_source(o,binding):
    b=o["rigid"];c=o["candidates"][0];k=len(b["masses"])
    p=_Proof(HEADER+"open PhysHorizon.Newton PhysHorizon.MechanicalModels PhysHorizon.Modeling PhysHorizon.Bodies PhysHorizon.Frames Matrix\n")
    p.source+=f"def masses : Fin {k} → ℝ := {lean_vector(b['masses'])}\ndef reference : Fin {k} → Vec 3 := !["+",".join(lean_vector(x) for x in b["points"])+"]\n"
    p.source+=f"def material : MassDistribution 3 {k} := ⟨masses,(by intro j; fin_cases j <;> norm_num [masses]),∑ j, masses j,rfl,(by norm_num [masses,Fin.sum_univ_succ])⟩\n"
    for name,value in (("q0",b["position"]),("v0",b["velocity"]),("w0",b["angular_velocity"]),("force",b["force"]),("bodyTorque",b["torque"]),("cq0",c["position"]),("cv0",c["velocity"]),("ca",c["acceleration"])):
        p.source+=f"def {name} : Vec 3 := {lean_vector(value)}\n"
    p.source+=f"def bodyRate : ℝ := {literal(c['angular_rate'])}\ndef witness : Motion 3 := constantForce 1 cq0 cv0 ca\ndef pose := spin witness bodyRate\ndef angular : PhysHorizon.RigidDynamics.Spin := ⟨(fun _ => ![0,0,bodyRate]),(fun _ => 0),(by intro t i; exact hasDerivAt_const t _)⟩\ndef state : RigidMotion := (pose,angular)\n"
    p.source+=f"def rigid : Rigid {k} := ⟨⟨{_lean_string(b['entity_id'])}⟩,material,reference,(by intro i j h; fin_cases i <;> fin_cases j <;> first | rfl | (exfalso; first | have hh := congrFun h 0; norm_num [reference] at hh | have hh := congrFun h 1; norm_num [reference] at hh | have hh := congrFun h 2; norm_num [reference] at hh)),(by ext i; fin_cases i <;> norm_num [material,MassDistribution.center,reference,masses,Fin.sum_univ_succ]),Set.univ,(fun _ _ => force),(fun _ _ => bodyTorque)⟩\n"
    p.source+="def centerContext := initialContext q0 v0\ndef rigidContext := (centerContext.pullback (fun s : RigidMotion => s.1.origin)).restrict (fun s => s.2.omega 0=w0)\ndef sourceModel := rigid.model rigidContext\n"
    p.add("rigidLaw","rigid.law state",'''by
  refine ⟨(fun t => spin_det bodyRate t),?_,?_,?_⟩
  · intro t x; ext i; fin_cases i <;> simp [state,pose,angular,spin,spinRate,spinBasis,cross,Matrix.mulVec,dotProduct,Fin.sum_univ_succ] <;> ring
  · intro t ht i; fin_cases i <;> norm_num [rigid,state,pose,spin,witness,constantForce,material,masses,force,ca,Fin.sum_univ_succ]
  · intro t ht; ext i; fin_cases i <;> norm_num [rigid,state,angular,inertia,material,masses,reference,cross,squared,PhysHorizon.RigidDynamics.angularMomentum,bodyTorque,bodyRate,Matrix.mulVec,dotProduct,Fin.sum_univ_succ]''')
    p.add("rigidInitial","initial 0 q0 v0 witness ∧ angular.omega 0=w0",'''by
  refine ⟨⟨?_,?_⟩,?_⟩ <;> ext i <;> fin_cases i <;> norm_num [initial,witness,constantForce,q0,v0,cq0,cv0,angular,bodyRate,w0]''')
    p.add("rigidRealizes","sourceModel.realizes state","⟨trivial,⟨rigidInitial.1,rigidInitial.2⟩,trivial,rigidLaw⟩")
    p.add("rigidNonempty","∃ s, sourceModel.realizes s","⟨state,rigidRealizes⟩")
    p.add("momentumBalance","∀ s, sourceModel.realizes s ↔ (rigidContext.withLaws rigid.baseBalanceLaw).realizes s",
        "by intro s; exact ⟨(rigid.toBaseBalance rigidContext).valid s,(rigid.fromBaseBalance rigidContext).valid s⟩")
    p.source+="def particle := Particle.mk material.total material.total_positive Set.univ (fun _ _ => force)\ndef targetModel := particle.model centerContext\n"
    # The intermediate context needs no angular restriction; the exact force
    # closure is required by the general Rigid.centerRefinement constructor.
    p.source+="def centerBridge := (Context.forgetRestriction (centerContext.pullback (fun s : RigidMotion => s.1.origin)) rigid.law (fun s => s.2.omega 0=w0)).comp (rigid.centerRefinement (fun _ _ => force) centerContext (by intros; rfl))\n"
    p.add("centerRealizes","targetModel.realizes witness","centerBridge.valid state rigidRealizes")
    p.add("centerBehavior","sourceModel.behavior ⊆ targetModel.behavior","refinement_sound centerBridge")
    p.source+="def baseFrame : Frame 3 := cartesian (constantForce 1 0 0 0) 1 (by simp) (by simp)\ndef object := rigid.asObject baseFrame state rigidLaw.1\n"
    p.add("objectIdentity","object.entity=rigid.entity ∧ (object.asPoint material).entity=rigid.entity ∧ (object.asPoint material).mass=material.total","⟨rfl,rfl,rfl⟩")
    p.add("objectProjection","(object.asPoint material).motion=baseFrame.observe witness","rigid.center_motion baseFrame state rigidLaw.1")
    p.add("materialRigidity","∀ t i j, squared (object.position t i-object.position t j)=squared (reference i-reference j)","object.rigidity")
    if o["composition"]["observer"] is not None:
        _observer_source(p,o);_observer_acceleration(p,o,"witness")
        p.source+="def localModel := (particle.inFrame observer).model (centerContext.pullback observer.lift)\ndef composedBridge := centerBridge.comp (baseToFrame particle observer centerContext)\n"
        p.add("localRealizes","localModel.realizes (observer.observe witness)","composedBridge.valid state rigidRealizes")
        p.add("localNonempty","∃ q, localModel.realizes q","⟨observer.observe witness,localRealizes⟩")
        p.add("composedBehavior","sourceModel.behavior ⊆ localModel.behavior","refinement_sound composedBridge")
        p.source+="def observedObject := rigid.asObject observer state rigidLaw.1\n"
        p.add("observedMaterialCenter","(observedObject.asPoint material).motion=observer.observe witness","rigid.center_motion observer state rigidLaw.1")
    return p.finish(binding)
