"""Solver-neutral interval meshes, exact P1 assembly and continuous certificates.

An untrusted producer supplies nodal values plus a smooth reconstruction. The
checker binds the discrete problem, recomputes its defect and certifies the
entire piecewise candidate by residual stability + cell reconstruction bounds.
"""

from fractions import Fraction as F

from .acceptance import assess_budgets, validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import _certificate, validate_evidence_closure
from .contracts import ErrorContract
from .errors import ValidationError
from .intervals import Interval, rational
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import audit, derivative_proof, expression, literal, range_proof
from .plugins import Capability, check_claims
from .polynomial import add, derivative, enclosure, evaluate, magnitude, mul, polynomial, scale
from .residual import residual_source

DIALECT = "physhorizon.interval_mesh/0.1"
PLUGIN_ID = "pde.poisson1d.mesh_certificate"
CHECKER_ID = "lean4.poisson_mesh"
STATEMENT_ID = "poisson_mesh_reconstruction_transfer.v1"


def package_payload():
    return {"package_id": "pde.poisson1d.mesh", "version": "0.1.0", "statement_id": STATEMENT_ID,
            "problem": "-u''=f on [0,1]; Dirichlet endpoints", "candidate": "continuous_P1",
            "certificate": "smooth_residual_plus_cell_reconstruction",
            "gradient_semantics": "selected_cell_slope_including_one_sided_vertex_values"}


def mesh_payload(nodes):
    nodes = list(nodes)
    return {"topology": "interval_chain", "coordinate_unit": "1", "nodes": nodes,
            "cells": [[i, i+1] for i in range(len(nodes)-1)],
            "boundary_tags": {"left": [0], "right": [len(nodes)-1]}}


def parse_mesh(p):
    require_fields(p, ("topology", "coordinate_unit", "nodes", "cells", "boundary_tags"))
    if p["topology"] != "interval_chain" or p["coordinate_unit"] != "1":
        raise ValidationError("unsupported_mesh", "Expected dimensionless interval chain")
    if type(p["nodes"]) is not list or not 3 <= len(p["nodes"]) <= 17:
        raise ValidationError("invalid_mesh", "Use two to sixteen cells")
    nodes = tuple(rational(x) for x in p["nodes"])
    if nodes[0] != 0 or nodes[-1] != 1 or any(a >= b for a, b in zip(nodes, nodes[1:])):
        raise ValidationError("invalid_mesh", "Nodes must strictly increase from 0 to 1")
    expected = mesh_payload(p["nodes"])
    if (p != expected or any(type(i) is not int for cell in p["cells"] for i in cell)
            or any(type(i) is not int for values in p["boundary_tags"].values() for i in values)):
        raise ValidationError("mesh_topology_mismatch", "Cells/tags must bind the ordered complete interval chain")
    return nodes


def integral_on(p, a, b):
    return sum((c*(b**(i+1)-a**(i+1))/(i+1) for i, c in enumerate(p)), F(0))


def assemble(nodes, forcing):
    """Full P1 matrix/load; endpoint equations are replaced by explicit BCs."""
    count = len(nodes)
    stiffness = [[F(0) for _ in nodes] for _ in nodes]; load = [F(0) for _ in nodes]
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        h = b-a
        for j, sign_j in ((i, -1), (i+1, 1)):
            for k, sign_k in ((i, -1), (i+1, 1)):
                stiffness[j][k] += F(sign_j*sign_k)/h
        load[i] += integral_on(mul(forcing, (b/h, -1/h)), a, b)
        load[i+1] += integral_on(mul(forcing, (-a/h, 1/h)), a, b)
    return tuple(tuple(row) for row in stiffness), tuple(load)


