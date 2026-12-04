"""Subprocess Lean backend with pinned semantics and kernel/audit certificates.

Input bundles do not supply executable Lean. A small, strict encoder translates
the supported AST into constructors; fixed wrappers state the exact obligations.
"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from .assessment import CheckResult
from .canonical import digest
from .errors import MissingParameter, ValidationError
from .free_fall import DIALECT, FreeFallLink, exact_parameters
from .intervals import rational
from .plugins import Capability


def _file_digest(path):
    return "sha256:" + hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _lake_command():
    found = shutil.which("lake")
    fallback = Path.home() / ".elan/bin/lake"
    return Path(found) if found else fallback if fallback.is_file() else None


def _real_literal(value):
    return f"(({value.numerator} : ℝ) / ({value.denominator} : ℝ))"


def encode_expression(expression):
    """Decode only explicit, algebraic constructors; never interpolate source."""
    if type(expression) is not dict:
        raise ValidationError("lean_ast_unsupported", "Expected an expression object")
    if set(expression) == {"var"}:
        if expression["var"] not in ("H", "R", "g0", "mu", "z", "v"):
            raise ValidationError("lean_ast_unsupported", "Unknown variable in the Lean bridge")
        return f'(PhysHorizon.Syntax.Expr.var "{expression["var"]}")'
    if set(expression) == {"rational"}:
        value = rational(expression["rational"])
        return f"(PhysHorizon.Syntax.Expr.rat ({value.numerator}) {value.denominator})"
    if set(expression) != {"op", "args"} or type(expression["args"]) is not list:
        raise ValidationError("lean_ast_unsupported", "Malformed scalar expression")
    name, args = expression["op"], expression["args"]
    arities = {"add": 2, "sub": 2, "mul": 2, "div": 2, "neg": 1, "pow": 2}
    if type(name) is not str or name not in arities or len(args) != arities[name]:
        raise ValidationError("lean_ast_unsupported", "Unsupported Lean expression operator or arity")
    if name == "pow":
        if type(args[1]) is not dict or set(args[1]) != {"rational"}:
            raise ValidationError("lean_ast_unsupported", "Exponent must be an exact natural number")
        exponent = rational(args[1]["rational"])
        if exponent.denominator != 1 or not 0 <= exponent <= 16:
            raise ValidationError("lean_ast_unsupported", "Exponent must be a natural number at most 16")
        return f"(PhysHorizon.Syntax.Expr.pow {encode_expression(args[0])} {exponent.numerator})"
    return f"(PhysHorizon.Syntax.Expr.{name} " + " ".join(encode_expression(arg) for arg in args) + ")"


class LeanBackend:
    def __init__(self, project=None, lake=None, timeout=120):
        from .installation import default_project
        self.project = Path(project) if project is not None else default_project()
        self.lake = Path(lake) if lake is not None else _lake_command()
        self.timeout = timeout
        self._environment = None
        self._certificates = {}
        self._status = None
        lock_path = self.project / "requirements.lock.json"
        self.lock = json.loads(lock_path.read_text()) if lock_path.is_file() else {}

    def _run(self, args, **kwargs):
        environment = dict(os.environ)
        if self.lake:
            environment["PATH"] = str(self.lake.parent) + os.pathsep + environment.get("PATH", "")
        environment.update(kwargs.pop("env", {}))
        return subprocess.run(args, cwd=self.project, env=environment, capture_output=True, text=True,
                              timeout=self.timeout, **kwargs)

    def status(self):
        if self._status is not None:
            return self._status
        status = {"available": False, "reason": "lean_project_or_lake_missing"}
        self._status = status
        if not self.project.is_dir() or self.lake is None or not self.lake.is_file():
            return status
        sources = {str(path.relative_to(self.project)): _file_digest(path) for path in sorted(self.project.glob("PhysHorizon/*.lean"))}
        for name in ("lakefile.toml", "lean-toolchain", "lake-manifest.json", "requirements.lock.json", "PhysHorizon.lean"):
            path = self.project / name
            if not path.is_file():
                return status
            sources[name] = _file_digest(path)
        try:
            manifest = json.loads((self.project / "lake-manifest.json").read_text())
            locked = {package["name"]: package for package in manifest["packages"]}
            if locked.get("mathlib", {}).get("rev") != self.lock.get("mathlib_revision"):
                status["reason"] = "mathlib_version_mismatch"
                return status
            for name, package in sorted(locked.items()):
                path = self.project / ".lake/packages" / name
                head = self._run(["git", "-C", str(path), "rev-parse", "HEAD"])
                if head.returncode or head.stdout.strip() != package["rev"]:
                    status["reason"] = "lean_dependency_missing_or_changed"
                    return status
                dirty = self._run(["git", "-C", str(path), "diff", "--name-only", "HEAD", "--", "*.lean", "*.toml", "*.json", "lean-toolchain"])
                if dirty.returncode or dirty.stdout.strip():
                    status["reason"] = "lean_dependency_source_modified"
                    return status
            # No implicit builds or downloads during evaluation.
            for module in ("Syntax", "FreeFall", "Trajectory", "Composition", "Contracts", "Poisson", "Probability", "Bridge", "Audit",
                           "Scenario", "Modeling", "Approximation", "Typed", "Geometry", "Mesh",
                           "WeakComputation", "Relu", "Newton", "Mechanics", "Frames", "Bodies", "Analytical",
                           "Lagrangian", "Coordinates", "Nonholonomic", "Oscillations", "RigidDynamics", "Canonical", "Continuum",
                           "Variational", "Orbits", "HamiltonJacobi", "Nonlinear", "MechanicsInstances",
                           "KeplerTime", "TimeCoordinates", "ConstrainedFlow", "Impacts", "OpenSystems", "RigidStability", "PhaseGeometry", "ActionAngle", "CoarseGraining", "Behavior", "Discovery",
                           "HamiltonFlow", "EulerAngles", "HeavyTop", "ContinuumIntegral", "MomentDynamics", "Perturbation", "Resonance", "Bifurcation",
                           "ConstraintDomain", "ControlVolumes", "DifferentialGeometry", "ElasticBoundary", "GeneratingImplicit",
                           "HamiltonExistence", "ManifoldDynamics", "MemoryLink", "NonlinearEscape", "NonlinearStability",
                           "OrbitPeriod", "ParabolicKepler", "SpectralFloquet", "StrainCompatibility", "TopQuadrature", "HyperbolicKepler",
                           "Kinematics", "MechanicalModels", "MechanicalComposition",
                           "LinearDynamics", "LinearHamilton", "GlobalDynamics", "RollingDisk", "RigidQuadrature",
                           "KeplerInitial", "RadialCollision", "Scattering", "CollisionHistory", "HJComplete",
                           "IntegrableDynamics", "InvariantTorus", "ContactGeometry", "NonlinearOrbits",
                           "CompatibleStrain", "FluidTransport", "ViscousChannel", "MaterialTransport", "DilationTransport", "RotatingFluid", "ConjugateDynamics", "CauchyTransport", "HyperbolicScattering", "Korn", "Electromagnetism", "ElectromagneticExamples"):
                if not (self.project / f".lake/build/lib/lean/PhysHorizon/{module}.olean").is_file():
                    status["reason"] = "lean_project_not_built"
                    return status
            elan = self.lake.parent / "elan"
            if elan.is_file():
                which = self._run([str(elan), "which", "lean"])
            else:
                which = self._run(["which", "lean"])
            lean = Path(which.stdout.strip())
            if which.returncode or not lean.is_file():
                status["reason"] = "lean_executable_unavailable"
                return status
            version = self._run([str(lean), "--version"])
            if version.returncode or self.lock.get("lean_commit") not in version.stdout:
                status["reason"] = "lean_version_mismatch"
                return status
            up_to_date = self._run([str(self.lake), "--no-build", "--rehash", "build", "PhysHorizon"])
            if up_to_date.returncode:
                status["reason"] = "lean_build_stale"
                return status
            search = self._run([str(self.lake), "env", "printenv", "LEAN_PATH"])
            if search.returncode:
                status["reason"] = "lean_search_path_unavailable"
                return status
            # Bind the compiled modules (including private proof bodies) as well.
            build = self.project / ".lake/build/lib/lean/PhysHorizon"
            for path in sorted(build.glob("*.olean*")):
                sources["compiled/" + path.name] = _file_digest(path)
            sources["lean_executable"] = _file_digest(lean)
            status.update(available=True, reason="ready", lean_version=version.stdout.strip(),
                          toolchain=self.lock["toolchain"], mathlib_revision=self.lock["mathlib_revision"],
                          environment_digest=digest(sources))
            self._environment = {"lean": str(lean), "LEAN_PATH": search.stdout.strip()}
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError):
            status["reason"] = "lean_probe_failed"
        return status

    def check_source(self, source, binding_digest):
        """Compile a generated fixed wrapper and consume its audited certificate."""
        status = self.status()
        if not status["available"]:
            return CheckResult.pending(status["reason"], backend="lean4")
        cache_key = digest({"source": source, "binding": binding_digest, "environment": status["environment_digest"]})
        if cache_key in self._certificates:
            return self._certificates[cache_key]
        try:
            with tempfile.TemporaryDirectory(prefix="physhorizon-lean-") as temporary:
                wrapper = Path(temporary) / "Request.lean"
                wrapper.write_text(source, encoding="utf-8")
                process = self._run([self._environment["lean"], "-j1", str(wrapper)],
                                    env={"LEAN_PATH": self._environment["LEAN_PATH"]})
            # A proof search/typecheck failure is not a mathematical counterexample.
            if process.returncode:
                return CheckResult("completed", "inconclusive", {"reason": "lean_rejected_candidate",
                    "backend": "lean4", "diagnostic": process.stdout.replace(str(wrapper), "Request.lean")[-6000:]})
            marker = "PHYSHORIZON_CERTIFICATE "
            lines = [line.split(marker, 1)[1] for line in process.stdout.splitlines() if marker in line]
            if len(lines) != 1:
                raise ValidationError("lean_certificate_missing", "Expected exactly one Lean audit certificate")
            certificate = json.loads(lines[0])
            if certificate.get("binding_digest") != binding_digest or certificate.get("kernel_checked") is not True:
                raise ValidationError("lean_certificate_mismatch", "Lean certificate does not bind the requested claim")
            if set(certificate.get("axioms", [])) - set(self.lock["allowed_axioms"]):
                raise ValidationError("lean_forbidden_axiom", "Lean certificate exceeds the configured axiom policy")
            result = CheckResult.passed(method="lean4_kernel_with_type_and_axiom_audit", audit=certificate,
                wrapper_source_digest=digest({"source": source}), wrapper_source=source,
                environment_digest=status["environment_digest"], toolchain=status["toolchain"],
                mathlib_revision=status["mathlib_revision"])
            self._certificates[cache_key] = result
            return result
        except subprocess.TimeoutExpired:
            return CheckResult.pending("lean_timeout", timeout_seconds=self.timeout)
        except OSError:
            return CheckResult.pending("lean_process_unavailable")


class LeanFreeFallChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        status = self.backend.status()
        self.capability = Capability("lean4.free_fall", "0.3.0",
            digest({"adapter": _file_digest(__file__), "environment": status}), (DIALECT,), ("formal_proof",),
            ("lean_kernel", "pinned_mathlib", "restricted_ast_decoder", "axiom_allowlist"))

    def check(self, claim, bundle, premise_results):
        objects = FreeFallLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref not in [item.ref for item in objects["claims"].values()]:
            raise ValidationError("lean_claim_mismatch", "Claim is not an obligation of the validated link")
        theorem_id = claim.payload["theorem_id"]
        required_premises = claim.payload["premise_refs"]
        if set(premise_results) != set(required_premises) or any(result.verdict != "pass" for result in premise_results.values()):
            return CheckResult.pending("premise_not_discharged", premise_refs=required_premises)
        try:
            parameters = exact_parameters(objects["context"])
        except MissingParameter as error:
            return CheckResult.pending("missing_exact_parameter", parameter=error.path)
        H, R, g = (_real_literal(parameters[name]) for name in ("H", "R", "g0"))
        source_rhs = objects["source"].payload["mathematical_problem"]["equations"][1]["args"][1]
        target_rhs = objects["target"].payload["mathematical_problem"]["equations"][1]["args"][1]
        delta_rhs = objects["package"].payload["bound_expressions"]["delta_g"]
        mu_rhs = objects["source"].payload["mathematical_problem"]["parameter_bindings"]["mu"]
        source = f'''import PhysHorizon
set_option autoImplicit false
set_option maxRecDepth 2048
open PhysHorizon.FreeFall PhysHorizon.Bridge PhysHorizon.Syntax
noncomputable section
def H : ℝ := {H}
def R : ℝ := {R}
def g : ℝ := {g}
def decodedSource : Expr := {encode_expression(source_rhs)}
def decodedTarget : Expr := {encode_expression(target_rhs)}
def decodedDelta : Expr := {encode_expression(delta_rhs)}
def decodedMu : Expr := {encode_expression(mu_rhs)}
theorem sourceShape : decodedSource = inverseRhs := rfl
theorem targetShape : decodedTarget = constantRhs := rfl
theorem deltaShape : decodedDelta = deltaRhs := rfl
theorem muShape : decodedMu = muRhs := rfl
theorem sourceSemantics (z v : ℝ) : eval (env H R g z v) decodedSource = -gravity R g z := by
  rw [sourceShape]
  exact inverse_rhs_semantics H R g z v
theorem targetSemantics (z v : ℝ) : eval (env H R g z v) decodedTarget = -g := by
  rw [targetShape]
  exact constant_rhs_semantics H R g z v
theorem deltaSemantics (z v : ℝ) : eval (env H R g z v) decodedDelta = deltaGravity H R g := by
  rw [deltaShape]
  exact delta_rhs_semantics H R g z v
theorem muSemantics (z v : ℝ) : eval (env H R g z v) decodedMu = g * R ^ 2 := by
  rw [muShape]
  exact mu_rhs_semantics H R g z v
'''
        acceleration_proof = "acceleration_bound H R g (by norm_num [H]) (by norm_num [R]) (by norm_num [g])"
        domain_proof = "common_preimpact_domain H R g (by norm_num [H]) (by norm_num [R]) (by norm_num [g])"
        position_proof = f"position_comparison H R g ({acceleration_proof})"
        event_proof = f"event_comparison H R g (by norm_num [H]) (by norm_num [R]) (by norm_num [g]) ({position_proof})"
        definitions = {
            "acceleration_comparison": ("AccelerationBound H R g", acceleration_proof),
            "common_preimpact_domain": ("CommonPreimpactDomain H R g", domain_proof),
            "position_comparison": ("CertifiedPositionBound H R g", f"certified_position_bound H R g ({domain_proof}) ({position_proof})"),
            "first_crossing_comparison": ("CertifiedFirstCrossingBound H R g", f"certified_first_crossing_bound H R g ({domain_proof}) ({event_proof})"),
        }
        if theorem_id not in definitions:
            return CheckResult("unsupported", details={"reason": "unsupported_lean_theorem"})
        expected, proof = definitions[theorem_id]
        # Types of these bridge proofs are part of the audited theorem itself.
        source += f'''def Expected : Prop :=
  (∀ z v : ℝ, eval (env H R g z v) decodedSource = -gravity R g z) ∧
  (∀ z v : ℝ, eval (env H R g z v) decodedTarget = -g) ∧
  (∀ z v : ℝ, eval (env H R g z v) decodedDelta = deltaGravity H R g) ∧
  (∀ z v : ℝ, eval (env H R g z v) decodedMu = g * R ^ 2) ∧
  {expected}
theorem checked : Expected := ⟨sourceSemantics, targetSemantics, deltaSemantics, muSemantics, {proof}⟩
physhorizon_audit checked expected Expected binding "{claim.digest}"
'''
        return self.backend.check_source(source, claim.digest)
