"""Real Lean checkers for uniform-parameter links and their composed path."""

from .assessment import CheckResult
from .canonical import digest
from .errors import MissingParameter, ValidationError
from .ir import Bundle
from .lean_backend import LeanBackend, _file_digest, _real_literal, encode_expression
from .plugins import Capability
from .uniform_gravity import (CHECKER_ID, DIALECT, UniformGravityLink, parameters,
                              uniform_parameter)


def _header(values):
    source = '''import PhysHorizon
set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 1600000
open PhysHorizon.FreeFall PhysHorizon.Composition PhysHorizon.Bridge PhysHorizon.Syntax
noncomputable section
'''
    for name, value in values.items():
        source += f"def {name} : ℝ := {_real_literal(value)}\n"
    return source


def _audit(source, expected, proof, binding):
    return source + f'''def Expected : Prop := {expected}
theorem checked : Expected := {proof}
physhorizon_audit checked expected Expected binding "{binding}"
'''


class LeanUniformChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__), "environment": self.backend.status()}),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "pinned_mathlib", "fixed_uniform_parameter_semantics"))

    def check(self, claim, bundle, premise_results):
        objects = UniformGravityLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != objects["claim"].ref or premise_results:
            raise ValidationError("lean_claim_mismatch", "Uniform checker requires its exact claim and premise set")
        try:
            p = parameters(objects)
        except MissingParameter as error:
            return CheckResult.pending("missing_exact_parameter", parameter=error.path)
        source = _header({"H": p["H"], "g": p["g0"], "a": p["source_g"], "b": p["target_g"]})
        rhs = objects["target"].payload["mathematical_problem"]["equations"][1]["args"][1]
        source += f'''def decoded : Expr := {encode_expression(rhs)}
theorem decodedShape : decoded = constantRhs := rfl
theorem sourceSemantics (z v : ℝ) : eval (env H 1 a z v) decoded = -a := by
  rw [decodedShape]; exact constant_rhs_semantics H 1 a z v
theorem targetSemantics (z v : ℝ) : eval (env H 1 b z v) decoded = -b := by
  rw [decodedShape]; exact constant_rhs_semantics H 1 b z v
'''
        expected = '''(∀ z v : ℝ, eval (env H 1 a z v) decoded = -a) ∧
  (∀ z v : ℝ, eval (env H 1 b z v) decoded = -b) ∧ UniformParameterComparison H g a b'''
        proof = '''⟨sourceSemantics, targetSemantics,
  uniform_parameter_comparison H g a b (by norm_num [H]) (by norm_num [g])
    (by norm_num [a]) (by norm_num [b]) (by norm_num [a, g]) (by norm_num [b, a])⟩'''
        return self.backend.check_source(_audit(source, expected, proof, claim.digest), claim.digest)