def solve_p1(nodes, forcing, left=F(0), right=F(0)):
    """Optional exact candidate producer, separate from certification."""
    K, load = assemble(nodes, forcing); count = len(nodes)-2
    a = [list(K[i][1:-1])+[load[i]-K[i][0]*left-K[i][-1]*right] for i in range(1, len(nodes)-1)]
    for i in range(count):
        pivot = a[i][i]
        if not pivot:
            raise ValidationError("singular_discrete_problem", "Exact elimination encountered a zero pivot")
        a[i] = [x/pivot for x in a[i]]
        for j in range(count):
            if j != i:
                factor = a[j][i]; a[j] = [x-factor*y for x, y in zip(a[j], a[i])]
    return (left,)+tuple(row[-1] for row in a)+(right,)


def interpolate_polynomial(nodes, values):
    """Independent nodal reconstruction. It does not use the PDE or a reference."""
    result = (F(0),)
    for i, (x, y) in enumerate(zip(nodes, values)):
        basis = (y,)
        for j, z in enumerate(nodes):
            if j != i:
                basis = scale(mul(basis, (-z, F(1))), 1/(x-z))
        result = add(result, basis)
    return result


def candidate_payload(mesh, forcing=("0", "6"), boundary=("0", "0")):
    nodes = parse_mesh(mesh); f = polynomial(list(forcing)); l, r = map(rational, boundary)
    values = solve_p1(nodes, f, l, r)
    return {"representation": "P1_nodal", "values": list(map(str, values)),
            "smooth_reconstruction": list(map(str, interpolate_polynomial(nodes, values))),
            "producer": {"adapter_id": "exact_p1_interval", "version": "0.1.0", "method": "exact_assembly_and_elimination"}}


class PoissonMeshLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("mesh_validation", "discretization_check", "solver_output_validation", "validated_enclosure", "law_instance_check"),
            ("exact_interval_assembly", "smooth_reconstruction_stability"))

    def validate(self, bundle):
        req = bundle.resolve(bundle.request_ref); p = req.payload
        require_fields(p, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        obs = p["observables"]
        if req.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or type(obs) is not list or not obs or any(type(x) is not str or x not in ("value", "gradient") for x in obs) or len(set(obs)) != len(obs):
            raise ValidationError("unsupported_request", "Expected value/gradient mesh certificate request")
        context = bundle.get(p["context_ref"], "model_context")
        require_fields(context.payload, ("scenario_ref", "assumptions", "unit_system"))
        if context.payload["assumptions"] != ["classical_scalar_poisson", "closed_unit_interval"] or context.payload["unit_system"] != "dimensionless":
            raise ValidationError("context_mismatch", "Declare the dimensionless classical Poisson context")
        scenario = bundle.get(context.payload["scenario_ref"], "scenario")
        if type(scenario.payload.get("parameter_slots")) is not dict:
            raise ValidationError("invalid_scenario", "Preserve scenario parameter slots")
        problem = bundle.get(p["source_view_ref"], "model_view"); pp = problem.payload
        require_fields(pp, ("context_ref", "law_id", "domain", "forcing", "boundary"))
        require_fields(pp["boundary"], ("kind", "left", "right"))
        if pp["context_ref"] != context.id or pp["law_id"] != "negative_second_derivative" or pp["domain"] != {"lower": "0", "upper": "1"} or pp["boundary"]["kind"] != "dirichlet":
            raise ValidationError("problem_mismatch", "Declare -u''=f and the actual Dirichlet endpoints")
        forcing = polynomial(pp["forcing"]); left, right = rational(pp["boundary"]["left"]), rational(pp["boundary"]["right"])
        if len(forcing) > 7:
            raise ValidationError("unsupported_degree", "Load degree must be at most six")
        target = bundle.get(p["target_view_ref"], "model_view"); tp = target.payload
        require_fields(tp, ("context_ref", "problem_ref", "mesh_ref", "discretization_ref", "run_ref", "representation", "values", "smooth_reconstruction", "producer"))
        if tp["context_ref"] != context.id or tp["problem_ref"] != problem.id or tp["representation"] != "P1_nodal":
            raise ValidationError("candidate_mismatch", "Candidate must bind the exact problem and P1 reconstruction")
        mesh = bundle.get(tp["mesh_ref"], "mesh"); nodes = parse_mesh(mesh.payload)
        if type(tp["values"]) is not list or len(tp["values"]) != len(nodes):
            raise ValidationError("candidate_shape_mismatch", "Nodal values must match the entire mesh")
        values = tuple(rational(x) for x in tp["values"])
        raw = tp["smooth_reconstruction"]
        if type(raw) is not list or not 1 <= len(raw) <= 17:
            raise ValidationError("unsupported_degree", "Smooth reconstruction degree must be at most sixteen")
        reconstruction = tuple(rational(x) for x in raw)
        while len(reconstruction) > 1 and not reconstruction[-1]:
            reconstruction = reconstruction[:-1]
        if values[0] != left or values[-1] != right or evaluate(reconstruction, F(0)) != left or evaluate(reconstruction, F(1)) != right:
            raise ValidationError("boundary_mismatch", "Both candidates must satisfy the specified boundary")
        producer = tp["producer"]
        if type(producer) is not dict or any(type(producer.get(k)) is not str or not producer[k] for k in ("adapter_id", "version")):
            raise ValidationError("invalid_producer", "Record producer name and version")
        discretization = bundle.get(tp["discretization_ref"], "discretization")
        if discretization.payload != {"problem_ref": problem.id, "mesh_ref": mesh.id, "basis": "continuous_P1",
                "assembly": "exact_polynomial_integrals", "boundary_enforcement": "strong_dirichlet", "cell_selector": "left_at_interior_vertices"}:
            raise ValidationError("discretization_mismatch", "Exact P1 method/BC/selector differs")
        run = bundle.get(tp["run_ref"], "solver_run")
        require_fields(run.payload, ("problem_ref", "mesh_ref", "discretization_ref", "producer", "arithmetic", "execution_state"))
        if run.payload != {"problem_ref": problem.id, "mesh_ref": mesh.id, "discretization_ref": discretization.id,
                "producer": producer, "arithmetic": "exact_rational", "execution_state": "completed"}:
            raise ValidationError("solver_manifest_mismatch", "Run input/producer/arithmetic differs from the actual candidate")
        link = bundle.get(p["link_ref"], "horizon_link"); lp = link.payload
        require_fields(lp, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "package_ref", "domain_ref", "claim_ref"))
        if lp["plugin_id"] != PLUGIN_ID or any(lp[k] != p[k] for k in ("context_ref", "source_view_ref", "target_view_ref")):
            raise ValidationError("link_mismatch", "Mesh certificate changes problem or candidate")
        package = bundle.get(lp["package_ref"], "theory_package")
        if package.payload != package_payload():
            raise ValidationError("package_mismatch", "Mesh theorem semantics differ")
        domain = bundle.get(lp["domain_ref"], "domain")
        if domain.payload != {"context_ref": context.id, "coordinate": "x", "unit": "1", "interval": {"lower": "0", "upper": "1"}}:
            raise ValidationError("domain_mismatch", "Certificate covers the closed unit interval")
        claim = bundle.get(lp["claim_ref"], "claim")
        expected = {k: v for k, v in lp.items() if k not in ("plugin_id", "claim_ref")}
        expected.update(theorem_id="poisson_mesh", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[])
        if claim.payload != expected:
            raise ValidationError("claim_mismatch", "Mesh claim binding differs")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, obs, {x: "1" for x in obs})
        for item in (context, scenario, problem, target, mesh, discretization, run, link, package, domain, claim, acceptance):
            if item.dialect != DIALECT:
                raise ValidationError("dialect_mismatch", "Mesh objects must share the exact dialect")
        return dict(request=req, context=context, source=problem, target=target, mesh=mesh, discretization=discretization,
                    run=run, link=link, package=package, domain=domain, claim=claim, acceptance=acceptance,
                    nodes=nodes, values=values, forcing=forcing, candidate=reconstruction, left=left, right=right)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle); c = calculate(o)
        _, checked, certs = check_claims(bundle, [o["claim"].id], checkers)
        contracts = [ErrorContract(o["source"].ref, o["target"].ref, o["context"].ref, o["domain"].ref,
            "poisson_mesh:"+name, "1", "absolute_difference", c["bounds"][name], (o["claim"].ref,),
            tuple(x["certificate_digest"] for x in certs), contribution_ids=(o["target"].digest+":"+name,))
            for name in o["request"].payload["observables"]]
        solver = {"mesh_ref": o["mesh"].ref.to_dict(), "discretization_ref": o["discretization"].ref.to_dict(),
            "run_ref": o["run"].ref.to_dict(), "candidate_ref": o["target"].ref.to_dict(), "producer": o["target"].payload["producer"],
            "cell_count": len(o["nodes"])-1, "stiffness": [[str(x) for x in row] for row in c["K"]],
            "load": list(map(str, c["load"])), "algebraic_defect": list(map(str, c["defect"])),
            "discrete_equations_satisfied": all(x == 0 for x in c["defect"]),
            "smooth_residual_coefficients": list(map(str, c["residual"])), "smooth_residual_bound": str(c["R"]),
            "reconstruction_gap": {"value": str(c["V"]), "gradient": str(c["G"])},
            "reference_solution_used": False, "boundary_checked": True,
            "gradient_semantics": package_payload()["gradient_semantics"],
            "certification_scope": "continuous_problem_all_points_including_cell_interiors",
            "certificate_result": {"execution_state": checked.execution_state, "verdict": checked.verdict,
                "evidence_refs": [x["certificate_digest"] for x in certs]}}
        root = _certificate("poisson_mesh_reconstruction", solver, checked,
            [bundle.get(k).ref.to_dict() for k in bundle.closure(o["request"].id)],
            [x["certificate_digest"] for x in certs], self.capability.to_dict())
        from dataclasses import replace
        dims = {"model_consistency": CheckResult.passed(method="mesh_topology_bc_discretization_run_binding"),
                "law_instantiation": CheckResult.passed(method="continuous_poisson_and_cell_reconstruction"),
                "derivation": checked, "horizon_link": checked,
                "numeric_enclosure": CheckResult.passed(method="exact_cell_polynomial_bounds")}
        intervals = {name: Interval(F(0), c["bounds"][name]) for name in o["request"].payload["observables"]}
        dims.update(assess_budgets(intervals, o["acceptance"], {x: "1" for x in intervals}, checked, precision))
        return {"dimensions": dims, "contracts": [replace(x, evidence_refs=x.evidence_refs+(root["certificate_digest"],)).to_dict() for x in contracts],
                "enclosures": {name+"_error_bound": Interval.point(c["bounds"][name]).to_dict("1", precision) for name in intervals},
                "theorem_certificates": certs, "composition_certificates": [root],
                "evidence_closure": validate_evidence_closure(certs+[root], [root["certificate_digest"]]),
                "solver_evidence": solver,
                "obligation_plan": {"claim_refs": [o["claim"].ref.to_dict()], "rules": ["mesh_coverage", "exact_assembly",
                    "candidate_cell_semantics", "smooth_residual_stability", "cell_reconstruction_transfer"]}}


