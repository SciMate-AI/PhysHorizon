---
name: physhorizon-development
description: Develop PhysHorizon theories, Horizon links, adapters, examples, and documentation with its exact-input and checked-evidence interfaces. Use when contributing to or extending a PhysHorizon checkout.
---

# PhysHorizon development

Help a developer make a concrete, reviewable contribution to the formalization
library. This skill guides an external coding assistant; it does not add an
agent, automatic law selector, or planning loop to PhysHorizon.

## Start from the checkout

Locate the target checkout and read its `AGENTS.md`, `spec.md`, and the latest
progress in `architecture.md`. Those files describe the current interfaces;
the long-term architecture is not an implementation claim. Follow the user's
requested scope and existing authorization. Installing this skill does not
authorize publishing, credential use, or unrelated repository changes.

Choose the smallest relevant path in
[contribution-workflows.md](references/contribution-workflows.md): a theorem,
model/link, external adapter, or documentation change. Inspect the corresponding
existing example before inventing an API. Query `physhorizon resources` and
`physhorizon describe` to locate reusable resources; discovery is not evidence
that a theorem's premises apply.

## Preserve the physical meaning

- Keep sourced Scenario facts, explicit modeling assumptions, unknowns,
  proposed solutions, and proved results distinct. A proposed collision state
  or later trajectory belongs to a candidate, not the initial conditions.
- State the system, reference structure, laws, domain, retained degrees of
  freedom, and requested observation before stating a claim. An unknown law
  may remain quantified; do not silently choose it to obtain an answer.
- Use exact strings or `Fraction` for physical inputs. Never replace an
  unknown with zero or an interval with its midpoint.
- A Horizon link needs aligned entities and observations, compatible units
  and domains, and its own proved relation or error contract. Similar names
  or successful simulations do not establish a link.
- Derive guarantees first. Only the caller supplies acceptance thresholds.
  Preserve a proved link when a stricter error budget fails. Execution state
  and verdict are separate; keep independently completed checks.

## Produce evidence that checks the intended statement

Write the complete expected proposition independently of the candidate proof.
Use the existing expected-type, kernel, and transitive-axiom checks. Proving a
different proposition, adding `sorry` or a new axiom, or accepting a process exit
code is not a substitute. For a new semantic claim, include an observable
rejection case such as a missing necessary premise or an incorrect candidate.

Keep artifact references content-pinned and use immutable revision helpers.
Do not edit a certificate or refresh a historical digest to make a stale report
appear current. Re-execute the affected checks and replay against the current
inputs and checker. A hash identifies an artifact; it is not a proof.

## Finish at the right validation level

Use the commands and source map in the reference. Documentation-only work
needs strict bilingual builds, example execution, and design checks. Runtime
or formal changes need the relevant tests and actual Lean validation; ordinary
backend-free CI is not that validation. Do not call a pending or skipped check
a pass. Report the commands actually run and remaining obligations.

Update `spec.md` for changed interfaces and `architecture.md` for completed
work, validation, and limits. Keep public English/Chinese pages and their code
in sync. Stop when the authorized contribution is implemented and reviewable;
do not publish packages or add new physics merely to complete a checklist.
