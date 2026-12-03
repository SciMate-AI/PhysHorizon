"""Mechanical objects, explicit physical identity and exact COM view bridges.

The installed dialect uses three dimensions and finite material masses. It
certifies rigid kinematics and translational dynamics; a prescribed spin is a
kinematic input, not an asserted solution of arbitrary rigid-body torques.
"""
from fractions import Fraction as F

from .acceptance import PROFILES, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields, require_text
from .composition import validate_evidence_closure
from .errors import ValidationError
from .geometry import identity, transpose, matmul, matrix, vector, lean_matrix, lean_vector
from .intervals import rational
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .plugins import Capability, check_claims
from .quantities import QuantityValue, unit_dimension

DIALECT = "physhorizon.mechanical_objects/0.1"
PLUGIN_ID = "mechanics.objects"
CHECKER_ID = "lean4.mechanical_objects"
STATEMENT_ID = "identity_frames_rigidity_center_dynamics.v1"


def package_payload():
    return dict(package_id=PLUGIN_ID, version="0.1.0", statement_id=STATEMENT_ID,
        spacetime="galilean_R_time_R3_space", frames="twice_differentiable_euclidean_observers",
        material="finite_positive_point_masses", rigid_pose="translation_SO3_axial_spin",
        dynamics="center_of_mass_second_law", bridge="exact_center_of_mass_observable")


def _quantity(value, unit):
    return dict(kind="Exact", value=str(value), unit=unit, epistemic_role="model_specification")


def _qvector(xs, unit):
    return [_quantity(x, unit) for x in xs]


def _values(xs, unit):
    if type(xs) is not list or len(xs) != 3:
        raise ValidationError("vector_shape_mismatch", "Declare three exact SI components")
    return tuple(QuantityValue.from_dict(x).require_exact(unit, unit) for x in xs)


def center(masses, points):
    total = sum(masses, F(0))
    return tuple(sum((m*p[i] for m, p in zip(masses, points)), F(0))/total for i in range(3))


def inertia_tensor(masses, points):
    return tuple(tuple(sum((m*((sum((x*x for x in p), F(0)) if i == j else F(0))-p[i]*p[j])
        for m, p in zip(masses, points)), F(0)) for j in range(3)) for i in range(3))


def determinant3(q):
    a,b,c=q[0];d,e,f=q[1];g,h,i=q[2]
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)


