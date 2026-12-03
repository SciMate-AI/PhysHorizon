"""Unified error-transformer algebra and a checked certificate-program dialect.

This module never accepts input verdicts as evidence. All leaf requests execute
again, and the combined mathematical conclusion is independently checked in Lean.
"""

from dataclasses import dataclass
from fractions import Fraction

from .acceptance import assess_budgets, validate_acceptance
from .assessment import CheckResult, aggregate
from .canonical import digest, require_fields, require_text
from .composition import _certificate, validate_evidence_closure
from .contracts import ErrorContract
from .errors import ValidationError
from .intervals import Interval, rational
from .ir import Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, absolute_range, audit, expression, literal, range_proof
from .plugins import Capability, check_claims
from .polynomial import add, compose, enclosure, magnitude, polynomial, scale
from .quantities import dimension_unit, unit_dimension

DIALECT = "physhorizon.certificate_program/0.1"
PLUGIN_ID = "certificate.affine_program"
CHECKER_ID = "lean4.certificate_program"
STATEMENT_ID = "certificate_program_denotation_bound.v1"


@dataclass(frozen=True)
class ErrorTransformer:
    gain: Fraction
    offset: Fraction
    input_unit: str
    output_unit: str

    def __post_init__(self):
        if any(not isinstance(x, Fraction) or x < 0 for x in (self.gain,self.offset)):
            raise ValidationError("invalid_transformer", "Use nonnegative exact gains/offsets")
        unit_dimension(self.input_unit)
        unit_dimension(self.output_unit)

    @classmethod
    def identity(cls, unit):
        return cls(Fraction(1),Fraction(0),unit,unit)

    def apply(self, error):
        if not isinstance(error,Fraction) or error < 0:
            raise ValidationError("invalid_bound", "Input error must be a nonnegative Fraction")
        return self.gain*error+self.offset

    def then(self, other):
        if not isinstance(other,ErrorTransformer) or self.output_unit != other.input_unit:
            raise ValidationError("unit_mismatch", "Transformer intermediate units must match")
        return ErrorTransformer(other.gain*self.gain,other.gain*self.offset+other.offset,self.input_unit,other.output_unit)

    @property
    def gain_unit(self):
        return dimension_unit(tuple(b-a for a,b in zip(unit_dimension(self.input_unit),unit_dimension(self.output_unit))))

    def to_dict(self):
        return {"gain":str(self.gain),"offset":str(self.offset),"input_unit":self.input_unit,
                "output_unit":self.output_unit,"gain_unit":self.gain_unit}


def package_payload():
    return {"package_id":"core.certificate_program","version":"0.1.0",
            "rules":["polynomial_leaf","triangle","restrict","transport","cover","evolve"],
            "semantics":"pointwise_real_maps_with_affine_error_transformers","statement_id":STATEMENT_ID}


def polynomial_gain(values, radius):
    """A conservative Horner Lipschitz constant, valid for every finite degree."""
    gain, bound = Fraction(0),Fraction(0)
    for coefficient in reversed(values):
        gain = bound+radius*gain
        bound = abs(coefficient)+radius*bound
    return gain


def same_polynomial(a,b):
    return not any(add(a,scale(b,Fraction(-1))))


