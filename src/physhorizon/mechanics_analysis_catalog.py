"""Complete expected propositions for actual scattering limits and Korn analysis.

Statements are independently specified here, not inferred from proof candidates.
"""

H = "PhysHorizon.HyperbolicKepler"
S = "PhysHorizon.HyperbolicScattering"
O = "PhysHorizon.Orbits"
K = "PhysHorizon.Korn"

CATALOGS = {
    "mechanics.hyperbolic_scattering": ({
        "anomaly_forward": (f"∀ p : {H}.Data, Filter.Tendsto ({H}.anomaly p) Filter.atTop Filter.atTop", f"@{S}.anomaly_forward"),
        "anomaly_odd": (f"∀ (p : {H}.Data) (t : ℝ), {H}.anomaly p (-t) = -{H}.anomaly p t", f"@{S}.anomaly_odd"),
        "velocity_forward": (f"∀ p : {H}.Data, Filter.Tendsto ({H}.velocity p) Filter.atTop (nhds ({S}.outgoing p))", f"@{S}.velocity_forward"),
        "velocity_backward": (f"∀ p : {H}.Data, Filter.Tendsto ({H}.velocity p) Filter.atBot (nhds ({S}.incoming p))", f"@{S}.velocity_backward"),
        "asymptotic_speed": (f"∀ p : {H}.Data, {O}.radius ({S}.incoming p) = {S}.speed p ∧ {O}.radius ({S}.outgoing p) = {S}.speed p", f"@{S}.asymptotic_speed"),
        "deflection_cosine": (f"∀ p : {H}.Data, ({S}.incoming p ⬝ᵥ {S}.outgoing p) / ({O}.radius ({S}.incoming p) * {O}.radius ({S}.outgoing p)) = 1 - 2 / p.e^2", f"@{S}.deflection_cosine"),
        "deflection_formula": (f"∀ p : {H}.Data, {S}.deflection p = 2 * Real.arcsin (1 / p.e)", f"@{S}.deflection_formula"),
        "half_angle": (f"∀ p : {H}.Data, Real.sin ({S}.deflection p / 2) = 1 / p.e ∧ 0 < Real.cos ({S}.deflection p / 2)", f"@{S}.half_angle"),
        "impact_parameter_relation": (f"∀ p : {H}.Data, {H}.minor p = PhysHorizon.Scattering.impact p.a ({S}.deflection p)", f"@{S}.impact_parameter_relation"),
        "angular_momentum": (f"∀ (p : {H}.Data) (t : ℝ), {O}.hvec ({H}.motion p) t = ![0, 0, {H}.minor p * p.a * p.n]", f"@{S}.angular_momentum"),
        "physical_impact": (f"∀ (p : {H}.Data) (t : ℝ), {O}.radius ({O}.hvec ({H}.motion p) t) / {S}.speed p = {H}.minor p", f"@{S}.physical_impact"),
        "kepler_scattering_scale": (f"∀ p : {H}.Data, {H}.mu p / ({S}.speed p)^2 = p.a", f"@{S}.kepler_scattering_scale"),
        "rutherford_from_trajectory": (f"∀ p : {H}.Data, PhysHorizon.Scattering.crossSection (PhysHorizon.Scattering.impact ({H}.mu p / ({S}.speed p)^2)) ({S}.deflection p) = ({H}.mu p / ({S}.speed p)^2)^2 / (4 * (Real.sin ({S}.deflection p / 2))^4)", f"@{S}.rutherford_from_trajectory"),
    }, ("actual_kepler_asymptotes", "incoming_outgoing_velocities", "observed_deflection", "physical_impact_parameter"), ("kepler", "rutherford_cross_section")),
    "mechanics.korn": ({
        "partial_commute": (f"∀ {{n : ℕ}} (i j : Fin n) (f : SchwartzMap ({K}.Space n) ℝ), {K}.gradientComponent i ({K}.gradientComponent j f) = {K}.gradientComponent j ({K}.gradientComponent i f)", f"@{K}.partial_commute"),
        "cross_integral": (f"∀ {{n : ℕ}} (u : {K}.Displacement n) (i j : Fin n), (∫ x, {K}.gradientComponent j (u i) x * {K}.gradientComponent i (u j) x) = ∫ x, {K}.gradientComponent i (u i) x * {K}.gradientComponent j (u j) x", f"@{K}.cross_integral"),
        "divergence_energy": (f"∀ {{n : ℕ}} (u : {K}.Displacement n), {K}.divergenceEnergy u = ∑ i, ∑ j, ∫ x, {K}.gradientComponent i (u i) x * {K}.gradientComponent j (u j) x", f"@{K}.divergence_energy"),
        "korn_identity": (f"∀ {{n : ℕ}} (u : {K}.Displacement n), 2 * {K}.strainEnergy u = {K}.gradientEnergy u + {K}.divergenceEnergy u", f"@{K}.korn_identity"),
        "korn_inequality": (f"∀ {{n : ℕ}} (u : {K}.Displacement n), {K}.gradientEnergy u ≤ 2 * {K}.strainEnergy u", f"@{K}.korn_inequality"),
        "lame_coercivity": (f"∀ {{n : ℕ}} (mu lam : ℝ), 0 < mu → 0 ≤ lam → ∀ u : {K}.Displacement n, mu * {K}.gradientEnergy u ≤ {K}.elasticEnergy mu lam u", f"@{K}.lame_coercivity"),
        'l2_norm_square': ('∀ {n : ℕ} (f : SchwartzMap (PhysHorizon.Korn.Space n) ℝ), ‖f.toLp 2 MeasureTheory.volume‖^2 = ∫ x, (f x)^2', '@PhysHorizon.Korn.l2_norm_square'),
        'gradient_energy_l2': ('∀ {n : ℕ} (u : PhysHorizon.Korn.Displacement n), PhysHorizon.Korn.l2GradientEnergy (PhysHorizon.Korn.gradientL2 u) = PhysHorizon.Korn.gradientEnergy u', '@PhysHorizon.Korn.gradient_energy_l2'),
        'strain_energy_l2': ('∀ {n : ℕ} (u : PhysHorizon.Korn.Displacement n), PhysHorizon.Korn.l2StrainEnergy (PhysHorizon.Korn.gradientL2 u) = PhysHorizon.Korn.strainEnergy u', '@PhysHorizon.Korn.strain_energy_l2'),
        'divergence_energy_l2': ('∀ {n : ℕ} (u : PhysHorizon.Korn.Displacement n), PhysHorizon.Korn.l2DivergenceEnergy (PhysHorizon.Korn.gradientL2 u) = PhysHorizon.Korn.divergenceEnergy u', '@PhysHorizon.Korn.divergence_energy_l2'),
        'korn_l2_identity': ('∀ {n : ℕ} (G : PhysHorizon.Korn.L2Matrix n), PhysHorizon.Korn.AdmissibleGradient G → 2*PhysHorizon.Korn.l2StrainEnergy G = PhysHorizon.Korn.l2GradientEnergy G+PhysHorizon.Korn.l2DivergenceEnergy G', '@PhysHorizon.Korn.korn_l2_identity'),
        'korn_l2_inequality': ('∀ {n : ℕ} (G : PhysHorizon.Korn.L2Matrix n), PhysHorizon.Korn.AdmissibleGradient G → PhysHorizon.Korn.l2GradientEnergy G ≤ 2*PhysHorizon.Korn.l2StrainEnergy G', '@PhysHorizon.Korn.korn_l2_inequality'),
        'lame_l2_coercivity': ('∀ {n : ℕ} (mu lam : ℝ), 0 < mu → 0 ≤ lam → ∀ G : PhysHorizon.Korn.L2Matrix n, PhysHorizon.Korn.AdmissibleGradient G → mu*PhysHorizon.Korn.l2GradientEnergy G ≤ 2*mu*PhysHorizon.Korn.l2StrainEnergy G+lam*PhysHorizon.Korn.l2DivergenceEnergy G', '@PhysHorizon.Korn.lame_l2_coercivity'),
    }, ("schwartz_displacement", "actual_mixed_derivatives", "korn_identity", "gradient_coercivity"), ("linear_elasticity", "integration_by_parts")),
}
