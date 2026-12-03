"""Solver-neutral acceptance of stored ReLU functions and bound computation runs.

The producer, optimiser and run log are provenance, not trusted proofs. The
checker reinterprets every stored weight exactly and proves cellwise semantics.
"""
from fractions import Fraction as F
import hashlib

from .canonical import digest, require_fields, require_text
from .errors import ValidationError
from .ir import Artifact, Bundle
from .lean_backend import LeanBackend, _file_digest
from .lean_scalar import audit, literal
from .mesh import (PoissonMeshLink, calculate, mesh_source,
                   DIALECT as MESH_DIALECT, PLUGIN_ID as MESH_PLUGIN,
                   CHECKER_ID as MESH_CHECKER, STATEMENT_ID as MESH_STATEMENT,
                   package_payload as mesh_package, parse_mesh)
from .intervals import rational
from .plugins import Capability

DIALECT = "physhorizon.relu_candidate/0.1"
PLUGIN_ID = "computation.relu_poisson"
CHECKER_ID = "lean4.relu_poisson"
STATEMENT_ID = "stored_relu_continuous_error.v1"


def package_payload():
    return dict(package_id="computation.relu_poisson", version="0.1.0", statement_id=STATEMENT_ID,
                network="bias+slope*x+sum(weight*max(0,x-knot)); gain=1",
                weight_semantics="exact_stored_rationals", certificate="all_cells_network_identity_and_continuous_error",
                gradient_semantics=mesh_package()["gradient_semantics"])


def parse_weights(p, nodes):
    require_fields(p, ("architecture", "bias", "slope", "neurons", "unit"))
    if p["architecture"] != "relu_single_hidden_fixed_knots" or p["unit"] != "1":
        raise ValidationError("unsupported_network", "Expected dimensionless fixed-knot ReLU network")
    raw = p["neurons"]
    if type(raw) is not list or len(raw) != len(nodes)-2:
        raise ValidationError("network_mesh_mismatch", "Every internal knot must delimit a mesh cell")
    neurons = []
    for entry in raw:
        require_fields(entry, ("weight", "knot"))
        neurons.append((rational(entry["weight"]), rational(entry["knot"])))
    if tuple(k for _, k in neurons) != nodes[1:-1]:
        raise ValidationError("network_mesh_mismatch", "Mesh must contain every knot exactly once in order")
    return rational(p["bias"]), rational(p["slope"]), tuple(neurons)


def network_value(weights, x):
    b, s, neurons = weights
    return b+s*x+sum((w*max(F(0), x-k) for w,k in neurons), F(0))


def project_mesh(bundle, values, reconstruction, producer):
    """A semantic projection only; no candidate solver or training runs here."""
    req = bundle.resolve(bundle.request_ref); rp = req.payload
    target_id = rp["target_view_ref"]; target = bundle.get(target_id).payload
    run_id = target["run_ref"]; run = bundle.get(run_id).payload
    link_id = rp["link_ref"]; link = bundle.get(link_id).payload
    keep = {rp["context_ref"], rp["source_view_ref"], target_id, target["mesh_ref"], target["discretization_ref"], run_id,
            link_id, link["package_ref"], link["domain_ref"], link["claim_ref"], rp["acceptance_ref"], req.id}
    context = bundle.get(rp["context_ref"]); scenario = bundle.get(context.payload["scenario_ref"])
    keep.add(scenario.id); keep.update(scenario.payload.get("source_refs", []))
    payloads = {}
    for key in keep:
        p = bundle.get(key).payload
        if key == req.id: p["plugin_id"] = MESH_PLUGIN
        elif key == target_id:
            p = {k:p[k] for k in ("context_ref", "problem_ref", "mesh_ref", "discretization_ref", "run_ref")}
            p.update(representation="P1_nodal", values=list(map(str,values)), smooth_reconstruction=list(map(str,reconstruction)), producer=producer)
        elif key == run_id:
            p = dict(problem_ref=run["problem_ref"], mesh_ref=run["mesh_ref"], discretization_ref=run["discretization_ref"],
                     producer=producer, arithmetic="exact_rational", execution_state="completed")
        elif key == link_id: p["plugin_id"] = MESH_PLUGIN
        elif key == link["package_ref"]: p = mesh_package()
        elif key == link["claim_ref"]: p.update(theorem_id="poisson_mesh", checker_id=MESH_CHECKER, statement_id=MESH_STATEMENT)
        payloads[key] = p
    made = {}
    for key in bundle.closure(req.id):
        if key not in keep: continue
        old = bundle.get(key)
        refs = [made[r.id].ref for r in old.input_refs if r.id in keep]
        made[key] = Artifact.create(key, old.kind, MESH_DIALECT, payloads[key], refs)
    return Bundle(tuple(made.values()), made[req.id].ref)