def calculate(o):
    w = o["candidate"]; dw = derivative(w)
    residual = add(o["forcing"], derivative(dw)); R = magnitude(enclosure(residual, Interval(F(0), F(1))))
    cells = []; V = F(0); G = F(0)
    for i, (a, b) in enumerate(zip(o["nodes"], o["nodes"][1:])):
        slope = (o["values"][i+1]-o["values"][i])/(b-a)
        p = (o["values"][i]-slope*a, slope)
        gap = add(w, scale(p, -F(1))); dgap = add(dw, (-slope,))
        # Centered coordinates avoid a poor global-x Horner enclosure on small cells.
        from math import comb
        def shifted(q):
            return tuple(sum((q[k]*comb(k,j)*a**(k-j) for k in range(j,len(q))),F(0)) for j in range(len(q)))
        local_gap, local_dgap = shifted(gap), shifted(dgap)
        D = Interval(F(0), b-a)
        v = magnitude(enclosure(local_gap, D)); g = magnitude(enclosure(local_dgap, D))
        V = max(V, v); G = max(G, g)
        cells.append(dict(p=p, slope=slope, gap=gap, dgap=dgap, local_gap=local_gap, local_dgap=local_dgap, V=v, G=g))
    K, load = assemble(o["nodes"], o["forcing"])
    defect = tuple(sum((k*y for k,y in zip(K[i],o["values"])),F(0))-load[i] for i in range(1,len(o["nodes"])-1))
    return dict(residual=residual, R=R, V=V, G=G, cells=cells, K=K, load=load, defect=defect,
                bounds={"value": R+V, "gradient": R+G})