class CertificateProgramLink:
    def __init__(self,implementation_digest):
        self.capability=Capability(PLUGIN_ID,"0.1.0",implementation_digest,(DIALECT,),
            ("evidence_composition","domain_restriction","lipschitz_propagation","conditional_error_contract"),
            ("pinned_leaf_requests","exact_polynomial_reconstruction","si_quantity_checker"))

    def validate(self,bundle):
        request=bundle.resolve(bundle.request_ref); p=request.payload
        require_fields(p,("plugin_id","context_ref","source_view_ref","target_view_ref","link_ref","acceptance_ref","observables"),("plugin_requirements",))
        if request.dialect!=DIALECT or p["plugin_id"]!=PLUGIN_ID or p["observables"]!=["value"]:
            raise ValidationError("unsupported_request","Certificate programs return one value bound")
        link=bundle.get(p["link_ref"],"horizon_link"); lp=link.payload
        require_fields(lp,("plugin_id","context_ref","source_view_ref","target_view_ref","package_ref","domain_ref","nodes","root_id","claim_ref"))
        if any(lp[k]!=p[k] for k in ("plugin_id","context_ref","source_view_ref","target_view_ref")):
            raise ValidationError("link_mismatch","Program endpoints differ")
        package=bundle.get(lp["package_ref"],"theory_package")
        if package.payload!=package_payload():raise ValidationError("package_mismatch","Program semantics differ")
        context=bundle.get(p["context_ref"],"model_context")
        cp=context.payload
        require_fields(cp,("coordinate","input_unit","assumptions"))
        require_text(cp["coordinate"],"coordinate");unit_dimension(cp["input_unit"])
        if cp["assumptions"]!=["explicit_total_polynomial_maps"]:
            raise ValidationError("context_mismatch","Declare the model-map semantics")
        def domain(identity):
            d=bundle.get(identity,"domain");dp=d.payload
            require_fields(dp,("context_ref","coordinate","unit","interval"));require_fields(dp["interval"],("lower","upper"))
            if dp["context_ref"]!=context.id or dp["coordinate"]!=cp["coordinate"] or dp["unit"]!=cp["input_unit"]:
                raise ValidationError("domain_mismatch","Program domain scope differs")
            return d,Interval(rational(dp["interval"]["lower"]),rational(dp["interval"]["upper"]))
        views={}
        def view(identity):
            if identity in views:return views[identity]
            v=bundle.get(identity,"model_view");vp=v.payload
            require_fields(vp,("context_ref","coefficients","unit","coefficient_units"))
            if vp["context_ref"]!=context.id:raise ValidationError("context_mismatch","Program view context differs")
            values=polynomial(vp["coefficients"]);xd=unit_dimension(cp["input_unit"]);yd=unit_dimension(vp["unit"])
            if type(vp["coefficient_units"])is not list or len(vp["coefficient_units"])!=len(vp["coefficients"]):
                raise ValidationError("dimension_mismatch","Every map coefficient needs a unit")
            for i,unit in enumerate(vp["coefficient_units"]):
                if unit_dimension(unit)!=tuple(y-i*x for x,y in zip(xd,yd)):raise ValidationError("dimension_mismatch","Map coefficient unit differs")
            views[identity]=(v,values,vp["unit"]);return views[identity]
        raw=lp["nodes"]
        if type(raw)is not list or not 1<=len(raw)<=64:raise ValidationError("invalid_program","Declare 1..64 ordered nodes")
        nodes={};leaves=[]
        for item in raw:
            if type(item)is not dict:raise ValidationError("invalid_program","Node must be an object")
            identity=require_text(item.get("id"),"node.id");rule=item.get("rule")
            if identity in nodes:raise ValidationError("duplicate_node","Program node IDs must be unique")
            common=("id","rule","source_view_ref","target_view_ref","domain_ref")
            extras={"leaf":("request_ref","contribution_id"),"triangle":("left_id","right_id"),
                    "restrict":("parent_id",),"transport":("parent_id","map_coefficients","input_unit","output_unit","coefficient_units"),
                    "cover":("cell_ids",),"evolve":("parent_id","steps")}
            if type(rule)is not str or rule not in extras:raise ValidationError("unknown_rule","Unknown certificate rule")
            require_fields(item,common+extras[rule])
            source,f,unit=view(item["source_view_ref"]);target,g,target_unit=view(item["target_view_ref"])
            if unit!=target_unit:raise ValidationError("unit_mismatch","Program endpoint units differ")
            d,D=domain(item["domain_ref"]);parents=[]
            def parent(key):
                if type(key)is not str or key not in nodes:raise ValidationError("program_order","Only preceding nodes can be premises")
                parents.append(key);return nodes[key]
            base=dict(id=identity,rule=rule,source=source,target=target,f=f,g=g,unit=unit,domain=d,D=D,raw=item)
            if rule=="leaf":
                leaf=bundle.get(item["request_ref"],"evaluation_request")
                from .scalar import DIALECT as LEAF_DIALECT,ScalarPolynomialLink
                if leaf.dialect!=LEAF_DIALECT:raise ValidationError("unsupported_leaf","Install a semantic projection for this leaf dialect")
                o=ScalarPolynomialLink(self.capability.implementation_digest).validate(Bundle(bundle.artifacts,leaf.ref))
                if o["requested"]!=D or o["context"].payload["coordinate"]!=cp["coordinate"] or o["context"].payload["input_unit"]!=cp["input_unit"]:
                    raise ValidationError("domain_mismatch","Leaf projection changes coordinate/domain")
                if (not same_polynomial(compose(o["q"],o["f"]),f) or not same_polynomial(compose(o["q"],o["g"]),g) or o["observable"].payload["output_unit"]!=unit):
                    raise ValidationError("interpretation_mismatch","Leaf output is not the declared program map")
                from .scalar import calculate
                error=calculate(o)["output_bound"]
                contribution=require_text(item["contribution_id"],"contribution")
                base.update(error=error,contributions=(contribution,),transformer=ErrorTransformer(Fraction(1),Fraction(0),unit,unit),leaf=leaf)
                leaves.append(leaf)
            elif rule=="triangle":
                a=parent(item["left_id"]);b=parent(item["right_id"])
                if a["target"].ref!=b["source"].ref or a["source"].ref!=source.ref or b["target"].ref!=target.ref:
                    raise ValidationError("intermediate_mismatch","Triangle endpoints must match exact model versions")
                if any(n["domain"].ref!=d.ref or n["unit"]!=unit for n in (a,b)):
                    raise ValidationError("domain_mismatch","Restrict before composing different domains")
                if set(a["contributions"])&set(b["contributions"]):raise ValidationError("duplicate_contribution","Triangle would count a contribution twice")
                base.update(error=a["error"]+b["error"],contributions=a["contributions"]+b["contributions"])
            elif rule=="restrict":
                a=parent(item["parent_id"])
                if a["source"].ref!=source.ref or a["target"].ref!=target.ref or not a["D"].lower<=D.lower<=D.upper<=a["D"].upper:
                    raise ValidationError("domain_not_covered","Restriction requires identical models and a subdomain")
                base.update(error=a["error"],contributions=a["contributions"])
            elif rule=="transport":
                a=parent(item["parent_id"]);q=polynomial(item["map_coefficients"])
                if a["domain"].ref!=d.ref or item["input_unit"]!=a["unit"] or item["output_unit"]!=unit:
                    raise ValidationError("unit_mismatch","Transport domain or units differ")
                xd,yd=unit_dimension(a["unit"]),unit_dimension(unit)
                if type(item["coefficient_units"])is not list or len(item["coefficient_units"])!=len(item["map_coefficients"]):
                    raise ValidationError("dimension_mismatch","Every observable coefficient needs a unit")
                for i,u in enumerate(item["coefficient_units"]):
                    if unit_dimension(u)!=tuple(y-i*x for x,y in zip(xd,yd)):raise ValidationError("dimension_mismatch","Observable coefficient unit differs")
                if not same_polynomial(compose(q,a["f"]),f) or not same_polynomial(compose(q,a["g"]),g):raise ValidationError("interpretation_mismatch","Transport models must equal the actual composed maps")
                M=max(magnitude(enclosure(a["f"],D)),magnitude(enclosure(a["g"],D)))
                L=polynomial_gain(q,M);t=ErrorTransformer(L,Fraction(0),a["unit"],unit)
                base.update(error=t.apply(a["error"]),contributions=a["contributions"],q=q,M=M,L=L,transformer=t)
            elif rule=="evolve":
                a=parent(item["parent_id"]);steps=item["steps"]
                if a["domain"].ref!=d.ref or a["unit"]!=unit:
                    raise ValidationError("domain_mismatch","Evolution preserves coordinate and units")
                if type(steps)is not list or not 1<=len(steps)<=64:
                    raise ValidationError("invalid_evolution","Declare 1..64 affine one-step dynamics")
                ff,gg,error=a["f"],a["g"],a["error"];total=ErrorTransformer.identity(unit);history=[];contributions=list(a["contributions"])
                for step in steps:
                    require_fields(step,("gain","source_offset","target_offset","unit","contribution_id"))
                    if step["unit"]!=unit:raise ValidationError("unit_mismatch","Evolution offsets use the state unit")
                    cid=require_text(step["contribution_id"],"step.contribution_id")
                    if cid in contributions:raise ValidationError("duplicate_contribution","Evolution local errors need distinct contributions")
                    contributions.append(cid)
                    gain,b,c=(rational(step[k])for k in ("gain","source_offset","target_offset"))
                    ff=add(scale(ff,gain),(b,));gg=add(scale(gg,gain),(c,))
                    t=ErrorTransformer(abs(gain),abs(b-c),unit,unit)
                    error=t.apply(error);total=total.then(t)
                    history.append(dict(gain=gain,b=b,c=c,f=ff,g=gg,error=error,transformer=t))
                if not same_polynomial(ff,f)or not same_polynomial(gg,g):
                    raise ValidationError("interpretation_mismatch","Evolution endpoints differ from reconstructed dynamics")
                base.update(error=error,contributions=tuple(contributions),steps=history,transformer=total)
            else:
                ids=item["cell_ids"]
                if type(ids)is not list or not ids or any(type(k)is not str for k in ids)or len(set(ids))!=len(ids):raise ValidationError("invalid_cover","Declare unique cell nodes")
                cells=[parent(key)for key in ids]
                if any(c["source"].ref!=source.ref or c["target"].ref!=target.ref for c in cells):raise ValidationError("interpretation_mismatch","Cover endpoints differ")
                intervals=sorted((c["D"].lower,c["D"].upper)for c in cells);cursor=D.lower
                for lo,hi in intervals:
                    if lo>D.upper:break
                    if lo>cursor:raise ValidationError("domain_not_covered","A gap remains between certified cells")
                    cursor=max(cursor,hi)
                if cursor<D.upper:raise ValidationError("domain_not_covered","Cells do not cover requested domain")
                base.update(error=max(c["error"]for c in cells),contributions=tuple(sorted({x for c in cells for x in c["contributions"]})))
            base["parents"]=parents;nodes[identity]=base
        root=nodes.get(require_text(lp["root_id"],"root_id"))
        if root is None or root["source"].id!=p["source_view_ref"]or root["target"].id!=p["target_view_ref"]or root["domain"].id!=lp["domain_ref"]:
            raise ValidationError("root_mismatch","Program root differs from request")
        visited=set()
        def visit(key):
            if key in visited:return
            visited.add(key)
            for k in nodes[key]["parents"]:visit(k)
        visit(root["id"])
        if visited!=set(nodes):raise ValidationError("unused_program_node","All program nodes must support the root")
        claim=bundle.get(lp["claim_ref"],"claim");expected={k:v for k,v in lp.items()if k not in ("plugin_id","claim_ref")}
        expected.update(theorem_id="certificate_program",checker_id=CHECKER_ID,statement_id=STATEMENT_ID,premise_refs=[])
        if claim.payload!=expected:raise ValidationError("claim_mismatch","Program proof binding differs")
        acceptance=validate_acceptance(bundle,p["acceptance_ref"],context.id,["value"],{"value":root["unit"]})
        relevant=[link,package,context,claim]+[v[0]for v in views.values()]+[n["domain"]for n in nodes.values()]
        if any(a.dialect!=DIALECT for a in relevant):raise ValidationError("dialect_mismatch","Program objects must use the installed semantics")
        return dict(request=request,link=link,context=context,package=package,nodes=nodes,root=root,views=views,leaves=leaves,claim=claim,acceptance=acceptance)

    def instantiate_and_check(self,bundle,checkers,precision=60):
        o=self.validate(bundle);outputs=[];certificates={}
        for leaf in o["leaves"]:
            plugin=checkers.negotiate(leaf.payload["plugin_id"])
            if plugin is None:
                outputs.append({"dimensions":{"derivation":CheckResult.pending("leaf_plugin_missing")}});continue
            result=plugin.instantiate_and_check(Bundle(bundle.artifacts,leaf.ref),checkers,precision);outputs.append(result)
            for c in result["theorem_certificates"]+result.get("composition_certificates",[]):certificates[c["certificate_digest"]]=c
        leaf_status=aggregate({str(i):out["dimensions"]["derivation"]for i,out in enumerate(outputs)},[str(i)for i in range(len(outputs))])
        _,checked,own=check_claims(bundle,[o["claim"].id],checkers)
        combined=aggregate({"leaves":leaf_status,"calculus":checked},["leaves","calculus"])
        for c in own:certificates[c["certificate_digest"]]=c
        root=o["root"];premises=[c["certificate_digest"]for c in certificates.values()]
        contract=ErrorContract(root["source"].ref,root["target"].ref,o["context"].ref,root["domain"].ref,
            "program:value",root["unit"],"absolute_difference",root["error"],(o["claim"].ref,),tuple(premises),contribution_ids=tuple(sorted(root["contributions"])))
        node=_certificate("unified_certificate_program",{"request_ref":o["request"].ref.to_dict(),"contract":contract.to_dict()},combined,
            [bundle.get(k).ref.to_dict()for k in bundle.closure(o["request"].id)],premises,self.capability.to_dict())
        dimensions={"model_consistency":CheckResult.passed(method="typed_program_and_exact_model_maps"),
                    "law_instantiation":CheckResult.passed(method="installed_composition_rules"),"derivation":combined,
                    "horizon_link":combined,"numeric_enclosure":CheckResult.passed(method="exact_transformer_evaluation")}
        dimensions.update(assess_budgets({"value":Interval(Fraction(0),root["error"])},o["acceptance"],{"value":root["unit"]},combined,precision))
        from dataclasses import replace
        published=replace(contract,evidence_refs=contract.evidence_refs+(node["certificate_digest"],))
        all_c=list(certificates.values())+[node]
        return {"dimensions":dimensions,"contracts":[published.to_dict()],"enclosures":{"value_error_bound":Interval.point(root["error"]).to_dict(root["unit"],precision)},
            "theorem_certificates":[c for c in certificates.values()if "claim"in c],
            "composition_certificates":[c for c in all_c if "claim"not in c],
            "evidence_closure":validate_evidence_closure(all_c,[node["certificate_digest"]]),
            "certificate_program":[{"id":n["id"],"rule":n["rule"],"error":str(n["error"]),"unit":n["unit"],
                "transformer":n["transformer"].to_dict()if "transformer"in n else None}for n in o["nodes"].values()]}


