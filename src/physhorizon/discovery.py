"""Explicit reusable-resource discovery and Lean application, without an agent.

Search ranks metadata only. Applicability uses actual Lean unification. Local
goal/context source is a developer API, never accepted from bundle JSON.
"""
from dataclasses import dataclass
import json
import re
import subprocess
import tempfile
from pathlib import Path

from .canonical import canonical_bytes, digest, loads, require_fields, require_text
from .errors import ValidationError
from .ir import ArtifactRef

KINDS = ("concept", "law", "theorem", "model_builder", "horizon_link", "computation")


@dataclass(frozen=True)
class ResourceDescriptor:
    _data: bytes

    @classmethod
    def from_dict(cls, data):
        require_fields(data, ("resource_id", "kind", "package", "title", "summary", "tags",
            "input_contract", "output_contract", "entrypoint"), ("implementation_digest",))
        for key in ("resource_id", "title", "summary", "input_contract", "output_contract"):
            require_text(data[key], "$."+key)
        if data["kind"] not in KINDS:
            raise ValidationError("resource_kind", "Unknown reusable-resource kind")
        ArtifactRef.from_dict(data["package"])
        tags=data["tags"]
        if type(tags) is not list or any(type(t) is not str or not t for t in tags) or len(set(tags)) != len(tags):
            raise ValidationError("resource_tags", "Tags must be unique strings")
        require_fields(data["entrypoint"], ("mode", "name"))
        if data["entrypoint"]["mode"] not in ("lean_template", "python", "semantic_declaration"):
            raise ValidationError("resource_entrypoint", "Unsupported entrypoint mode")
        require_text(data["entrypoint"]["name"], "$.entrypoint.name")
        if "implementation_digest" in data:
            ArtifactRef(data["resource_id"],data["implementation_digest"])
        return cls(canonical_bytes(dict(data,tags=sorted(tags))))

    def to_dict(self): return loads(self._data)

    @property
    def resource_id(self): return self.to_dict()["resource_id"]

    @property
    def digest(self): return digest(self.to_dict())


class ResourceIndex:
    def __init__(self):
        self._resources={};self._templates={};self._builders={}

    def register(self, descriptor, template=None):
        if not isinstance(descriptor,ResourceDescriptor):
            raise ValidationError("resource_shape", "Register a ResourceDescriptor explicitly")
        key=descriptor.resource_id;row=descriptor.to_dict()
        if key in self._resources:
            raise ValidationError("duplicate_resource", "Resource IDs must be unique")
        if template is not None:
            if row["kind"]!="theorem" or row["entrypoint"]["mode"]!="lean_template" or type(template) is not tuple or len(template)!=2 or any(type(t) is not str or not t for t in template):
                raise ValidationError("resource_template", "A developer theorem template needs statement and proof")
            if row.get("implementation_digest") != digest(dict(statement=template[0],proof=template[1])):
                raise ValidationError("resource_template_digest", "Template content must match its descriptor")
            self._templates[key]=template
        self._resources[key]=descriptor

    def register_builder(self,resource_id,builder):
        self.get(resource_id)
        if not callable(builder) or resource_id in self._builders:
            raise ValidationError("resource_builder","Explicitly register one callable per resource")
        self._builders[resource_id]=builder

    def prepare(self,resource_id,arguments):
        """Build a request only; no evaluation or implicit model choice."""
        from .ir import Bundle
        self.get(resource_id)
        if resource_id not in self._builders:
            raise ValidationError("resource_no_builder","This descriptor has no registered request builder")
        if type(arguments) is not dict:
            raise ValidationError("resource_arguments","Request-builder arguments must be a JSON object")
        result=self._builders[resource_id](loads(canonical_bytes(arguments)))
        if not isinstance(result,Bundle):
            raise ValidationError("resource_builder_result","A request builder must return a Bundle")
        return result

    def get(self,resource_id):
        if type(resource_id) is not str or resource_id not in self._resources:
            raise ValidationError("resource_missing", "Unknown reusable resource: "+str(resource_id))
        return self._resources[resource_id]

    def template(self,resource_id):
        self.get(resource_id)
        if resource_id not in self._templates:
            raise ValidationError("resource_not_theorem", "This resource has no installed Lean template")
        return self._templates[resource_id]

    def search(self,query="",kind=None,tags=(),limit=20):
        if type(query) is not str or (kind is not None and kind not in KINDS) or type(limit) is not int or not 1<=limit<=1000:
            raise ValidationError("resource_query", "Invalid resource query or limit")
        if type(tags) not in (tuple,list) or any(type(t) is not str or not t for t in tags):
            raise ValidationError("resource_query", "Tags must be a list of strings")
        tokens=re.findall(r"[\w]+",query.casefold());rows=[]
        for key,r in self._resources.items():
            d=r.to_dict()
            if kind is not None and d["kind"]!=kind:continue
            if not set(tags)<=set(d["tags"]):continue
            hay=" ".join((key,d["title"],d["summary"],*d["tags"],*self._templates.get(key,())[:1])).casefold()
            if tokens and not all(t in hay for t in tokens):continue
            score=sum(3 if t in key.casefold() else 1 for t in tokens)
            rows.append(dict(d,descriptor_digest=r.digest,search_score=score,
                applicability="not_checked",evidence="not_checked"))
        return sorted(rows,key=lambda r:(-r["search_score"],r["resource_id"]))[:limit]

    def snapshot(self):
        rows=[dict(self._resources[k].to_dict(),descriptor_digest=self._resources[k].digest) for k in sorted(self._resources)]
        return dict(schema_version="0.1",resources=rows,index_digest=digest(rows),semantics="discovery_metadata_not_evidence")


