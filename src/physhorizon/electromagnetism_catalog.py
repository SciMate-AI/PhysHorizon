"""Reusable Cartesian electromagnetism, with independently stated full types.

Law predicates are modeling choices. Only checking the exact expected proposition
produces proof evidence. No numerical tolerance or agent is introduced.
"""

E = "PhysHorizon.Electromagnetism"
X = "PhysHorizon.ElectromagneticExamples"
M = "PhysHorizon.Modeling"
N = "PhysHorizon.Newton"

CATALOGS = {
    "electromagnetism.maxwell": ({
        "mixed_derivatives": (f"∀ (u v : {E}.Event) (f : {E}.Scalar) (z : {E}.Event), ({E}.directional u ({E}.directional v f)).value z=({E}.directional v ({E}.directional u f)).value z", f"@{E}.partial_commute"),
        "div_curl": (f"∀ (F : {E}.Vector) (z : {E}.Event), ({E}.div ({E}.curl F)).value z=0", f"@{E}.div_curl"),
        "curl_grad": (f"∀ (f : {E}.Scalar) (z : {E}.Event), {E}.vectorValue ({E}.curl ({E}.grad f)) z=0", f"@{E}.curl_grad"),
        "charge_conservation": (f"∀ (F : {E}.Field) (G : {E}.Excitation) (S : {E}.Source) (D : Set {E}.Event), IsOpen D → {E}.MaxwellOn F G S D → S.ConservedOn D", f"@{E}.maxwell_charge_conservation"),
        "poynting_balance": (f"∀ (m : {E}.Medium) (F : {E}.Field) (S : {E}.Source) (D : Set {E}.Event), m.MaxwellOn F S D → ∀ z ∈ D, ({E}.dt ({E}.energyDensity m F)).value z+({E}.div ({E}.poynting m F)).value z+{E}.vectorValue S.current z ⬝ᵥ {E}.vectorValue F.electric z=0", f"@{E}.poynting_balance"),
        "uniform_solution": (f"∀ (m : {E}.Medium) (electric magnetic : {N}.Vec 3) (D : Set {E}.Event), m.MaxwellOn ({E}.uniformField electric magnetic) {E}.noSource D", f"@{E}.uniform_maxwell"),
        "nonempty_solution": (f"∀ (m : {E}.Medium) (D : Set {E}.Event), ∃ F : {E}.Field, m.MaxwellOn F {E}.noSource D", f"@{E}.uniform_exists"),
    }, ("smooth_cartesian_spacetime", "electric_magnetic_fields", "charge_current",
        "constitutive_response", "surface_jump_conditions", "poynting_flux"),
       ("maxwell_gauss", "no_magnetic_monopoles", "faraday_induction", "ampere_maxwell")),
    "electromagnetism.potentials": ({
        "no_monopoles": (f"∀ (P : {E}.Potential) (z : {E}.Event), ({E}.div P.field.magnetic).value z=0", f"@{E}.potential_no_monopoles"),
        "faraday": (f"∀ (P : {E}.Potential) (z : {E}.Event) (i : Fin 3), ({E}.curl P.field.electric i).value z= -({E}.dt (P.field.magnetic i)).value z", f"@{E}.potential_faraday"),
        "gauge_invariant": (f"∀ (P : {E}.Potential) (chi : {E}.Scalar) (z : {E}.Event), {E}.vectorValue (P.gauge chi).field.electric z={E}.vectorValue P.field.electric z ∧ {E}.vectorValue (P.gauge chi).field.magnetic z={E}.vectorValue P.field.magnetic z", f"@{E}.gauge_invariant"),
        "electrostatic_poisson": (f"∀ (m : {E}.Medium) (phi rho : {E}.Scalar) (D : Set {E}.Event), (∀ z ∈ D, ({E}.div (m.excitation ({E}.electrostaticField phi)).displacement).value z=rho.value z) ↔ {E}.PoissonOn m phi rho D", f"@{E}.electrostatic_gauss_iff"),
    }, ("scalar_vector_potential", "gauge_transformation", "poisson_equation"), ()),
    "electromagnetism.horizon_links": ({
        "static_equivalence": (f"∀ (F : {E}.Field) (G : {E}.Excitation) (S : {E}.Source) (D : Set {E}.Event), {E}.SteadyOn F G D → ({E}.MaxwellOn F G S D ↔ {E}.StaticOn F G S D)", f"@{E}.static_maxwell_iff"),
        "steady_to_static": (f"∀ (O : Type) (base : {M}.Model {E}.Field O) (response : {E}.Field → {E}.Excitation) (S : {E}.Source) (D : Set {E}.Event), ({E}.steadyModel base response S D).behavior ⊆ ({E}.staticModel base response S D).behavior", f"fun O base response S D => {M}.refinement_sound ({E}.steadyToStatic base response S D)"),
        "static_to_steady": (f"∀ (O : Type) (base : {M}.Model {E}.Field O) (response : {E}.Field → {E}.Excitation) (S : {E}.Source) (D : Set {E}.Event), ({E}.staticModel base response S D).behavior ⊆ ({E}.steadyModel base response S D).behavior", f"fun O base response S D => {M}.refinement_sound ({E}.staticToSteady base response S D)"),
        "induction_error": (f"∀ (P : {E}.Potential) (z : {E}.Event) (i : Fin 3), |(P.field.electric i).value z-(({E}.electrostaticField P.scalar).electric i).value z|=|({E}.dt (P.vector i)).value z|", f"@{E}.induction_error"),
        "induction_bound": (f"∀ (P : {E}.Potential) (z : {E}.Event) (i : Fin 3) (eps : ℝ), |({E}.dt (P.vector i)).value z|≤eps → |(P.field.electric i).value z-(({E}.electrostaticField P.scalar).electric i).value z|≤eps", f"@{E}.induction_bound"),
        "induction_approximation": (f"∀ (base : {M}.Model {E}.Potential ℝ) (z : {E}.Event) (i : Fin 3) (eps : ℝ), ∀ o ∈ ({E}.inductionView base z i eps true).behavior, ∃ p ∈ ({E}.inductionView base z i eps false).behavior, dist o p≤eps", f"fun base z i eps => {M}.approximation_sound ({E}.inductionApproximation base z i eps)"),
    }, ("aligned_field_observation", "static_horizon", "controlled_induction",
        "composable_model_refinement"), ()),
    "electromagnetism.charged_particle": ({
        "shared_particle_law": (f"∀ (mass : ℝ) (positive : 0<mass) (charge : ℝ) (F : {E}.Field) (D : Set ℝ) (q : {N}.Motion 3), ({E}.lorentzParticle mass positive charge F D).law q ↔ {E}.lorentzLaw mass charge F q D", f"@{E}.lorentz_particle_law"),
        "magnetic_no_work": (f"∀ (charge : ℝ) (F : {E}.Field) (z : {E}.Event) (v : {N}.Vec 3), {E}.lorentz charge F z v ⬝ᵥ v=charge*({E}.vectorValue F.electric z ⬝ᵥ v)", f"@{E}.lorentz_power"),
        "kinetic_power": (f"∀ (mass charge : ℝ) (F : {E}.Field) (q : {N}.Motion 3), {E}.lorentzLaw mass charge F q Set.univ → ∀ t : ℝ, HasDerivAt ({N}.kinetic mass q) (charge*({E}.vectorValue F.electric (t,q.position t) ⬝ᵥ q.velocity t)) t", f"@{E}.charged_kinetic_power"),
        "electric_force_error": (f"∀ (charge : ℝ) (P : {E}.Potential) (z : {E}.Event) (i : Fin 3), |charge*(P.field.electric i).value z-charge*(({E}.electrostaticField P.scalar).electric i).value z|=|charge| * |({E}.dt (P.vector i)).value z|", f"@{E}.electric_force_error"),
        "electric_force_bound": (f"∀ (charge : ℝ) (P : {E}.Potential) (z : {E}.Event) (i : Fin 3) (eps : ℝ), |({E}.dt (P.vector i)).value z|≤eps → |charge*(P.field.electric i).value z-charge*(({E}.electrostaticField P.scalar).electric i).value z|≤|charge| * eps", f"@{E}.electric_force_bound"),
    }, ("reused_point_particle", "electromagnetic_force", "work_energy"), ("lorentz_force",)),
    "electromagnetism.examples": ({
        "ramp_induction": (f"∀ (a : ℝ) (z : {E}.Event), (({X}.rampPotential a).field.electric 0).value z= -a ∧ ((({E}.electrostaticField ({X}.rampPotential a).scalar).electric 0).value z=0) ∧ |(({X}.rampPotential a).field.electric 0).value z-(({E}.electrostaticField ({X}.rampPotential a).scalar).electric 0).value z|=|a|", f"@{X}.ramp_induction"),
        "plane_wave": (f"∀ (m : {E}.Medium) (amplitude k c : ℝ), 0<c → m.epsilon*m.mu*c^2=1 → ∀ D : Set {E}.Event, m.MaxwellOn ({X}.planeWave amplitude k c) {E}.noSource D", f"@{X}.plane_wave_maxwell"),
        "plane_wave_origin": (f"∀ amplitude k c : ℝ, (({X}.planeWave amplitude k c).electric 0).value (0,0)=amplitude ∧ (({X}.planeWave amplitude k c).magnetic 1).value (0,0)=amplitude/c", f"@{X}.plane_wave_origin"),
        "uniform_electric_motion": (f"∀ (mass : ℝ) (positive : 0<mass) (charge : ℝ) (electric x v : {N}.Vec 3), {E}.lorentzLaw mass charge ({E}.uniformField electric 0) ({N}.constantForce mass x v (charge • electric)) Set.univ", f"@{X}.uniform_electric_particle"),
        "magnetic_energy": (f"∀ (mass charge : ℝ) (B : {E}.Vector) (q : {N}.Motion 3), {E}.lorentzLaw mass charge ⟨{E}.zeroVector,B⟩ q Set.univ → ∀ a b : ℝ, ∀ t ∈ Set.Icc a b, {N}.kinetic mass q t={N}.kinetic mass q a", f"@{X}.magnetic_energy_conservation"),
        "charged_plane_boundary": (f"∀ (m : {E}.Medium) (left right : ℝ) (D : Set {E}.Event), ({X}.chargedPlane m left right).BoundaryOn ({E}.uniformField ![0,0,left] 0) ({E}.uniformField ![0,0,right] 0) (m.excitation ({E}.uniformField ![0,0,left] 0)) (m.excitation ({E}.uniformField ![0,0,right] 0)) D", f"@{X}.charged_plane_boundary"),
    }, ("nonempty_field_witness", "exact_plane_wave", "induction_counterexample"), ()),
}