def mesh_source(o, binding):
    c = calculate(o); nodes = o["nodes"]; n = len(nodes)-1
    # Reuse the actual continuous residual proof with w represented by v.
    source = residual_source(o, binding).split("def Expected : Prop :=",1)[0]
    from .geometry import lean_matrix, lean_vector
    source += "open PhysHorizon.Mesh Matrix\nopen scoped Matrix\n"
    source += f"def cellL : Fin {n} → ℝ := {lean_vector(nodes[:-1])}\ndef cellR : Fin {n} → ℝ := {lean_vector(nodes[1:])}\n"
    selector = str(n-1)
    for i in reversed(range(n-1)):
        selector = f"if x ≤ {literal(nodes[i+1])} then {i} else ({selector})"
    source += f"def selectCell (x : ℝ) : Fin {n} := {selector}\n"
    source += f"theorem coverCells : ∀ x ∈ Set.Icc (0 : ℝ) 1, x ∈ Set.Icc (cellL (selectCell x)) (cellR (selectCell x)) := by\n  intro x hx\n  dsimp [selectCell]\n  split_ifs <;> simp only [cellL,cellR,Matrix.cons_val_zero,Matrix.cons_val_succ] <;> constructor <;> norm_num at * <;> linarith\n"
    source += f"def mesh : IntervalMesh {n} := ⟨cellL,cellR,selectCell,by intro i; fin_cases i <;> norm_num [cellL,cellR],by intro i; fin_cases i <;> norm_num [cellL,cellR],coverCells⟩\n"
    expected = [f"(∀ i, cellL i < cellR i) ∧ (∀ x ∈ Set.Icc (0 : ℝ) 1, x ∈ Set.Icc (cellL (selectCell x)) (cellR (selectCell x)))"]
    proofs = ["⟨mesh.positive,coverCells⟩"]
    # Prove actual load/stiffness integrals, not only a rational matrix defect.
    def cell_integral(name, coefficients, integrand, a, b):
        nonlocal source
        Q = (F(0),)+tuple(x/(i+1) for i,x in enumerate(coefficients))
        source += f"def {name} (x : ℝ) : ℝ := {expression(coefficients)}\n"
        source += f"def {name}D (x : ℝ) : ℝ := {expression(derivative(coefficients))}\n"
        source += f"def {name}Q (x : ℝ) : ℝ := {expression(Q)}\n"
        source += derivative_proof(name, coefficients, name+"D")
        source += derivative_proof(name+"Q", Q, name)
        statement = f"(∫ x in {literal(a)}..{literal(b)}, {integrand}) = {literal(integral_on(coefficients,a,b))}"
        source += f"theorem {name}Integral : {statement} := by\n  have he : (fun x : ℝ => {integrand}) = {name} := by funext x; simp only [forcing,{name}]; ring\n  rw [he]\n  rw [exact_cell_integral {name} {name}Q {literal(a)} {literal(b)} (continuous_iff_continuousAt.mpr (fun x => ({name}Derivative x).continuousAt)) {name}QDerivative]\n  norm_num [{name}Q]\n"
        expected.append(statement); proofs.append(name+"Integral")
    for i, cell in enumerate(c["cells"]):
        a, b = nodes[i:i+2]
        h = b-a
        for side, phi in (("L", (b/h, -1/h)), ("R", (-a/h, 1/h))):
            name=f"phi{i}{side}"
            source+=f"def {name} (x : ℝ) : ℝ := {expression(phi)}\ndef {name}D (_x : ℝ) : ℝ := {literal(phi[1])}\n"
            source+=derivative_proof(name,phi,name+"D")
            expected.append(f"{name} {literal(a)} = {1 if side=='L' else 0} ∧ {name} {literal(b)} = {0 if side=='L' else 1} ∧ (∀ x, HasDerivAt {name} ({name}D x) x)")
            proofs.append(f"⟨by norm_num [{name}],by norm_num [{name}],{name}Derivative⟩")
            cell_integral(f"load{i}{side}", mul(o["forcing"],phi), f"forcing x * ({expression(phi)})", a, b)
        for side, constant in (("Diag", 1/h**2), ("Off", -1/h**2)):
            cell_integral(f"stiff{i}{side}", (constant,), literal(constant), a, b)
        expected.append(f"∀ x : ℝ, phi{i}LD x*phi{i}LD x = {literal(1/h**2)} ∧ phi{i}RD x*phi{i}RD x = {literal(1/h**2)} ∧ phi{i}LD x*phi{i}RD x = {literal(-1/h**2)} ∧ phi{i}RD x*phi{i}LD x = {literal(-1/h**2)}")
        proofs.append(f"by intro x; norm_num [phi{i}LD,phi{i}RD]")
        source += f"def p{i} (x : ℝ) := {expression(cell['p'])}\ndef dp{i} (_x : ℝ) : ℝ := {literal(cell['slope'])}\n"
        source += derivative_proof("p"+str(i), cell["p"], "dp"+str(i))
        for key, values, bound in (("vg", cell["local_gap"], c["V"]), ("dg", cell["local_dgap"], c["G"])):
            name = key+str(i); code, I = range_proof(name, values, Interval(F(0), b-a)); source += code
            lhs = f"v x-p{i} x" if key == "vg" else f"dv x-dp{i} x"
            source += f"theorem {name}Bound (x : ℝ) (hx : {literal(a)} ≤ x ∧ x ≤ {literal(b)}) : |{lhs}| ≤ {literal(bound)} := by\n  have ht : (0 : ℝ) ≤ x-{literal(a)} ∧ x-{literal(a)} ≤ {literal(b-a)} := ⟨by linarith [hx.1],by linarith [hx.2]⟩\n  have hr := {name}Range (x-{literal(a)}) (by simpa only [zero_div] using ht)\n  have he : {lhs} = {name} (x-{literal(a)}) := by simp only [v,dv,p{i},dp{i},{name}]; ring\n  rw [he]\n  exact abs_le.mpr ⟨(show -{literal(bound)} ≤ {literal(I.lower)} by norm_num).trans hr.1,hr.2.trans (show {literal(I.upper)} ≤ {literal(bound)} by norm_num)⟩\n"
        expected.append(f"p{i} {literal(a)} = {literal(o['values'][i])} ∧ p{i} {literal(b)} = {literal(o['values'][i+1])} ∧ (∀ x, HasDerivAt p{i} (dp{i} x) x)")
        proofs.append(f"⟨by norm_num [p{i}],by norm_num [p{i}],p{i}Derivative⟩")
    source += f"def piece : Fin {n} → ℝ → ℝ := !["+",".join(f"p{i}" for i in range(n))+"]\n"
    source += f"def dpiece : Fin {n} → ℝ → ℝ := !["+",".join(f"dp{i}" for i in range(n))+"]\n"
    for name, fun, bound in (("valueGap", "piece", c["V"]), ("gradientGap", "dpiece", c["G"])):
        f = "v" if name == "valueGap" else "dv"; prefix = "vg" if name == "valueGap" else "dg"
        source += f"theorem {name} : ∀ i x, x ∈ Set.Icc (mesh.left i) (mesh.right i) → |{f} x-{fun} i x| ≤ {literal(bound)} := by\n  intro i x hx\n  fin_cases i\n"
        for i in range(n):
            source += f"  · exact {prefix}{i}Bound x (by simpa [mesh,cellL,cellR] using hx)\n"
    # Bind the recomputed discrete defect in Lean as a separate exact statement.
    source += f"def stiffness : Matrix (Fin {n+1}) (Fin {n+1}) ℝ := {lean_matrix(c['K'])}\ndef nodal : Fin {n+1} → ℝ := {lean_vector(o['values'])}\ndef load : Fin {n+1} → ℝ := {lean_vector(c['load'])}\n"
    for i in range(n+1):
        terms=[]
        if i>0:
            a,b=nodes[i-1:i+1];terms.append(integral_on(mul(o['forcing'],(-a/(b-a),1/(b-a))),a,b))
        if i<n:
            a,b=nodes[i:i+2];terms.append(integral_on(mul(o['forcing'],(b/(b-a),-1/(b-a))),a,b))
        expected.append(f"load {i} = "+"+".join(literal(t)for t in terms));proofs.append("by norm_num [load]")
        for j in range(n+1):
            terms=[]
            for k,(a,b)in enumerate(zip(nodes,nodes[1:])):
                if i in(k,k+1)and j in(k,k+1):terms.append((F(1)if i==j else F(-1))/(b-a))
            expected.append(f"stiffness {i} {j} = "+("+".join(literal(t)for t in terms)or"0"));proofs.append("by norm_num [stiffness]")
    for i, defect in enumerate(c["defect"],1):
        expected.append(f"(stiffness *ᵥ nodal) {i} - load {i} = {literal(defect)}")
        proofs.append("by norm_num [stiffness,nodal,load,Matrix.mulVec,dotProduct,Fin.sum_univ_succ]")
    left, right = literal(o["left"]), literal(o["right"])
    expected.append(f"∃ u du, PhysHorizon.Poisson.Solution forcing u du {left} {right}"); proofs.append("existence")
    expected.append(f"∀ u du, PhysHorizon.Poisson.Solution forcing u du {left} {right} → ∀ x ∈ Set.Icc (0 : ℝ) 1, |u x-piece (mesh.select x) x| ≤ {literal(c['R'])}+{literal(c['V'])} ∧ |du x-dpiece (mesh.select x) x| ≤ {literal(c['R'])}+{literal(c['G'])}")
    proofs.append(f"reconstruction_transfer mesh forcing v dv ddv piece dpiece {left} {right} {literal(c['R'])} {literal(c['V'])} {literal(c['G'])} boundary (fun x _ => vDerivative x) (fun x _ => dvDerivative x) (by norm_num) (fun x hx => by rw [residualIdentity]; exact residualBound x (by simpa only [DOMAIN_LO,DOMAIN_HI,div_one,Set.mem_Icc] using hx)) valueGap gradientGap")
    return audit(source," ∧ ".join("("+x+")" for x in expected),"⟨"+",".join(proofs)+"⟩",binding)


class LeanPoissonMeshChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID,"0.1.0",digest({"source":_file_digest(__file__),"environment":self.backend.status()}),
            (DIALECT,),("formal_proof",),("lean_kernel","poisson_residual_stability","cell_reconstruction_transfer"))

    def check(self, claim, bundle, premise_results):
        o = PoissonMeshLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != o["claim"].ref or premise_results:
            raise ValidationError("claim_mismatch","Unexpected mesh theorem")
        return self.backend.check_source(mesh_source(o,claim.digest),claim.digest)