def installed_index():
    from .theory_catalog import CATALOGS,package_payload
    from .library import THEOREMS,package_payload as core_package
    index=ResourceIndex()
    def add_package(name,package,theorems,concepts=(),laws=()):
        ref=dict(id=name,digest=digest(package))
        for key,(statement,proof) in theorems.items():
            rid=name+"/"+key
            index.register(ResourceDescriptor.from_dict(dict(resource_id=rid,kind="theorem",package=ref,
                title=key.replace("_"," "),summary="Installed universally quantified theorem; premises remain in its Lean type.",
                tags=[name,*concepts],input_contract=statement,output_contract="Conclusion of the elaborated theorem type",
                entrypoint=dict(mode="lean_template",name=rid),implementation_digest=digest(dict(statement=statement,proof=proof)))), (statement,proof))
        for kind,names in (("concept",concepts),("law",laws)):
            for key in names:
                index.register(ResourceDescriptor.from_dict(dict(resource_id=name+"/"+kind+"/"+key,kind=kind,package=ref,
                    title=key.replace("_"," "),summary="Package semantic declaration; adopting a law is a model choice, not a theorem proof.",
                    tags=[name],input_contract="See package definitions and selected context",
                    output_contract="Semantic declaration only",entrypoint=dict(mode="semantic_declaration",name=key))))
    core=core_package();sig=core["signature"]
    add_package("core.certified_theorems",core,THEOREMS,sig["concepts"],sig["laws"])
    for name,(theorems,concepts,laws) in sorted(CATALOGS.items()):
        add_package(name,package_payload(name),theorems,concepts,laws)
    # Explicit adapters; metadata does not execute/import a function by its string.
    from .coarse_graining import package_payload as moments_package
    from .textbook_models import MODELS,package_payload as model_package
    adapters=[
        ("mechanics.finite_moment_projection","horizon_link","physhorizon.coarse_graining.build_projection",moments_package(),
         ["micro_macro","质心","微宏","variance","closure"],
         "1..16 positive exact SI masses, positions, velocities and quadratic acceleration field; one specified microstate",
         "Mass-weighted projection; acceleration closure and discarded kinetic energy contracts, conditional on actual checker results"),
        ("horizon.scalar_triangle_chain","horizon_link","physhorizon.composition.ScalarChainLink",{"plugin":"horizon.scalar_triangle_chain","dialect":"physhorizon.link_chain/0.1"},
         ["composition","error","联络"],"Pinned adjacent compatible step requests; same context/domain, observable and units","Checked composed error contract and evidence DAG"),
        ("analysis.poisson_residual","computation","physhorizon.residual.ResidualPoissonLink",{"dialect":"physhorizon.poisson_residual/0.1"},
         ["poisson","residual","残差"],"Supported polynomial candidate, boundary conditions and continuous Poisson problem","A posteriori continuous error contract; candidate calculation alone is not proof"),
    ]
    for name,kind,entry,package,tags,inp,out in adapters:
        index.register(ResourceDescriptor.from_dict(dict(resource_id=name+"/adapter",kind=kind,package=dict(id=name,digest=digest(package)),
            title=name,summary=out,tags=tags,input_contract=inp,output_contract=out,entrypoint=dict(mode="python",name=entry))))
    for model in sorted(MODELS):
        rid="mechanics.textbook_models/"+model
        index.register(ResourceDescriptor.from_dict(dict(resource_id=rid,kind="model_builder",
            package=dict(id="mechanics.textbook_models",digest=digest(model_package(model))),title=model,
            summary="Explicit exact model builder; requires all physical parameters.",tags=["model",model],
            input_contract="All parameters required by the installed "+model+" model; no default tolerance",
            output_contract="Bundle for separate evaluation and replay",entrypoint=dict(mode="python",name="physhorizon.textbook_models.build_textbook_model"))))
    from .profiles import newtonian
    profile_package=dict(id="mechanics.newtonian",digest=newtonian().digest)
    index.register(ResourceDescriptor.from_dict(dict(resource_id="mechanics.newtonian/profile",kind="concept",package=profile_package,
        title="Newtonian theory profile",summary="Versioned explicit modeling conventions; not a theorem or source fact.",
        tags=["profile","newtonian"],input_contract="Galilean inertial Cartesian SI choices; dimensions 1..4 and a reference identity",
        output_contract="Deterministic profile expansion",entrypoint=dict(mode="python",name="physhorizon.newtonian"))))
    index.register(ResourceDescriptor.from_dict(dict(resource_id="mechanics.core_models/adapter",kind="model_builder",package=profile_package,
        title="Shared mechanics model builder",summary="Separate sourced scene, model definition, analytic candidate and checked result.",
        tags=["model","profile","newtonian","center_of_mass","rigid_body","constraint","observer"],input_contract="Pinned MechanicalModel, RigidModel or ComposedModel definition and explicit observation duration; optional independent candidate",
        output_contract="Bundle for actual Lean realization, nonempty behavior and supported representation/constraint/frame/center refinements",
        entrypoint=dict(mode="python",name="physhorizon.composed_mechanics.definition_from_dict"))))
    from .engine import default_registry
    from .lean_backend import _file_digest
    caps=default_registry(lean=False).capabilities()
    by_id={c["plugin_id"]:c for c in caps}
    for key,resource in list(index._resources.items()):
        row=resource.to_dict()
        if row["entrypoint"]["mode"]=="python":
            package_id=row["package"]["id"]
            if package_id in by_id:
                row["implementation_digest"]=by_id[package_id]["implementation_digest"]
            else:
                row["implementation_digest"]=_file_digest(__file__)
            index._resources[key]=ResourceDescriptor.from_dict(row)
    for cap in caps:
        name=cap["plugin_id"]
        if name+"/adapter" in index._resources:continue
        if "universal_theorem_plan" in cap["produces"]:continue
        if name.startswith(("horizon.","newtonian.")) or "projection" in name or "representation_bridge" in cap["produces"]:
            kind="horizon_link"
        elif any(x in cap["produces"] for x in ("physical_model_construction","model_construction")):
            kind="model_builder"
        else:kind="computation"
        index.register(ResourceDescriptor.from_dict(dict(resource_id=name+"/adapter",kind=kind,
            package=dict(id=name,digest=cap["implementation_digest"]),title=name,
            summary="Explicitly registered adapter; inspect dialect contract before invocation.",
            tags=list(cap["dialects"])+list(cap["produces"]),input_contract="Installed dialect: "+", ".join(cap["dialects"]),
            output_contract=", ".join(cap["produces"])+"; capability declarations are not evidence",
            entrypoint=dict(mode="python",name="Registry.negotiate:"+name),implementation_digest=cap["implementation_digest"])))
    from .theory_catalog import build_catalog
    from .textbook_models import build_textbook_model
    from .coarse_graining import build_projection
    from .library import DIALECT as core_dialect
    from .ir import Artifact,Bundle
    def theorem_request(catalog,key,args):
        require_fields(args,())
        if catalog!="core.certified_theorems":return build_catalog(catalog,[key])
        items={}
        def add(k,kind,p,refs=()):
            items[k]=Artifact.create(k,kind,core_dialect,p,[items[r].ref for r in refs])
        add("context","model_context",dict(mode="universal_theorems",assumptions="quantified_in_theorem_types"))
        add("package","theory_package",core_package())
        add("claim","claim",dict(context_ref="context",package_ref="package",theorem_id=key,
            checker_id="lean4.library_theorems",statement_id=key+".universal.v1",premise_refs=[]),["context","package"])
        add("acceptance","acceptance_spec",dict(context_ref="context",evidence_profile="formal_theorems",
            required_dimensions=["derivation","law_instantiation","model_consistency"],error_limits={},
            interval_rule="contained_disjoint_overlap",aggregation_rule="all_required_pass"),["context"])
        add("request","evaluation_request",dict(plugin_id="library.universal_theorems",context_ref="context",package_ref="package",
            claim_refs=["claim"],acceptance_ref="acceptance",observables=[]),["context","package","claim","acceptance"])
        return Bundle(tuple(items.values()),items["request"].ref)
    for key in list(index._templates):
        catalog,theorem=key.rsplit("/",1)
        index.register_builder(key,lambda args,c=catalog,t=theorem:theorem_request(c,t,args))
    for model in MODELS:
        def model_request(args,model=model):
            require_fields(args,("parameters",),("duration",))
            return build_textbook_model(model,args["parameters"],**({"duration":args["duration"]} if "duration" in args else {}))
        index.register_builder("mechanics.textbook_models/"+model,model_request)
    def moment_request(args):
        require_fields(args,("masses","positions","velocities","field"),("limits",))
        return build_projection(**args)
    index.register_builder("mechanics.finite_moment_projection/adapter",moment_request)
    def core_model_request(args):
        from .composed_mechanics import definition_from_dict
        require_fields(args,("definition","duration"),("candidate",))
        return definition_from_dict(args["definition"]).request(duration=args["duration"],**({"candidate":args["candidate"]}if"candidate"in args else{}))
    index.register_builder("mechanics.core_models/adapter",core_model_request)
    return index


