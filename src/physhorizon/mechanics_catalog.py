"""Independent textbook catalogues; existing installed signatures stay fixed."""

N="PhysHorizon.Newton"
F="PhysHorizon.Frames"
B="PhysHorizon.Bodies"
A="PhysHorizon.Analytical"

FRAMES={
    "local_inertia_position":(f"∀ (n : ℕ) (m : ℝ), 0<m → ∀ (q : {N}.Motion n) (force : ℝ → {N}.Vec n) (a b : ℝ), {F}.intervalLaw m q force (Set.Icc a b) → (∀ t ∈ Set.Icc a b, ∀ i, force t i=0) → ∀ t ∈ Set.Icc a b, q.velocity t=q.velocity a ∧ q.position t=(fun i => q.position a i+q.velocity a i*(t-a))",f"fun _ => {F}.local_first_law"),
    "frame_inverse":(f"∀ (n : ℕ) (f : {F}.Frame n) (t : ℝ) (x : {N}.Vec n), f.fromBase t (f.toBase t x)=x ∧ f.toBase t (f.fromBase t x)=x",f"fun n f t x => ⟨f.from_to t x,f.to_from t x⟩"),
    "frame_metric":(f"∀ (n : ℕ) (f : {F}.Frame n) (t : ℝ) (x y : {N}.Vec n), {F}.squared (f.toBase t x-f.toBase t y)={F}.squared (x-y)",f"fun _ => {F}.Frame.distance_preserved"),
    "frame_cocycle":(f"∀ (n : ℕ) (f g h : {F}.Frame n) (t : ℝ) (x : {N}.Vec n), {F}.transition g h t ({F}.transition f g t x)={F}.transition f h t x",f"fun _ => {F}.transition_cocycle"),
    "inertial_sufficiency":(f"∀ (n : ℕ) (f : {F}.Frame n) (D : Set ℝ), (∀ t ∈ D, f.origin.acceleration t=0 ∧ f.rate t=0 ∧ f.second t=0) → f.IsInertialOn D",f"fun _ => {F}.Frame.inertial_of_rates"),
    "noninertial_witness":(f"∀ (n : ℕ) (f : {F}.Frame n) (D : Set ℝ), f.IsNoninertialOn D → ¬f.IsInertialOn D",f"fun _ => {F}.Frame.noninertial_not_inertial"),
    "second_law_transport":(f"∀ (n : ℕ) (f : {F}.Frame n) (m : ℝ) (q : {N}.Motion n) (force : ℝ → {N}.Vec n) (D : Set ℝ), {F}.intervalLaw m (f.lift q) force D → {F}.intervalLaw m q (f.transportForce m q force) D",f"fun _ => {F}.Frame.second_law_transport"),
    "angular_velocity_skew":(f"∀ (n : ℕ) (f : {F}.Frame n) (t : ℝ), ({F}.omegaMatrix f t).transpose= -{F}.omegaMatrix f t",f"fun _ => {F}.Frame.omega_skew"),
    "galilei_inverse":(f"∀ (n : ℕ) (g : {F}.Galilei n) (e : {F}.Event n), g.unmap (g.map e)=e ∧ g.map (g.unmap e)=e",f"fun n g e => ⟨g.unmap_map e,g.map_unmap e⟩"),
    "galilei_time_metric":(f"∀ (n : ℕ) (g : {F}.Galilei n), (∀ (e f : {F}.Event n), (g.map e).1-(g.map f).1=e.1-f.1) ∧ (∀ (t : ℝ) (x y : {N}.Vec n), {F}.squared ((g.map (t,x)).2-(g.map (t,y)).2)={F}.squared (x-y))",f"fun n g => ⟨g.time_interval,g.simultaneous_distance⟩"),
}

