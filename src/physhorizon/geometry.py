"""Exact finite tensor components and certified affine charts on real space.

The JSON dialect is deliberately finite (rank <= 2). A chart is a smooth global
coordinate map, not a claim of support for arbitrary curved manifolds.
"""

from fractions import Fraction as F
from itertools import product
import re

from .acceptance import validate_acceptance
from .assessment import CheckResult
from .canonical import digest, require_fields
from .composition import validate_evidence_closure
from .errors import ValidationError
from .intervals import rational
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import HEADER, audit, literal
from .plugins import Capability, check_claims
from .quantities import unit_dimension

DIALECT = "physhorizon.affine_tensor/0.1"
PLUGIN_ID = "geometry.affine_tensor"
CHECKER_ID = "lean4.affine_tensor"
STATEMENT_ID = "affine_atlas_tensor_semantics.v1"


def package_payload():
    return {"package_id": "geometry.affine_tensor", "version": "0.1.0",
            "manifold": "real_affine_space", "charts": "global_smooth_affine",
            "tensor_rank_max": 2, "statement_id": STATEMENT_ID}


def identity(n):
    return tuple(tuple(F(i == j) for j in range(n)) for i in range(n))


def transpose(a):
    return tuple(zip(*a))


def matmul(a, b):
    return tuple(tuple(sum((x*y for x, y in zip(row, col)), F(0))
                       for col in transpose(b)) for row in a)


def matvec(a, x):
    return tuple(sum((u*v for u, v in zip(row, x)), F(0)) for row in a)


def vector(value, n):
    if type(value) is not list or len(value) != n:
        raise ValidationError("tensor_shape_mismatch", "Expected exact dimension-sized vector")
    return tuple(rational(x) for x in value)


def matrix(value, n):
    if type(value) is not list or len(value) != n:
        raise ValidationError("tensor_shape_mismatch", "Expected exact square matrix")
    return tuple(vector(row, n) for row in value)


def transform(components, slots, a, b):
    if not slots:
        return components
    if len(slots) == 1:
        return matvec(a if slots[0] == "up" else transpose(b), components)
    l = a if slots[0] == "up" else transpose(b)
    r = transpose(a) if slots[1] == "up" else b
    return matmul(matmul(l, components), r)


def transition(source, target):
    a = matmul(target["matrix"], source["inverse"])
    shift = matvec(a, source["offset"])
    return a, tuple(x-y for x, y in zip(target["offset"], shift))


def _name(value):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,63}", value):
        raise ValidationError("invalid_geometry_id", "Use a simple nonempty local identifier")
    return value


