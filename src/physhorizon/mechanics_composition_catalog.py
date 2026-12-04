"""Frozen full theorem types for reusable mechanics composition links.

These are existing Lean proofs exposed through the same resource protocol;
search does not discharge their premises.
"""

CATALOGS = {
    "mechanics.composition": ({
        'observe_lift': ('∀ {n : ℕ} (f : PhysHorizon.Frames.Frame n) (q : PhysHorizon.Newton.Motion n), f.observe (f.lift q) = q', '@PhysHorizon.MechanicalModels.observe_lift'),
        'frame_law_iff': ('∀ {n : ℕ} (p : PhysHorizon.MechanicalModels.Particle n) (f : PhysHorizon.Frames.Frame n)\n  (q : PhysHorizon.Newton.Motion n), (p.inFrame f).law q ↔ p.law (f.lift q)', '@PhysHorizon.MechanicalModels.frame_law_iff'),
        'constraint_frame_iff': ('∀ {n r : ℕ} (C : PhysHorizon.Nonholonomic.Constraint n r) (f : PhysHorizon.Frames.Frame n)\n  (q : PhysHorizon.Newton.Motion n) (D : Set ℝ),\n  (PhysHorizon.MechanicalModels.constraintInFrame C f).Admissible q D ↔ C.Admissible (f.lift q) D', '@PhysHorizon.MechanicalModels.constraint_frame_iff'),
        'reaction_frame': ('∀ {n r : ℕ} (C : PhysHorizon.Nonholonomic.Constraint n r) (f : PhysHorizon.Frames.Frame n) (t : ℝ)\n  (x : PhysHorizon.Newton.Vec n) (lambda : PhysHorizon.Newton.Vec r),\n  (PhysHorizon.MechanicalModels.constraintInFrame C f).reaction t x lambda =\n    (Matrix.transpose (f.basis t)).mulVec (C.reaction t (f.toBase t x) lambda)', '@PhysHorizon.MechanicalModels.reaction_frame'),
        'constrained_frame_law_iff': ('∀ {n r : ℕ} (p : PhysHorizon.MechanicalModels.Particle n) (C : PhysHorizon.Nonholonomic.Constraint n r)\n  (f : PhysHorizon.Frames.Frame n) (s : PhysHorizon.MechanicalModels.ConstrainedMotion n r),\n  PhysHorizon.MechanicalModels.constrainedLaw (p.inFrame f) (PhysHorizon.MechanicalModels.constraintInFrame C f) s ↔\n    PhysHorizon.MechanicalModels.constrainedLaw p C (f.lift s.1, s.2)', '@PhysHorizon.MechanicalModels.constrained_frame_law_iff'),
        'affine_multiplier_unique': ('∀ {n r : ℕ} (m : ℝ) (hm : 0 < m) (A : Matrix (Fin r) (Fin n) ℝ) (G : Matrix (Fin r) (Fin r) ℝ),\n  G * (A * A.transpose) = 1 →\n    ∀ (b : PhysHorizon.Newton.Vec r) (F : PhysHorizon.Newton.Vec n)\n      (s : PhysHorizon.MechanicalModels.ConstrainedMotion n r),\n      PhysHorizon.MechanicalModels.constrainedLaw\n          { mass := m, mass_positive := hm, domain := Set.univ, force := fun x x_1 => F }\n          (PhysHorizon.MechanicalModels.affineConstraint A b) s →\n        ∀ (t : ℝ), s.2 t = PhysHorizon.MechanicalModels.affineReaction A G F', '@PhysHorizon.MechanicalModels.affine_multiplier_unique'),
        'affine_position': ('∀ {n r : ℕ} (A : Matrix (Fin r) (Fin n) ℝ) (b : PhysHorizon.Newton.Vec r) (q : PhysHorizon.Newton.Motion n),\n  (PhysHorizon.MechanicalModels.affineConstraint A b).Admissible q Set.univ →\n    ∀ (T t : ℝ), t ∈ Set.Icc 0 T → A.mulVec (q.position t) = A.mulVec (q.position 0) + t • b', '@PhysHorizon.MechanicalModels.affine_position'),
        'rigid_balance': ('∀ {k : ℕ} (p : PhysHorizon.MechanicalModels.Rigid k) (s : PhysHorizon.MechanicalModels.RigidMotion),\n  p.law s ↔ p.baseBalanceLaw s', '@PhysHorizon.MechanicalModels.Rigid.balance_iff'),
    }, ("composable_model", "observer", "constraint", "rigid_model"),
        ("force_transport", "reaction_balance", "rigid_euler")),
}
