# Changelog

## 0.22.0 — unreleased

- Adopt the principle: keep core definitions small; grow models and theorems
  through composition.
- Connect observers, ideal constraints and rigid dynamics to the generic
  Model/Context/Refinement interfaces, including force/reaction transport,
  d'Alembert correspondence and rigid momentum/center links.
- Add immutable Observer, AffineConstraint, RigidModel and ComposedModel Python
  definitions. Preserve sourced facts and unknowns; candidates remain separate.
- Reuse the mechanics adapter/checker for finite affine constraints,
  Cartesian/axial observers and steady axial rigid candidates. Check existence,
  reactions, energy balance, pose/spin compatibility and composed refinements.
- Expose eight full link propositions through the installed theorem protocol;
  add bilingual examples and actual rejection/replay experiments.
- Public PyPI remains 0.19.0; this development package is not published.

## 0.21.0 — unreleased

- Extract shared Cartesian kinematics while retaining the original Newton API.
- Add law-based particle and finite-system builders for generic Model semantics;
  prove Newton/Lagrange/Hamilton representation bridges and a center-of-mass
  refinement with explicit force closure.
- Add pinned Newtonian profiles, sourced scene bindings and partial model
  definitions. Concrete requests create separate candidates and actual Lean
  checks; unknown quantities and laws remain unresolved.
- Reuse the same adapter for constant forces, positive isotropic springs with
  exact square-root frequencies, and finite constant-force particle systems.
- Preserve legacy exchange formats and caller-owned tolerances; add paired
  tutorials, generated-input invariants, proof rejection and replay checks.
- The development package is not yet published to PyPI.

## 0.20.0 — unreleased

- Add 72 complete quantified mechanics propositions in eight installed catalogs:
  Hamilton flows, ZXZ Euler angles, the symmetric heavy top, integral continuum
  balance and standing waves, dynamic moment closure, perturbations, resonance,
  and pitchfork bifurcation.
- Derive symplecticity from actual Hamilton equations and derivative witnesses;
  derive microscopic-to-macroscopic trajectory error bounds and an exact extended
  closure with the hidden variable retained.
- Extend resource discovery and theorem request builders to 594 templates;
  add actual proof, counterexample, missing-premise, and replay checks.
- Add another 116 full propositions in 16 catalogs: actual manifold/Hamilton local
  solutions, rank domains, implicit generating functions, differential forms,
  nonlinear rigid-body escape and stability, orbital periods and parabolic/
  hyperbolic trajectories, regular heavy-top quadrature, conditional Floquet
  factorization, control-volume flux, elastic boundaries, and exact memory links.
- Existing JSON dialects and caller-owned tolerance semantics are unchanged.
  The public PyPI 0.19.0 artifacts and tag are unchanged.

## 0.19.0 — 2026-12-03

### Distribution and installation

- Source-only Lean project and lock files, plus schemas, are included in wheels.
- Explicit setup-lean provisioning supports both checkouts and writable user-cache
  projects after pip installation; evaluation never downloads or builds.
- Doctor reports package, source, project selection, and formal-backend readiness.
- Release checks inspect wheel/source contents, license metadata, and exclusions;
  a fresh-environment smoke test runs outside the source checkout.

### Community and documentation

- English README, installation guide, tutorials, API/trust reference, and MkDocs site.
- Apache-2.0 license, notices, citation metadata, governance, contribution guides,
  issue forms, pull-request template, and a complete external theorem example.
- Python/package/docs CI, actual-Lean CI, GitHub Pages deployment configuration,
  and explicitly selected TestPyPI/PyPI release workflows.

### Compatibility and status

- Python package version is 0.19.0. Existing IR envelopes and dialects are unchanged.
- Runtime changes invalidate old assessments; actual experiments are rerun.
- First PyPI release, with public source at SciMate-AI/PhysHorizon and hosted
  English tutorials at scimate-ai.github.io/PhysHorizon.
