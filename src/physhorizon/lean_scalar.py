"""Fixed Lean constructors for exact scalar polynomial certificates."""

from fractions import Fraction

from .intervals import Interval
from .lean_backend import _real_literal
from .polynomial import interval_mul


def literal(value):
    return _real_literal(Fraction(value))


def expression(coefficients, variable="x"):
    result = "(0 : ℝ)"
    for value in reversed(coefficients):
        result = f"({literal(value)} + {variable} * {result})"
    return result


HEADER = '''import PhysHorizon
set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000
open PhysHorizon.Contracts PhysHorizon.Composition
noncomputable section
'''


def audit(source, expected, proof, binding):
    return source + f'''def Expected : Prop := {expected}
theorem checked : Expected := {proof}
physhorizon_audit checked expected Expected binding "{binding}"
'''


def range_proof(name, coefficients, domain):
    """Emit a Horner range proof, verifying every rational interval endpoint."""
    lo, hi = literal(domain.lower), literal(domain.upper)
    previous = Interval.point(Fraction(0))
    source = f'''def {name}0 (_x : ℝ) : ℝ := 0
theorem {name}Range0 (x : ℝ) (_hx : {lo} ≤ x ∧ x ≤ {hi}) :
    (0 : ℝ) ≤ {name}0 x ∧ {name}0 x ≤ 0 := by simp [{name}0]
'''
    definitions = [name + "0"]
    for index, coefficient in enumerate(reversed(coefficients), 1):
        product = interval_mul(domain, previous)
        current = Interval(product.lower + coefficient, product.upper + coefficient)
        ml, mh = literal(product.lower), literal(product.upper)
        cl, ch, c = literal(current.lower), literal(current.upper), literal(coefficient)
        source += f'''def {name}{index} (x : ℝ) : ℝ := {c} + x * {name}{index-1} x
theorem {name}Range{index} (x : ℝ) (hx : {lo} ≤ x ∧ x ≤ {hi}) :
    {cl} ≤ {name}{index} x ∧ {name}{index} x ≤ {ch} := by
  have hp := {name}Range{index-1} x hx
  have hm : {ml} ≤ x * {name}{index-1} x ∧ x * {name}{index-1} x ≤ {mh} := by
    apply interval_mul hx hp <;> norm_num
  change {cl} ≤ {c} + x * {name}{index-1} x ∧ {c} + x * {name}{index-1} x ≤ {ch}
  exact interval_add (show {c} ≤ {c} ∧ {c} ≤ {c} from ⟨le_rfl, le_rfl⟩) hm (by norm_num) (by norm_num)
'''
        definitions.append(name + str(index))
        previous = current
    count = len(coefficients)
    source += f'''def {name} (x : ℝ) : ℝ := {expression(coefficients)}
theorem {name}Range (x : ℝ) (hx : {lo} ≤ x ∧ x ≤ {hi}) :
    {literal(previous.lower)} ≤ {name} x ∧ {name} x ≤ {literal(previous.upper)} := by
  simpa only [{name}, {', '.join(reversed(definitions))}] using {name}Range{count} x hx
'''
    return source, previous


def absolute_range(name, interval, bound, theorem="errorBound"):
    return f'''theorem {theorem} (x : ℝ) (hx : DOMAIN_LO ≤ x ∧ x ≤ DOMAIN_HI) : |{name} x| ≤ {literal(bound)} := by
  have hr := {name}Range x hx
  exact abs_le.mpr ⟨(show -{literal(bound)} ≤ {literal(interval.lower)} by norm_num).trans hr.1,
    hr.2.trans (show {literal(interval.upper)} ≤ {literal(bound)} by norm_num)⟩
'''


def derivative_proof(name, coefficients, derivative_name):
    term = "(hasDerivAt_const x (0 : ℝ))"
    for coefficient in reversed(coefficients):
        term = f"(((hasDerivAt_id x).mul {term}).const_add {literal(coefficient)})"
    return f'''theorem {name}Derivative (x : ℝ) : HasDerivAt {name} ({derivative_name} x) x := by
  change HasDerivAt (fun y : ℝ => {expression(coefficients, 'y')}) ({derivative_name} x) x
  convert {term} using 1 <;> simp only [{derivative_name}, Pi.mul_apply, id_eq] <;> ring
'''