class ReluComputationLink(PoissonMeshLink):
    def __init__(self, implementation_digest):
        self.capability = Capability(PLUGIN_ID, "0.1.0", implementation_digest, (DIALECT,),
            ("solver_output_validation", "run_manifest_validation", "validated_enclosure", "law_instance_check"),
            ("stored_weight_semantics", "continuous_reconstruction_transfer", "untrusted_candidate_producer"))

    def validate(self, bundle):
        req = bundle.resolve(bundle.request_ref); p = req.payload
        require_fields(p, ("plugin_id", "context_ref", "source_view_ref", "target_view_ref", "link_ref", "acceptance_ref", "observables"), ("plugin_requirements",))
        if req.dialect != DIALECT or p.get("plugin_id") != PLUGIN_ID:
            raise ValidationError("unsupported_request", "Expected stored network certification")
        target = bundle.get(p["target_view_ref"], "model_view"); tp = target.payload
        require_fields(tp, ("context_ref", "problem_ref", "mesh_ref", "discretization_ref", "run_ref", "representation", "weights_ref", "smooth_reconstruction", "producer"))
        if tp["representation"] != "stored_relu":
            raise ValidationError("candidate_mismatch", "Certify the actual stored network")
        nodes = parse_mesh(bundle.get(tp["mesh_ref"], "mesh").payload)
        weights_artifact = bundle.get(tp["weights_ref"], "network_weights")
        weights = parse_weights(weights_artifact.payload, nodes)
        values = tuple(network_value(weights, x) for x in nodes)
        raw = tp["smooth_reconstruction"]
        if type(raw) is not list or not 1 <= len(raw) <= 17:
            raise ValidationError("unsupported_degree", "Reconstruction degree is limited to sixteen")
        reconstruction = tuple(rational(x) for x in raw)
        run = bundle.get(tp["run_ref"], "solver_run"); r = run.payload
        require_fields(r, ("problem_ref", "mesh_ref", "discretization_ref", "producer", "arithmetic", "execution_state",
                           "input_ref", "output_ref", "producer_ref", "log_ref"))
        producer_source = bundle.get(r["producer_ref"], "producer_source")
        require_fields(producer_source.payload, ("language", "text", "content_digest"))
        script = producer_source.payload
        require_text(script["text"], "producer_source.text")
        actual_hash = "sha256:"+hashlib.sha256(script["text"].encode("utf-8")).hexdigest()
        if script["language"] != "python" or script["content_digest"] != actual_hash:
            raise ValidationError("producer_source_mismatch", "Bind the exact producer bytes; never execute bundle code")
        producer = tp["producer"]
        if type(producer) is not dict or producer.get("script_digest") != actual_hash:
            raise ValidationError("producer_source_mismatch", "Candidate producer differs from bound source")
        inp = bundle.get(r["input_ref"], "computation_input"); ip = inp.payload
        require_fields(ip, ("problem_ref", "mesh_ref", "discretization_ref", "training_spec"))
        if any(ip[k] != tp[k] for k in ("problem_ref", "mesh_ref", "discretization_ref")):
            raise ValidationError("computation_input_mismatch", "Actual run input must select the certified problem/mesh/method")
        training = ip["training_spec"]
        require_fields(training, ("objective", "optimizer", "steps", "learning_rate", "quadrature_points", "initial_weights", "rounding_digits"))
        if training["objective"] != "dirichlet_ritz_energy" or training["optimizer"] != "full_batch_gradient_descent" or training["initial_weights"] != "zero":
            raise ValidationError("unsupported_training", "Declare this adapter's actual training recipe")
        if (type(training["steps"]) is not int or not 1 <= training["steps"] <= 100000 or
            type(training["quadrature_points"]) is not int or not 2 <= training["quadrature_points"] <= 4096 or
            type(training["rounding_digits"]) is not int or not 1 <= training["rounding_digits"] <= 12 or rational(training["learning_rate"]) <= 0):
            raise ValidationError("invalid_training", "Invalid training recipe")
        out = bundle.get(r["output_ref"], "computation_output"); op = out.payload
        require_fields(op, ("input_ref", "weights_ref", "representation", "smooth_reconstruction", "producer", "raw_stdout"))
        if (op["input_ref"] != inp.id or op["weights_ref"] != weights_artifact.id or op["representation"] != tp["representation"] or
            op["smooth_reconstruction"] != raw or op["producer"] != producer):
            raise ValidationError("computation_output_mismatch", "Run output must be the exact certified candidate")
        from .canonical import loads
        stdout = loads(op["raw_stdout"])
        require_fields(stdout, ("input_digest", "producer", "weights", "smooth_reconstruction", "training_log"))
        expected_input = dict(nodes=bundle.get(tp["mesh_ref"]).payload["nodes"], forcing=bundle.get(tp["problem_ref"]).payload["forcing"],
                              boundary=[bundle.get(tp["problem_ref"]).payload["boundary"][k] for k in ("left", "right")], training_spec=training)
        if stdout["input_digest"] != digest(expected_input) or stdout["weights"] != weights_artifact.payload or stdout["smooth_reconstruction"] != raw or stdout["producer"] != producer:
            raise ValidationError("run_output_mismatch", "Raw producer output differs from input/weights/reconstruction")
        log = bundle.get(r["log_ref"], "run_log"); lp = log.payload
        require_fields(lp, ("input_ref", "output_ref", "producer_ref", "exit_code", "stdout_digest", "stderr", "training_log"))
        if (lp["input_ref"] != inp.id or lp["output_ref"] != out.id or lp["producer_ref"] != producer_source.id or
            type(lp["exit_code"]) is not int or lp["exit_code"] != 0 or lp["stderr"] != "" or
            lp["stdout_digest"] != "sha256:"+hashlib.sha256(op["raw_stdout"].encode()).hexdigest() or lp["training_log"] != stdout["training_log"]):
            raise ValidationError("run_log_mismatch", "Bind actual captured output and completion separately from mathematical verdict")
        diagnostic = lp["training_log"]
        require_fields(diagnostic, ("iterations", "initial_loss", "final_loss", "gradient_linf", "loss_role"))
        if type(diagnostic["iterations"]) is not int or diagnostic["iterations"] != training["steps"] or diagnostic["loss_role"] != "untrusted_training_diagnostic":
            raise ValidationError("run_log_mismatch", "Record the training iterations and diagnostic role")
        for key in ("initial_loss", "final_loss", "gradient_linf"):
            rational(diagnostic[key])
        if r["producer"] != producer or r["arithmetic"] != "binary64_training_exact_stored_decimal" or r["execution_state"] != "completed":
            raise ValidationError("solver_manifest_mismatch", "Actual producer/arithmetic/state differs")
        if any(r[k] != tp[k] for k in ("problem_ref", "mesh_ref", "discretization_ref")):
            raise ValidationError("solver_manifest_mismatch", "Run and candidate input differ")
        link = bundle.get(p["link_ref"])
        if link.payload.get("plugin_id") != PLUGIN_ID or bundle.get(link.payload["package_ref"]).payload != package_payload():
            raise ValidationError("package_mismatch", "Network proof package differs")
        claim = bundle.get(link.payload["claim_ref"])
        if any(claim.payload.get(k) != v for k,v in dict(theorem_id="relu_poisson", checker_id=CHECKER_ID, statement_id=STATEMENT_ID).items()):
            raise ValidationError("claim_mismatch", "Stored-network theorem binding differs")
        projected = project_mesh(bundle, values, reconstruction, producer)
        o = PoissonMeshLink("projection").validate(projected)
        # Retain all original artifacts in contracts, evidence and provenance.
        for key in ("request", "context", "source", "target", "mesh", "discretization", "run", "link", "package", "domain", "claim", "acceptance"):
            o[key] = bundle.get(o[key].id)
        if any(bundle.get(k).dialect != DIALECT for k in bundle.closure(req.id)):
            raise ValidationError("dialect_mismatch", "Run artifacts must use the same exact dialect")
        o.update(weights=weights, weights_artifact=weights_artifact, computation_input=inp, computation_output=out,
                 producer_source=producer_source, run_log=log)
        return o

    def instantiate_and_check(self, bundle, checkers, precision=60):
        output = super().instantiate_and_check(bundle, checkers, precision)
        o = self.validate(bundle)
        output["computation_evidence"] = {key+"_ref":o[key].ref.to_dict() for key in
            ("weights_artifact", "computation_input", "computation_output", "producer_source", "run_log")}
        output["computation_evidence"].update(provenance_status="bound_record_not_execution_attestation",
            producer_success_is_proof=False, weight_semantics="exact_stored_rationals",
            training_log=o["run_log"].payload["training_log"])
        output["obligation_plan"]["rules"] += ["stored_network_cell_identity", "run_input_output_weights_correspondence"]
        return output