class AffineTensorLink:
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("tensor_type_check", "chart_transition_check", "law_instance_check"),
            ("exact_rational_components", "global_affine_chart_semantics"))

    def validate(self, bundle):
        req = bundle.resolve(bundle.request_ref); p = req.payload
        require_fields(p, ("plugin_id", "context_ref", "atlas_ref", "transport_ref", "package_ref",
                           "claim_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        if req.dialect != DIALECT or p["plugin_id"] != PLUGIN_ID or p["observables"] != []:
            raise ValidationError("unsupported_request", "Expected an affine tensor theorem request")
        context = bundle.get(p["context_ref"], "model_context")
        require_fields(context.payload, ("scenario_ref", "space", "dimension", "coordinate_unit"))
        cp = context.payload; n = cp["dimension"]
        if cp["space"] != "real_affine_space" or type(n) is not int or not 1 <= n <= 4:
            raise ValidationError("unsupported_geometry", "Real affine space dimension must be 1..4")
        unit_dimension(cp["coordinate_unit"])
        scenario = bundle.get(cp["scenario_ref"], "scenario")
        # Scenario quantities remain unchanged; context declares the chosen model.
        if not isinstance(scenario.payload.get("parameter_slots"), dict):
            raise ValidationError("invalid_scenario", "Preserve explicit scenario parameter slots")
        package = bundle.get(p["package_ref"], "theory_package")
        if package.payload != package_payload():
            raise ValidationError("package_mismatch", "Geometry theorem semantics differ")
        atlas = bundle.get(p["atlas_ref"], "coordinate_atlas")
        ap = atlas.payload
        require_fields(ap, ("context_ref", "domain", "charts", "transitions"))
        if ap["context_ref"] != context.id or ap["domain"] != "all_real_space":
            raise ValidationError("atlas_mismatch", "Current charts cover the full real affine space")
        if type(ap["charts"]) is not list or not 2 <= len(ap["charts"]) <= 4:
            raise ValidationError("invalid_atlas", "Declare two to four charts")
        charts = {}
        for c in ap["charts"]:
            require_fields(c, ("id", "matrix", "inverse", "offset"))
            key = _name(c["id"])
            if key in charts:
                raise ValidationError("duplicate_chart", "Chart names must be unique")
            a, b = matrix(c["matrix"], n), matrix(c["inverse"], n)
            if matmul(a, b) != identity(n) or matmul(b, a) != identity(n):
                raise ValidationError("chart_inverse_mismatch", "Both matrix inverse identities must hold")
            charts[key] = {"matrix": a, "inverse": b, "offset": vector(c["offset"], n)}
        if type(ap["transitions"]) is not list:
            raise ValidationError("invalid_atlas", "Declare every directed chart transition")
        transitions = {}
        for t in ap["transitions"]:
            require_fields(t, ("source_id", "target_id", "matrix", "offset"))
            pair = (_name(t["source_id"]), _name(t["target_id"]))
            if pair in transitions or any(k not in charts for k in pair):
                raise ValidationError("invalid_transition", "Transition chart names differ or repeat")
            actual = matrix(t["matrix"], n), vector(t["offset"], n)
            if actual != transition(charts[pair[0]], charts[pair[1]]):
                raise ValidationError("transition_mismatch", "Declared transition differs from chart semantics")
            transitions[pair] = actual
        if set(transitions) != set(product(charts, repeat=2)):
            raise ValidationError("incomplete_atlas", "All directed transitions, including identities, are required")
        transport = bundle.get(p["transport_ref"], "tensor_transport")
        tp = transport.payload
        require_fields(tp, ("context_ref", "atlas_ref", "source_id", "target_id", "tensors"))
        if tp["context_ref"] != context.id or tp["atlas_ref"] != atlas.id:
            raise ValidationError("context_mismatch", "Tensor transport changes the atlas or context")
        pair = (_name(tp["source_id"]), _name(tp["target_id"]))
        if any(k not in charts for k in pair):
            raise ValidationError("unknown_chart", "Tensor chart is undeclared")
        a, _ = transitions[pair]; b, _ = transitions[pair[::-1]]
        if type(tp["tensors"]) is not list or not 1 <= len(tp["tensors"]) <= 12:
            raise ValidationError("invalid_tensor", "Supply one to twelve tensor declarations")
        tensors = []; names = set()
        for t in tp["tensors"]:
            require_fields(t, ("id", "slots", "unit", "source_chart", "target_chart", "source", "target"))
            name = _name(t["id"]); slots = t["slots"]
            if name in names or type(slots) is not list or len(slots) > 2 or any(s not in ("up", "down") for s in slots):
                raise ValidationError("invalid_tensor_type", "Unique tensor names and explicit up/down slots required")
            names.add(name); dims = unit_dimension(t["unit"])
            if t["source_chart"] != pair[0] or t["target_chart"] != pair[1]:
                raise ValidationError("tensor_chart_mismatch", "Tensor components belong to the selected charts")
            parse = rational if not slots else (lambda x: vector(x, n)) if len(slots) == 1 else (lambda x: matrix(x, n))
            src, dst = parse(t["source"]), parse(t["target"])
            if dst != transform(src, slots, a, b):
                raise ValidationError("tensor_transform_mismatch", "Tensor components violate the declared variance rule")
            tensors.append(dict(t, src=src, dst=dst, dimensions=dims))
        claim = bundle.get(p["claim_ref"], "claim")
        expected = {k: p[k] for k in ("context_ref", "atlas_ref", "transport_ref", "package_ref")}
        expected.update(theorem_id="affine_tensor", checker_id=CHECKER_ID, statement_id=STATEMENT_ID, premise_refs=[])
        if claim.payload != expected:
            raise ValidationError("claim_mismatch", "Geometry claim must bind the actual atlas and tensors")
        acceptance = validate_acceptance(bundle, p["acceptance_ref"], context.id, [], {})
        if acceptance.payload["evidence_profile"] != "formal_theorems":
            raise ValidationError("evidence_profile_mismatch", "Geometry request requires formal_theorems")
        for item in (context, scenario, package, atlas, transport, claim, acceptance):
            if item.dialect != DIALECT:
                raise ValidationError("dialect_mismatch", "Geometry objects must use the exact dialect")
        return dict(request=req, context=context, atlas=atlas, transport=transport, package=package,
                    claim=claim, acceptance=acceptance, charts=charts, transitions=transitions,
                    tensors=tensors, n=n, pair=pair, a=a, b=b)

    def instantiate_and_check(self, bundle, checkers, precision=60):
        o = self.validate(bundle)
        _, checked, certs = check_claims(bundle, [o["claim"].id], checkers)
        return {"dimensions": {"model_consistency": CheckResult.passed(method="tensor_shapes_units_chart_binding"),
                "law_instantiation": CheckResult.passed(method="exact_affine_tensor_rules"), "derivation": checked},
                "contracts": [], "enclosures": {}, "theorem_certificates": certs,
                "evidence_closure": validate_evidence_closure(certs, [c["certificate_digest"] for c in certs]),
                "geometry_semantics": {"manifold": "real_affine_space", "dimension": o["n"],
                    "chart_count": len(o["charts"]), "transition_count": len(o["transitions"]),
                    "tensor_count": len(o["tensors"]), "rank_max": 2, "coordinate_unit": o["context"].payload["coordinate_unit"],
                    "certificate_result": {"execution_state": checked.execution_state, "verdict": checked.verdict,
                        "evidence_refs": [c["certificate_digest"] for c in certs]},
                    "requested_rules": ["smooth_charts", "jacobian", "two_sided_inverse", "transition_cocycle",
                        "variance_transform", "dual_pairing", "bilinear_invariance", "mixed_trace", "mixed_action", "contraction_type"]},
                "obligation_plan": {"claim_refs": [o["claim"].ref.to_dict()], "rules": ["atlas_semantics", "tensor_semantics"]}}


def lean_vector(values):
    return "![" + ",".join(literal(x) for x in values) + "]"


def lean_matrix(values):
    return "![" + ",".join(lean_vector(row) for row in values) + "]"


def geometry_source(o, binding):
    n = o["n"]; names = list(o["charts"])
    source = HEADER + "open PhysHorizon.Geometry Matrix\nopen scoped Matrix\n"
    expected = []; proofs = []
    def theorem(name, statement, proof):
        nonlocal source
        source += f"theorem {name} : {statement} := {proof}\n"
        expected.append(statement); proofs.append(name)
    for i, key in enumerate(names):
        c = o["charts"][key]
        source += f"def A{i} : Mat {n} := {lean_matrix(c['matrix'])}\ndef B{i} : Mat {n} := {lean_matrix(c['inverse'])}\ndef b{i} : Vec {n} := {lean_vector(c['offset'])}\n"
        solve = f"by ext i j; fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply] <;> norm_num [A{i},B{i},Fin.sum_univ_succ]"
        source += f"def c{i} : AffineChart {n} := ⟨A{i},B{i},b{i},{solve},{solve}⟩\n"
        theorem(f"chart{i}", f"(∀ x, c{i}.uncoord (c{i}.coord x) = x ∧ c{i}.coord (c{i}.uncoord x) = x) ∧ ContDiff ℝ ⊤ c{i}.coord ∧ ContDiff ℝ ⊤ c{i}.uncoord ∧ (∀ x, HasFDerivAt c{i}.coord c{i}.forward.mulVecLin.toContinuousLinearMap x)",
            f"⟨fun x => ⟨c{i}.uncoord_coord x,c{i}.coord_uncoord x⟩,c{i}.smooth_coord,c{i}.smooth_uncoord,c{i}.jacobian⟩")
    for (a, b), (m, offset) in o["transitions"].items():
        i, j = names.index(a), names.index(b)
        source += f"def t{i}_{j} : Vec {n} → Vec {n} := fun x => {lean_matrix(m)} *ᵥ x + {lean_vector(offset)}\n"
        theorem(f"transition{i}_{j}", f"∀ x, t{i}_{j} x = transition c{i} c{j} x",
            f"by intro x; ext k; fin_cases k <;> simp [t{i}_{j},transition,AffineChart.coord,AffineChart.uncoord,c{i},c{j},A{i},B{i},b{i},A{j},B{j},b{j},Matrix.mulVec,dotProduct,Fin.sum_univ_succ,Matrix.vecHead,Matrix.vecTail] <;> ring")
    for i, j, k in product(range(len(names)), repeat=3):
        theorem(f"cocycle{i}_{j}_{k}", f"∀ x, t{j}_{k} (t{i}_{j} x) = t{i}_{k} x",
            f"by intro x; simp only [transition{j}_{k},transition{i}_{j},transition{i}_{k}]; exact transition_cocycle c{i} c{j} c{k} x")
    source += f"def J : Mat {n} := {lean_matrix(o['a'])}\ndef K : Mat {n} := {lean_matrix(o['b'])}\ntheorem invJK : K*J = 1 := by ext i j; fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply] <;> norm_num [J,K,Fin.sum_univ_succ]\n"
    si, ti = (names.index(k) for k in o["pair"])
    theorem("transitionJacobian", f"J = c{ti}.forward*c{si}.inverse ∧ (∀ x, HasFDerivAt (transition c{si} c{ti}) J.mulVecLin.toContinuousLinearMap x)",
        f"by\n  constructor\n  · ext i j; fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply] <;> norm_num [J,c{si},c{ti},A{ti},B{si},Fin.sum_univ_succ]\n  · intro x\n    have ht : transition c{si} c{ti} = t{si}_{ti} := funext (fun y => (transition{si}_{ti} y).symm)\n    rw [ht]\n    exact (J.mulVecLin.toContinuousLinearMap.hasFDerivAt).add_const {lean_vector(o['transitions'][o['pair']][1])}")
    theorem("invariants", f"(∀ a v : Vec {n}, (K.transpose *ᵥ a) ⬝ᵥ (J *ᵥ v) = a ⬝ᵥ v) ∧ (∀ (g : Mat {n}) (v w : Vec {n}), (J *ᵥ v) ⬝ᵥ ((K.transpose*g*K) *ᵥ (J *ᵥ w)) = v ⬝ᵥ (g *ᵥ w)) ∧ (∀ T : Mat {n}, Matrix.trace (J*T*K) = Matrix.trace T) ∧ (∀ (T : Mat {n}) (v : Vec {n}), (J*T*K) *ᵥ (J *ᵥ v) = J *ᵥ (T *ᵥ v))",
        "⟨dual_pairing J K invJK,(fun g => covariant_bilinear J K g invJK),(fun T => mixed_trace J K T invJK),(fun T => mixed_action J K T invJK)⟩")
    for i, t in enumerate(o["tensors"]):
        slots = t["slots"]; rank = len(slots)
        encode = literal if rank == 0 else lean_vector if rank == 1 else lean_matrix
        typ = "ℝ" if rank == 0 else f"Vec {n}" if rank == 1 else f"Mat {n}"
        source += f"def s{i} : {typ} := {encode(t['src'])}\ndef d{i} : {typ} := {encode(t['dst'])}\n"
        expr = f"s{i}" if rank == 0 else f"({'J' if slots[0]=='up' else 'K.transpose'}) *ᵥ s{i}" if rank == 1 else f"({'J' if slots[0]=='up' else 'K.transpose'})*s{i}*({'J.transpose' if slots[1]=='up' else 'K'})"
        solve = "" if rank == 0 else "ext i" + (" j" if rank == 2 else "") + "; fin_cases i" + (" <;> fin_cases j" if rank == 2 else "") + " <;> "
        proof = f"by norm_num [s{i},d{i}]" if rank == 0 else f"by {solve}simp only [Matrix.mul_apply,Matrix.transpose_apply] <;> norm_num [s{i},d{i},J,K,Matrix.mulVec,dotProduct,Matrix.transpose,Fin.sum_univ_succ]"
        theorem(f"tensor{i}", f"d{i} = {expr}", proof)
        variance = "["+",".join("."+s for s in slots)+"]"
        dims = "!["+",".join(str(int(x)) for x in t["dimensions"])+"]"
        source += f'def ty{i} : TensorType := ⟨{n},"{o["pair"][0]}",{variance},{dims}⟩\n'
        theorem(f"typeBinding{i}", f'ty{i}.size = {n} ∧ ty{i}.chart = "{o["pair"][0]}" ∧ ty{i}.slots = {variance} ∧ ty{i}.unit = {dims}',
                "⟨rfl,rfl,rfl,rfl⟩")
        if slots in (["up", "down"], ["down", "up"]):
            theorem(f"contraction{i}", f'∃ u, contractType ty{i} = some u ∧ u.slots = [] ∧ u.unit = ty{i}.unit',
                f'⟨{{ty{i} with slots := []}},by decide,rfl,rfl⟩')
    return audit(source, " ∧ ".join("("+x+")" for x in expected), "⟨"+",".join(proofs)+"⟩", binding)


class LeanAffineTensorChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__), "environment": self.backend.status()}),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "finite_tensor_decoder", "affine_chart_semantics"))

    def check(self, claim, bundle, premise_results):
        o = AffineTensorLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != o["claim"].ref or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected affine tensor claim")
        return self.backend.check_source(geometry_source(o, claim.digest), claim.digest)
