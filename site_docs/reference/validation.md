# Release validation

This records the local validation of version 0.19.0 on December 3, 2026.
These checks preceded the public source push to SciMate-AI/PhysHorizon.
Package-index publication is a separate release step. A configured workflow
is not a completed remote CI run; the results below describe local execution.

## Installation checks

| Path | Actual result | Scope |
| --- | --- | --- |
| Wheel and source distribution | Passed build, metadata, license, and source-content checks | Private books and build caches excluded |
| Source distribution rebuild | Built a wheel independently from the archive | Original verification sources and locks included |
| Fresh virtual environment | Installed the wheel outside the checkout | Discovered 625 resources and 45 Lean source modules |
| Wheel without Lean | Structure checks passed, formal checks stayed pending | No implicit setup or missing-value substitution |
| Wheel-owned verification project | Built and checked a theorem, then replayed it | Writable cache; reused pinned dependency checkouts |
| Explicit setup command | Download/cache/build path completed | Existing locked toolchain and checkouts; not a fresh-machine test |
| Independent community distribution | Installed and checked the impulse theorem, then replayed it | Explicit registration outside the built-in catalogue |

The local platform was macOS on Apple Silicon with Python 3.9.6 and the pinned
Lean 4.36.0 environment. Linux and additional Python versions are configured
in CI; they are not reported here as locally tested.

## Formal and documentation checks

- All 45 declaration modules were independently rechecked with leanchecker.
- Four public tutorial blocks ran outside the checkout working directory with
  the actual formal backend.
- The English documentation site built successfully in strict mode.
- With the backend deliberately unavailable, the ordinary suite ran 136 tests
  successfully with 14 expected backend-related skips.

The required-backend full regression passed all **229 tests**, with no skips,
in 1977.224 seconds. All eight historical experiment matrices were actually
rerun: 134 experiments, 157 rejection checks, and 18 additional concrete Lean
kernel instances. The reuse audit re-exported all 406 complete theorem types.
The contest example's two main certificates, independent refutation, six
rejection cases, and fresh-backend replay were regenerated and archived.

The final design check passed for 75 rebuildable bundles and 429 local links,
including exact runtime, source, and evidence bindings. All four tutorial blocks
also passed with the backend deliberately unavailable; actual-backend runs
assert their advertised proof, replay, and missing-premise outcomes.

The inspected wheel is 325,903 bytes; the source distribution is 318,596 bytes.
Artifact checks compare packaged Python, Lean, lock, and schema bytes against
the current source tree. Counts describe executed checks; hashes, resource
metadata, and ordinary software tests are not mathematical proofs.

## Public source and hosted documentation

The source was pushed to the public SciMate-AI/PhysHorizon main branch.
[GitHub CI](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47001982214)
passed on Ubuntu 22.04 with Python 3.9, 3.12, and 3.13; its documentation job
also passed. These jobs check Python behavior, examples, packaging, and
installation without a provisioned Lean backend. They do not replace the
required-backend local formal regression recorded above.

[The documentation deployment](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47001682939)
completed successfully. The hosted site and public source metadata were
independently fetched over HTTPS with status 200.

## PyPI 0.19.0

[PhysHorizon 0.19.0](https://pypi.org/project/physhorizon/0.19.0/) was published
from source commit `bc450ffd4ad4354aeecd58c41be726866e9a440f`, tagged `v0.19.0`.
The release wheel is 325,920 bytes and the source archive is 318,613 bytes;
the earlier sizes above refer to the initial prepublication build. Updated
README metadata accounts for the difference; Python and Lean sources are
unchanged. The [release manifest](../assets/releases/0.19.0.json) records both
published SHA-256 digests and the verification scope.

PyPI returned both uploaded files with digests matching the checked local
artifacts. A fresh virtual environment installed `physhorizon==0.19.0` directly
from `https://pypi.org/simple/` with cache disabled and no checkout import path.
The installed package discovered 625 resources and 45 Lean source modules;
independent checks retained their results without a checker. An actual theorem
and its replay passed against an explicitly selected existing pinned local
Lean project. This was not a fresh-machine toolchain installation.

Linux Python 3.9/3.12/3.13 CI and English Pages deployment also passed for the
release source commit. Publication used the existing OS-keyring credential;
no credential was committed or included in either distribution.

See the [release process](releases.md) for publication steps and
[evidence and trust](evidence.md) for certificate semantics.

## Bilingual documentation

The site has 19 English/Chinese page pairs, with English at the original URLs
and Simplified Chinese under `/zh/`. The source repository has paired READMEs
and contribution guides. Generated-page checks verify the canonical
`SciMate-AI/PhysHorizon` label, page-specific language links, translated
navigation, local links, bilingual search content and Chinese segmentation.
Translation coverage and identical fenced code are checked before deployment.

Use `python tools/check_translations.py` after `mkdocs build --strict` to check
these properties. `python tools/check_tutorials.py --require-lean` executes
all twelve English/Chinese tutorial blocks with actual-backend assertions.
This documentation update does not change the runtime, formal source,
0.19.0 release artifacts or release tag.

## Worked physics examples and project brief

The particle/center-of-mass and free-fall examples have versioned runnable
sources. The tutorial checker compares their code with those files, executes
them outside the checkout working directory, and checks actual guarantees,
replay, and the guarantee-pass / strict-budget-fail distinction. Code-design
excerpts are compared with the actual Lean declarations.

The [nine-page Chinese brief](../assets/PhysHorizon-zh.pdf) has editable Tectonic
sources in the repository. Its builder runs the examples, generates numeric
tables and snippets, cross-checks arithmetic, and checks nine pages, embedded
fonts, text bounds and overflow. Generator checks reject both a fabricated
numeric result, an incorrect center acceleration, and a manually changed table cell. A layout-only archived-data
rebuild is explicitly distinguished from new formal verification.

The second edition adds two states with the same retained mass/center/velocity
but different acceleration. The builder checks both projections, five existing
universal propositions (including an all-time stationary witness that violates
the uncorrected center law), and actual replay. Printed tables are independently
cross-checked against exact mass-weighted sums. No runtime or formal source changed.