BODIES={
    "scenario_projection":(f"∀ (n k : ℕ) (b : {B}.RigidBody n (Fin k)) (d : {B}.MassDistribution n k) (scene : {B}.Scene) (original : {B}.Entity), {B}.Represents scene original b.entity → {B}.Represents scene original (b.asPoint d).entity",f"fun _ _ => {B}.RigidBody.represents_projection"),
    "no_interaction_zero":(f"∀ (n k : ℕ) (s : {B}.System) (fs : Fin k → {B}.Interaction n), {B}.NoExternalInteraction s fs → ∀ t, {B}.netExternal s fs t=0",f"fun _ _ => {B}.no_interaction_zero"),
    "rigid_distance":(f"∀ (n : ℕ) (Material : Type) (b : {B}.RigidBody n Material) (t : ℝ) (p q : Material), {F}.squared (b.position t p-b.position t q)={F}.squared (b.reference p-b.reference q)",f"fun _ _ => {B}.RigidBody.rigidity"),
    "center_affine":(f"∀ (n k : ℕ) (d : {B}.MassDistribution n k) (x : Fin k → {N}.Vec n) (o : {N}.Vec n) (Q : {F}.Mat n), d.center (fun j => o+Q*ᵥx j)=o+Q*ᵥd.center x",f"fun _ _ => {B}.MassDistribution.center_affine"),
    "center_second_law":(f"∀ (n k : ℕ) (d : {B}.MassDistribution n k) (q : Fin k → {N}.Motion n) (force : Fin k → ℝ → {N}.Vec n), (∀ j, {N}.SecondLaw (d.mass j) (q j) (force j)) → {N}.SecondLaw d.total (d.motion q) (fun t i => ∑ j, force j t i)",f"fun _ _ => {B}.MassDistribution.center_law"),
    "internal_force_cancel":(f"∀ (n k : ℕ) (d : {B}.MassDistribution n k) (q : Fin k → {N}.Motion n) (external : Fin k → ℝ → {N}.Vec n) (internal : Fin k → Fin k → ℝ → {N}.Vec n), (∀ j l t i, internal j l t i= -internal l j t i) → (∀ j, {N}.SecondLaw (d.mass j) (q j) (fun t i => external j t i+∑ l, internal j l t i)) → {N}.SecondLaw d.total (d.motion q) (fun t i => ∑ j, external j t i)",f"fun _ _ => {B}.MassDistribution.internal_cancel"),
    "rigid_point_projection":(f"∀ (n k : ℕ) (b : {B}.RigidBody n (Fin k)) (d : {B}.MassDistribution n k), (b.asPoint d).entity=b.entity ∧ (b.asPoint d).frame=b.frame ∧ (b.asPoint d).mass=∑ j, d.mass j ∧ ∀ t, (b.asPoint d).motion.position t=d.center (b.position t)",f"fun _ _ => {B}.RigidBody.point_projection"),
    "centered_rigid_motion":(f"∀ (n k : ℕ) (b : {B}.RigidBody n (Fin k)) (d : {B}.MassDistribution n k), d.center b.reference=0 → (b.asPoint d).motion=b.frame.observe b.pose.origin",f"fun _ _ => {B}.RigidBody.centered_motion"),
    "inertia_symmetry":(f"∀ (k : ℕ) (d : {B}.MassDistribution 3 k) (r : Fin k → {N}.Vec 3), ({B}.inertia d r).transpose={B}.inertia d r",f"fun _ => {B}.inertia_symmetric"),
    "inertia_action":(f"∀ (k : ℕ) (d : {B}.MassDistribution 3 k) (r : Fin k → {N}.Vec 3) (omega : {N}.Vec 3), {B}.inertia d r*ᵥomega=(fun i => ∑ p, d.mass p*({F}.squared (r p)*omega i-(r p ⬝ᵥ omega)*r p i))",f"fun _ => {B}.inertia_action"),
    "rotational_energy":(f"∀ (k : ℕ) (d : {B}.MassDistribution 3 k) (r : Fin k → {N}.Vec 3) (omega : {N}.Vec 3), {B}.rotationalEnergy d r omega=∑ p, d.mass p/2*{F}.squared ({B}.cross omega (r p))",f"fun _ => {B}.rotational_energy"),
    "rotational_energy_nonnegative":(f"∀ (k : ℕ) (d : {B}.MassDistribution 3 k) (r : Fin k → {N}.Vec 3) (omega : {N}.Vec 3), 0≤{B}.rotationalEnergy d r omega",f"fun _ => {B}.rotational_energy_nonnegative"),
    "rotational_angular_momentum":(f"∀ (k : ℕ) (d : {B}.MassDistribution 3 k) (r : Fin k → {N}.Vec 3) (omega : {N}.Vec 3), (fun i => ∑ p, d.mass p*{B}.cross (r p) ({B}.cross omega (r p)) i)={B}.inertia d r*ᵥomega",f"fun _ => {B}.rotational_angular_momentum"),
}