class LeanCertificateProgramChecker:
    def __init__(self,backend=None):
        self.backend=backend if backend is not None else LeanBackend()
        self.capability=Capability(CHECKER_ID,"0.1.0",digest({"source":_file_digest(__file__),"environment":self.backend.status()}),
            (DIALECT,),("formal_proof",),("lean_kernel","fixed_certificate_interpreter","polynomial_leaf_recheck"))

    def check(self,claim,bundle,premise_results):
        o=CertificateProgramLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref!=o["claim"].ref or premise_results:raise ValidationError("claim_mismatch","Unexpected certificate proof")
        return self.backend.check_source(program_source(o,claim.digest),claim.digest)


def program_source(o,binding):
    source=HEADER+"open PhysHorizon.Approximation\n";names={}
    for i,(identity,(_,values,_))in enumerate(o["views"].items()):
        names[identity]=f"v{i}";source+=f"def v{i} (x : ℝ) : ℝ := {expression(values)}\n"
    node_names={}
    for i,n in enumerate(o["nodes"].values()):
        name=f"n{i}";node_names[n["id"]]=name
        f,g=(names[n[k].id]for k in ("source","target"));lo,hi=literal(n["D"].lower),literal(n["D"].upper);e=literal(n["error"])
        source+=f"def {name}Domain : Set ℝ := Set.Icc {lo} {hi}\n"
        rule=n["rule"];parents=[o["nodes"][k]for k in n["parents"]];pn=[node_names[k]for k in n["parents"]]
        if rule=="leaf":
            difference=add(n["f"],scale(n["g"],Fraction(-1)))
            code,I=range_proof(name+"Diff",difference,n["D"]);source+=code
            source+=f"theorem {name}Leaf (x : ℝ) (hx : x ∈ {name}Domain) : |{f} x-{g} x| ≤ {e} := by\n  have h := {name}DiffRange x hx\n  have he : {f} x-{g} x = {name}Diff x := by simp only [{f},{g},{name}Diff] <;> ring\n  rw [he]\n  exact abs_le.mpr ⟨(by norm_num : -{e} ≤ {literal(I.lower)}).trans h.1,h.2.trans (by norm_num)⟩\n"
            body=f"by intro x hx; simpa only [Real.dist_eq] using {name}Leaf x hx"
        elif rule=="triangle":
            body=f"by convert PhysHorizon.Approximation.triangle {pn[0]}Bound {pn[1]}Bound using 1 <;> norm_num [{pn[0]}Domain,{pn[1]}Domain,{name}Domain]"
        elif rule=="restrict":
            body=f"by apply PhysHorizon.Approximation.restrict {pn[0]}Bound; intro x hx; dsimp [{name}Domain] at hx; dsimp [{pn[0]}Domain]; constructor <;> linarith [hx.1,hx.2]"
        elif rule=="evolve":
            parent=parents[0];previous=pn[0]+"Derivation"
            pf,pg=(names[parent[k].id]for k in ("source","target"));pe=parent["error"]
            for j,step in enumerate(n["steps"]):
                sn=f"{name}S{j}";a,b,c=(literal(step[k])for k in ("gain","b","c"))
                L,delta=literal(abs(step["gain"])),literal(abs(step["b"]-step["c"]))
                sf,sg=sn+"F",sn+"G";se=literal(step["error"])
                source+=f"def {sf} (x : ℝ) := {expression(step['f'])}\ndef {sg} (x : ℝ) := {expression(step['g'])}\n"
                source+=f"def {sn}Q (x : ℝ) := {a}*x+{b}\ndef {sn}R (x : ℝ) := {a}*x+{c}\n"
                source+=f"theorem {sn}IdF : {sf} = {sn}Q ∘ {pf} := by funext x; simp only [Function.comp_apply,{sf},{sn}Q,{pf}] <;> ring\n"
                source+=f"theorem {sn}IdG : {sg} = {sn}R ∘ {pg} := by funext x; simp only [Function.comp_apply,{sg},{sn}R,{pg}] <;> ring\n"
                source+=f"theorem {sn}Derivation : Derivation ℝ {name}Domain {sf} {sg} {se} := by\n  have h : Derivation ℝ {name}Domain ({sn}Q ∘ {pf}) ({sn}R ∘ {pg}) ({L}*{literal(pe)}+{delta}) := by\n    apply Derivation.transport (C := Set.univ) (show Derivation ℝ {name}Domain {pf} {pg} {literal(pe)} from {previous}) (by norm_num)\n    · intro x _; trivial\n    · intro x _; trivial\n    · intro u _ v _\n      have he : ({a}*u+{b})-({a}*v+{b}) = {a}*(u-v) := by ring\n      simp only [Real.dist_eq,{sn}Q,he,abs_mul]\n      norm_num\n    · intro x _\n      have he : ({a}*x+{b})-({a}*x+{c}) = {b}-{c} := by ring\n      simp only [Real.dist_eq,{sn}Q,{sn}R,he]\n      norm_num\n  rw [{sn}IdF,{sn}IdG]\n  convert h using 1 <;> norm_num\n"
                previous,pf,pg,pe=sn+"Derivation",sf,sg,step["error"]
            source+=f"theorem {name}Evolution : Derivation ℝ {name}Domain {f} {g} {e} := by\n  have hf : {f} = {pf} := by funext x; simp only [{f},{pf}] <;> ring\n  have hg : {g} = {pg} := by funext x; simp only [{g},{pg}] <;> ring\n  rw [hf,hg]\n  exact {previous}\n"
            body=f"{name}Evolution.sound"
        elif rule=="cover":
            body="by\n  intro x hx\n  dsimp ["+name+"Domain] at hx\n"
            for j,(p,prev)in enumerate(zip(parents,pn)):
                pl,ph=literal(p["D"].lower),literal(p["D"].upper)
                body+=f"  by_cases h{j} : {pl} ≤ x ∧ x ≤ {ph}\n  · exact ({prev}Bound x h{j}).trans (by norm_num)\n"
            body+="  exfalso\n  push Not at *\n  grind"
        else:
            parent=parents[0];prev=pn[0];pf,pg=(names[parent[k].id]for k in ("source","target"));M=literal(n["M"]);L=literal(n["L"])
            for suffix,values in (("F",parent["f"]),("G",parent["g"])):
                code,I=range_proof(name+suffix,values,n["D"]);source+=code
                source+=f"theorem {name}{suffix}Magnitude (x : ℝ) (hx : x ∈ {name}Domain) : |{name}{suffix} x| ≤ {M} := by\n  have h := {name}{suffix}Range x hx\n  exact abs_le.mpr ⟨(by norm_num : -{M} ≤ {literal(I.lower)}).trans h.1,h.2.trans (by norm_num)⟩\n"
            # Use a derivative-based global polynomial Lipschitz certificate,
            # checking its derivative polynomial and conservative interval bound.
            from .polynomial import derivative
            q=n["q"];dq=derivative(q);C=Interval(-n["M"],n["M"]);derivI=enclosure(dq,C)
            # polynomial_gain is a proven divided-difference upper bound; the
            # derivative Horner bound is no larger than that chosen constant.
            for suffix,values in (("Q",q),("DQ",dq)):
                code,_=range_proof(name+suffix,values,C);source+=code
            from .lean_scalar import derivative_proof
            source+=derivative_proof(name+"Q",q,name+"DQ")
            source+=f"theorem {name}Lip : ∀ a ∈ Set.Icc (-{M}) {M}, ∀ b ∈ Set.Icc (-{M}) {M}, |{name}Q a-{name}Q b| ≤ {L} * |a-b| := by\n  apply derivative_transport\n  · intro x _; exact ({name}QDerivative x).differentiableAt\n  · intro x hx\n    rw [({name}QDerivative x).deriv, Real.norm_eq_abs]\n    have h := {name}DQRange x (by norm_num at hx ⊢; exact hx)\n    exact abs_le.mpr ⟨(by norm_num : -{L} ≤ {literal(derivI.lower)}).trans h.1,h.2.trans (by norm_num)⟩\n"
            source+=f"theorem {name}IdentityF (x : ℝ) : {f} x = {name}Q ({pf} x) := by simp only [{f},{name}Q,{pf}] <;> ring\n"
            source+=f"theorem {name}IdentityG (x : ℝ) : {g} x = {name}Q ({pg} x) := by simp only [{g},{name}Q,{pg}] <;> ring\n"
            body=f"by\n  intro x hx\n  have hF : |{pf} x| ≤ {M} := by simpa only [{pf},{name}F] using {name}FMagnitude x hx\n  have hG : |{pg} x| ≤ {M} := by simpa only [{pg},{name}G] using {name}GMagnitude x hx\n  have h := {name}Lip ({pf} x) (abs_le.mp hF) ({pg} x) (abs_le.mp hG)\n  have hp := {prev}Bound x hx\n  rw [Real.dist_eq] at hp ⊢\n  rw [{name}IdentityF,{name}IdentityG]\n  calc\n    _ ≤ {L} * |{pf} x-{pg} x| := h\n    _ ≤ {L} * {literal(parent['error'])} := mul_le_mul_of_nonneg_left hp (by norm_num)\n    _ = {e} := by norm_num"
        source+=f"theorem {name}BoundDirect : Bound {name}Domain {f} {g} {e} := {body}\n"
        if rule=="triangle":
            deriv=f"by convert Derivation.triangle {pn[0]}Derivation {pn[1]}Derivation using 1 <;> norm_num [{pn[0]}Domain,{pn[1]}Domain,{name}Domain]"
        elif rule=="restrict":
            deriv=f"by apply Derivation.restrict {pn[0]}Derivation; intro x hx; dsimp [{name}Domain] at hx; dsimp [{pn[0]}Domain]; constructor <;> linarith [hx.1,hx.2]"
        elif rule=="evolve":
            deriv=name+"Evolution"
        elif rule=="transport":
            deriv=f"by\n  have h : Derivation ℝ {prev}Domain ({name}Q ∘ {pf}) ({name}Q ∘ {pg}) ({L} * {literal(parent['error'])}+0) := by\n    apply Derivation.transport (C := Set.Icc (-{M}) {M}) {prev}Derivation (by norm_num)\n    · intro x hx; have h := {name}FMagnitude x hx; simpa only [Set.mem_Icc,{pf},{name}F] using abs_le.mp h\n    · intro x hx; have h := {name}GMagnitude x hx; simpa only [Set.mem_Icc,{pg},{name}G] using abs_le.mp h\n    · intro a ha b hb; simpa only [Real.dist_eq] using {name}Lip a ha b hb\n    · intro x _; simp\n  have hf : {f} = {name}Q ∘ {pf} := funext {name}IdentityF\n  have hg : {g} = {name}Q ∘ {pg} := funext {name}IdentityG\n  rw [hf,hg]\n  convert h using 1 <;> norm_num [{name}Domain,{prev}Domain]"
        elif rule=="cover":
            cells="["+",".join(p+"Domain"for p in pn)+"]"
            deriv=f"by\n  apply Derivation.cover (cells := {cells})\n  · intro x hx\n    dsimp [{name}Domain] at hx\n"
            for j,(p,prev)in enumerate(zip(parents,pn)):
                pl,ph=literal(p["D"].lower),literal(p["D"].upper)
                deriv+=f"    by_cases h{j} : {pl} ≤ x ∧ x ≤ {ph}\n    · exact ⟨{prev}Domain,by simp,h{j}⟩\n"
            deriv+="    exfalso\n    push Not at *\n    grind\n  · intro C hC\n    simp only [List.mem_cons,List.not_mem_nil,or_false] at hC\n"
            for j,prev in enumerate(pn):
                if j<len(pn)-1:deriv+=f"    rcases hC with hC | hC\n    · subst C; exact Derivation.weaken {prev}Derivation (by norm_num)\n"
                else:deriv+=f"    subst C; exact Derivation.weaken {prev}Derivation (by norm_num)"
        else:
            deriv=f"Derivation.leaf {name}BoundDirect"
        source+=f"theorem {name}Derivation : Derivation ℝ {name}Domain {f} {g} {e} := {deriv}\n"
        source+=f"theorem {name}Bound : Bound {name}Domain {f} {g} {e} := {name}Derivation.sound\n"
    root=o["root"];name=node_names[root["id"]];f,g=(names[root[k].id]for k in ("source","target"))
    bound=f"Bound {name}Domain {f} {g} {literal(root['error'])}"
    derivation=f"Derivation ℝ {name}Domain {f} {g} {literal(root['error'])}"
    behavior=f"∀ o ∈ (mapModel {name}Domain {f}).behavior, ∃ p ∈ (mapModel {name}Domain {g}).behavior, dist o p ≤ {literal(root['error'])}"
    proof=f"⟨{name}Bound,{name}Derivation,PhysHorizon.Modeling.approximation_sound (modelApproximation {name}Bound)⟩"
    return audit(source,f"({bound}) ∧ ({derivation}) ∧ ({behavior})",proof,binding)
