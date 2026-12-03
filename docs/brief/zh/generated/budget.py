strict_bundle = with_acceptance(
    bundle,
    policy("context", {"acceleration": "m/s^2", "kinetic_energy": "J"},
           limits={"acceleration": "2", "kinetic_energy": "5"}),
)
strict_assessment = evaluate(strict_bundle)
