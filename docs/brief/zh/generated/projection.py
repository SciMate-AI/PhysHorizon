bundle = build_projection(
    masses=["1", "3"],
    positions=["-1", "1"],
    velocities=["2", "-2"],
    field=["1", "2", "3"],
)
assessment = evaluate(bundle)
