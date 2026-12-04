"""Fixed, fully quantified textbook statements with independently checked types.

The installed catalogue exposes proofs, not executable source from an input
bundle. No numerical tolerance or empirical confidence is assigned here.
"""

N = "PhysHorizon.Newton"
F = "PhysHorizon.Frames"
L = "PhysHorizon.Lagrangian"
V = "PhysHorizon.Variational"
O = "PhysHorizon.Oscillations"
R = "PhysHorizon.RigidDynamics"
C = "PhysHorizon.Canonical"
K = "PhysHorizon.Orbits"
J = "PhysHorizon.HamiltonJacobi"
D = "PhysHorizon.Continuum"
P = "PhysHorizon.Nonlinear"
I = "PhysHorizon.MechanicsInstances"
Q = "PhysHorizon.Coordinates"
H = "PhysHorizon.Nonholonomic"

COORDINATES = {
    "boost_boundary_derivative": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (u : {N}.Vec n) (e t : ℝ), HasDerivAt ({Q}.boostBoundary m q u e) ({Q}.boostGauge m q u e t) t", f"fun _ => {Q}.boost_boundary_derivative"),
    "free_finite_boost": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (u : {N}.Vec n) (e t : ℝ), ({Q}.freeJet n m).value (({Q}.boostVariation q u).transformed e t)*({Q}.boostVariation q u).clockRate e t=({Q}.freeJet n m).value ({L}.state q t)+{Q}.boostGauge m q u e t", f"fun _ => {Q}.free_finite_boost"),
    "boost_gauge_derivative": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (u : {N}.Vec n) (t : ℝ), HasDerivAt (fun e => {Q}.boostGauge m q u e t) ((m • q.velocity t) ⬝ᵥu) 0", f"fun _ => {Q}.boost_gauge_derivative"),
    "boost_noether_conservation": (f"∀ (n : ℕ) (m : ℝ) (q : {N}.Motion n) (u : {N}.Vec n) (a b : ℝ), {L}.EulerLagrangeOn ({Q}.freeJet n m) q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, (m • q.velocity t) ⬝ᵥ(t • u)-(m • q.position t) ⬝ᵥu=(m • q.velocity a) ⬝ᵥ(a • u)-(m • q.position a) ⬝ᵥu", f"fun _ => {Q}.boost_noether_conservation"),
    "axial_rotation_group": (f"∀ s t : ℝ, {F}.spinBasis 1 (s+t)={F}.spinBasis 1 s*{F}.spinBasis 1 t", f"{Q}.axial_rotation_group"),
    "axial_rotation_momentum": (f"∀ (m : ℝ) (U : {N}.Vec 3 → ℝ) (g : {N}.Vec 3 → {N}.Vec 3) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (q : {N}.Motion 3), (∀ x e, U ({F}.spinBasis 1 e*ᵥx)=U x) → ∀ a b : ℝ, {L}.EulerLagrangeOn ({Q}.naturalJet m U g gradient) q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, PhysHorizon.Mechanics.angular m q t 0 1=PhysHorizon.Mechanics.angular m q a 0 1", f"{Q}.axial_rotation_momentum"),
    "natural_finite_rotation": (f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (q : {N}.Motion n) (R : ℝ → {F}.Mat n) (A : {F}.Mat n) (identity : R 0=1) (derivative : ∀ i j, HasDerivAt (fun e => R e i j) (A i j) 0), (∀ e, (R e).transpose*R e=1) → (∀ x e, U (R e*ᵥx)=U x) → ∀ e t : ℝ, ({Q}.naturalJet m U g gradient).value (({Q}.linearVariation q R A identity derivative).transformed e t)*({Q}.linearVariation q R A identity derivative).clockRate e t=({Q}.naturalJet m U g gradient).value ({L}.state q t)", f"fun _ => {Q}.natural_finite_rotation"),
    "rotation_momentum_conservation": (f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (q : {N}.Motion n) (R : ℝ → {F}.Mat n) (A : {F}.Mat n) (identity : R 0=1) (derivative : ∀ i j, HasDerivAt (fun e => R e i j) (A i j) 0), (∀ e, (R e).transpose*R e=1) → (∀ x e, U (R e*ᵥx)=U x) → ∀ a b : ℝ, {L}.EulerLagrangeOn ({Q}.naturalJet m U g gradient) q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, (m • q.velocity t) ⬝ᵥ(A*ᵥq.position t)=(m • q.velocity a) ⬝ᵥ(A*ᵥq.position a)", f"fun _ => {Q}.rotation_momentum_conservation"),
    "natural_finite_translation": (f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (q : {N}.Motion n) (direction : {N}.Vec n), (∀ (x : {N}.Vec n) (e : ℝ), U (x+e • direction)=U x) → ∀ e t : ℝ, ({Q}.naturalJet m U g gradient).value (({Q}.translationVariation q direction).transformed e t)*({Q}.translationVariation q direction).clockRate e t=({Q}.naturalJet m U g gradient).value ({L}.state q t)", f"fun _ => {Q}.natural_finite_translation"),
    "translation_momentum_conservation": (f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (q : {N}.Motion n) (direction : {N}.Vec n), (∀ (x : {N}.Vec n) (e : ℝ), U (x+e • direction)=U x) → ∀ a b : ℝ, {L}.EulerLagrangeOn ({Q}.naturalJet m U g gradient) q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, (m • q.velocity t) ⬝ᵥdirection=(m • q.velocity a) ⬝ᵥdirection", f"fun _ => {Q}.translation_momentum_conservation"),
    "jacobian_along": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (q : {N}.Motion n) (t : ℝ) (i : Fin r) (j : Fin n), HasDerivAt (fun s => f.jacobian (q.position s) i j) (∑ k, f.hessian (q.position t) i j k*q.velocity t k) t", f"fun _ _ => {Q}.jacobian_along"),
    "pullback_differential": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (L : {L}.Jet r) (z : {L}.State n), HasFDerivAt (f.pullback L).value ({L}.differential ((f.pullback L).dt z) ((f.pullback L).dq z) ((f.pullback L).dv z)) z", f"fun _ _ f L z => (f.pullback L).derivative z"),
    "momentum_pullback": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (L : {L}.Jet r) (q : {N}.Motion n) (t : ℝ), {L}.p (f.pullback L) q t=(f.jacobian (q.position t)).transpose*ᵥ{L}.p L (f.motion q) t", f"fun _ _ => {Q}.momentum_pullback"),
    "energy_pullback": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (L : {L}.Jet r) (q : {N}.Motion n) (t : ℝ), {L}.energy (f.pullback L) q t={L}.energy L (f.motion q) t", f"fun _ _ => {Q}.energy_pullback"),
    "euler_lagrange_pullback": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (L : {L}.Jet r) (q : {N}.Motion n) (D : Set ℝ), {L}.EulerLagrangeOn L (f.motion q) D → {L}.EulerLagrangeOn (f.pullback L) q D", f"fun _ _ => {Q}.euler_lagrange_pullback"),
    "euler_lagrange_reflect": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (L : {L}.Jet r) (q : {N}.Motion n) (D : Set ℝ) (pdot : ℝ → {N}.Vec r), (∀ t i, HasDerivAt (fun s => {L}.p L (f.motion q) s i) (pdot t i) t) → (∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec) → {L}.EulerLagrangeOn (f.pullback L) q D → {L}.EulerLagrangeOn L (f.motion q) D", f"fun _ _ => {Q}.euler_lagrange_reflect"),
    "euler_lagrange_iff": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (L : {L}.Jet r) (q : {N}.Motion n) (D : Set ℝ) (pdot : ℝ → {N}.Vec r), (∀ t i, HasDerivAt (fun s => {L}.p L (f.motion q) s i) (pdot t i) t) → (∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec) → ({L}.EulerLagrangeOn (f.pullback L) q D ↔ {L}.EulerLagrangeOn L (f.motion q) D)", f"fun _ _ => {Q}.euler_lagrange_iff"),
    "natural_euler_lagrange": (f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (q : {N}.Motion n) (D : Set ℝ), {L}.EulerLagrangeOn ({Q}.naturalJet m U g gradient) q D ↔ ∀ t ∈ D, ∀ i, m*q.acceleration t i= -g (q.position t) i", f"fun _ => {Q}.natural_euler_lagrange"),
    "natural_coordinate_euler_lagrange": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (m : ℝ) (U : {N}.Vec r → ℝ) (g : {N}.Vec r → {N}.Vec r) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (q : {N}.Motion n) (D : Set ℝ), (∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec) → ({L}.EulerLagrangeOn (f.pullback ({Q}.naturalJet m U g gradient)) q D ↔ ∀ t ∈ D, ∀ i, m*(f.motion q).acceleration t i= -g ((f.motion q).position t) i)", f"fun _ _ => {Q}.natural_coordinate_euler_lagrange"),
    "kinetic_metric_value": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (m : ℝ) (x v : {N}.Vec n), (m/2)*∑ i, ((f.jacobian x*ᵥv) i)^2=(v ⬝ᵥ(f.kineticMetric m x*ᵥv))/2", f"fun _ _ => {Q}.kinetic_metric_value"),
    "kinetic_metric_positive": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (m : ℝ), 0<m → ∀ x : {N}.Vec n, Function.Injective (f.jacobian x).mulVec → (f.kineticMetric m x).PosDef", f"fun _ _ => {Q}.kinetic_metric_positive"),
    "natural_pullback_metric": (f"∀ (n r : ℕ) (f : {Q}.Map n r) (m : ℝ) (U : {N}.Vec r → ℝ) (g : {N}.Vec r → {N}.Vec r) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (t : ℝ) (x v : {N}.Vec n), (f.pullback ({Q}.naturalJet m U g gradient)).value (t,(x,v))=(v ⬝ᵥ(f.kineticMetric m x*ᵥv))/2-U (f.value x)", f"fun _ _ => {Q}.natural_pullback_metric"),
    "shear_inverse": (f"∀ (a : ℝ) (x : {N}.Vec 2), ({Q}.shear (-a)).value (({Q}.shear a).value x)=x ∧ ({Q}.shear a).value (({Q}.shear (-a)).value x)=x", f"{Q}.shear_inverse"),
    "shear_jacobian_inverse": (f"∀ (a : ℝ) (x : {N}.Vec 2), ({Q}.shear (-a)).jacobian (({Q}.shear a).value x)*({Q}.shear a).jacobian x=1 ∧ ({Q}.shear a).jacobian x*({Q}.shear (-a)).jacobian (({Q}.shear a).value x)=1", f"{Q}.shear_jacobian_inverse"),
    "shear_acceleration": (f"∀ (a : ℝ) (q : {N}.Motion 2) (t : ℝ), (({Q}.shear a).motion q).acceleration t=![q.acceleration t 0,q.acceleration t 1+2*a*q.position t 0*q.acceleration t 0+2*a*(q.velocity t 0)^2]", f"{Q}.shear_acceleration"),
    "shear_kinetic_metric": (f"∀ (a m : ℝ) (x : {N}.Vec 2), ({Q}.shear a).kineticMetric m x=!![m*(1+4*a^2*(x 0)^2),2*m*a*x 0;2*m*a*x 0,m]", f"{Q}.shear_kinetic_metric"),
    "shear_rank": (f"∀ (a : ℝ) (x : {N}.Vec 2), Function.Injective (({Q}.shear a).jacobian x).mulVec ∧ Function.Injective (({Q}.shear a).jacobian x).transpose.mulVec", f"{Q}.shear_rank"),
    "shear_free_euler_lagrange": (f"∀ (a m : ℝ), m ≠ 0 → ∀ (q : {N}.Motion 2) (D : Set ℝ), {L}.EulerLagrangeOn (({Q}.shear a).pullback ({Q}.freeJet 2 m)) q D ↔ ∀ t ∈ D, q.acceleration t 0=0 ∧ q.acceleration t 1+2*a*(q.velocity t 0)^2=0", f"{Q}.shear_free_euler_lagrange"),
    "zero_jacobian_not_injective": (f"¬ Function.Injective (0 : Matrix (Fin 1) (Fin 1) ℝ).transpose.mulVec", f"{Q}.zero_jacobian_not_injective"),
}

NONHOLONOMIC = {
    "reaction_pairing": (f"∀ (n r : ℕ) (C : {H}.Constraint n r) (t : ℝ) (x v : {N}.Vec n) (multipliers : {N}.Vec r), C.reaction t x multipliers ⬝ᵥv=multipliers ⬝ᵥ(C.coefficients t x*ᵥv)", f"fun _ _ => {H}.reaction_pairing"),
    "reaction_virtual_work": (f"∀ (n r : ℕ) (C : {H}.Constraint n r) (t : ℝ) (x v : {N}.Vec n) (multipliers : {N}.Vec r), C.Virtual t x v → C.reaction t x multipliers ⬝ᵥv=0", f"fun _ _ => {H}.reaction_virtual_work"),
    "reaction_power": (f"∀ (n r : ℕ) (C : {H}.Constraint n r) (q : {N}.Motion n) (D : Set ℝ), C.Admissible q D → ∀ (multipliers : ℝ → {N}.Vec r) (t : ℝ), t ∈ D → C.reaction t (q.position t) (multipliers t) ⬝ᵥq.velocity t=multipliers t ⬝ᵥC.offset t (q.position t)", f"fun _ _ => {H}.reaction_power"),
    "differentiated_constraint": (f"∀ (n r : ℕ) (C : {H}.SmoothConstraint n r) (q : {N}.Motion n), C.toConstraint.Admissible q Set.univ → ∀ t : ℝ, C.coefficients t (q.position t)*ᵥq.acceleration t=C.accelerationRhs t (q.position t) (q.velocity t)", f"fun _ _ => {H}.differentiated_constraint"),
    "dalembert_virtual_work": (f"∀ (n r : ℕ) (L : {L}.Jet n) (C : {H}.Constraint n r) (q : {N}.Motion n) (multipliers : ℝ → {N}.Vec r) (D : Set ℝ), {H}.DalembertOn L C q multipliers D → ∀ (t : ℝ), t ∈ D → ∀ dp v : {N}.Vec n, (∀ i, HasDerivAt (fun s => {L}.p L q s i) (dp i) t) → C.Virtual t (q.position t) v → (L.dq ({L}.state q t)-dp) ⬝ᵥv=0", f"fun _ _ => {H}.dalembert_virtual_work"),
    "natural_dalembert": (f"∀ (n r : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n) (gradient : PhysHorizon.Analytical.PotentialGradient U g) (C : {H}.Constraint n r) (q : {N}.Motion n) (multipliers : ℝ → {N}.Vec r) (D : Set ℝ), {H}.DalembertOn ({Q}.naturalJet m U g gradient) C q multipliers D ↔ C.Admissible q D ∧ ∀ t ∈ D, ∀ i, m*q.acceleration t i= -g (q.position t) i+C.reaction t (q.position t) (multipliers t) i", f"fun _ _ => {H}.natural_dalembert"),
    "energy_balance": (f"∀ (n r : ℕ) (L : {L}.Jet n) (C : {H}.Constraint n r) (q : {N}.Motion n) (multipliers : ℝ → {N}.Vec r) (D : Set ℝ), {H}.DalembertOn L C q multipliers D → ∀ (t : ℝ), t ∈ D → HasDerivAt ({L}.energy L q) (-L.dt ({L}.state q t)+multipliers t ⬝ᵥC.offset t (q.position t)) t", f"fun _ _ => {H}.energy_balance"),
    "homogeneous_energy": (f"∀ (n r : ℕ) (L : {L}.Jet n) (C : {H}.Constraint n r) (q : {N}.Motion n) (multipliers : ℝ → {N}.Vec r) (a b : ℝ), {H}.DalembertOn L C q multipliers (Set.Icc a b) → (∀ t ∈ Set.Icc a b, L.dt ({L}.state q t)=0) → (∀ t ∈ Set.Icc a b, C.offset t (q.position t)=0) → ∀ t ∈ Set.Icc a b, {L}.energy L q t={L}.energy L q a", f"fun _ _ => {H}.homogeneous_energy"),
    "holonomic_velocity": (f"∀ (n r : ℕ) (C : {L}.Holonomic n r) (q : {N}.Motion n), C.Admissible q Set.univ → ({H}.fromHolonomic C).Admissible q Set.univ", f"fun _ _ => {H}.holonomic_velocity"),
    "acceleration_constraint": (f"∀ (n r : ℕ) (A : Matrix (Fin r) (Fin n) ℝ) (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ), m ≠ 0 → (A*A.transpose)*Ginv=1 → ∀ (force : {N}.Vec n) (c : {N}.Vec r), A*ᵥ{H}.constrainedAcceleration A Ginv m force c=c", f"fun _ _ => {H}.acceleration_constraint"),
    "constrained_newton": (f"∀ (n r : ℕ) (A : Matrix (Fin r) (Fin n) ℝ) (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ), m ≠ 0 → ∀ (force : {N}.Vec n) (c : {N}.Vec r), m • {H}.constrainedAcceleration A Ginv m force c=force+A.transpose*ᵥ{H}.multiplier A Ginv m force c", f"fun _ _ => {H}.constrained_newton"),
    "multiplier_unique": (f"∀ (n r : ℕ) (A : Matrix (Fin r) (Fin n) ℝ) (Ginv : Matrix (Fin r) (Fin r) ℝ) (m : ℝ), Ginv*(A*A.transpose)=1 → ∀ (force : {N}.Vec n) (c : {N}.Vec r) (acc : {N}.Vec n) (multipliers : {N}.Vec r), m • acc=force+A.transpose*ᵥmultipliers → A*ᵥacc=c → multipliers={H}.multiplier A Ginv m force c", f"fun _ _ => {H}.multiplier_unique"),
    "contact_generators": (f"∀ (t : ℝ) (x : {N}.Vec 3), {H}.contactConstraint.Virtual t x ({H}.contactX x) ∧ {H}.contactConstraint.Virtual t x ({H}.contactY x)", f"{H}.contact_generators"),
    "contact_bracket": (f"∀ x : {N}.Vec 3, VectorField.lieBracket ℝ {H}.contactX {H}.contactY x=(![0,0,-1]:{N}.Vec 3)", f"{H}.contact_bracket"),
    "contact_noninvolutive": (f"∀ (t : ℝ) (x : {N}.Vec 3), ¬ {H}.contactConstraint.Virtual t x (VectorField.lieBracket ℝ {H}.contactX {H}.contactY x)", f"{H}.contact_noninvolutive"),
    "contact_motion_admissible": (f"{H}.contactConstraint.Admissible {H}.contactMotion Set.univ", f"{H}.contact_motion_admissible"),
    "contact_acceleration_rhs": (f"∀ (t : ℝ) (x v : {N}.Vec 3), {H}.contactSmooth.accelerationRhs t x v=(![v 0*v 1]:{N}.Vec 1)", f"{H}.contact_acceleration_rhs"),
    "contact_motion_acceleration": (f"∀ t : ℝ, {H}.contactConstraint.coefficients t ({H}.contactMotion.position t)*ᵥ{H}.contactMotion.acceleration t=(![1]:{N}.Vec 1)", f"{H}.contact_motion_acceleration"),
    "contact_newton": (f"∀ m : ℝ, {N}.SecondLaw m {H}.contactMotion (fun t => (![m*t,0,0]:{N}.Vec 3)+{H}.contactConstraint.reaction t ({H}.contactMotion.position t) (fun _ => m))", f"{H}.contact_newton"),
    "contact_dalembert": (f"∀ m : ℝ, {H}.DalembertOn ({H}.contactJet m) {H}.contactConstraint {H}.contactMotion (fun _ _ => m) Set.univ", f"{H}.contact_dalembert"),
    "contact_energy": (f"∀ m t : ℝ, {L}.energy ({H}.contactJet m) {H}.contactMotion t=m", f"{H}.contact_energy"),
    "contact_not_unconstrained": (f"∀ m : ℝ, m ≠ 0 → ¬ {L}.EulerLagrangeOn ({H}.contactJet m) {H}.contactMotion Set.univ", f"{H}.contact_not_unconstrained"),
    "moving_dalembert": (f"∀ m : ℝ, {H}.DalembertOn ({Q}.freeJet 1 m) {H}.movingConstraint {H}.movingMotion (fun _ _ => m) Set.univ", f"{H}.moving_dalembert"),
    "moving_energy_derivative": (f"∀ m t : ℝ, HasDerivAt ({L}.energy ({Q}.freeJet 1 m) {H}.movingMotion) (m*t) t", f"{H}.moving_energy_derivative"),
    "moving_nonzero_power": (f"∀ m : ℝ, m ≠ 0 → ¬ HasDerivAt ({L}.energy ({Q}.freeJet 1 m) {H}.movingMotion) 0 1", f"{H}.moving_nonzero_power"),
}

LAGRANGIAN = {
    "finite_time_energy": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (a b : ℝ), (∀ t e x v, L.value (t+e,(x,v))=L.value (t,(x,v))) → {L}.EulerLagrangeOn L q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, {L}.energy L q t={L}.energy L q a", f"fun _ => {L}.finite_time_energy"),
    "finite_density_derivative": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (F : {L}.FiniteVariation q) (t : ℝ), HasDerivAt (fun e => L.value (F.transformed e t)*F.clockRate e t) (L.dt ({L}.state q t)*F.tau t+∑ i, L.dq ({L}.state q t) i*F.eta t i+∑ i, {L}.p L q t i*(F.deta t i-q.velocity t i*F.dtau t)+L.value ({L}.state q t)*F.dtau t) 0", f"fun _ => {L}.finite_density_derivative"),
    "finite_to_infinitesimal": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (F : {L}.FiniteVariation q) (gauge : ℝ → ℝ → ℝ) (dB : ℝ → ℝ) (D : Set ℝ), (∀ t ∈ D, HasDerivAt (fun e => gauge e t) (dB t) 0) → (∀ t ∈ D, ∀ e, L.value (F.transformed e t)*F.clockRate e t=L.value ({L}.state q t)+gauge e t) → {L}.InfinitesimalSymmetryOn L q F.eta F.deta F.tau F.dtau dB D", f"fun _ => {L}.finite_to_infinitesimal"),
    "finite_noether_conservation": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (F : {L}.FiniteVariation q) (gauge : ℝ → ℝ → ℝ) (B dB : ℝ → ℝ) (a b : ℝ), (∀ t ∈ Set.Icc a b, HasDerivAt (fun e => gauge e t) (dB t) 0) → (∀ t, HasDerivAt B (dB t) t) → (∀ t ∈ Set.Icc a b, ∀ e, L.value (F.transformed e t)*F.clockRate e t=L.value ({L}.state q t)+gauge e t) → {L}.EulerLagrangeOn L q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, {L}.noetherCharge L q F.eta F.tau B t={L}.noetherCharge L q F.eta F.tau B a", f"fun _ => {L}.finite_noether_conservation"),
    "along_derivative": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (t : ℝ), HasDerivAt (fun s => L.value ({L}.state q s)) (L.dt ({L}.state q t)+∑ i, L.dq ({L}.state q t) i*q.velocity t i+∑ i, {L}.p L q t i*q.acceleration t i) t", f"fun _ => {L}.along_derivative"),
    "energy_balance": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (D : Set ℝ), {L}.EulerLagrangeOn L q D → ∀ t ∈ D, HasDerivAt ({L}.energy L q) (-L.dt ({L}.state q t)) t", f"fun _ => {L}.energy_derivative"),
    "autonomous_energy": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (a b : ℝ), {L}.EulerLagrangeOn L q (Set.Icc a b) → (∀ t ∈ Set.Icc a b, L.dt ({L}.state q t)=0) → ∀ t ∈ Set.Icc a b, {L}.energy L q t={L}.energy L q a", f"fun _ => {L}.autonomous_energy"),
    "noether_conservation": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (η dη : ℝ → {N}.Vec n) (τ dτ B dB : ℝ → ℝ) (a b : ℝ), (∀ t i, HasDerivAt (fun s => η s i) (dη t i) t) → (∀ t, HasDerivAt τ (dτ t) t) → (∀ t, HasDerivAt B (dB t) t) → {L}.EulerLagrangeOn L q (Set.Icc a b) → {L}.InfinitesimalSymmetryOn L q η dη τ dτ dB (Set.Icc a b) → ∀ t ∈ Set.Icc a b, {L}.noetherCharge L q η τ B t={L}.noetherCharge L q η τ B a", f"fun _ => {L}.noether_conservation"),
    "holonomic_chain": (f"∀ (n r : ℕ) (C : {L}.Holonomic n r) (q : {N}.Motion n) (t : ℝ) (k : Fin r), HasDerivAt (fun s => C.value (s,q.position s) k) (C.timePartial t (q.position t) k+(C.jacobian t (q.position t)*ᵥq.velocity t) k) t", f"fun _ _ => {L}.holonomic_chain"),
    "holonomic_zero_work": (f"∀ (n r : ℕ) (C : {L}.Holonomic n r) (t : ℝ) (x δ : {N}.Vec n) (multipliers : {N}.Vec r), C.Virtual t x δ → C.reaction t x multipliers ⬝ᵥ δ=0", f"fun _ _ => {L}.holonomic_zero_work"),
}

OSCILLATIONS = {
    "energy_conservation": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.transpose=M → K.transpose=K → ∀ q : {N}.Motion n, {O}.Law M K q → ∀ a b, ∀ t ∈ Set.Icc a b, {O}.energy M K q t={O}.energy M K q a", f"fun _ => {O}.energy_conservation"),
    "mode_initial": (f"∀ (n : ℕ) (e : {N}.Vec n) (ω A B : ℝ), ({O}.mode e ω A B).position 0=(fun i => A*e i) ∧ ({O}.mode e ω A B).velocity 0=(fun i => ω*B*e i)", f"fun _ => {O}.mode_initial"),
    "mode_law": (f"∀ (n : ℕ) (M K : {F}.Mat n) (e : {N}.Vec n) (ω A B : ℝ), K*ᵥe=ω^2 • (M*ᵥe) → {O}.Law M K ({O}.mode e ω A B)", f"fun _ => {O}.mode_law"),
    "superposition": (f"∀ (n k : ℕ) (M K : {F}.Mat n) (q : Fin k → {N}.Motion n), (∀ j, {O}.Law M K (q j)) → {O}.Law M K ({O}.superposition q)", f"fun _ _ => {O}.superposition_law"),
    "eigen_orthogonality": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.transpose=M → K.transpose=K → ∀ (u v : {N}.Vec n) (α β : ℝ), K*ᵥu=α • (M*ᵥu) → K*ᵥv=β • (M*ᵥv) → α ≠ β → u ⬝ᵥ (M*ᵥv)=0", f"fun _ => {O}.eigen_orthogonality"),
    "eigenvalue_positive": (f"∀ (n : ℕ) (M K : {F}.Mat n) (e : {N}.Vec n) (ω2 : ℝ), 0<e ⬝ᵥ (M*ᵥe) → 0<e ⬝ᵥ (K*ᵥe) → K*ᵥe=ω2 • (M*ᵥe) → 0<ω2", f"fun _ => {O}.eigenvalue_positive"),
    "principal_axes": (f"∀ (n : ℕ) (K : {F}.Mat n), K.transpose=K → ∃ (Q : {F}.Mat n) (lambda : {N}.Vec n), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧ K*Q=Q*Matrix.diagonal lambda", f"fun _ => {O}.principal_axes"),
    "positive_principal_axes": (f"∀ (n : ℕ) (K : {F}.Mat n), K.PosDef → ∃ (Q : {F}.Mat n) (lambda : {N}.Vec n), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧ K*Q=Q*Matrix.diagonal lambda ∧ (∀ i, 0<lambda i)", f"fun _ => {O}.positive_principal_axes"),
    "complete_modal_initial": (f"∀ (n : ℕ) (Q : {F}.Mat n), Q*Q.transpose=1 → ∀ omega : {N}.Vec n, (∀ i, omega i ≠ 0) → ∀ q0 v0 : {N}.Vec n, let q := {O}.superposition (fun j => {O}.mode (fun i => Q i j) (omega j) ((Q.transpose*ᵥq0) j) (((Q.transpose*ᵥv0) j)/omega j)); q.position 0=q0 ∧ q.velocity 0=v0", f"fun _ => {O}.complete_modal_initial"),
    "complete_normal_motion": (f"∀ (n : ℕ) (m : ℝ), 0<m → ∀ K : {F}.Mat n, K.PosDef → ∀ q0 v0 : {N}.Vec n, ∃ q : {N}.Motion n, {O}.Law (Matrix.diagonal (fun _ => m)) K q ∧ q.position 0=q0 ∧ q.velocity 0=v0", f"fun _ => {O}.complete_normal_motion"),
    "mass_whitening": (f"∀ (n : ℕ) (M : {F}.Mat n), M.PosDef → ∃ W V : {F}.Mat n, W*V=1 ∧ V*W=1 ∧ W.transpose*M*W=1", f"fun _ => {O}.mass_whitening"),
    "general_normal_motion": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.PosDef → ∀ q0 v0 : {N}.Vec n, ∃ q : {N}.Motion n, {O}.Law M K q ∧ q.position 0=q0 ∧ q.velocity 0=v0", f"fun _ => {O}.general_normal_motion"),
    "motion_unique": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.PosDef → ∀ q r : {N}.Motion n, {O}.Law M K q → {O}.Law M K r → ∀ a b : ℝ, q.position a=r.position a → q.velocity a=r.velocity a → ∀ t ∈ Set.Icc a b, q.position t=r.position t ∧ q.velocity t=r.velocity t", f"fun _ => {O}.motion_unique"),
    "quadratic_fderivative": (f"∀ (n : ℕ) (A : {F}.Mat n), A.transpose=A → ∀ x : {N}.Vec n, HasFDerivAt ({O}.quadratic A) (PhysHorizon.Analytical.potentialDifferential (A*ᵥx)) x", f"fun _ => {O}.quadratic_fderivative"),
    "quadratic_euler_lagrange": (f"∀ (n : ℕ) (M K : {F}.Mat n) (hM : M.transpose=M) (hK : K.transpose=K) (q : {N}.Motion n) (D : Set ℝ), {L}.EulerLagrangeOn ({O}.quadraticJet M K hM hK) q D ↔ ∀ t ∈ D, M*ᵥq.acceleration t+K*ᵥq.position t=0", f"fun _ => {O}.quadratic_euler_lagrange"),
    "simultaneous_diagonalization": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.PosDef → ∃ (S T : {F}.Mat n) (lambda : {N}.Vec n), S*T=1 ∧ T*S=1 ∧ S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧ (∀ i, 0<lambda i)", f"fun _ => {O}.simultaneous_diagonalization"),
    "diagonal_lagrangian": (f"∀ (n : ℕ) (M K S : {F}.Mat n) (lambda : {N}.Vec n), S.transpose*M*S=1 → S.transpose*K*S=Matrix.diagonal lambda → ∀ x v : {N}.Vec n, {O}.quadratic M (S*ᵥv)-{O}.quadratic K (S*ᵥx)=∑ i, ((v i)^2/2-(lambda i/2)*(x i)^2)", f"fun _ => {O}.diagonal_lagrangian"),
    "transformed_law": (f"∀ (n : ℕ) (M K S T : {F}.Mat n), S*T=1 → ∀ q : {N}.Motion n, {O}.Law M K ({O}.transform S q) ↔ {O}.Law (S.transpose*M*S) (S.transpose*K*S) q", f"fun _ => {O}.transformed_law"),
    "decoupled_law": (f"∀ (n : ℕ) (M K S T : {F}.Mat n) (lambda : {N}.Vec n), S*T=1 → S.transpose*M*S=1 → S.transpose*K*S=Matrix.diagonal lambda → ∀ q : {N}.Motion n, {O}.Law M K ({O}.transform S q) ↔ ∀ t i, q.acceleration t i+lambda i*q.position t i=0", f"fun _ => {O}.decoupled_law"),
    "diagonal_motion_law": (f"∀ (n : ℕ) (m k omega A B : {N}.Vec n), (∀ i, k i=m i*(omega i)^2) → {O}.Law (Matrix.diagonal m) (Matrix.diagonal k) ({O}.diagonalMotion omega A B)", f"fun _ => {O}.diagonal_motion_law"),
    "diagonal_motion_initial": (f"∀ (n : ℕ) (omega : {N}.Vec n), (∀ i, omega i ≠ 0) → ∀ q0 v0 : {N}.Vec n, ({O}.diagonalMotion omega q0 (fun i => v0 i/omega i)).position 0=q0 ∧ ({O}.diagonalMotion omega q0 (fun i => v0 i/omega i)).velocity 0=v0", f"fun _ => {O}.diagonal_motion_initial"),
    "diagonal_general_solution": (f"∀ (n : ℕ) (m k : {N}.Vec n), (∀ i, 0<m i) → (∀ i, 0<k i) → ∀ q : {N}.Motion n, {O}.Law (Matrix.diagonal m) (Matrix.diagonal k) q → ∃ C phi : {N}.Vec n, (∀ i, 0≤C i) ∧ ∀ t i, q.position t i=C i*Real.cos (Real.sqrt (k i/m i)*t+phi i)", f"fun _ => {O}.diagonal_general_solution"),
    "general_modal_solution": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.PosDef → ∀ q : {N}.Motion n, {O}.Law M K q → ∃ (S T : {F}.Mat n) (lambda C phi : {N}.Vec n), S*T=1 ∧ T*S=1 ∧ S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧ (∀ i, 0<lambda i) ∧ (∀ i, 0≤C i) ∧ ∀ t i, (T*ᵥq.position t) i=C i*Real.cos (Real.sqrt (lambda i)*t+phi i)", f"fun _ => {O}.general_modal_solution"),
    "amplitude_phase": ("∀ A B : ℝ, ∃ C phi : ℝ, 0≤C ∧ ∀ theta : ℝ, A*Real.cos theta+B*Real.sin theta=C*Real.cos (theta+phi)", f"{O}.amplitude_phase"),
    "motion_unique_global": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.PosDef → ∀ q r : {N}.Motion n, {O}.Law M K q → {O}.Law M K r → q.position 0=r.position 0 → q.velocity 0=r.velocity 0 → ∀ t, q.position t=r.position t ∧ q.velocity t=r.velocity t", f"fun _ => {O}.motion_unique_global"),
    "symmetric_simultaneous_diagonalization": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.transpose=K → ∃ (S T : {F}.Mat n) (lambda : {N}.Vec n), S*T=1 ∧ T*S=1 ∧ S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda", f"fun _ => {O}.symmetric_simultaneous_diagonalization"),
    "semidefinite_diagonalization": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.PosSemidef → ∃ (S T : {F}.Mat n) (lambda : {N}.Vec n), S*T=1 ∧ T*S=1 ∧ S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧ (∀ i, 0≤lambda i)", f"fun _ => {O}.semidefinite_diagonalization"),
    "spectral_coordinate_initial": (f"∀ lambda x v : ℝ, ({O}.spectralCoordinate lambda x v).position 0 0=x ∧ ({O}.spectralCoordinate lambda x v).velocity 0 0=v", f"{O}.spectral_coordinate_initial"),
    "spectral_coordinate_law": (f"∀ lambda x v t : ℝ, ({O}.spectralCoordinate lambda x v).acceleration t 0+lambda*({O}.spectralCoordinate lambda x v).position t 0=0", f"{O}.spectral_coordinate_law"),
    "spectral_motion_initial": (f"∀ (n : ℕ) (lambda x v : {N}.Vec n), ({O}.spectralMotion lambda x v).position 0=x ∧ ({O}.spectralMotion lambda x v).velocity 0=v", f"fun _ => {O}.spectral_motion_initial"),
    "spectral_motion_law": (f"∀ (n : ℕ) (lambda x v : {N}.Vec n), {O}.Law 1 (Matrix.diagonal lambda) ({O}.spectralMotion lambda x v)", f"fun _ => {O}.spectral_motion_law"),
    "diagonal_motion_unique": (f"∀ (n : ℕ) (lambda : {N}.Vec n) (q r : {N}.Motion n), {O}.Law 1 (Matrix.diagonal lambda) q → {O}.Law 1 (Matrix.diagonal lambda) r → q.position 0=r.position 0 → q.velocity 0=r.velocity 0 → ∀ t, q.position t=r.position t ∧ q.velocity t=r.velocity t", f"fun _ => {O}.diagonal_motion_unique"),
    "spectral_motion_complete": (f"∀ (n : ℕ) (lambda : {N}.Vec n) (q : {N}.Motion n), {O}.Law 1 (Matrix.diagonal lambda) q → ∀ t, q.position t=({O}.spectralMotion lambda (q.position 0) (q.velocity 0)).position t ∧ q.velocity t=({O}.spectralMotion lambda (q.position 0) (q.velocity 0)).velocity t", f"fun _ => {O}.spectral_motion_complete"),
    "symmetric_normal_motion": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.transpose=K → ∀ q0 v0 : {N}.Vec n, ∃ q : {N}.Motion n, {O}.Law M K q ∧ q.position 0=q0 ∧ q.velocity 0=v0", f"fun _ => {O}.symmetric_normal_motion"),
    "symmetric_modal_solution": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.transpose=K → ∀ q : {N}.Motion n, {O}.Law M K q → ∃ (S T : {F}.Mat n) (lambda : {N}.Vec n), S*T=1 ∧ T*S=1 ∧ S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧ ∀ t, T*ᵥq.position t=({O}.spectralMotion lambda (T*ᵥq.position 0) (T*ᵥq.velocity 0)).position t ∧ T*ᵥq.velocity t=({O}.spectralMotion lambda (T*ᵥq.position 0) (T*ᵥq.velocity 0)).velocity t", f"fun _ => {O}.symmetric_modal_solution"),
    "symmetric_motion_unique": (f"∀ (n : ℕ) (M K : {F}.Mat n), M.PosDef → K.transpose=K → ∀ q r : {N}.Motion n, {O}.Law M K q → {O}.Law M K r → q.position 0=r.position 0 → q.velocity 0=r.velocity 0 → ∀ t, q.position t=r.position t ∧ q.velocity t=r.velocity t", f"fun _ => {O}.symmetric_motion_unique"),
}

RIGID = {
    "cross_cofactor": (f"∀ (Q : {F}.Mat 3) (u v : {N}.Vec 3), Q.transpose*ᵥPhysHorizon.Bodies.cross (Q*ᵥu) (Q*ᵥv)=Q.det • PhysHorizon.Bodies.cross u v", f"{R}.cross_cofactor"),
    "rotation_cross": (f"∀ (Q : {F}.Mat 3), Q*Q.transpose=1 → Q.det=1 → ∀ u v : {N}.Vec 3, PhysHorizon.Bodies.cross (Q*ᵥu) (Q*ᵥv)=Q*ᵥPhysHorizon.Bodies.cross u v", f"{R}.rotation_cross"),
    "euler_rotation_equivalence": (f"∀ (Q I J : {F}.Mat 3), Q.transpose*Q=1 → Q*Q.transpose=1 → Q.det=1 → I*Q=Q*J → ∀ (w : {R}.Spin) (torque : ℝ → {N}.Vec 3), {R}.EulerLaw I ({R}.rotateSpin Q w) (fun t => Q*ᵥtorque t) ↔ {R}.EulerLaw J w torque", f"{R}.euler_rotation_equivalence"),
    "principal_euler_equivalence": (f"∀ (I : {F}.Mat 3), I.transpose=I → ∃ (Q : {F}.Mat 3) (moments : {N}.Vec 3), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧ Q.det=1 ∧ I*Q=Q*Matrix.diagonal moments ∧ ∀ (w : {R}.Spin) (torque : ℝ → {N}.Vec 3), {R}.EulerLaw I ({R}.rotateSpin Q w) (fun t => Q*ᵥtorque t) ↔ {R}.EulerLaw (Matrix.diagonal moments) w torque", f"{R}.principal_euler_equivalence"),
    "oriented_principal_axes": (f"∀ (I : {F}.Mat 3), I.transpose=I → ∃ (Q : {F}.Mat 3) (moments : {N}.Vec 3), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧ Q.det=1 ∧ I*Q=Q*Matrix.diagonal moments", f"{R}.oriented_principal_axes"),
    "positive_oriented_principal_axes": (f"∀ (I : {F}.Mat 3), I.PosDef → ∃ (Q : {F}.Mat 3) (moments : {N}.Vec 3), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧ Q.det=1 ∧ I*Q=Q*Matrix.diagonal moments ∧ (∀ i, 0<moments i)", f"{R}.positive_oriented_principal_axes"),
    "momentum_derivative": (f"∀ (I : {F}.Mat 3) (w : {R}.Spin) (t : ℝ) (i : Fin 3), HasDerivAt (fun s => {R}.angularMomentum I w s i) ((I*ᵥw.alpha t) i) t", f"{R}.momentum_derivative"),
    "euler_base_balance": (f"∀ (f : {F}.Frame 3) (w : {R}.Spin) (I : {F}.Mat 3) (torque : ℝ → {N}.Vec 3), (∀ t x, f.rate t*ᵥx=f.basis t*ᵥPhysHorizon.Bodies.cross (w.omega t) x) → ({R}.EulerLaw I w torque ↔ ∀ t i, HasDerivAt (fun s => (f.basis s*ᵥ{R}.angularMomentum I w s) i) ((f.basis t*ᵥtorque t) i) t)", f"{R}.euler_iff_base_balance"),
    "diagonal_euler": (f"∀ (I1 I2 I3 : ℝ) (w : {R}.Spin) (torque : ℝ → {N}.Vec 3), {R}.EulerLaw (Matrix.diagonal ![I1,I2,I3]) w torque ↔ ∀ t, I1*w.alpha t 0+(I3-I2)*w.omega t 1*w.omega t 2=torque t 0 ∧ I2*w.alpha t 1+(I1-I3)*w.omega t 2*w.omega t 0=torque t 1 ∧ I3*w.alpha t 2+(I2-I1)*w.omega t 0*w.omega t 1=torque t 2", f"{R}.diagonal_components"),
    "energy_balance": (f"∀ (I : {F}.Mat 3), I.transpose=I → ∀ (w : {R}.Spin) (torque : ℝ → {N}.Vec 3), {R}.EulerLaw I w torque → ∀ t, HasDerivAt ({R}.rotationalEnergy I w) (w.omega t ⬝ᵥ torque t) t", f"{R}.energy_derivative"),
    "momentum_square_balance": (f"∀ (I : {F}.Mat 3) (w : {R}.Spin) (torque : ℝ → {N}.Vec 3), {R}.EulerLaw I w torque → ∀ t, HasDerivAt (fun s => {F}.squared ({R}.angularMomentum I w s)) (2*({R}.angularMomentum I w t ⬝ᵥ torque t)) t", f"{R}.momentum_square_derivative"),
    "free_energy": (f"∀ (I : {F}.Mat 3), I.transpose=I → ∀ w : {R}.Spin, {R}.EulerLaw I w (fun _ => 0) → ∀ a b, ∀ t ∈ Set.Icc a b, {R}.rotationalEnergy I w t={R}.rotationalEnergy I w a", f"{R}.free_energy"),
    "free_momentum_norm": (f"∀ (I : {F}.Mat 3) (w : {R}.Spin), {R}.EulerLaw I w (fun _ => 0) → ∀ a b, ∀ t ∈ Set.Icc a b, {F}.squared ({R}.angularMomentum I w t)={F}.squared ({R}.angularMomentum I w a)", f"{R}.free_momentum_norm"),
}

CANONICAL = {
    "canonical_position_momentum": (f"∀ (n : ℕ) (i j : Fin n) (z : {C}.Phase n), {C}.bracket ({C}.positionObservable i) ({C}.momentumObservable j) z=if i=j then 1 else 0", f"fun _ => {C}.canonical_position_momentum"),
    "canonical_same_brackets": (f"∀ (n : ℕ) (i j : Fin n) (z : {C}.Phase n), {C}.bracket ({C}.positionObservable i) ({C}.positionObservable j) z=0 ∧ {C}.bracket ({C}.momentumObservable i) ({C}.momentumObservable j) z=0", f"fun _ => {C}.canonical_same_brackets"),
    "inverse_generating_kick_canonical": (f"∀ (n : ℕ) (S : {C}.Generator n), {C}.IsCanonical ({C}.inverseGeneratingKick S)", f"fun _ => {C}.inverse_generating_kick_canonical"),
    "kick_hamiltonian_differential": (f"∀ (n : ℕ) (H : {C}.Observable n) (S : {C}.Generator n) (z : {C}.Phase n), HasFDerivAt ({C}.kickHamiltonian H S).value ({C}.differential (({C}.kickHamiltonian H S).dq z) (({C}.kickHamiltonian H S).dp z)) z", f"fun _ H S z => ({C}.kickHamiltonian H S).derivative z"),
    "kick_hamiltonian_value": (f"∀ (n : ℕ) (H : {C}.Observable n) (S : {C}.Generator n) (z : {C}.Phase n), ({C}.kickHamiltonian H S).value ({C}.generatingKick S z)=H.value z", f"fun _ => {C}.kick_hamiltonian_value"),
    "kick_hamilton_equivalence": (f"∀ (n : ℕ) (H : {C}.Observable n) (S : {C}.Generator n) (c : {C}.Curve n) (D : Set ℝ), {C}.HamiltonOn ({C}.kickHamiltonian H S) ({C}.mapCurve ({C}.generatingKick S) (fun z => ({C}.generating_kick_canonical S z).1) c) D ↔ {C}.HamiltonOn H c D", f"fun _ => {C}.kick_hamilton_equivalence"),
    "kick_poisson_covariance": (f"∀ (n : ℕ) (F H : {C}.Observable n) (S : {C}.Generator n) (z : {C}.Phase n), {C}.bracket F H z={C}.bracket ({C}.kickHamiltonian F S) ({C}.kickHamiltonian H S) ({C}.generatingKick S z)", f"fun _ => {C}.kick_poisson_covariance"),
    "canonical_derivative_bijective": (f"∀ (n : ℕ) (f : {C}.Phase n → {C}.Phase n), {C}.IsCanonical f → ∀ z : {C}.Phase n, Function.Bijective (fderiv ℝ f z)", f"fun _ => {C}.canonical_derivative_bijective"),
    "canonical_hamiltonian_vector": (f"∀ (n : ℕ) (f : {C}.Phase n → {C}.Phase n), {C}.IsCanonical f → ∀ H K : {C}.Observable n, (∀ z, K.value (f z)=H.value z) → ∀ z : {C}.Phase n, fderiv ℝ f z ({C}.hamiltonianVector H z)={C}.hamiltonianVector K (f z)", f"fun _ => {C}.canonical_hamiltonian_vector"),
    "canonical_hamilton_transport": (f"∀ (n : ℕ) (f : {C}.Phase n → {C}.Phase n) (canonical : {C}.IsCanonical f) (H K : {C}.Observable n), (∀ z, K.value (f z)=H.value z) → ∀ (c : {C}.Curve n) (D : Set ℝ), {C}.HamiltonOn H c D → {C}.HamiltonOn K ({C}.mapCurve f (fun z => (canonical z).1) c) D", f"fun _ => {C}.canonical_hamilton_transport"),
    "canonical_hamilton_iff": (f"∀ (n : ℕ) (f : {C}.Phase n → {C}.Phase n) (canonical : {C}.IsCanonical f) (H K : {C}.Observable n), (∀ z, K.value (f z)=H.value z) → ∀ (c : {C}.Curve n) (D : Set ℝ), {C}.HamiltonOn K ({C}.mapCurve f (fun z => (canonical z).1) c) D ↔ {C}.HamiltonOn H c D", f"fun _ => {C}.canonical_hamilton_iff"),
    "canonical_poisson_covariance": (f"∀ (n : ℕ) (f : {C}.Phase n → {C}.Phase n), {C}.IsCanonical f → ∀ F H G K : {C}.Observable n, (∀ z, G.value (f z)=F.value z) → (∀ z, K.value (f z)=H.value z) → ∀ z : {C}.Phase n, {C}.bracket F H z={C}.bracket G K (f z)", f"fun _ => {C}.canonical_poisson_covariance"),
    "poisson_antisymmetric": (f"∀ (n : ℕ) (F G : {C}.Observable n) (z : {C}.Phase n), {C}.bracket F G z= -{C}.bracket G F z", f"fun _ => {C}.bracket_antisymmetric"),
    "poisson_leibniz": (f"∀ (n : ℕ) (F G H : {C}.Observable n) (z : {C}.Phase n), {C}.bracket (F.mul G) H z=F.value z*{C}.bracket G H z+G.value z*{C}.bracket F H z", f"fun _ => {C}.bracket_leibniz"),
    "poisson_evolution": (f"∀ (n : ℕ) (F H : {C}.Observable n) (c : {C}.Curve n) (D : Set ℝ), {C}.HamiltonOn H c D → ∀ t ∈ D, HasDerivAt (fun s => F.value (c.point s)) ({C}.bracket F H (c.point t)) t", f"fun _ => {C}.poisson_evolution"),
    "first_integral": (f"∀ (n : ℕ) (F H : {C}.Observable n) (c : {C}.Curve n) (a b : ℝ), {C}.HamiltonOn H c (Set.Icc a b) → (∀ t ∈ Set.Icc a b, {C}.bracket F H (c.point t)=0) → ∀ t ∈ Set.Icc a b, F.value (c.point t)=F.value (c.point a)", f"fun _ => {C}.first_integral"),
    "hamiltonian_conservation": (f"∀ (n : ℕ) (H : {C}.Observable n) (c : {C}.Curve n) (a b : ℝ), {C}.HamiltonOn H c (Set.Icc a b) → ∀ t ∈ Set.Icc a b, H.value (c.point t)=H.value (c.point a)", f"fun _ => {C}.hamiltonian_conservation"),
    "omega_antisymmetric": (f"∀ (n : ℕ) (u v : {C}.Phase n), {C}.omega u v= -{C}.omega v u", f"fun _ => {C}.omega_antisymmetric"),
    "omega_nondegenerate": (f"∀ (n : ℕ) (u : {C}.Phase n), (∀ v, {C}.omega u v=0) → u=0", f"fun _ => {C}.omega_nondegenerate"),
    "hamiltonian_symplectic": (f"∀ (n : ℕ) (H : {C}.Observable n) (z v : {C}.Phase n), {C}.omega ({C}.hamiltonianVector H z) v={C}.differential (H.dq z) (H.dp z) v", f"fun _ => {C}.hamiltonian_symplectic"),
    "symplectic_injective": (f"∀ (n : ℕ) (f : {C}.Phase n →ₗ[ℝ] {C}.Phase n), {C}.IsSymplectic f → Function.Injective f", f"fun _ => {C}.symplectic_injective"),
    "symplectic_composition": (f"∀ (n : ℕ) (f g : {C}.Phase n → {C}.Phase n), {C}.IsSymplectic f → {C}.IsSymplectic g → {C}.IsSymplectic (g ∘ f)", f"fun _ => {C}.symplectic_composition"),
    "symmetric_shear": (f"∀ (n : ℕ) (S : Matrix (Fin n) (Fin n) ℝ), S.transpose=S → {C}.IsSymplectic ({C}.shear S)", f"fun _ => {C}.symmetric_shear"),
    "shear_inverse": (f"∀ (n : ℕ) (S : Matrix (Fin n) (Fin n) ℝ) (z : {C}.Phase n), {C}.unshear S ({C}.shear S z)=z ∧ {C}.shear S ({C}.unshear S z)=z", f"fun _ => {C}.shear_inverse"),
    "poisson_jacobi": (f"∀ (n : ℕ) (F G H : {C}.SecondOrder n) (z : {C}.Phase n), {C}.bracket F.toObservable (G.poisson H) z+{C}.bracket G.toObservable (H.poisson F) z+{C}.bracket H.toObservable (F.poisson G) z=0", f"fun _ => {C}.poisson_jacobi"),
    "hamiltonian_divergence": (f"∀ (n : ℕ) (H : {C}.SecondOrder n) (z : {C}.Phase n), (∑ i, fderiv ℝ (fun x => H.dp (x,z.2) i) z.1 (Pi.single i 1))+(∑ i, fderiv ℝ (fun p => -H.dq (z.1,p) i) z.2 (Pi.single i 1))=0", f"fun _ => {C}.hamiltonian_divergence"),
    "canonical_composition": (f"∀ (n : ℕ) (f g : {C}.Phase n → {C}.Phase n), {C}.IsCanonical f → {C}.IsCanonical g → {C}.IsCanonical (g ∘ f)", f"fun _ => {C}.canonical_composition"),
    "generating_kick_inverse": (f"∀ (n : ℕ) (S : {C}.Generator n) (z : {C}.Phase n), {C}.inverseGeneratingKick S ({C}.generatingKick S z)=z ∧ {C}.generatingKick S ({C}.inverseGeneratingKick S z)=z", f"fun _ => {C}.generating_kick_inverse"),
    "generating_kick_canonical": (f"∀ (n : ℕ) (S : {C}.Generator n), {C}.IsCanonical ({C}.generatingKick S)", f"fun _ => {C}.generating_kick_canonical"),
}

CONTINUUM = {
    "material_chain": (f"∀ (n : ℕ) (v : {D}.VectorField n) (f : {D}.ScalarField n) (q : {N}.Motion n) (t : ℝ), q.velocity t={D}.velocity v (t,q.position t) → HasDerivAt (fun s => f.value (s,q.position s)) ({D}.material v f (t,q.position t)) t", f"fun _ => {D}.material_chain"),
    "material_acceleration": (f"∀ (n : ℕ) (v : {D}.VectorField n) (q : {N}.Motion n), (∀ t, q.velocity t={D}.velocity v (t,q.position t)) → ∀ t, q.acceleration t=(fun i => {D}.material v (v i) (t,q.position t))", f"fun _ => {D}.material_acceleration"),
    "steady_material": (f"∀ (n : ℕ) (v : {D}.VectorField n) (f : {D}.ScalarField n) (z : {D}.SpaceTime n), f.dt z=0 → {D}.material v f z=∑ i, f.grad z i*(v i).value z", f"fun _ => {D}.steady_material"),
    "lagrangian_acceleration": (f"∀ (n : ℕ) (q : {N}.Motion n) (t : ℝ), HasDerivAt q.velocity (q.acceleration t) t", f"fun _ => {D}.lagrangian_acceleration"),
    "eulerian_local_derivative": (f"∀ (n : ℕ) (f : {D}.ScalarField n) (t : ℝ) (x : {N}.Vec n), HasDerivAt (fun s => f.value (s,x)) (f.dt (t,x)) t", f"fun _ => {D}.eulerian_local_derivative"),
    "eulerian_local_limit": (f"∀ (n : ℕ) (f : {D}.ScalarField n) (t : ℝ) (x : {N}.Vec n), Filter.Tendsto (fun h : ℝ => h⁻¹*(f.value (t+h,x)-f.value (t,x))) (nhdsWithin 0 ({{0}}ᶜ)) (nhds (f.dt (t,x)))", f"fun _ => {D}.eulerian_local_limit"),
    "steady_velocity_time": (f"∀ (n : ℕ) (v : {D}.VectorField n), (∀ z i, (v i).dt z=0) → ∀ (t s : ℝ) (x : {N}.Vec n), {D}.velocity v (t,x)={D}.velocity v (s,x)", f"fun _ => {D}.steady_velocity_time"),
    "steady_streamline": (f"∀ (n : ℕ) (v : {D}.VectorField n) (q : {N}.Motion n), (∀ z i, (v i).dt z=0) → ∀ s : ℝ, (∀ t, q.velocity t={D}.velocity v (t,q.position t)) ↔ (∀ t, q.velocity t={D}.velocity v (s,q.position t))", f"fun _ => {D}.steady_streamline"),
    "flux_product": (f"∀ (n : ℕ) (rho : {D}.ScalarField n) (v : {D}.VectorField n) (z : {D}.SpaceTime n), {D}.divergence ({D}.massFlux rho v) z=rho.value z*{D}.divergence v z+∑ i, rho.grad z i*(v i).value z", f"fun _ => {D}.flux_product"),
    "continuity_material": (f"∀ (n : ℕ) (rho : {D}.ScalarField n) (v : {D}.VectorField n) (S : Set ({D}.SpaceTime n)), {D}.Continuity rho v S ↔ ∀ z ∈ S, {D}.material v rho z+rho.value z*{D}.divergence v z=0", f"fun _ => {D}.continuity_material"),
    "constant_density_incompressible": (f"∀ (n : ℕ) (rho : {D}.ScalarField n) (v : {D}.VectorField n) (S : Set ({D}.SpaceTime n)), (∀ z ∈ S, 0<rho.value z) → (∀ z ∈ S, {D}.material v rho z=0) → ({D}.Continuity rho v S ↔ ∀ z ∈ S, {D}.divergence v z=0)", f"fun _ => {D}.constant_density_incompressible"),
    "gradient_split": (f"∀ (n : ℕ) (G : Matrix (Fin n) (Fin n) ℝ), {D}.strain G+{D}.spin G=G", f"fun _ => {D}.gradient_split"),
    "strain_symmetric": (f"∀ (n : ℕ) (G : Matrix (Fin n) (Fin n) ℝ), ({D}.strain G).transpose={D}.strain G", f"fun _ => {D}.strain_symmetric"),
    "spin_skew": (f"∀ (n : ℕ) (G : Matrix (Fin n) (Fin n) ℝ), ({D}.spin G).transpose= -{D}.spin G", f"fun _ => {D}.spin_skew"),
    "stress_symmetric": (f"∀ (n : ℕ) (lambda mu : ℝ) (G : Matrix (Fin n) (Fin n) ℝ), ({D}.stress lambda mu ({D}.strain G)).transpose={D}.stress lambda mu ({D}.strain G)", f"fun _ => {D}.stress_symmetric"),
    "elastic_energy_nonnegative": (f"∀ (n : ℕ) (lambda mu : ℝ), 0≤lambda → 0≤mu → ∀ E : Matrix (Fin n) (Fin n) ℝ, 0≤{D}.storedEnergy lambda mu E", f"fun _ => {D}.energy_nonnegative"),
    "inviscid_reduction": (f"∀ (n : ℕ) (rho : {D}.ScalarField n) (v : {D}.SmoothVelocity n) (p : {D}.ScalarField n) (force : {D}.SpaceTime n → {N}.Vec n) (S : Set ({D}.SpaceTime n)), {D}.NavierStokes rho v p 0 force S → {D}.MomentumLaw rho v.field p force S", f"fun _ => {D}.inviscid_reduction"),
    "bernoulli_conservation": (f"∀ (n : ℕ) (r : ℝ), 0<r → ∀ (rho : {D}.ScalarField n) (v : {D}.VectorField n) (p potential : {D}.ScalarField n) (q : {N}.Motion n) (force : {D}.SpaceTime n → {N}.Vec n) (S : Set ({D}.SpaceTime n)) (a b : ℝ), {D}.MomentumLaw rho v p force S → (∀ t ∈ Set.Icc a b, (t,q.position t) ∈ S) → (∀ t ∈ Set.Icc a b, q.velocity t={D}.velocity v (t,q.position t)) → (∀ z ∈ S, rho.value z=r) → (∀ z ∈ S, force z= -r • potential.grad z) → (∀ z ∈ S, p.dt z=0) → (∀ z ∈ S, potential.dt z=0) → ∀ t ∈ Set.Icc a b, {D}.bernoulliHead r v p potential (t,q.position t)={D}.bernoulliHead r v p potential (a,q.position a)", f"fun _ => {D}.bernoulli_conservation"),
    "equal_area_velocity": (f"∀ (a b : {D}.FlowSection), a.area ≠ 0 → a.area=b.area → {D}.SteadyFluxBalance a b → a.speed=b.speed", f"{D}.equal_area_velocity"),
    "flux_speed_strict": (f"∀ (a b : {D}.FlowSection), 0<a.area → a.area<b.area → 0<b.speed → {D}.SteadyFluxBalance a b → b.speed<a.speed", f"{D}.flux_speed_strict"),
    "torricelli": (f"∀ (rho g : ℝ) (a b : {D}.FlowSection), {D}.BernoulliBalance rho g a b → a.speed=0 → a.pressure=b.pressure → 0≤b.speed → b.speed=Real.sqrt (2*g*(a.height-b.height))", f"{D}.torricelli"),
    "venturi": (f"∀ (rho : ℝ), rho ≠ 0 → ∀ a b : {D}.FlowSection, a.area ≠ 0 → a.area^2-b.area^2 ≠ 0 → {D}.BernoulliBalance rho 0 a b → {D}.SteadyFluxBalance a b → a.speed^2=2*(a.pressure-b.pressure)*b.area^2/(rho*(a.area^2-b.area^2)) ∧ b.speed^2=2*(a.pressure-b.pressure)*a.area^2/(rho*(a.area^2-b.area^2))", f"{D}.venturi"),
}

_VAR = f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (η dη : ℝ → {N}.Vec n) (a b : ℝ), "
_REG = f"(∀ t i, HasDerivAt (fun s => η s i) (dη t i) t) → (∀ i, Continuous (fun t => dη t i)) → (∀ i, Continuous (fun t => L.dq ({L}.state q t) i)) → (∀ i, Continuous (fun t => {L}.p L q t i)) → (η a=0 ∧ η b=0) → "
VARIATIONAL = {
    "action_derivative": (_VAR+f"{V}.Domination L q η dη a b → HasDerivAt ({V}.action L q η dη a b) ({V}.firstVariation L q η dη a b) 0", f"fun _ => {V}.action_derivative"),
    "first_variation_stationary": (_VAR+f"a≤b → {L}.EulerLagrangeOn L q (Set.Icc a b) → "+_REG+f"{V}.firstVariation L q η dη a b=0", f"fun _ => {V}.first_variation_stationary"),
    "hamilton_stationary": (_VAR+f"a≤b → {V}.Domination L q η dη a b → {L}.EulerLagrangeOn L q (Set.Icc a b) → "+_REG+f"HasDerivAt ({V}.action L q η dη a b) 0 0", f"fun _ => {V}.hamilton_stationary"),
    "fundamental_lemma": ("∀ (f : ℝ → ℝ) (U : Set ℝ), IsOpen U → ContinuousOn f U → (∀ g : ℝ → ℝ, ContDiff ℝ ((⊤ : ENat) : WithTop ENat) g → HasCompactSupport g → tsupport g ⊆ U → (∫ t, g t*f t)=0) → ∀ t ∈ U, f t=0", f"{V}.fundamental_lemma"),
    "stationary_euler_lagrange": (f"∀ (n : ℕ) (L : {L}.Jet n) (q : {N}.Motion n) (dp : ℝ → {N}.Vec n) (a b : ℝ), a<b → (∀ t i, HasDerivAt (fun s => {L}.p L q s i) (dp t i) t) → (∀ i, Continuous (fun t => dp t i)) → (∀ i, Continuous (fun t => L.dq ({L}.state q t) i)) → (∀ (i : Fin n) (g : ℝ → ℝ), ContDiff ℝ ((⊤ : ENat) : WithTop ENat) g → HasCompactSupport g → tsupport g ⊆ Set.Ioo a b → {V}.Domination L q ({V}.coordinateVariation i g) ({V}.coordinateVariation i (deriv g)) a b) → {V}.CompactStationary L q a b → {L}.EulerLagrangeOn L q (Set.Ioo a b)", f"fun _ => {V}.stationary_euler_lagrange"),
}

ORBITS = {
    "radius_derivative": (f"∀ (q : {N}.Motion 3) (t : ℝ), 0<{F}.squared (q.position t) → HasDerivAt (fun s => {K}.radius (q.position s)) ((q.position t ⬝ᵥ q.velocity t)/{K}.radius (q.position t)) t", f"{K}.radius_derivative"),
    "angular_conservation": (f"∀ (mu : ℝ) (q : {N}.Motion 3) (a b : ℝ), {K}.KeplerOn mu q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, {K}.hvec q t={K}.hvec q a", f"{K}.angular_conservation"),
    "lrl_conservation": (f"∀ (mu : ℝ) (q : {N}.Motion 3) (a b : ℝ), {K}.KeplerOn mu q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, {K}.lrl mu q t={K}.lrl mu q a", f"{K}.lrl_conservation"),
    "conic_identity": (f"∀ (mu : ℝ) (q : {N}.Motion 3) (t : ℝ), {K}.radius (q.position t) ≠ 0 → {K}.lrl mu q t ⬝ᵥ q.position t={F}.squared ({K}.hvec q t)-mu*{K}.radius (q.position t)", f"{K}.conic_identity"),
    "specific_energy_conservation": (f"∀ (mu : ℝ) (q : {N}.Motion 3) (a b : ℝ), {K}.KeplerOn mu q (Set.Icc a b) → ∀ t ∈ Set.Icc a b, {K}.specificEnergy mu q t={K}.specificEnergy mu q a", f"{K}.energy_conservation"),
    "lrl_norm_energy": (f"∀ (mu : ℝ) (q : {N}.Motion 3) (t : ℝ), {K}.radius (q.position t) ≠ 0 → {F}.squared ({K}.lrl mu q t)=mu^2+2*{K}.specificEnergy mu q t*{F}.squared ({K}.hvec q t)", f"{K}.lrl_norm_energy"),
    "polar_radius": (f"∀ (P : {K}.PolarPath) (t : ℝ), 0<P.radial t → {K}.radius (P.motion.position t)=P.radial t", f"{K}.polar_radius"),
    "polar_angular_momentum": (f"∀ (P : {K}.PolarPath) (t : ℝ), {K}.hvec P.motion t=![0,0,(P.radial t)^2*P.angularSpeed t]", f"{K}.polar_angular_momentum"),
    "polar_kepler_equivalence": (f"∀ (mu : ℝ) (P : {K}.PolarPath) (S : Set ℝ), (∀ t ∈ S, 0<P.radial t) → ({K}.KeplerOn mu P.motion S ↔ ∀ t ∈ S, P.radialAcceleration t-P.radial t*(P.angularSpeed t)^2= -mu/(P.radial t)^2 ∧ 2*P.speed t*P.angularSpeed t+P.radial t*P.angularAcceleration t=0)", f"{K}.polar_kepler_iff"),
    "binet_equation": (f"∀ (mu h : ℝ), h ≠ 0 → ∀ (P : {K}.PolarPath) (S : {K}.InverseShape), (∀ t, 0<P.radial t) → (∀ t, P.radial t=1/S.value (P.angle t)) → (∀ t, P.angularSpeed t=h*(S.value (P.angle t))^2) → {K}.KeplerOn mu P.motion Set.univ → ∀ t, S.second (P.angle t)+S.value (P.angle t)=mu/h^2", f"{K}.binet_equation"),
    "conic_binet_solution": (f"∀ mu h A B theta : ℝ, ({K}.conicShape mu h A B).second theta+({K}.conicShape mu h A B).value theta=mu/h^2", f"{K}.conic_binet_solution"),
    "eccentricity_energy_classification": (f"∀ mu : ℝ, 0<mu → ∀ (q : {N}.Motion 3) (t : ℝ), {K}.radius (q.position t) ≠ 0 → 0<{F}.squared ({K}.hvec q t) → ({K}.eccentricity mu q t<1 ↔ {K}.specificEnergy mu q t<0) ∧ ({K}.eccentricity mu q t=1 ↔ {K}.specificEnergy mu q t=0) ∧ (1<{K}.eccentricity mu q t ↔ 0<{K}.specificEnergy mu q t)", f"{K}.eccentricity_energy_classification"),
}

HAMILTON_JACOBI = {
    "momentum_chain": (f"∀ (n : ℕ) (S : {J}.Principal n) (q : {N}.Motion n) (t : ℝ) (i : Fin n), HasDerivAt (fun s => S.scalar.grad (s,q.position s) i) (S.mixed (t,q.position t) i+(S.hessian (t,q.position t)*ᵥq.velocity t) i) t", f"fun _ => {J}.momentum_chain"),
    "differentiated_hj": (f"∀ (n : ℕ) (H : {C}.Observable n) (S : {J}.Principal n), {J}.HJ H S → ∀ (z : {D}.SpaceTime n) (i : Fin n), S.mixed z i+H.dq (z.2,S.scalar.grad z) i+∑ j, H.dp (z.2,S.scalar.grad z) j*S.hessian z j i=0", f"fun _ => {J}.differentiated_hj"),
    "characteristic_hamilton": (f"∀ (n : ℕ) (H : {C}.Observable n) (S : {J}.Principal n), {J}.HJ H S → ∀ (q : {N}.Motion n) (D : Set ℝ), (∀ t ∈ D, q.velocity t=H.dp (q.position t,S.scalar.grad (t,q.position t))) → {C}.HamiltonOn H ({J}.lift S q) D", f"fun _ => {J}.characteristic_hamilton"),
}

NONLINEAR = {
    "potential_derivative": (f"∀ k beta x : ℝ, HasDerivAt ({P}.potential k beta) (k*x+beta*x^3) x", f"{P}.potential_derivative"),
    "dissipative_energy": (f"∀ (m k beta gamma : ℝ) (q : {N}.Motion 1), {N}.SecondLaw m q ({P}.duffingForce k beta gamma q) → ∀ t, HasDerivAt (fun s => {N}.kinetic m q s+{P}.potential k beta (q.position s 0)) (-gamma*(q.velocity t 0)^2) t", f"{P}.dissipative_energy_derivative"),
    "dissipation_nonpositive": (f"∀ gamma : ℝ, 0≤gamma → ∀ v : ℝ, -gamma*v^2≤0", f"{P}.dissipation_nonpositive"),
    "cubic_lipschitz": (f"∀ k beta x y M : ℝ, |x|≤M → |y|≤M → |(-k*x-beta*x^3)-(-k*y-beta*y^3)|≤(|k|+3*|beta| *M^2)*|x-y|", f"{P}.cubic_lipschitz"),
    "truncation_residual": (f"∀ k beta x M : ℝ, |x|≤M → |(-k*x-beta*x^3)-(-k*x)|≤|beta| *M^3", f"{P}.truncation_residual"),
    "logistic_interval": (f"∀ r x : ℝ, (0≤r ∧ r≤4) → (0≤x ∧ x≤1) → 0≤{P}.logistic r x ∧ {P}.logistic r x≤1", f"{P}.logistic_interval"),
    "logistic_fixed": (f"∀ r : ℝ, r ≠ 0 → {P}.logistic r 0=0 ∧ {P}.logistic r (1-1/r)=1-1/r", f"{P}.logistic_fixed"),
    "logistic_derivative": (f"∀ r x : ℝ, HasDerivAt ({P}.logistic r) (r*(1-2*x)) x", f"{P}.logistic_derivative"),
    "residual_flow_bound": (f"∀ (E : Type) [NormedAddCommGroup E] [NormedSpace ℝ E] (F : ℝ → E → E) (x y dx dy : ℝ → E) (S : Set E) (a b delta K eps : ℝ), (∀ t, HasDerivAt x (dx t) t) → (∀ t, HasDerivAt y (dy t) t) → (∀ t ∈ Set.Icc a b, x t ∈ S ∧ y t ∈ S) → (∀ t ∈ Set.Icc a b, ∀ u ∈ S, ∀ v ∈ S, ‖F t u-F t v‖≤K*‖u-v‖) → (∀ t ∈ Set.Icc a b, dx t=F t (x t)) → (∀ t ∈ Set.Icc a b, ‖dy t-F t (y t)‖≤eps) → ‖x a-y a‖≤delta → ∀ t ∈ Set.Icc a b, ‖x t-y t‖≤gronwallBound delta K eps (t-a)", f"fun E _ _ => @{P}.residual_flow_bound E _ _"),
}

INSTANCES = {
    "steady_rotation": (f"∀ (R w : ℝ), 0<R → w ≠ 0 → (∀ z i, ({I}.rotationVelocity w i).dt z=0) ∧ (∀ t, ({I}.circular R w).velocity t={D}.velocity ({I}.rotationVelocity w) (t,({I}.circular R w).position t)) ∧ ({I}.circular R w).acceleration 0 ≠ 0", f"{I}.steady_rotation"),
    "coupled_modes": (f"∀ k c : ℝ, {I}.stiffnessPair k c*ᵥ(![1,1]:{N}.Vec 2)=(fun i => k) ∧ {I}.stiffnessPair k c*ᵥ(![1,-1]:{N}.Vec 2)=(fun i => (k+2*c)*(![1,-1]:{N}.Vec 2) i)", f"{I}.pair_modes"),
    "coupled_dynamics": (f"∀ m k c w1 w2 A1 B1 A2 B2 : ℝ, m*w1^2=k → m*w2^2=k+2*c → {O}.Law ({I}.massPair m m) ({I}.stiffnessPair k c) ({I}.pairMotion w1 w2 A1 B1 A2 B2)", f"{I}.pair_dynamics"),
    "symmetric_top": (f"∀ a c rate amplitude axial : ℝ, a*rate=(c-a)*axial → {R}.EulerLaw (Matrix.diagonal ![a,a,c]) ({I}.symmetricSpin a c rate amplitude axial) (fun _ => 0)", f"{I}.symmetric_top"),
    "circular_radius": (f"∀ R w t : ℝ, {F}.squared (({I}.circular R w).position t)=R^2", f"{I}.circular_radius"),
    "circular_kepler": (f"∀ R w mu : ℝ, 0<R → mu=R^3*w^2 → {K}.KeplerOn mu ({I}.circular R w) Set.univ", f"{I}.circular_kepler"),
    "circular_return": (f"∀ R w : ℝ, w ≠ 0 → ∀ t : ℝ, ({I}.circular R w).position (t+2*Real.pi/w)=({I}.circular R w).position t ∧ ({I}.circular R w).velocity (t+2*Real.pi/w)=({I}.circular R w).velocity t", f"{I}.circular_return"),
    "circular_third_law": (f"∀ R w mu : ℝ, 0<R → 0<w → mu=R^3*w^2 → 0<2*Real.pi/w ∧ mu*(2*Real.pi/w)^2=4*Real.pi^2*R^3", f"{I}.circular_third_law"),
    "nonlinear_canonical_kick": (f"∀ a : ℝ, {C}.IsCanonical (fun z : {C}.Phase 1 => (z.1,fun i => z.2 i+a*(z.1 0)^2))", f"{I}.nonlinear_canonical_kick"),
    "natural_euler_lagrange": (f"∀ (m k : ℝ) (q : {N}.Motion 1) (D : Set ℝ), {L}.EulerLagrangeOn ({I}.naturalJet1 m k) q D ↔ ∀ t ∈ D, m*q.acceleration t 0= -k*q.position t 0", f"{I}.natural_el"),
    "natural_time_symmetry": (f"∀ (m k : ℝ) (q : {N}.Motion 1) (D : Set ℝ), {L}.InfinitesimalSymmetryOn ({I}.naturalJet1 m k) q (fun _ => 0) (fun _ => 0) (fun _ => 1) (fun _ => 0) (fun _ => 0) D", f"{I}.natural_noether_time"),
    "free_hamilton_jacobi": (f"∀ m P : ℝ, {J}.HJ ({I}.freeHamiltonian m) ({I}.freePrincipal m P)", f"{I}.free_hj"),
    "planar_shear": (f"∀ rho pressure viscosity rate : ℝ, {D}.NavierStokes ({I}.affineField rho 0 (0:{N}.Vec 2)) ({I}.shearVelocity rate) ({I}.affineField pressure 0 (0:{N}.Vec 2)) viscosity (fun _ => 0) Set.univ", f"{I}.planar_shear"),
    "shear_gradient": (f"∀ (rate : ℝ) (z : {D}.SpaceTime 2), {D}.gradient ({I}.shearVelocity rate).field z=!![0,rate;0,0]", f"{I}.shear_gradient"),
    "shear_kinematics": (f"∀ (rate : ℝ) (z : {D}.SpaceTime 2), {D}.strain ({D}.gradient ({I}.shearVelocity rate).field z)=!![0,rate/2;rate/2,0] ∧ {D}.spin ({D}.gradient ({I}.shearVelocity rate).field z)=!![0,rate/2;-rate/2,0]", f"{I}.shear_kinematics"),
}

CATALOGS = {
    "mechanics.coordinates": (COORDINATES, ("nonlinear_coordinate_map", "jacobian", "hessian", "cotangent_momentum", "kinetic_metric", "finite_spatial_variation", "rotation_group"), ("euler_lagrange_on", "natural_newton_equation", "finite_potential_symmetry")),
    "mechanics.nonholonomic": (NONHOLONOMIC, ("affine_velocity_constraint", "virtual_displacement", "ideal_reaction", "constraint_power", "noninvolutive_distribution"), ("lagrange_dalembert", "acceleration_compatibility")),
    "mechanics.lagrangian": (LAGRANGIAN, ("time_dependent_jet", "nonlinear_holonomic_constraint", "noether_charge", "finite_variation", "gauge_density"), ("euler_lagrange_on", "infinitesimal_symmetry", "finite_quasi_invariance")),
    "mechanics.coupled_oscillations": (OSCILLATIONS, ("mass_matrix", "stiffness_matrix", "normal_mode", "superposition"), ("linear_coupled_motion",)),
    "mechanics.rigid_dynamics": (RIGID, ("differentiable_spin", "body_frame_momentum", "principal_axis_equations", "proper_principal_frame", "rotated_spin"), ("euler_body_dynamics", "base_angular_balance", "proper_rotation_covariance")),
    "mechanics.canonical": (CANONICAL, ("canonical_observable", "poisson_bracket", "symplectic_form", "linear_symplectic_map", "nonlinear_canonical_map", "transformed_hamiltonian"), ("hamilton_on", "canonical_covariance")),
    "mechanics.continuum": (CONTINUUM, ("spacetime_field", "material_derivative", "mass_flux", "linear_strain", "isotropic_elastic_stress"), ("continuity", "euler_momentum", "incompressible_navier_stokes")),
    "mechanics.variational_general": (VARIATIONAL, ("general_action", "dominated_variation", "fixed_endpoint"), ("euler_lagrange_on",)),
    "mechanics.kepler": (ORBITS, ("euclidean_radius", "collision_free_domain", "runge_lenz_vector", "conic_identity"), ("inverse_square_acceleration",)),
    "mechanics.hamilton_jacobi": (HAMILTON_JACOBI, ("principal_function", "actual_hessian", "characteristic_graph"), ("hamilton_jacobi_pde", "position_characteristic")),
    "mechanics.nonlinear": (NONLINEAR, ("duffing_potential", "dissipation", "truncation_residual", "state_tube", "logistic_map"), ("duffing_second_law", "lipschitz_vector_field",)),
    "mechanics.textbook_instances": (INSTANCES, ("coupled_pair", "free_symmetric_top", "circular_kepler_orbit", "free_principal_function"), ("model_frequency_relations",)),
}

from .mechanics_advanced_catalog import CATALOGS as ADVANCED_CATALOGS
CATALOGS.update(ADVANCED_CATALOGS)

from .mechanics_dynamics_catalog import CATALOGS as DYNAMICS_CATALOGS
CATALOGS.update(DYNAMICS_CATALOGS)

from .mechanics_completion_catalog import CATALOGS as COMPLETION_CATALOGS
CATALOGS.update(COMPLETION_CATALOGS)

from .mechanics_composition_catalog import CATALOGS as COMPOSITION_CATALOGS
CATALOGS.update(COMPOSITION_CATALOGS)

from .mechanics_transport_catalog import CATALOGS as TRANSPORT_CATALOGS
CATALOGS.update(TRANSPORT_CATALOGS)

from .mechanics_analysis_catalog import CATALOGS as ANALYSIS_CATALOGS
CATALOGS.update(ANALYSIS_CATALOGS)
