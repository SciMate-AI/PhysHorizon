from physhorizon import evaluate, replay
from physhorizon.canonical import digest
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog

bundle = build_catalog("mechanics.moment_dynamics", [
    "microscopic_laws", "initial_alignment", "extended_closure", "hidden_dynamics",
    "variance_uniform", "position_error", "horizon_interval", "velocity_error",
    "exact_limit",
])
assessment = evaluate(bundle)
print(assessment["guarantee"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])

statement = """∀ t ∈ Set.Icc (0 : ℝ) 4,
  |(PhysHorizon.MomentDynamics.center 3 2 (1/10)).position t 0 -
    (PhysHorizon.MomentDynamics.macroMotion 3 2).position t 0| ≤ 6/25"""
proof = """by
  intro t ht
  convert PhysHorizon.MomentDynamics.horizon_interval 3 2 (1/10) 4
    (by norm_num) t ht using 1 <;> norm_num"""
binding = digest({"statement": statement, "proof": proof})
source = audit(HEADER, statement, proof, binding)
concrete = LeanBackend().check_source(source, binding)
print(concrete.verdict)
concrete_replay = LeanBackend().check_source(source, binding)
print(concrete_replay.verdict)

memory_bundle = build_catalog("mechanics.memory_link", [
    "particle_projection_memory", "memory_bound", "cubic_closure",
    "equal_variance_different_skewness",
])
memory_assessment = evaluate(memory_bundle)
print(memory_assessment["guarantee"])
memory_replayed = replay(memory_bundle, memory_assessment)
print(memory_replayed["verdict"])