def _run_metadata(backend,source,marker):
    status=backend.status()
    if not status["available"]:return dict(execution_state="pending",reason=status["reason"],rows=[])
    try:
        with tempfile.TemporaryDirectory(prefix="physhorizon-discovery-") as temp:
            path=Path(temp)/"Query.lean";path.write_text(source,encoding="utf-8")
            p=backend._run([backend._environment["lean"],"-j1",str(path)],env={"LEAN_PATH":backend._environment["LEAN_PATH"]})
        if p.returncode:
            return dict(execution_state="completed",reason="lean_rejected_query",rows=[],diagnostic=p.stdout[-6000:])
        rows=[json.loads(line.split(marker,1)[1]) for line in p.stdout.splitlines() if marker in line]
        return dict(execution_state="completed",reason="checked",rows=rows,environment_digest=status["environment_digest"],source_digest=digest({"source":source}))
    except subprocess.TimeoutExpired:return dict(execution_state="pending",reason="lean_timeout",rows=[])


def describe_theorems(index,resource_ids,backend=None):
    from .lean_backend import LeanBackend
    from .lean_scalar import HEADER
    if type(resource_ids) not in (list,tuple) or not resource_ids or any(type(x) is not str or not x for x in resource_ids) or len(resource_ids)!=len(set(resource_ids)):
        raise ValidationError("resource_query", "Select unique theorem resources")
    backend=backend or LeanBackend();source=HEADER+"open Matrix\n"
    for i,key in enumerate(resource_ids):
        statement,proof=index.template(key)
        source+=f"theorem reusable{i} : {statement} := {proof}\nphyshorizon_describe reusable{i} key {json.dumps(key,ensure_ascii=False)}\n"
    result=_run_metadata(backend,source,"PHYSHORIZON_DESCRIPTOR ")
    if result["reason"]=="checked":
        if len(result["rows"])!=len(resource_ids):raise ValidationError("descriptor_missing", "Lean did not export every requested type")
        for row in result["rows"]:
            resource=index.get(row["key"])
            row.update(resource_digest=resource.digest,package=resource.to_dict()["package"])
    result["export_digest"]=digest(result)
    return result


