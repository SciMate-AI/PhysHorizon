from physhorizon import evaluate, replay
from physhorizon.acceptance import policy
from physhorizon.coarse_graining import build_projection
from physhorizon.migration import with_acceptance

# [start:projection]
bundle = build_projection(
    masses=["1", "3"],
    positions=["-1", "1"],
    velocities=["2", "-2"],
    field=["1", "2", "3"],
)
assessment = evaluate(bundle)
# [end:projection]
print(assessment["moment_projection"]["moments"])
print(assessment["guarantee"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])

# [start:budget]
strict_bundle = with_acceptance(
    bundle,
    policy("context", {"acceleration": "m/s^2", "kinetic_energy": "J"},
           limits={"acceleration": "2", "kinetic_energy": "5"}),
)
strict_assessment = evaluate(strict_bundle)
# [end:budget]
print(strict_assessment["guarantee"])
print(strict_assessment["acceptance"])