def build_bodies(masses=("1", "1"), points=(("-1", "0", "0"), ("1", "0", "0")),
                 position=("0", "0", "0"), velocity=("1", "0", "0"),
                 forces=(), interaction_status="complete", observer_origin=("0", "0", "0"),
                 observer_velocity=("0", "0", "0"), observer_acceleration=("0", "0", "0"),
                 observer_rotation=None, observer_spin="0", body_spin="0", duration="5"):
    """Construct chosen views; never fill unknown Scenario properties.

    Supplied points are recentered exactly at their mass center. A force is
    (source_entity_id, SI_vector); source body:A denotes an internal interaction.
    Completeness is a modeling statement independent of the original Scenario.
    """
    ms=tuple(rational(x) for x in masses)
    ps=tuple(tuple(rational(x) for x in row) for row in points)
    if len(ms) != len(ps) or not 1 <= len(ms) <= 16 or any(m <= 0 for m in ms) or any(len(p)!=3 for p in ps):
        raise ValidationError("invalid_material", "Use one to sixteen positive 3D material masses")
    c=center(ms,ps); ps=tuple(tuple(x-y for x,y in zip(p,c)) for p in ps)
    I=inertia_tensor(ms,ps); total=sum(ms,F(0)); fs=list(forces)
    force=tuple(sum((rational(v[i]) for s,v in fs if s != "body:A"),F(0)) for i in range(3))
    items={}
    def add(key,kind,p,refs=()):
        items[key]=Artifact.create(key,kind,DIALECT,p,[items[r].ref for r in refs]);return items[key]
    add("source","source",dict(source_type="modeling_problem",text="同一实验物体的质点平动与有限材料刚体视图"))
    entities=[dict(id="body:A",sort="physical_body",label="实验钢球 A")]+[
        dict(id=s,sort="physical_body",label=s) for s in sorted({s for s,_ in fs if s!="body:A"})]
    add("scenario","scenario",dict(source_refs=["source"],entities=entities,assertions=[],
        parameter_slots={k:dict(kind="Unknown") for k in ("mass","shape","material","interactions")}),["source"])
    add("context","model_context",dict(scenario_ref="scenario",source_refs=["source"],spacetime="galilean_R_time_R3_space",
        base_inertial_structure="chosen_Newtonian_inertial_reference",entity_id="body:A",
        position=_qvector(position,"m"),velocity=_qvector(velocity,"m/s"),
        candidate_acceleration=_qvector(tuple(x/total for x in force),"m/s^2"),
        modeling_decisions=["rigid_body_idealization","finite_mass_distribution","center_translation_dynamics","prescribed_axial_spin"]),["scenario","source"])
    add("package","theory_package",package_payload())
    add("domain","domain",dict(context_ref="context",time=dict(lower="0",upper=duration,unit="s")),["context"])
    add("system","physical_system",dict(context_ref="context",scenario_ref="scenario",member_ids=["body:A"]),["context","scenario"])
    zero=_qvector(("0",)*3,"m"); zvel=_qvector(("0",)*3,"m/s"); zacc=_qvector(("0",)*3,"m/s^2")
    add("base","reference_frame",dict(context_ref="context",origin=zero,velocity=zvel,acceleration=zacc,
        orientation=[[str(x) for x in row] for row in identity(3)],angular_rate=_quantity("0","s^-1")),["context"])
    add("observer","reference_frame",dict(context_ref="context",origin=_qvector(observer_origin,"m"),
        velocity=_qvector(observer_velocity,"m/s"),acceleration=_qvector(observer_acceleration,"m/s^2"),
        orientation=[[str(x) for x in row] for row in (identity(3) if observer_rotation is None else observer_rotation)],
        angular_rate=_quantity(observer_spin,"s^-1")),["context"])
    add("interactions","interaction_inventory",dict(context_ref="context",system_ref="system",frame_ref="base",
        knowledge=interaction_status,interactions=[dict(id="force:"+str(i),source_id=s,target_id="body:A",force=_qvector(v,"N"))for i,(s,v)in enumerate(fs)]),["context","system","base"])
    add("horizon","horizon",dict(context_ref="context",domain_ref="domain",package_ref="package",
        retained=["center_position","center_velocity","rigid_pose","finite_material_configuration"],
        laws=["center_second_law"],spin_semantics="prescribed_kinematics"),["context","domain","package"])
    add("rigid","rigid_body",dict(context_ref="context",scenario_ref="scenario",horizon_ref="horizon",frame_ref="base",entity_id="body:A",
        material_points=[dict(id="material:"+str(i),mass=_quantity(m,"kg"),reference=_qvector(p,"m"))for i,(m,p)in enumerate(zip(ms,ps))],
        pose=dict(center_motion="specified_constant_acceleration",angular_rate=_quantity(body_spin,"s^-1")),
        total_mass=_quantity(total,"kg"),reference_center=_qvector(("0",)*3,"m"),inertia=dict(unit="kg*m^2",components=[[str(x)for x in row]for row in I])),
        ["context","scenario","horizon","base"])
    add("particle","point_particle",dict(context_ref="context",scenario_ref="scenario",horizon_ref="horizon",frame_ref="base",entity_id="body:A",
        mass=_quantity(total,"kg"),position=_qvector(position,"m"),velocity=_qvector(velocity,"m/s"),
        net_force=_qvector(force,"N") if interaction_status=="complete" else dict(kind="Unknown")),["context","scenario","horizon","base"])
    add("projection","representation_link",dict(context_ref="context",source_ref="rigid",target_ref="particle",entity_id="body:A",
        constructor="finite_mass_center",observable="center_position_velocity",relation="exact"),["context","rigid","particle"])
    refs=["context","package","domain","system","base","observer","interactions","horizon","rigid","particle","projection"]
    add("claim","claim",dict(context_ref="context",package_ref="package",domain_ref="domain",system_ref="system",base_ref="base",observer_ref="observer",
        inventory_ref="interactions",horizon_ref="horizon",rigid_ref="rigid",particle_ref="particle",projection_ref="projection",
        theorem_id="mechanical_objects",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]),refs)
    add("acceptance","acceptance_spec",dict(context_ref="context",evidence_profile="formal_theorems",required_dimensions=sorted(PROFILES["formal_theorems"]),
        error_limits={},interval_rule="contained_disjoint_overlap",aggregation_rule="all_required_pass"),["context"])
    p=dict(plugin_id=PLUGIN_ID,**{k:v for k,v in items["claim"].payload.items() if k.endswith("_ref")},claim_ref="claim",acceptance_ref="acceptance",observables=[])
    req=add("request","evaluation_request",p,refs+["claim","acceptance"])
    return Bundle(tuple(items.values()),req.ref)


