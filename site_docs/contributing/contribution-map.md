# Contribution map

Start with one small component and an executable example. Physics knowledge,
proof engineering, numerical analysis, and clear teaching all matter.

| Contribution | Minimum useful unit | Review focus |
| --- | --- | --- |
| Concept | Definition, construction conditions, one example | Identity, state space, interpretation |
| Law | Formal statement and explicit model scope | Assumptions and domain |
| Theorem | Complete statement, proof, applicability example | Actual type, kernel, axiom audit |
| Horizon link | Source/target meaning, alignment, error contract | Domain and composable evidence |
| Model builder | Exact inputs, generated Bundle, checks | No hidden assumptions or defaults |
| Solver adapter | Bound equation/BC/IC, candidate, certificate | Solver success is not proof |
| Tutorial | A small explanation whose code runs | Accuracy and newcomer usability |
| Counterexample | A precise failed premise or false conclusion | Refutation versus failed proof search |

Good first contributions include documenting an existing theorem's hypotheses,
adding a missing-premise example, improving an error message, or formalizing a
short lemma used by an existing model. Larger domains can live in external
packages using the same registration contracts.

Core work prioritizes reusable spacetime/object/model/law definitions, verified
Horizon links and evidence composition. A complete textbook or a catalogue of
special solutions is not required. General KAM, complete arbitrary-initial-data
rigid-body/conic reconstruction and general bounded-domain weak elasticity are
optional domain contributions, not current core milestones. Choose a deeper
result when a concrete model, claimed guarantee or reusable link needs it.
See the [current architectural scope](../reference/architecture.md#core-development-scope).

Current mechanics coverage is substantial but incomplete. Electrodynamics now has
smooth field, Maxwell, potential, Lorentz and Horizon-link foundations. Statistical mechanics,
relativity, global manifold dynamics, and higher-dimensional
solver certification need their own semantics and review; listing a desired
topic is not a claim that it has been implemented.
