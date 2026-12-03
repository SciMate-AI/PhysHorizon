# Governance

PhysHorizon is an open scientific infrastructure project in the scimate-ai
namespace. Its purpose is to make physical modeling, derivations, and Horizon
relationships explicit and checkable. It is not an agent product.

## Decisions and review

Maintainers steward releases, interface compatibility, and the trusted computing
boundary. They review contributions for physical meaning as well as formal
correctness. A theorem about a different statement cannot substitute for the
requested physical claim.

Small additions use focused pull requests. Changes to common IR, evidence
semantics, trust rules, or public compatibility require a written proposal with
migration impact and an executable example. Maintainers seek agreement in the
public discussion and record the resulting decision. No claim of an existing
elected committee or domain-maintainer roster is made at this stage.

## Growing domain ownership

Contributors can start with documentation or small theorem packages. Sustained
contributions and constructive reviews can lead to responsibility for a domain
or adapter. New maintainers are nominated in a public issue and added by the
current maintainers after review. Domain ownership does not waive common proof,
compatibility, or contribution requirements.

External packages remain possible: resource IDs, pinned package metadata,
explicit registration, and checker contracts support independent work without
requiring every domain to be merged into one repository.

## Credit and research

Code credit follows contribution history and acknowledgments. Research-paper
authorship is discussed based on actual scholarly contributions and the target
venue's criteria; it is neither automatically granted nor excluded by a code
contribution. Formalizing a published theorem does not claim discovery of the
underlying physics. Project citation metadata must not invent a paper or DOI.

## Releases

The project is pre-1.0. Breaking changes require release notes and explicit
schema/dialect version handling. Maintainers publish reviewed artifacts through
the release workflow. Credentials are never placed in source or example bundles.
