"""Typed scenario elaboration and a proof-producing polynomial model constructor.

Relational truth comes from explicit context facts. Mathematical realizations are
checked independently: every law and horizon predicate is proved on the full domain.
"""

from fractions import Fraction

from .acceptance import validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields, require_text
from .composition import validate_evidence_closure
from .errors import ValidationError
from .intervals import Interval, rational
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, derivative_proof, literal, range_proof
from .plugins import Capability, check_claims
from .polynomial import add, derivative, enclosure, mul, polynomial, scale
from .quantities import QuantityValue, unit_dimension
from .scenario import Formula, Vocabulary, conjunction, entity_table, validate_interpretation

DIALECT = "physhorizon.modeling/0.1"
PLUGIN_ID = "model.typed_constructor"
CHECKER_ID = "lean4.typed_model"
STATEMENT_ID = "typed_scenario_compilation_and_model_realization.v1"


def package_payload(vocabulary):
    """The package extends the relational signature, not the installed proof code."""
    v = vocabulary if isinstance(vocabulary, Vocabulary) else Vocabulary.from_dict(vocabulary)
    return {"package_id": "core.typed_model", "version": "0.1.0", "signature": v.to_dict(),
            "semantics": "open_world_relations_and_real_polynomial_equations.v1", "statement_id": STATEMENT_ID}


def compile_term(term, environment, depth=0):
    """Return (exact polynomial, SI dimension). No inference from missing values."""
    if depth > 32 or type(term) is not dict:
        raise ValidationError("invalid_term", "Expected a finite scalar term")
    if "var" in term:
        require_fields(term, ("var",))
        name = require_text(term["var"], "variable")
        if name not in environment:
            raise ValidationError("unbound_variable", "Undeclared model variable: " + name)
        return environment[name]
    if "value" in term:
        require_fields(term, ("value", "unit"))
        return (rational(term["value"]),), unit_dimension(term["unit"])
    require_fields(term, ("op", "args"))
    op, args = term["op"], term["args"]
    arities = {"add": 2, "sub": 2, "mul": 2, "neg": 1}
    if type(op) is not str or op not in arities or type(args) is not list or len(args) != arities[op]:
        raise ValidationError("invalid_term", "Unsupported term operator or arity")
    left, ld = compile_term(args[0], environment, depth+1)
    if op == "neg":
        return scale(left, Fraction(-1)), ld
    right, rd = compile_term(args[1], environment, depth+1)
    if op == "mul":
        result, dim = mul(left, right), tuple(a+b for a,b in zip(ld, rd))
    else:
        if ld != rd:
            raise ValidationError("dimension_mismatch", "Cannot equate/add scalar terms with different dimensions")
        result, dim = add(left, scale(right, Fraction(-1) if op == "sub" else Fraction(1))), ld
    if len(result) > 25:
        raise ValidationError("term_degree", "Compiled term degree exceeds 24")
    return result, dim


def _truth_formulas(records, vocabulary, entities, bundle):
    if type(records) is not list or len(records) > 128:
        raise ValidationError("invalid_assertions", "Expected at most 128 assertions")
    formulas, ids = [], set()
    for record in records:
        require_fields(record, ("id", "formula", "source_refs", "epistemic_role"))
        identity = require_text(record["id"], "assertion.id")
        if identity in ids:
            raise ValidationError("duplicate_assertion", "Duplicate assertion")
        ids.add(identity)
        if record["epistemic_role"] not in ("user_asserted", "measured", "estimated", "inferred", "proposed", "model_specification"):
            raise ValidationError("invalid_assertion", "Declare an epistemic role")
        if type(record["source_refs"]) is not list or not record["source_refs"]:
            raise ValidationError("missing_source", "Each assertion requires explicit provenance")
        for source in record["source_refs"]:
            bundle.get(source, "source")
        formulas.append(Formula.from_dict(record["formula"]).check_type(vocabulary, entities))
    return conjunction(formulas)


class TypedModelLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("typed_scenario", "model_construction", "semantic_compilation", "law_instance_check"),
            ("typed_relational_decoder", "explicit_context_facts", "si_quantity_checker"))

    def validate(self, bundle):
        request = bundle.resolve(bundle.request_ref)
        p = request.payload
        require_fields(p, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        if request.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or p["observables"] != []:
            raise ValidationError("unsupported_request", "A model construction request has no error budget")
        link = bundle.get(p["link_ref"], "horizon_link")
        lp = link.payload
        require_fields(lp, ("plugin_id", "context_ref", "scenario_ref", "model_ref", "package_ref", "claim_ref"))
        if lp["plugin_id"] != PLUGIN_ID or lp["context_ref"] != p["context_ref"] or lp["model_ref"] != p["target_view_ref"] or lp["scenario_ref"] != p["source_view_ref"]:
            raise ValidationError("link_mismatch", "Model construction scope differs")
        package = bundle.get(lp["package_ref"], "theory_package")
        vocabulary = Vocabulary.from_dict(package.payload.get("signature"))
        if package.payload != package_payload(vocabulary):
            raise ValidationError("package_mismatch", "Unrecognized model semantics")
        scenario = bundle.get(lp["scenario_ref"], "scenario")
        sp = scenario.payload
        require_fields(sp, ("package_ref", "source_refs", "entities", "assertions", "parameter_slots"))
        if sp["package_ref"] != package.id or type(sp["parameter_slots"]) is not dict:
            raise ValidationError("scenario_mismatch", "Scenario signature or parameter slots differ")
        for value in sp["parameter_slots"].values():
            QuantityValue.from_dict(value)
        entities = entity_table(sp["entities"], vocabulary)
        original = _truth_formulas(sp["assertions"], vocabulary, entities, bundle)
        context = bundle.get(p["context_ref"], "model_context")
        cp = context.payload
        require_fields(cp, ("scenario_ref", "package_ref", "source_refs", "entities", "interpretation", "facts", "assumptions"))
        if cp["scenario_ref"] != scenario.id or cp["package_ref"] != package.id:
            raise ValidationError("context_mismatch", "Context must bind the exact scenario and signature")
        targets = entity_table(cp["entities"], vocabulary)
        validate_interpretation(cp["interpretation"], entities, targets)
        for key in (sp["source_refs"], cp["source_refs"]):
            if type(key) is not list or not key:
                raise ValidationError("missing_source", "Scenario and Context need provenance")
            for source in key:
                bundle.get(source, "source")
        if type(cp["facts"]) is not list or len(cp["facts"]) > 256:
            raise ValidationError("invalid_facts", "Expected explicit relational facts")
        facts = {}
        for fact in cp["facts"]:
            require_fields(fact, ("predicate", "arguments", "value", "source_refs"))
            atom = Formula.from_dict({"op": "atom", "predicate": fact["predicate"], "arguments": fact["arguments"]}).check_type(vocabulary, targets)
            if type(fact["value"]) is not bool or type(fact["source_refs"]) is not list or not fact["source_refs"]:
                raise ValidationError("invalid_facts", "Facts require an explicit Boolean and provenance")
            for source in fact["source_refs"]:
                bundle.get(source, "source")
            key = (atom.predicate, atom.args)
            if key in facts:
                raise ValidationError("conflicting_facts", "Duplicate/conflicting relational fact")
            facts[key] = fact["value"]
        compiled = original.rename(cp["interpretation"]).check_type(vocabulary, targets)
        assumptions = _truth_formulas(cp["assumptions"], vocabulary, targets, bundle)
        view = bundle.get(lp["model_ref"], "model_view")
        vp = view.payload
        require_fields(vp, ("context_ref", "horizon_ref", "coordinate", "state", "laws", "observable"))
        if vp["context_ref"] != context.id:
            raise ValidationError("context_mismatch", "Model context differs")
        require_fields(vp["coordinate"], ("name", "unit"))
        require_fields(vp["state"], ("name", "unit", "coefficients", "coefficient_units"))
        xname, yname = (require_text(vp[k]["name"], k) for k in ("coordinate", "state"))
        if xname == yname or xname == "state_derivative" or yname == "state_derivative":
            raise ValidationError("duplicate_variable", "Coordinate, state and state_derivative must differ")
        xd, yd = unit_dimension(vp["coordinate"]["unit"]), unit_dimension(vp["state"]["unit"])
        coefficients = polynomial(vp["state"]["coefficients"])
        units = vp["state"]["coefficient_units"]
        if type(units) is not list or len(units) != len(vp["state"]["coefficients"]):
            raise ValidationError("dimension_mismatch", "Declare each state coefficient's unit")
        for i, unit in enumerate(units):
            if unit_dimension(unit) != tuple(y-i*x for x,y in zip(xd,yd)):
                raise ValidationError("dimension_mismatch", "State coefficient dimension differs")
        environment = {xname: ((Fraction(0), Fraction(1)), xd), yname: (coefficients, yd),
                       "state_derivative": (derivative(coefficients), tuple(y-x for x,y in zip(xd,yd)))}
        if type(vp["laws"]) is not list or not vp["laws"] or len(vp["laws"]) > 32:
            raise ValidationError("invalid_laws", "Declare one to 32 equations")
        laws = []
        for law in vp["laws"]:
            require_fields(law, ("lhs", "rhs"))
            left, ld = compile_term(law["lhs"], environment)
            right, rd = compile_term(law["rhs"], environment)
            if ld != rd:
                raise ValidationError("dimension_mismatch", "Law sides have different dimensions")
            laws.append((left, right))
        observable, _ = compile_term(vp["observable"], environment)
        horizon = bundle.get(vp["horizon_ref"], "horizon")
        hp = horizon.payload
        require_fields(hp, ("context_ref", "domain_ref", "constraints"))
        domain = bundle.get(hp["domain_ref"], "domain")
        dp = domain.payload
        require_fields(dp, ("context_ref", "coordinate", "unit", "interval"))
        require_fields(dp["interval"], ("lower", "upper"))
        if hp["context_ref"] != context.id or dp["context_ref"] != context.id or dp["coordinate"] != xname or dp["unit"] != vp["coordinate"]["unit"]:
            raise ValidationError("domain_mismatch", "Horizon coordinate/context/unit differs")
        D = Interval(rational(dp["interval"]["lower"]), rational(dp["interval"]["upper"]))
        if type(hp["constraints"]) is not list or len(hp["constraints"]) > 32:
            raise ValidationError("invalid_horizon", "Expected at most 32 horizon constraints")
        constraints = []
        for constraint in hp["constraints"]:
            require_fields(constraint, ("term", "lower", "upper", "unit"))
            values, dim = compile_term(constraint["term"], environment)
            if dim != unit_dimension(constraint["unit"]):
                raise ValidationError("dimension_mismatch", "Horizon constraint unit differs")
            constraints.append((values, Interval(rational(constraint["lower"]), rational(constraint["upper"]))))
        claim = bundle.get(lp["claim_ref"], "claim")
        expected = {k:v for k,v in lp.items() if k not in ("plugin_id", "claim_ref")}
        expected.update(theorem_id="typed_model", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[])
        if claim.dialect != DIALECT or claim.payload != expected:
            raise ValidationError("claim_mismatch", "Model theorem scope differs")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, [], {})
        if acceptance.payload["evidence_profile"] != "formal_theorems":
            raise ValidationError("evidence_profile_mismatch", "Model construction requires a theorem profile")
        if any(a.dialect!=DIALECT for a in (link,package,scenario,context,view,horizon,domain,claim)):
            raise ValidationError("dialect_mismatch","Model objects must use the installed semantics")
        return dict(request=request, context=context, scenario=scenario, package=package, vocabulary=vocabulary,
                    entities=entities, targets=targets, mapping=cp["interpretation"], facts=facts, original=original,
                    compiled=compiled, assumptions=assumptions, view=view, horizon=horizon, domain=domain, D=D,
                    coefficients=coefficients, laws=laws, constraints=constraints, observable=observable,
                    environment=environment, claim=claim, acceptance=acceptance)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle)
        _, result, certificates = check_claims(bundle, [o["claim"].id], checkers)
        values = {"scenario": o["compiled"].evaluate(o["facts"]), "assumptions": o["assumptions"].evaluate(o["facts"])}
        return {"dimensions": {"model_consistency": CheckResult.passed(method="many_sorted_elaboration_and_si_types"),
                    "law_instantiation": result, "derivation": result},
                "contracts": [], "enclosures": {}, "theorem_certificates": certificates,
                "evidence_closure": validate_evidence_closure(certificates, [c["certificate_digest"] for c in certificates]),
                "model_semantics": {"scenario_ref": o["scenario"].ref.to_dict(), "model_ref": o["view"].ref.to_dict(),
                    "compiled_formula": o["compiled"].to_dict(), "context_truth": values,
                    "unknown_parameter_slots": o["scenario"].payload["parameter_slots"],
                    "semantics_status": "certified" if result.verdict == "pass" else "unresolved"},
                "obligation_plan": {"claim_refs": [o["claim"].ref.to_dict()],
                    "rules": ["typecheck_correct", "compile_typed", "compile_semantics", "builder_correct",
                              "context_realization", "polynomial_laws", "horizon_coverage", "nonempty_domain"]}}


