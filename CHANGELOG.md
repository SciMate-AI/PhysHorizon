# Changelog

## 0.19.0 — unreleased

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
- Source publication targets the public SciMate-AI/PhysHorizon repository.
  Package-index upload remains a separate, pending release step.