ANALYTICAL={
    "hamilton_position_partial":(f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n), {A}.PotentialGradient U g → ∀ (x p : {N}.Vec n) (i : Fin n), HasDerivAt (fun z => {A}.naturalH m U (Function.update x i z) p) (g x i) (x i)",f"fun _ => {A}.hamiltonian_position_partial"),
    "hamilton_momentum_partial":(f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (x p : {N}.Vec n) (i : Fin n), HasDerivAt (fun z => {A}.naturalH m U x (Function.update p i z)) (p i/m) (p i)",f"fun _ => {A}.hamiltonian_momentum_partial"),
    "velocity_partial":(f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (x v : {N}.Vec n) (i : Fin n), HasDerivAt (fun z => {A}.naturalL m U x (Function.update v i z)) (m*v i) (v i)",f"fun _ => {A}.lagrangian_velocity_partial"),
    "position_partial":(f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n), {A}.PotentialGradient U g → ∀ (x v : {N}.Vec n) (i : Fin n), HasDerivAt (fun z => {A}.naturalL m U (Function.update x i z) v) (-g x i) (x i)",f"fun _ => {A}.lagrangian_position_partial"),
    "newton_euler_lagrange":(f"∀ (n : ℕ) (m : ℝ) (g : {N}.Vec n → {N}.Vec n) (q : {N}.Motion n), {N}.SecondLaw m q (fun t => -g (q.position t)) ↔ {A}.EulerLagrange m g q",f"fun _ => {A}.newton_euler_lagrange"),
    "newton_hamilton":(f"∀ (n : ℕ) (m : ℝ), m ≠ 0 → ∀ (g : {N}.Vec n → {N}.Vec n) (q : {N}.Motion n), {N}.SecondLaw m q (fun t => -g (q.position t)) ↔ {A}.Hamilton m g q",f"fun _ => {A}.newton_hamilton"),
    "legendre_energy":(f"∀ (n : ℕ) (m : ℝ), m ≠ 0 → ∀ (U : {N}.Vec n → ℝ) (x v : {N}.Vec n), (∑ i, (m*v i)*v i)-{A}.naturalL m U x v={A}.naturalH m U x (fun i => m*v i)",f"fun _ => {A}.legendre_energy"),
    "potential_chain":(f"∀ (n : ℕ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n), {A}.PotentialGradient U g → ∀ (q : {N}.Motion n) (t : ℝ), HasDerivAt (fun s => U (q.position s)) (∑ i, g (q.position t) i*q.velocity t i) t",f"fun _ => {A}.potential_chain"),
    "conservative_energy":(f"∀ (n : ℕ) (m : ℝ) (U : {N}.Vec n → ℝ) (g : {N}.Vec n → {N}.Vec n), {A}.PotentialGradient U g → ∀ q : {N}.Motion n, {N}.SecondLaw m q (fun t => -g (q.position t)) → ∀ T, ∀ t ∈ Set.Icc (0 : ℝ) T, {N}.kinetic m q t+U (q.position t)={N}.kinetic m q 0+U (q.position 0)",f"fun _ => {A}.conservative_energy"),
    "ideal_reaction":(f"∀ (n r : ℕ) (A : Matrix (Fin r) (Fin n) ℝ) (p : {N}.Vec r) (δ : {N}.Vec n), {A}.Tangent A δ → {A}.Reaction A p ⬝ᵥ δ=0",f"fun _ _ => {A}.ideal_reaction"),
    "dalembert":(f"∀ (n r : ℕ) (m : ℝ) (a force : {N}.Vec n) (A : Matrix (Fin r) (Fin n) ℝ) (p : {N}.Vec r), (∀ i, m*a i=force i+{A}.Reaction A p i) → ∀ δ : {N}.Vec n, {A}.Tangent A δ → (fun i => force i-m*a i) ⬝ᵥ δ=0",f"fun _ _ => {A}.dalembert"),
    "cyclic_momentum":(f"∀ (n : ℕ) (m : ℝ) (g : {N}.Vec n → {N}.Vec n) (q : {N}.Motion n), {A}.EulerLagrange m g q → ∀ (i : Fin n) (a b : ℝ), (∀ t ∈ Set.Icc a b, g (q.position t) i=0) → ∀ t ∈ Set.Icc a b, {N}.momentum m q t i={N}.momentum m q a i",f"fun _ => {A}.cyclic_momentum"),
}

VARIATIONAL={
    "action_expansion":(f"∀ (m k : ℝ) (x v η dη : ℝ → ℝ) (a b ε : ℝ), Continuous x → Continuous v → Continuous η → Continuous dη → {A}.quadraticAction m k (fun t => x t+ε*η t) (fun t => v t+ε*dη t) a b={A}.quadraticAction m k x v a b+ε*{A}.firstVariation m k x v η dη a b+ε^2*{A}.quadraticAction m k η dη a b",f"{A}.action_expansion"),
    "action_derivative":(f"∀ (m k : ℝ) (x v η dη : ℝ → ℝ) (a b : ℝ), Continuous x → Continuous v → Continuous η → Continuous dη → HasDerivAt (fun ε => {A}.quadraticAction m k (fun t => x t+ε*η t) (fun t => v t+ε*dη t) a b) ({A}.firstVariation m k x v η dη a b) 0",f"{A}.action_derivative"),
    "hamilton_stationary":(f"∀ (m k : ℝ) (q : {N}.Motion 1) (η dη : ℝ → ℝ) (a b : ℝ), (∀ t, HasDerivAt η (dη t) t) → Continuous dη → Continuous (fun t => q.acceleration t 0) → (∀ t, m*q.acceleration t 0= -k*q.position t 0) → (η a=0 ∧ η b=0) → HasDerivAt (fun ε => {A}.quadraticAction m k (fun t => q.position t 0+ε*η t) (fun t => q.velocity t 0+ε*dη t) a b) 0 0",f"{A}.hamilton_stationary"),
}

CATALOGS={
    "mechanics.frames":(FRAMES,("twice_differentiable_frame","galilean_spacetime","inertial_property","noninertial_witness","angular_velocity"),("interval_second_law",)),
    "mechanics.bodies":(BODIES,("physical_entity","system_boundary","interaction","point_particle","rigid_body","mass_distribution","inertia_tensor"),("second_law","third_law")),
    "mechanics.analytical_nd":(ANALYTICAL,("natural_lagrangian_nd","potential_gradient","linear_constraint","virtual_displacement","cyclic_coordinate"),("second_law","euler_lagrange","hamilton_equations")),
    "mechanics.variational_quadratic":(VARIATIONAL,("action_integral","first_variation","fixed_endpoint_variation"),("quadratic_natural_equation",)),
}

from .mechanics_extended_catalog import CATALOGS as EXTENDED_CATALOGS
CATALOGS.update(EXTENDED_CATALOGS)