def match_theorem(index,resource_id,goal,context_source="",backend=None):
    """Trusted developer Lean source API. Never infer facts from ledger strings."""
    from .lean_backend import LeanBackend
    from .lean_scalar import HEADER,audit
    require_text(goal,"$.goal")
    if type(context_source) is not str:raise ValidationError("resource_query","Context source must be developer code")
    statement,proof=index.template(resource_id);backend=backend or LeanBackend()
    source=HEADER+"open Matrix\n"+context_source+f"\ntheorem reusable : {statement} := {proof}\ndef ReuseGoal : Prop := {goal}\n"
    result=_run_metadata(backend,source+"physhorizon_match reusable goal ReuseGoal\n","PHYSHORIZON_MATCH ")
    binding=digest(dict(resource_digest=index.get(resource_id).digest,goal=goal,context_source=context_source))
    if result["reason"]=="checked":
        if len(result["rows"])!=1:raise ValidationError("match_missing","Lean did not return exactly one match")
        result.update(result.pop("rows")[0])
        if result["complete"]:
            result["certificate"]=backend.check_source(audit(source,"ReuseGoal","by intros; apply reusable <;> assumption",binding),binding).to_dict()
            result["complete"]=result["certificate"]["verdict"]=="pass"
            result["kernel_checked"]=result["complete"]
    else:result.update(matched=None if result["execution_state"]=="pending" else False,complete=False,remaining_obligations=[])
    result.update(resource_id=resource_id,application_binding=binding,
        assumption_semantics="All caller hypotheses remain quantified; model adoption is not experimental certification")
    result["application_digest"]=digest(result)
    return result