def relu_source(o, binding):
    original = mesh_source(o, binding)
    source, tail = original.split("def Expected : Prop :=", 1)
    expected, tail = tail.split("\ntheorem checked : Expected :=", 1)
    proof = tail.split("\nphyshorizon_audit", 1)[0]
    source += "def MeshExpected : Prop :="+expected+"\ntheorem meshChecked : MeshExpected :="+proof+"\n"
    b, s, neurons = o["weights"]
    source += f"def network : PhysHorizon.Relu.Network := ⟨{literal(b)},{literal(s)},["+",".join(f"({literal(w)},{literal(k)})" for w,k in neurons)+"]⟩\n"
    n = len(o["nodes"])-1
    source += "theorem networkCells : ∀ i x, x ∈ Set.Icc (mesh.left i) (mesh.right i) → network.eval x = piece i x := by\n  intro i x hx\n  fin_cases i\n"
    for i in range(n):
        source += f"  · change cellL {i} ≤ x ∧ x ≤ cellR {i} at hx\n    norm_num [cellL,cellR] at hx\n    simp only [network,PhysHorizon.Relu.Network.eval,List.map_cons,List.map_nil,List.sum_cons,List.sum_nil]\n"
        for j, (_, k) in enumerate(neurons):
            h = "PhysHorizon.Relu.active" if j < i else "PhysHorizon.Relu.inactive"
            source += f"    rw [{h} x {literal(k)} (by linarith [hx.1,hx.2])]\n"
        source += f"    norm_num [piece,p{i}]\n    <;> ring\n"
    source += "theorem networkDerivative : ∀ i x, x ∈ Set.Ioo (mesh.left i) (mesh.right i) → HasDerivAt network.eval (dpiece i x) x := by\n  intro i x hx\n  apply PhysHorizon.Relu.cell_derivative network (piece i) (mesh.left i) (mesh.right i) x (dpiece i x) (networkCells i) hx\n  fin_cases i\n"
    for i in range(n):
        source += f"  · simpa [piece,dpiece] using p{i}Derivative x\n"
    # Direct statement for the actual stored function, for every strong solution.
    c = calculate(o); left, right = literal(o["left"]), literal(o["right"])
    theorem = f"∀ u du, PhysHorizon.Poisson.Solution forcing u du {left} {right} → ∀ x ∈ Set.Icc (0 : ℝ) 1, |u x-network.eval x| ≤ {literal(c['bounds']['value'])}"
    source += f"theorem actualNetworkBound : {theorem} := by\n  intro u du hu\n  apply PhysHorizon.Relu.network_transfer mesh network piece networkCells u {literal(c['bounds']['value'])}\n  intro x hx\n  have h := PhysHorizon.Mesh.reconstruction_transfer mesh forcing v dv ddv piece dpiece {left} {right} {literal(c['R'])} {literal(c['V'])} {literal(c['G'])} boundary (fun x _ => vDerivative x) (fun x _ => dvDerivative x) (by norm_num) (fun x hx => by rw [residualIdentity]; exact residualBound x (by simpa only [DOMAIN_LO,DOMAIN_HI,div_one,Set.mem_Icc] using hx)) valueGap gradientGap u du hu x hx\n  convert h.1 using 1 <;> norm_num\n"
    return audit(source, "MeshExpected ∧ (∀ i x, x ∈ Set.Icc (mesh.left i) (mesh.right i) → network.eval x = piece i x) ∧ (∀ i x, x ∈ Set.Ioo (mesh.left i) (mesh.right i) → HasDerivAt network.eval (dpiece i x) x) ∧ ("+theorem+")",
                 "⟨meshChecked,networkCells,networkDerivative,actualNetworkBound⟩", binding)


class LeanReluChecker:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else LeanBackend()
        self.capability = Capability(CHECKER_ID, "0.1.0", digest({"source":_file_digest(__file__), "environment":self.backend.status()}),
            (DIALECT,), ("formal_proof",), ("lean_kernel", "actual_network_cell_semantics", "continuous_residual_stability"))

    def check(self, claim, bundle, premise_results):
        o = ReluComputationLink(self.capability.implementation_digest).validate(bundle)
        if claim.ref != o["claim"].ref or premise_results:
            raise ValidationError("claim_mismatch", "Unexpected stored-network claim")
        return self.backend.check_source(relu_source(o,claim.digest), claim.digest)
