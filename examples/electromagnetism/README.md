# Electrodynamics foundations

Use PhysHorizon 0.24.0 and its pinned Lean project; clone the repository for these bundle files. The five bundles
are data-only requests for installed, fully quantified propositions. Parameters
and necessary premises stay in their types; no tolerance is built into a law.

```sh
python3 examples/electromagnetism/build_bundle.py
physhorizon run examples/electromagnetism/maxwell.bundle.json --output maxwell.assessment.json
physhorizon replay examples/electromagnetism/maxwell.bundle.json maxwell.assessment.json
python3 examples/tutorials/electromagnetism.py
python3 tools/experiment_electromagnetism.py
```

- `maxwell`: genuine differential identities, charge continuity, Poynting balance
  and actual nonempty field solutions.
- `potentials`: homogeneous equations, gauge invariance and the Poisson relation.
- `horizon_links`: static-law refinements and controlled induction observations.
- `charged_particle`: shared mechanics builder, Lorentz work and force-error propagation.
- `examples`: nonzero plane waves, interface jumps, Newton motion and magnetic energy.

The [paired English/Chinese tutorial](../../site_docs/tutorials/electromagnetism.md)
explains the objects and checks exact electric-field and force errors. The
[experiment runner](../../tools/experiment_electromagnetism.py) also rejects
incorrect candidates. A rejected proof is not itself a mathematical refutation;
the nonzero-induction counterexample has a separate checked inequality proof.

Boundary jumps are specified on explicit one-sided traces. Their distributional
derivation and general boundary PDE solvers are outside this package. Fixed-gauge
induction observation bounds do not certify a full electrostatic solution.