class LeanScalarChainChecker:
    """The first route has native end-to-end semantics, not uninterpreted claims."""

    def __init__(self, backend=None):
        from .composition import CHECKER_ID as CHAIN_CHECKER_ID, DIALECT as CHAIN_DIALECT
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHAIN_CHECKER_ID, "0.1.0", digest({"source": _file_digest(__file__), "environment": self.backend.status()}),
            (CHAIN_DIALECT,), ("formal_composition",), ("lean_kernel", "pinned_mathlib", "scalar_triangle", "fixed_radial_uniform_route"))

    def check_composition(self, bundle, objects, contracts, precision=60):
        from .free_fall import PLUGIN_ID as FREE_FALL_ID, FreeFallLink, exact_parameters
        from .uniform_gravity import PLUGIN_ID as UNIFORM_ID
        steps = objects["steps"]
        if (steps[0].payload["plugin_id"] != FREE_FALL_ID
                or any(step.payload["plugin_id"] != UNIFORM_ID for step in steps[1:])):
            return CheckResult("unsupported", details={"reason": "formal_route_not_implemented",
                "supported_route": "radial_inverse_to_constant_then_ordered_uniform_parameter_changes"})
        base = FreeFallLink(self.capability.implementation_digest).validate(Bundle(bundle.artifacts, steps[0].ref))
        uniform_steps = []
        try:
            p = exact_parameters(base["context"])
            target = bundle.get(objects["request"].payload["target_view_ref"], "model_view")
            b = uniform_parameter(bundle, target, base).require_exact("target_g", "m/s^2")
            for step in steps[1:]:
                validated = UniformGravityLink(self.capability.implementation_digest).validate(Bundle(bundle.artifacts, step.ref))
                if validated["reference_request"].ref != steps[0].ref:
                    raise ValidationError("observable_mismatch", "Uniform links must share the exact reference request/time")
                parameters(validated)
                uniform_steps.append(validated)
        except MissingParameter as error:
            return CheckResult.pending("missing_exact_parameter", parameter=error.path)
        from .intervals import sqrt_interval
        from .free_fall import calculate_bounds
        from .uniform_gravity import numeric_bounds
        all_parameters = [parameters(step) for step in uniform_steps]
        numeric = [numeric_bounds(values, precision) for values in all_parameters]
        radial = calculate_bounds(p["H"], p["R"], p["g0"], precision)
        times = [sqrt_interval(2 * p["H"] / p["g0"], precision)] + [entry["times"]["target"] for entry in numeric]
        values = {"H": p["H"], "R": p["R"], "g": p["g0"], "b": b}
        for index, interval in enumerate(times):
            values["lo" + str(index)] = interval.lower
            values["hi" + str(index)] = interval.upper
            values["a" + str(index)] = p["g0"] if index == 0 else all_parameters[index - 1]["target_g"]
        by_observable = {item.observable: item for item in contracts}
        for observable, name in (("radial_position_at_T0", "position"), ("first_surface_crossing_time", "impact_time")):
            if observable in by_observable:
                symbol = "ep" if name == "position" else "et"
                values[symbol] = by_observable[observable].upper_bound
                values[symbol + "0"] = radial["error_intervals"][name].upper
                for index, entry in enumerate(numeric, 1):
                    values[symbol + str(index)] = entry["bounds"][name]
        source = _header(values)
        source += """theorem hc : CommonPreimpactDomain H R g :=
  common_preimpact_domain H R g (by norm_num [H]) (by norm_num [R]) (by norm_num [g])
theorem ha : AccelerationBound H R g :=
  acceleration_bound H R g (by norm_num [H]) (by norm_num [R]) (by norm_num [g])
theorem hp : CertifiedPositionBound H R g :=
  certified_position_bound H R g hc (position_comparison H R g ha)
theorem ht : CertifiedFirstCrossingBound H R g :=
  certified_first_crossing_bound H R g hc
    (event_comparison H R g (by norm_num [H]) (by norm_num [R]) (by norm_num [g])
      (position_comparison H R g ha))
theorem hu : UniformParameterComparison H g g b :=
  uniform_parameter_comparison H g g b (by norm_num [H]) (by norm_num [g])
    (by norm_num [g]) (by norm_num [b]) (by rfl) (by norm_num [b, g])
"""
        count = len(numeric)
        for index in range(count + 1):
            source += f"""theorem timeEnclosure{index} : lo{index} ≤ impactTime H a{index} ∧ impactTime H a{index} ≤ hi{index} := by
  apply sqrt_enclosure <;> norm_num [H, a{index}, lo{index}, hi{index}]
"""
        for index in range(1, count + 1):
            prev = index - 1
            source += f"""theorem uniform{index} : UniformParameterComparison H g a{prev} a{index} :=
  uniform_parameter_comparison H g a{prev} a{index} (by norm_num [H]) (by norm_num [g])
    (by norm_num [a{prev}]) (by norm_num [a{index}]) (by norm_num [a{prev}, g]) (by norm_num [a{index}, a{prev}])
"""
            if "ep" in values:
                source += f"""theorem positionStep{index} :
    |constantPosition H a{prev} (impactTime H g) - constantPosition H a{index} (impactTime H g)| ≤ ep{index} := by
  rw [uniform{index}.2.2.2.2.1]
  norm_num [a{prev}, a{index}, H, g, ep{index}]
"""
            if "et" in values:
                if all_parameters[prev]["source_g"] == all_parameters[prev]["target_g"]:
                    proof = f"simp [a{prev}, a{index}, et{index}]"
                else:
                    proof = f"""rw [uniform{index}.2.2.2.2.2]
  have hd := sub_le_sub timeEnclosure{index}.2 timeEnclosure{prev}.1
  have he : hi{index} - lo{prev} ≤ et{index} := by norm_num [hi{index}, lo{prev}, et{index}]
  exact hd.trans he"""
                source += f"""theorem impactStep{index} : |impactTime H a{prev} - impactTime H a{index}| ≤ et{index} := by
  {proof}
"""
        propositions, proofs = [], []
        for symbol, native, statement in (("ep", "position", "CertifiedChainPosition"), ("et", "impact", "CertifiedChainImpact")):
            if symbol not in values:
                continue
            budgets = ", ".join(symbol + str(index) for index in range(count + 1))
            body = "BoundedPath.nil _"
            for index in range(count, 0, -1):
                body = f"BoundedPath.cons {native}Step{index} ({body})"
            if symbol == "ep":
                source += """theorem positionNative : CertifiedChainPosition H R g b ep := by
  obtain ⟨T, z, v, hT, hs, hcross, hT0, hlo, hhi⟩ := hp.2
  have first : |z (impactTime H g) - constantPosition H a0 (impactTime H g)| ≤ ep0 := by
    change |z (Real.sqrt (2 * H / g)) - constantPosition H g (Real.sqrt (2 * H / g))| ≤ ep0
    rw [abs_of_nonneg hlo]
    have he : deltaGravity H R g * (2 * H / g) / 2 ≤ ep0 := by norm_num [deltaGravity, H, R, g, ep0]
    exact hhi.trans he
"""
                source += f"""  have path : BoundedPath (z (impactTime H g)) (constantPosition H b (impactTime H g)) [{budgets}] :=
    BoundedPath.cons first ({body})
  have total : ([{budgets}] : List ℝ).sum ≤ ep := by norm_num [{', '.join(['ep'] + ['ep' + str(i) for i in range(count + 1)])}]
  exact ⟨hc, hu, T, z, v, hT, hs, hcross, hT0, path.bound.trans total⟩
"""
                proofs.append("positionNative")
            else:
                source += """theorem impactNative : CertifiedChainImpact H R g b et := by
  obtain ⟨T, z, v, hT, hs, hcross, hbefore, hvneg, hlo, hhi⟩ := ht.2
  have first : |T - impactTime H a0| ≤ et0 := by
    change |T - Real.sqrt (2 * H / g)| ≤ et0
    rw [abs_of_nonneg hlo]
    have hb : impactTime H g * H / R ≤ hi0 * H / R :=
      div_le_div_of_nonneg_right (mul_le_mul_of_nonneg_right timeEnclosure0.2 (by norm_num [H])) (by norm_num [R])
    have he : hi0 * H / R ≤ et0 := by norm_num [hi0, H, R, et0]
    exact hhi.trans (hb.trans he)
"""
                source += f"""  have path : BoundedPath T (impactTime H b) [{budgets}] :=
    BoundedPath.cons first ({body})
  have total : ([{budgets}] : List ℝ).sum ≤ et := by norm_num [{', '.join(['et'] + ['et' + str(i) for i in range(count + 1)])}]
  exact ⟨hc, hu, T, z, v, hT, hs, hcross, hbefore, hvneg, path.bound.trans total⟩
"""
                proofs.append("impactNative")
            propositions.append(statement + " H R g b " + symbol)
        expected = " ∧ ".join(propositions)
        proof = proofs[0] if len(proofs) == 1 else "⟨" + ", ".join(proofs) + "⟩"
        binding = digest({"chain": objects["chain"].ref.to_dict(), "contracts": [contract.to_dict() for contract in contracts]})
        return self.backend.check_source(_audit(source, expected, proof, binding), binding)
