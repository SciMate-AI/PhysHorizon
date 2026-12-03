    cloud = build_projection(
        masses=["1", "1"], positions=["-1", "1"],
        velocities=["0", "0"], field=["-1", "0", "1"],
    )
    point = build_projection(
        masses=["1", "1"], positions=["0", "0"],
        velocities=["0", "0"], field=["-1", "0", "1"],
    )
    cloud_report, point_report = evaluate(cloud), evaluate(point)
    