def replay_application(index,resource_id,goal,recorded,context_source="",backend=None):
    """Re-run actual type matching/proof checks; never replay by hash alone."""
    expected=digest(dict(resource_digest=index.get(resource_id).digest,goal=goal,context_source=context_source))
    if (type(recorded) is not dict or recorded.get("application_binding")!=expected or
        recorded.get("application_digest")!=digest({k:v for k,v in recorded.items() if k!="application_digest"})):
        return dict(execution_state="stale",verdict=None,reason="application_input_or_record_changed")
    fresh=match_theorem(index,resource_id,goal,context_source,backend)
    if recorded.get("environment_digest") != fresh.get("environment_digest"):
        return dict(execution_state="stale",verdict=None,reason="lean_environment_changed")
    return dict(execution_state=fresh["execution_state"],
        verdict="pass" if fresh.get("complete") else None,fresh_application=fresh)


def find_contract_paths(contracts,source,target,max_hops=4,limit=20):
    """Bounded enumeration over caller-supplied scalar contracts, not an agent.
    Compatibility is exact. The resulting path/bound is only a proposal; this
    function does not accept evidence strings as proofs or execute plugins.
    """
    from .contracts import ErrorContract,compose_chain
    if not isinstance(source,ArtifactRef) or not isinstance(target,ArtifactRef):
        raise ValidationError("route_reference","Pinned source and target required")
    if type(max_hops) is not int or not 1<=max_hops<=12 or type(limit) is not int or not 1<=limit<=100:
        raise ValidationError("route_limits","Use 1..12 hops and 1..100 results")
    contracts=tuple(contracts)
    if len(contracts)>256 or any(not isinstance(c,ErrorContract) for c in contracts):
        raise ValidationError("route_contract","Supply at most 256 ErrorContracts")
    adjacency={}
    for c in sorted(contracts,key=lambda c:digest(c.to_dict())):
        adjacency.setdefault(c.source,[]).append(c)
    found=[];todo=[(source,(),frozenset((source,)))];expanded=0
    while todo and len(found)<limit:
        current,path,seen=todo.pop(0);expanded+=1
        if expanded>4096:
            return dict(paths=found,complete=False,reason="enumeration_limit",evidence_checked=False)
        for c in adjacency.get(current,[]):
            if c.target in seen:continue
            candidate=path+(c,)
            try:composed=compose_chain(candidate)
            except ValidationError:continue
            if c.target==target:
                found.append(dict(step_contract_digests=[digest(x.to_dict()) for x in candidate],
                    composed_contract=composed.to_dict(),execution_state="pending",verdict=None,
                    evidence_checked=False,requires="Re-execute step plugins and actual composition checker"))
                if len(found)>=limit:break
            elif len(candidate)<max_hops:
                todo.append((c.target,candidate,seen|{c.target}))
    return dict(paths=found,complete=not todo and len(found)<limit,reason="paths_proposed" if found else "no_compatible_path_found",
        evidence_checked=False,semantics="No path found is not a nonexistence theorem")