def _formula_code(formula, entities, predicates):
    if formula.op == "atom":
        return f"(.atom {predicates[formula.predicate]} [{','.join(str(entities[x]) for x in formula.args)}])"
    if formula.op == "equal":
        return f"(.equal {entities[formula.args[0]]} {entities[formula.args[1]]})"
    constructor = {"not":"neg", "and":"conj", "or":"disj", "true":"truth"}[formula.op]
    return "(." + constructor + (" " if formula.args else "") + " ".join(_formula_code(x,entities,predicates) for x in formula.args) + ")"


def _lookup(values, fallback):
    return "fun i => " + " ".join(f"if i = {i} then {value} else" for i,value in enumerate(values)) + " " + fallback


def _dimension_code(dimension):
    return "(fun i : Fin 7 => "+" ".join(f"if i.val = {i} then ({int(x)} : Int) else" for i,x in enumerate(dimension))+" 0)"


def _term_code(term,variables):
    if "var"in term:return f"(.var {variables[term['var']]})"
    if "value"in term:
        q=rational(term["value"]);d=_dimension_code(unit_dimension(term["unit"]))
        return f"(.rat ({q.numerator}) {q.denominator} {d})"
    return "(."+term["op"]+" "+" ".join(_term_code(arg,variables)for arg in term["args"])+")"


class LeanTypedModelChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source":_file_digest(__file__),
            "environment":self.backend.status()}), (DIALECT,), ("formal_proof",),
            ("lean_kernel", "grounded_formula_decoder", "polynomial_reconstruction"))

    def check(self, claim, bundle, premise_results):
        o = TypedModelLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != o["claim"].ref or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected construction proof")
        truth = [o[key].evaluate(o["facts"]) for key in ("compiled", "assumptions")]
        if None in truth:
            return CheckResult.pending("unresolved_context_predicate")
        if False in truth:
            return CheckResult("completed", "fail", {"reason":"context_refutes_scenario_or_assumptions"})
        sorts = {name:i for i,name in enumerate(o["vocabulary"].sorts)}
        source_entities = {name:i for i,name in enumerate(sorted(o["entities"]))}
        target_entities = {name:i for i,name in enumerate(sorted(o["targets"]))}
        predicates = {name:i for i,(name,_) in enumerate(o["vocabulary"].predicates)}
        pred_sorts = ["["+",".join(str(sorts[s]) for s in args)+"]" for _,args in o["vocabulary"].predicates]
        source = HEADER + "open PhysHorizon.Scenario PhysHorizon.Modeling\n"
        source += f"def sigma : Signature := ⟨{_lookup([str(sorts[o['entities'][n]]) for n in source_entities], '0')}, {_lookup(pred_sorts,'[]')}⟩\n"
        source += f"def tau : Signature := ⟨{_lookup([str(sorts[o['targets'][n]]) for n in target_entities], '0')}, sigma.predicateSorts⟩\n"
        mapping = [str(target_entities[o["mapping"][name]]) for name in source_entities]
        # Source indices outside the declared finite table have sort 0. Map them
        # to a fresh target index with the same fallback sort; never index a real entity.
        source += f"def rho : Nat → Nat := {_lookup(mapping, str(len(target_entities)))}\n"
        scene = _formula_code(o["original"],source_entities,predicates)
        compiled = _formula_code(o["compiled"],target_entities,predicates)
        assumptions = _formula_code(o["assumptions"],target_entities,predicates)
        source += f"def original : Formula := {scene}\ndef compiled : Formula := {compiled}\ndef assumptions : Formula := {assumptions}\n"
        fact_terms=[]
        fact_conditions=[]
        for (p,args),value in sorted(o["facts"].items()):
            atom=f"w.relation {predicates[p]} [{','.join(str(target_entities[n]) for n in args)}]"
            fact_conditions.append(atom if value else "¬("+atom+")")
            if value:
                fact_terms.append(f"(p = {predicates[p]} ∧ xs = [{','.join(str(target_entities[n]) for n in args)}])")
        source += "def world : World := ⟨id, fun p xs => " + (" ∨ ".join(fact_terms) or "False") + "⟩\n"
        source += "def contextFacts (w : World) : Prop := "+(" ∧ ".join(fact_conditions) or "True")+"\n"
        source += "theorem originalTyped : HasType sigma original := (typecheck_correct sigma original).mp (by decide)\n"
        source += "theorem entitySorts (i : Nat) : tau.entitySort (rho i) = sigma.entitySort i := by\n"
        for i in range(len(source_entities)):
            source += f"  by_cases h{i} : i = {i}\n  · subst i; rfl\n"
        source += "  simp [rho, sigma, tau, " + ", ".join(f"h{i}" for i in range(len(source_entities))) + "]\n"
        source += "theorem compiledTyped : HasType tau compiled := by\n  have h := compile_typed sigma tau rho entitySorts rfl original originalTyped\n  exact h\n"
        source += "theorem faithful (w : World) : denote w compiled ↔ denote (pullback rho w) original := compile_semantics rho w original\n"
        # Formula denote maps entity IDs through w.entity. Context models use the
        # declared IDs directly, represented by a normalized entity interpretation.
        source += "def normalized (w : World) : World := ⟨id, w.relation⟩\n"
        source += "theorem contextScenario (w : World) (h : contextFacts w) : denote (normalized w) compiled := by\n  simp_all [denote, normalized, compiled, contextFacts]\n"
        source += "theorem contextAssumptions (w : World) (h : contextFacts w) : denote (normalized w) assumptions := by\n  simp_all [denote, normalized, assumptions, contextFacts]\n"
        source += "theorem factsWitness : contextFacts world := by simp [contextFacts, world]\n"
        D=o["D"]
        source += f"abbrev DOMAIN_LO : ℝ := {literal(D.lower)}\nabbrev DOMAIN_HI : ℝ := {literal(D.upper)}\n"
        for name, values in (("state",o["coefficients"]),("stateD",derivative(o["coefficients"])),("observable",o["observable"])):
            code,_=range_proof(name,values,D)
            source+=code
        source += derivative_proof("state",o["coefficients"],"stateD")
        variable_names=list(o["environment"]);variable_ids={v:i for i,v in enumerate(variable_names)}
        source+="def termTypes : Nat → PhysHorizon.Typed.Dimension := "+_lookup([_dimension_code(o["environment"][v][1])for v in variable_names],_dimension_code((0,)*7))+"\n"
        source+="def termEnv (x : ℝ) : Nat → ℝ := "+_lookup(["x","state x","stateD x"],"0")+"\n"
        term_properties=[]
        term_proofs=[]
        def bind_term(name,term):
            nonlocal source
            values,dim=compile_term(term,o["environment"])
            code,_=range_proof(name+"Value",values,D);source+=code
            source+=f"def {name} : PhysHorizon.Typed.Term := {_term_code(term,variable_ids)}\n"
            source+=f"theorem {name}Typed : PhysHorizon.Typed.HasType termTypes {name} {_dimension_code(dim)} := PhysHorizon.Typed.infer_sound termTypes {name} _ (by decide)\n"
            source+=f"theorem {name}Semantics (x : ℝ) : PhysHorizon.Typed.eval (termEnv x) {name} = {name}Value x := by\n  simp only [PhysHorizon.Typed.eval,{name},termEnv,{name}Value,state,stateD]\n  norm_num <;> ring\n"
            term_properties.extend([f"PhysHorizon.Typed.HasType termTypes {name} {_dimension_code(dim)}",f"∀ x : ℝ, PhysHorizon.Typed.eval (termEnv x) {name} = {name}Value x"])
            term_proofs.extend([name+"Typed",name+"Semantics"])
        laws=[]
        for i,raw in enumerate(o["view"].payload["laws"]):
            bind_term(f"law{i}L",raw["lhs"]);bind_term(f"law{i}R",raw["rhs"])
            laws.append(f"PhysHorizon.Typed.eval (termEnv x) law{i}L = PhysHorizon.Typed.eval (termEnv x) law{i}R")
        law=" ∧ ".join(laws)
        simplifiers=["laws"]+[f"law{i}{suffix}Semantics"for i in range(len(laws))for suffix in ("L","R")]+[f"law{i}{suffix}Value"for i in range(len(laws))for suffix in ("L","R")]
        source+=f"def laws (x : ℝ) : Prop := {law}\ntheorem lawsChecked (x : ℝ) : laws x := by\n  simp only ["+",".join(simplifiers)+"]\n  repeat' constructor\n  all_goals ring\n"
        constraints=[]
        for i,(values,limit) in enumerate(o["constraints"]):
            bind_term(f"constraintTerm{i}",o["horizon"].payload["constraints"][i]["term"])
            code,I=range_proof(f"constraint{i}",values,D); source+=code
            constraints.append(f"{literal(limit.lower)} ≤ PhysHorizon.Typed.eval (termEnv x) constraintTerm{i} ∧ PhysHorizon.Typed.eval (termEnv x) constraintTerm{i} ≤ {literal(limit.upper)}")
            source += f"theorem constraintChecked{i} (x : ℝ) (hx : DOMAIN_LO ≤ x ∧ x ≤ DOMAIN_HI) : {constraints[-1]} := by\n  rw [constraintTerm{i}Semantics]\n  have h := constraint{i}Range x hx\n  change {literal(limit.lower)} ≤ constraint{i} x ∧ constraint{i} x ≤ {literal(limit.upper)}\n  constructor <;> linarith [h.1,h.2]\n"
        hp=" ∧ ".join("("+c+")"for c in constraints) or "True"
        proof="⟨"+", ".join(f"constraintChecked{i} x hx" for i in range(len(constraints)))+"⟩" if len(constraints)>1 else ("constraintChecked0 x hx" if constraints else "True.intro")
        source+=f"def horizon (x : ℝ) : Prop := (DOMAIN_LO ≤ x ∧ x ≤ DOMAIN_HI) ∧ ({hp})\ntheorem horizonChecked (x : ℝ) (hx : DOMAIN_LO ≤ x ∧ x ≤ DOMAIN_HI) : horizon x := ⟨hx,{proof}⟩\n"
        bind_term("observableTerm",o["view"].payload["observable"])
        source+="theorem observableSemantics (x : ℝ) : observable x = PhysHorizon.Typed.eval (termEnv x) observableTerm := by rw [observableTermSemantics]; rfl\n"
        source+="def model (w : World) : Model ℝ ℝ := build original rho (fun _ => normalized w) (fun _ => denote (normalized w) assumptions) horizon laws observable\n"
        source+="theorem realization (w : World) (h : contextFacts w) (x : ℝ) (hx : DOMAIN_LO ≤ x ∧ x ≤ DOMAIN_HI) : (model w).realizes x :=\n  ⟨contextScenario w h, contextAssumptions w h, horizonChecked x hx, lawsChecked x⟩\n"
        expected="HasType sigma original ∧ HasType tau compiled ∧ (∀ w : World, denote w compiled ↔ denote (pullback rho w) original) ∧ (∀ w : World, contextFacts w → ∀ x : ℝ, DOMAIN_LO ≤ x → x ≤ DOMAIN_HI → (model w).realizes x) ∧ (∃ (w : World) (x : ℝ), contextFacts w ∧ DOMAIN_LO ≤ x ∧ x ≤ DOMAIN_HI ∧ (model w).realizes x) ∧ (∀ x : ℝ, HasDerivAt state (stateD x) x)"
        proof=f"⟨originalTyped, compiledTyped, faithful, fun w h x hx hy => realization w h x ⟨hx,hy⟩, ⟨world,{literal(D.lower)}, factsWitness,by norm_num,by norm_num,realization world factsWitness _ ⟨by norm_num,by norm_num⟩⟩, stateDerivative⟩"
        expected="("+expected+") ∧ ("+" ∧ ".join("("+p+")"for p in term_properties)+") ∧ (∀ x : ℝ, observable x = PhysHorizon.Typed.eval (termEnv x) observableTerm)"
        proof="⟨"+proof+", ⟨"+",".join(term_proofs)+"⟩, observableSemantics⟩"
        return self.backend.check_source(audit(source,expected,proof,claim.digest),claim.digest)