class MechanicalObjectsLink:
    def __init__(self,implementation_digest):
        self.capability=Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,),
            ("mechanical_object_construction","representation_bridge","law_instance_check"),("explicit_system_boundary","second_derivative_frames","rigid_kinematics"))

    def validate(self,bundle):
        req=bundle.resolve(bundle.request_ref);p=req.payload
        kinds=dict(context_ref="model_context",package_ref="theory_package",domain_ref="domain",system_ref="physical_system",base_ref="reference_frame",
            observer_ref="reference_frame",inventory_ref="interaction_inventory",horizon_ref="horizon",rigid_ref="rigid_body",particle_ref="point_particle",projection_ref="representation_link")
        require_fields(p,("plugin_id","claim_ref","acceptance_ref","observables",*kinds))
        if req.dialect!=DIALECT or p["plugin_id"]!=PLUGIN_ID or p["observables"]!=[]:
            raise ValidationError("unsupported_request","Use the installed mechanics object theorem protocol")
        o={k[:-4]:bundle.get(p[k],kind)for k,kind in kinds.items()};ctx=o["context"];cp=ctx.payload
        require_fields(cp,("scenario_ref","source_refs","spacetime","base_inertial_structure","entity_id","position","velocity","candidate_acceleration","modeling_decisions"))
        if cp["spacetime"]!="galilean_R_time_R3_space" or cp["base_inertial_structure"]!="chosen_Newtonian_inertial_reference" or cp["modeling_decisions"]!=["rigid_body_idealization","finite_mass_distribution","center_translation_dynamics","prescribed_axial_spin"]:
            raise ValidationError("context_mismatch","Declare the implemented Newtonian object semantics")
        scenario=bundle.get(cp["scenario_ref"],"scenario");sp=scenario.payload
        require_fields(sp,("source_refs","entities","assertions","parameter_slots"))
        if type(sp["entities"])is not list or not sp["entities"] or type(sp["assertions"])is not list or sp["assertions"]!=[] or type(sp["parameter_slots"])is not dict:
            raise ValidationError("invalid_scenario","Keep explicit physical entities, unknown properties and source")
        entities=set()
        for e in sp["entities"]:
            require_fields(e,("id","sort","label"));require_text(e["id"],"entity.id");require_text(e["label"],"entity.label")
            if e["id"]in entities or e["sort"]!="physical_body":raise ValidationError("invalid_entity","Unique physical-body identities required")
            entities.add(e["id"])
        if cp["entity_id"]not in entities:raise ValidationError("entity_mapping_mismatch","Modeled entity must exist in Scenario")
        for value in sp["parameter_slots"].values():QuantityValue.from_dict(value)
        for refs in (cp["source_refs"],sp["source_refs"]):
            if type(refs)is not list or not refs:raise ValidationError("missing_provenance","Explicit original/modeling source required")
            for key in refs:
                source=bundle.get(key,"source");require_fields(source.payload,("source_type","text"));require_text(source.payload["text"],"source.text")
        if o["package"].payload!=package_payload():raise ValidationError("package_mismatch","Installed object definitions differ")
        if o["system"].payload!=dict(context_ref=ctx.id,scenario_ref=scenario.id,member_ids=[cp["entity_id"]]):
            raise ValidationError("system_boundary_mismatch","This constructor represents exactly the chosen physical body")
        d=o["domain"].payload;require_fields(d,("context_ref","time"));require_fields(d["time"],("lower","upper","unit"))
        if d["context_ref"]!=ctx.id or d["time"]["unit"]!="s" or rational(d["time"]["lower"])!=0 or rational(d["time"]["upper"])<0:
            raise ValidationError("invalid_domain","Use a nonempty SI time interval [0,T]")
        frames={}
        for key in ("base","observer"):
            f=o[key].payload;require_fields(f,("context_ref","origin","velocity","acceleration","orientation","angular_rate"))
            Q=matrix(f["orientation"],3);w=QuantityValue.from_dict(f["angular_rate"]).require_exact("angular_rate","s^-1")
            if f["context_ref"]!=ctx.id or matmul(transpose(Q),Q)!=identity(3) or matmul(Q,transpose(Q))!=identity(3) or determinant3(Q)!=1:
                raise ValidationError("frame_rotation_mismatch","A proper orthogonal basis is a checked construction condition")
            v=dict(origin=_values(f["origin"],"m"),velocity=_values(f["velocity"],"m/s"),acceleration=_values(f["acceleration"],"m/s^2"),Q=Q,omega=w)
            if w and Q!=identity(3):raise ValidationError("unsupported_frame","Use a static SO3 orientation or a z-axis spin")
            if key=="base" and (any(v[x]!=(F(0),)*3 for x in ("origin","velocity","acceleration"))or Q!=identity(3)or w):
                raise ValidationError("base_frame_mismatch","The chosen base is the identity observer")
            frames[key]=v
        ip=o["inventory"].payload;require_fields(ip,("context_ref","system_ref","frame_ref","knowledge","interactions"))
        if (ip["context_ref"],ip["system_ref"],ip["frame_ref"])!=(ctx.id,o["system"].id,o["base"].id) or ip["knowledge"]not in ("complete","unknown")or type(ip["interactions"])is not list or len(ip["interactions"])>32:
            raise ValidationError("interaction_scope_mismatch","Interactions bind their system, coordinate frame and knowledge status")
        forces=[];names=set()
        for f in ip["interactions"]:
            require_fields(f,("id","source_id","target_id","force"));require_text(f["id"],"force.id")
            if f["id"]in names or f["source_id"]not in entities or f["target_id"]!=cp["entity_id"]:
                raise ValidationError("interaction_entity_mismatch","Interaction endpoints must belong to Scenario")
            names.add(f["id"]);forces.append((f["source_id"],_values(f["force"],"N")))
        force=tuple(sum((v[i]for s,v in forces if s!=cp["entity_id"]),F(0))for i in range(3))
        h=o["horizon"].payload
        if h!=dict(context_ref=ctx.id,domain_ref=o["domain"].id,package_ref=o["package"].id,
            retained=["center_position","center_velocity","rigid_pose","finite_material_configuration"],laws=["center_second_law"],spin_semantics="prescribed_kinematics"):
            raise ValidationError("horizon_mismatch","Rigid kinematics and COM dynamics must be explicit")
        b=o["rigid"].payload;require_fields(b,("context_ref","scenario_ref","horizon_ref","frame_ref","entity_id","material_points","pose","total_mass","reference_center","inertia"))
        common=dict(context_ref=ctx.id,scenario_ref=scenario.id,horizon_ref=o["horizon"].id,frame_ref=o["base"].id,entity_id=cp["entity_id"])
        if any(b[k]!=v for k,v in common.items()):raise ValidationError("entity_mapping_mismatch","Rigid view must preserve the exact entity and frame")
        if type(b["material_points"])is not list or not 1<=len(b["material_points"])<=16:raise ValidationError("invalid_material","Declare actual material points")
        ms=[];ps=[];ids=set()
        for point in b["material_points"]:
            require_fields(point,("id","mass","reference"));require_text(point["id"],"material.id")
            m=QuantityValue.from_dict(point["mass"]).require_exact("mass","kg");x=_values(point["reference"],"m")
            if m<=0 or point["id"]in ids or x in ps:raise ValidationError("invalid_material","Positive masses, distinct material IDs and injective reference positions required")
            ids.add(point["id"]);ms.append(m);ps.append(x)
        M=sum(ms,F(0));c=center(ms,ps);I=inertia_tensor(ms,ps)
        if QuantityValue.from_dict(b["total_mass"]).require_exact("mass","kg")!=M or _values(b["reference_center"],"m")!=c or any(c):
            raise ValidationError("mass_center_mismatch","Bind the positive total mass and a mass-centered reference configuration")
        require_fields(b["inertia"],("unit","components"))
        if b["inertia"]["unit"]!="kg*m^2"or matrix(b["inertia"]["components"],3)!=I:raise ValidationError("inertia_mismatch","Actual finite masses determine all inertia tensor entries")
        require_fields(b["pose"],("center_motion","angular_rate"))
        spin=QuantityValue.from_dict(b["pose"]["angular_rate"]).require_exact("body_spin","s^-1")
        if b["pose"]["center_motion"]!="specified_constant_acceleration":raise ValidationError("pose_mismatch","Choose the explicit candidate center trajectory")
        q=o["particle"].payload;require_fields(q,(*common,"mass","position","velocity","net_force"))
        if any(q[k]!=v for k,v in common.items())or QuantityValue.from_dict(q["mass"]).require_exact("mass","kg")!=M:
            raise ValidationError("entity_mapping_mismatch","Point and rigid representations must preserve entity, frame and total mass")
        x,v=_values(cp["position"],"m"),_values(cp["velocity"],"m/s")
        acceleration=_values(cp["candidate_acceleration"],"m/s^2")
        if ip["knowledge"]=="complete":
            if _values(q["net_force"],"N")!=force or tuple(M*a for a in acceleration)!=force:
                raise ValidationError("motion_mismatch","Complete force inventory must agree with the candidate acceleration")
        elif q["net_force"]!={"kind":"Unknown"}:
            raise ValidationError("unknown_force_overwrite","An incomplete interaction inventory cannot determine the net external force")
        if _values(q["position"],"m")!=x or _values(q["velocity"],"m/s")!=v:
            raise ValidationError("motion_mismatch","COM motion and external force summation must match")
        if o["projection"].payload!=dict(context_ref=ctx.id,source_ref=o["rigid"].id,target_ref=o["particle"].id,entity_id=cp["entity_id"],constructor="finite_mass_center",observable="center_position_velocity",relation="exact"):
            raise ValidationError("representation_mismatch","Projection relates only the same-entity mass-center observable")
        claim=bundle.get(p["claim_ref"],"claim")
        if claim.payload!=dict(**{k:p[k]for k in kinds},theorem_id="mechanical_objects",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[]):
            raise ValidationError("claim_mismatch","The theorem binds all actual physical objects")
        a=validate_acceptance(bundle,p["acceptance_ref"],ctx.id,[],{})
        if a.payload["evidence_profile"]!="formal_theorems":raise ValidationError("evidence_profile_mismatch","Object constructions use full formal theorem checks")
        if any(bundle.get(k).dialect!=DIALECT for k in bundle.closure(req.id)):raise ValidationError("dialect_mismatch","Use the exact mechanical-object dialect")
        o.update(claim=claim,frames=frames,scenario_entities=sp["entities"],masses=tuple(ms),points=tuple(ps),mass=M,inertia=I,position=x,velocity=v,acceleration=acceleration,curve_force=tuple(M*a for a in acceleration),force=force,forces=forces,knowledge=ip["knowledge"],spin=spin,T=rational(d["time"]["upper"]))
        return o

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o=self.validate(bundle)
        _,checked,certs=check_claims(bundle,[o["claim"].id],checkers)
        known=o["knowledge"]=="complete"
        law=checked if known else CheckResult.pending("interaction_inventory_unknown")
        f=o["frames"]["observer"];inertial=not any(f["acceleration"])and not f["omega"]
        return dict(dimensions=dict(model_consistency=CheckResult.passed(method="explicit_identity_system_and_object_construction"),law_instantiation=law,derivation=checked,horizon_link=checked),contracts=[],enclosures={},
            theorem_certificates=certs,evidence_closure=validate_evidence_closure(certs,[c["certificate_digest"]for c in certs]),
            mechanical_objects=dict(entity_id=o["context"].payload["entity_id"],rigid_ref=o["rigid"].ref.to_dict(),particle_ref=o["particle"].ref.to_dict(),
                projection_ref=o["projection"].ref.to_dict(),material_count=len(o["masses"]),total_mass=dict(value=str(o["mass"]),unit="kg"),inertia=o["rigid"].payload["inertia"],
                observer_property="inertial"if inertial else "noninertial",observer_property_result=checked.to_dict(),observer_property_basis="all_free_motions"if inertial else "constructive_free_motion_counterexample",
                interaction_knowledge=o["knowledge"],free_particle=(not any(s!=o["context"].payload["entity_id"]for s,_ in o["forces"]))if known else None,
                zero_net_external_force=(not any(o["force"]))if known else None,law_result=law.to_dict(),construction_result=checked.to_dict(),
                spin_dynamics="prescribed_kinematics",projection_observable="center_position_velocity"),
            obligation_plan=dict(claim_refs=[o["claim"].ref.to_dict()],rules=["frame_inverse","frame_inertial_property_or_witness","rigid_distance_preservation","mass_center_construction","inertia_entries","same_entity_projection","center_second_law","observer_kinematics"]+(["local_first_law"]if known and not any(o["force"])else [])))


def objects_source(o,binding):
    k=len(o["masses"]);M=literal(o["mass"]);src=HEADER+"open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Bodies Matrix\n"
    lv=lean_vector
    src+=f"def mass : ℝ := {M}\ndef q0 : Vec 3 := {lv(o['position'])}\ndef v0 : Vec 3 := {lv(o['velocity'])}\ndef F : Vec 3 := {lv(o['curve_force'])}\n"
    src+="theorem hm : 0<mass := by norm_num [mass]\ndef centerMotion : Motion 3 := constantForce mass q0 v0 F\n"
    src+="def baseFrame : Frame 3 := cartesian (constantForce 1 0 0 0) 1 (by simp) (by simp)\n"
    f=o["frames"]["observer"]
    src+=f"def obsOrigin : Motion 3 := constantForce 1 {lv(f['origin'])} {lv(f['velocity'])} {lv(f['acceleration'])}\ndef Q : PhysHorizon.Frames.Mat 3 := {lean_matrix(f['Q'])}\n"
    ortho="by ext i j; fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply,Matrix.transpose_apply] <;> norm_num [Q,Fin.sum_univ_succ]"
    src+=f"def observer : Frame 3 := "+(f"spin obsOrigin {literal(f['omega'])}"if f["omega"]else f"cartesian obsOrigin Q ({ortho}) ({ortho})")+"\n"
    src+=f"def bodyPose : Frame 3 := spin centerMotion {literal(o['spin'])}\ndef entity : Entity := ⟨{_lean_string(o['context'].payload['entity_id'])}⟩\n"
    src+=f"def ms : Fin {k} → ℝ := {lv(o['masses'])}\ndef rp : Fin {k} → Vec 3 := {lean_matrix(o['points'])}\n"
    src+=f"def distribution : MassDistribution 3 {k} := ⟨ms,(by intro j; fin_cases j <;> norm_num [ms]),mass,(by norm_num [mass,ms,Fin.sum_univ_succ]),hm⟩\n"
    # The reference embedding is proved injective, independently of Python.
    inj="by intro a b h; fin_cases a <;> fin_cases b <;> first | rfl | (norm_num [rp,funext_iff,Fin.forall_fin_succ] at h)"
    src+=f"def body : RigidBody 3 (Fin {k}) := ⟨entity,baseFrame,rp,({inj}),bodyPose,spin_det {literal(o['spin'])}⟩\ndef particle : PointParticle 3 := body.asPoint distribution\n"
    entity_terms=",".join("(⟨"+_lean_string(e["id"])+"⟩ : Entity)"for e in o["scenario_entities"])
    src+=f"def scene : Scene := ⟨{{{entity_terms}}}⟩\n"
    src+="theorem centered : distribution.center body.reference=0 := by ext i; fin_cases i <;> norm_num [MassDistribution.center,distribution,body,rp,ms,mass,Fin.sum_univ_succ]\n"
    src+="theorem projectionMotion : particle.motion=centerMotion := by\n  calc\n    particle.motion=baseFrame.observe centerMotion := body.centered_motion distribution centered\n    _=centerMotion := by\n      apply motion_eq_of_position\n      intro t\n      simp [Frame.observe,Frame.fromBase,baseFrame,cartesian,constantForce]\n      rfl\n"
    expected=[];proofs=[]
    def add(statement,proof):expected.append(statement);proofs.append(proof)
    for name in ("baseFrame","observer","bodyPose"):
        add(f"∀ (t : ℝ) (x : Vec 3), {name}.fromBase t ({name}.toBase t x)=x ∧ {name}.toBase t ({name}.fromBase t x)=x",f"fun t x => ⟨{name}.from_to t x,{name}.to_from t x⟩")
        add(f"∀ (q : Motion 3) (t : ℝ), ({name}.observe ({name}.lift q)).position t=q.position t ∧ ({name}.lift ({name}.observe q)).position t=q.position t",f"fun q t => ⟨{name}.observe_lift_position q t,{name}.lift_observe_position q t⟩")
    add("∀ (t : ℝ) (x : Vec 3), PhysHorizon.Frames.transition observer baseFrame t (PhysHorizon.Frames.transition bodyPose observer t x)=PhysHorizon.Frames.transition bodyPose baseFrame t x","PhysHorizon.Frames.transition_cocycle bodyPose observer baseFrame")
    D=f"Set.Icc (0 : ℝ) {literal(o['T'])}"
    if any(f["acceleration"]):
        i=next(i for i,x in enumerate(f["acceleration"])if x)
        add(f"observer.IsNoninertialOn ({D})",f"by apply Frame.noninertial_of_origin observer _ 0 (by norm_num); intro h; have hi:=congrFun h {i}; norm_num [observer,spin,cartesian,obsOrigin,constantForce] at hi")
    elif f["omega"]:
        add(f"observer.IsNoninertialOn ({D})",f"spin_noninertial obsOrigin (by ext i; fin_cases i <;> norm_num [obsOrigin,constantForce]) {literal(f['omega'])} (by norm_num) _ (by norm_num)")
    else:
        add(f"observer.IsInertialOn ({D})","by apply cartesian_inertial; intro t ht; ext i; fin_cases i <;> norm_num [obsOrigin,constantForce]")
    add(f"∀ t (a b : Fin {k}), squared (body.position t a-body.position t b)=squared (rp a-rp b)","body.rigidity")
    add("particle.entity=entity ∧ particle.frame=baseFrame ∧ particle.mass=mass ∧ particle.motion=centerMotion","⟨rfl,rfl,rfl,projectionMotion⟩")
    add("Represents scene entity body.entity ∧ Represents scene entity particle.entity",
        "⟨(by constructor; simp [scene,body,entity]; rfl),body.represents_projection distribution scene entity (by constructor; simp [scene,body,entity]; rfl)⟩")
    add(f"∀ t, particle.motion.position t=distribution.center (body.position t)","(body.point_projection distribution).2.2.2")
    add(f"inertia distribution rp={lean_matrix(o['inertia'])}","by ext i j; fin_cases i <;> fin_cases j <;> norm_num [inertia,squared,dotProduct,distribution,ms,rp,Fin.sum_univ_succ]")
    add("(inertia distribution rp).transpose=inertia distribution rp","inertia_symmetric distribution rp")
    add("∀ omega : Vec 3, rotationalEnergy distribution rp omega=∑ p, distribution.mass p/2*squared (PhysHorizon.Bodies.cross omega (rp p))",
        "rotational_energy distribution rp")
    add("∀ omega : Vec 3, (fun i => ∑ p, distribution.mass p*PhysHorizon.Bodies.cross (rp p) (PhysHorizon.Bodies.cross omega (rp p)) i)=inertia distribution rp*ᵥomega",
        "rotational_angular_momentum distribution rp")
    add(f"(bodyPose.basis (0 : ℝ)).det=1 ∧ (∀ t, (bodyPose.basis t).det=1)",f"⟨spin_det {literal(o['spin'])} 0,spin_det {literal(o['spin'])}⟩")
    # Unknown inventories certify only geometry/kinematics; no force or free law.
    if o["knowledge"]=="complete":
        entity_id=o["context"].payload["entity_id"]
        src+="def system : System := ⟨{entity}⟩\n"
        fterms=[f"(⟨⟨{_lean_string(s)}⟩,entity,(fun _ => {lv(v)})⟩ : Interaction 3)"for s,v in o["forces"]]
        # A zero-size index has no valid value; the empty inventory is explicit.
        vals="!["+",".join(fterms)+"]"if fterms else "Fin.elim0"
        src+=f"def inventory : Fin {len(fterms)} → Interaction 3 := {vals}\n"
        force_defs="[netExternal,Interaction.External,system,inventory,entity,Fin.sum_univ_succ,F]"
        add("∀ t, netExternal system inventory t=F",f"by intro t; ext i; fin_cases i <;> norm_num {force_defs}")
        if not any(s!=entity_id for s,_ in o["forces"]):
            add("NoExternalInteraction system inventory","by intro j; fin_cases j <;> simp [inventory,Interaction.External,system,entity]")
            add("FreeParticle particle system inventory","⟨(by simp [particle,PointParticle.entity,RigidBody.asPoint,body,system]),(by intro j; fin_cases j <;> simp [inventory,Interaction.External,system,entity])⟩")
        else:
            witness=next(i for i,(s,v)in enumerate(o["forces"])if s!=entity_id)
            add("¬NoExternalInteraction system inventory",f"by intro h; have hh:=h {witness}; norm_num [inventory,Interaction.External,system,entity,Entity.mk.injEq] at hh")
        src+="theorem law : SecondLaw mass particle.motion (fun _ => F) := by rw [projectionMotion]; exact constant_force_law mass hm q0 v0 F\n"
        add("SecondLaw mass particle.motion (fun _ => F)","law")
        add(f"intervalLaw mass (observer.observe particle.motion) (observer.transportForce mass (observer.observe particle.motion) (fun _ => F)) ({D})",
            "by apply Frame.second_law_transport; intro t ht i; have he:=motion_eq_of_position (observer.lift (observer.observe particle.motion)) particle.motion (observer.lift_observe_position particle.motion); rw [he]; exact law t i")
        if not any(o["force"]):
            add(f"∀ t ∈ {D}, particle.motion.velocity t=particle.motion.velocity 0 ∧ particle.motion.position t=(fun i => particle.motion.position 0 i+particle.motion.velocity 0 i*(t-0))",
                f"local_first_law mass hm particle.motion (fun _ => F) 0 {literal(o['T'])} (fun t ht i => law t i) (by intro t ht i; fin_cases i <;> norm_num [F])")
    # Concrete observed accelerations are universally equal to the declared
    # source trajectory and the actual frame transformation, not sampled data.
    if not f["omega"]:
        from .geometry import matvec
        relative=tuple(x-a for x,a in zip(o["acceleration"],f["acceleration"]))
        obs_a=matvec(transpose(f["Q"]),relative)
        add(f"∀ t, (observer.observe particle.motion).acceleration t={lv(obs_a)}",
            f"by\n  intro t\n  rw [projectionMotion]\n  change ((cartesian obsOrigin Q _ _).observe centerMotion).acceleration t=_\n  rw [cartesian_observe_acceleration]\n  have ha : centerMotion.acceleration t-obsOrigin.acceleration t={lv(relative)} := by\n    ext i\n    fin_cases i <;> norm_num [centerMotion,obsOrigin,constantForce,F,mass]\n  rw [ha]\n  ext i\n  fin_cases i <;> simp only [Matrix.mulVec,dotProduct,Matrix.transpose_apply] <;> norm_num [Q,Fin.sum_univ_succ]")
    dim=lambda u:"!["+",".join(str(int(x))for x in unit_dimension(u))+"]"
    src+="def SI : Nat → PhysHorizon.Typed.Dimension := fun i => if i=0 then "+dim("kg")+" else if i=1 then "+dim("m")+" else if i=2 then "+dim("s^-1")+" else "+dim("m/s^2")+"\n"
    for term,u in ((".mul (.var 0) (.var 3)","N"),(".mul (.var 0) (.mul (.var 1) (.var 1))","kg*m^2"),(".mul (.var 2) (.mul (.var 2) (.var 1))","m/s^2")):
        add(f"PhysHorizon.Typed.HasType SI ({term}) {dim(u)}","PhysHorizon.Typed.infer_sound SI _ _ (by decide)")
    return audit(src," ∧ ".join("("+s+")"for s in expected),"⟨"+",".join(proofs)+"⟩",binding)


def _lean_string(value):
    # Escape as Lean syntax, never interpolate user identifiers as declarations.
    return '"'+value.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n').replace('\r','\\r').replace('\t','\\t')+'"'


class LeanMechanicalObjectsChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest(dict(source=_file_digest(__file__),environment=self.backend.status())),
            (DIALECT,),("formal_proof",),("lean_kernel","second_derivative_frames","rigidity","mass_center_projection"))

    def check(self,claim,bundle,premise_results):
        o=MechanicalObjectsLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected object construction claim")
        return self.backend.check_source(objects_source(o,claim.digest),claim.digest)
