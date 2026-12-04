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

The 0.19 documentation update provided 19 English/Chinese page pairs, with English at the original URLs
and Simplified Chinese under `/zh/`. The source repository has paired READMEs
and contribution guides. Generated-page checks verify the canonical
`SciMate-AI/PhysHorizon` label, page-specific language links, translated
navigation, local links, bilingual search content and Chinese segmentation.
Translation coverage and identical fenced code are checked before deployment.

Use `python tools/check_translations.py` after `mkdocs build --strict` to check
these properties. `python tools/check_tutorials.py --require-lean` executes
the twelve English/Chinese tutorial blocks from that update with actual-backend assertions.
That documentation update did not change the runtime, formal source,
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
cross-checked against exact mass-weighted sums. The brief update changed no runtime or formal source.

## Development 0.20.0: mechanics dynamics

The first dynamics stage added eight Lean modules and 72 complete propositions.
That stage contained 478 theorem templates (442 mechanics), 53 declaration modules,
and 735 discoverable resources. The public PyPI package and release tag remain
0.19.0. The mechanics library still has documented gaps; counts measure the
catalogue rather than completeness of the subject.

All 53 modules passed independent leanchecker replay. All 478 full types were
exported and checked; the new catalogues passed expected-type, kernel,
transitive-axiom and replay checks. The eight experiment matrices were actually
rerun: 142 experiments, 171 rejection checks and 33 extra concrete Lean kernel
instances. Contest certificates, refutation, rejections and fresh-backend
replay were regenerated under the same final runtime.

The bilingual site now has 20 page pairs. All fourteen tutorial blocks passed
actual-backend assertions outside the checkout working directory, including
the [dynamic Horizon example](../tutorials/dynamic-horizon.md). Strict site
build and language-switch checks passed. Local wheel and source-distribution
builds passed metadata, licence, source-content and twine checks; the wheel
includes all 53 Lean source modules and matches the checkout source bytes.
An isolated wheel installation was imported from outside the checkout, discovered
735 resources, and checked and replayed the new dynamic-link propositions using
an explicitly selected existing pinned Lean project. This was not a cold
toolchain installation. These development artifacts have not been published.

The final stable-runtime full regression passed all **229 tests, with no skips**,
in 1962.954 seconds, using
`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`.
It includes the new catalogue and concrete dynamics subtests. Design checks
passed for 83 rebuildable bundles and 496 local links. The architecture log
records implementation scope and remaining mechanics work.

## Development 0.20.0: further mechanics proofs

The next stage adds 16 modules and 116 full propositions. The checkout now
contains **594 theorem templates, including 558 mechanics templates**, 69 Lean
declaration modules and 927 discoverable resources. All 16 new catalogs passed
actual expected-type, kernel, transitive-axiom and replay checks; all 69 modules
passed independent leanchecker replay.

The added statements cover local manifold/Hamilton solutions, constraint rank
domains, implicit generating functions, differential forms, nonlinear
middle-axis escape, orbital periods and parabolic/hyperbolic trajectories,
regular heavy-top quadrature, conditional Floquet factorization, control-volume
flux, elastic boundaries, nonlinear decay and exact memory links. Independent
examples include both valid instances and rejected incorrect candidates.

All 116 new statements were proved and replayed again with fresh backends.
All 594 theorem types, premises, conclusions and axioms were actually exported
and checked. Eight experiment matrices were regenerated under the current
runtime and Lean environment: **158 experiments, 178 rejection checks and 51
extra concrete Lean instances**. The new standalone probes contribute 18 valid
instances and seven completed proof rejections. Contest certificates,
independent refutation, six rejection cases and fresh replay were regenerated.
Design checks passed for **99 rebuildable bundles and 501 local links**.

All fourteen bilingual tutorial blocks passed actual-backend assertions and
replay outside the checkout. The strict bilingual site build and language-switch
checks passed for 20 page pairs. Local wheel and source-distribution checks
passed with all 69 Lean modules; an isolated wheel installation discovered
927 resources, proved the particle-memory theorem and replayed it with a fresh
backend. These checks explicitly selected an existing pinned Lean project;
they do not claim a cold toolchain installation.

The final stable-runtime command
`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`
passed all **229 tests, with no skips**, in **2569.612 seconds**. The new
catalogs and concrete valid/invalid probes are subtests of existing methods;
the top-level method count is unchanged. This is a new run, separate from
the first dynamics stage. No new public package has been published. The
library still does not cover all mechanics topics.

## Development 0.21.0: shared mechanics models

This stage extracts common kinematics and adds law-based particle/finite-system
constructors, explicit Newtonian profiles, and separate candidate requests.
The checkout has **71 Lean declaration modules, 20 adapters/checkers and 929
discoverable resources**. The theorem catalog remains at 594 templates.

The full Lake build passed 6468 jobs, and all 71 modules passed independent
leanchecker replay. All **17 new tests** passed with a required actual Lean
backend, with no skips, in 21.593 seconds. Generated exact-input checks cover
supported dimensions and fractions, source/model consistency, immutable
profile expansion, unresolved inputs and legacy bundle compatibility.

The [shared-model experiments](https://github.com/SciMate-AI/PhysHorizon/blob/main/docs/experiments/core_models.md)
checked a 3D constant-force particle, a 2D spring with squared frequency 3/2,
and a three-particle center-of-mass refinement. All three passed proof and
replay; the finite system also passed replay using a fresh backend.
Four incorrect trajectories were completed Lean proof rejections. Further
tests rejected certification without force closure or nonempty lawful behavior.
Representation proofs preserve arbitrary modeling contexts in Lean.

All sixteen bilingual tutorial blocks passed actual-backend assertions and
replay outside the checkout; a deliberately unavailable-backend run also passed.
Strict site build and language-switch checks passed for **21 page pairs / 42 pages**.
Local wheel/source-distribution checks passed. The isolated installed wheel
discovered all 929 resources and 71 source modules, built models through the
public API, and actually proved and replayed spring and finite-system claims
using fresh backends. These checks selected the existing pinned Lean project;
they do not claim a cold toolchain installation or a new public release.

The Python compiler currently supports constant forces, positive isotropic
Hooke forces, and finite systems with constant external forces. The Lean
constructors allow general forces, domains, potentials and observations under
their explicit premises. Rigid-body/constraint adapters and other profiles
have not all been migrated to this public construction interface.

The eight historical matrices were actually regenerated under this runtime and
Lean environment: **158 experiments, 178 rejection checks and 51 extra concrete
Lean instances**. All 594 full theorem types, premises, conclusions and axioms
were exported and kernel-checked again; the resource snapshot contains 929
entries. Contest certificates, the independent refutation, six rejection cases
and fresh-backend replay were regenerated as well.

The final stable-runtime command
`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`
passed all **246 tests, with no skips**, in **2373.584 seconds**. Design checks
passed for **102 rebuildable bundles and 526 local links**, including the new
model evidence bindings. Python 3.9 syntax checks and `git diff --check` passed.
The public package remains 0.19.0; this development stage has not been pushed
or published.


## Development 0.22.0: composed mechanics

The shared model interface now accepts rigid-body, constraint and observer
components. There are **602 complete theorem templates (566 mechanics), 72 Lean
declaration modules, 20 adapters/checkers and 944 discoverable resources**.
Eight general link propositions are exposed through the existing theorem and
resource protocol. The public package remains 0.19.0.

The Lake build passed **6470 jobs**. All **72 declaration modules** passed
independent `leanchecker` replay. The twelve new tests passed with a required
actual backend, without skips, in 56.843 seconds. They cover immutable component
roundtrips, composition order, exact matrix inverse invariants, sourced quantities,
unknowns, domain/rank/unit errors, real proof rejection and evidence invalidation.

Six [composed-model experiments](https://github.com/SciMate-AI/PhysHorizon/blob/main/docs/experiments/composed_mechanics.md)
passed actual proof and replay: an accelerating-frame spring, a rotating-frame
particle, a moving affine constraint, a constraint plus rotating observer, a
rigid model with nonzero steady torque, and rigid-to-center-to-observer composition.
Ten wrong proposals were completed Lean rejections. These include omitted
inertial terms, false multipliers/inverses, incompatible position/velocity
constraints, wrong spin and missing torque. Structural pass results are retained.

The finite compiler checks candidate existence and actual refinement statements.
It proves all lawful particle trajectories agree over the requested interval;
for rigid models the observable link concerns center position and velocity,
without claiming full pose uniqueness. General smooth constraints and rigid
motions remain available in Lean; arbitrary rigid ODE solving and rigid contact
constraints are outside this Python candidate compiler.

The final stable-runtime command
`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`
passed all **258 tests, with no skips**, in **2500.696 seconds**. This includes
the twelve added composition tests and all preceding interfaces. Python 3.9
syntax checks and `git diff --check` also passed.

The historical archives have now been re-executed: **159 experiments, 178
rejection checks and 51 extra concrete Lean instances** across eight matrices.
The shared-model matrix adds three checked models and four rejected candidates;
the six-model composition matrix above is recorded separately. All **602 full
theorem types, premises, conclusions and axioms** were exported and kernel-checked
again, with a matching 944-resource snapshot. Contest certificates, the independent
refutation, six rejection cases and fresh-backend replay were regenerated.
Design checks passed for **109 rebuildable bundles and 546 local links**, including
current input, generated-source and evidence bindings.

Three additional universal checks passed for arbitrary contexts: observer-model
behavior equivalence, constrained observer-model behavior equivalence, and the
rigid-to-center-to-observer refinement with an explicit force-closure premise.
The public example's reaction, base and rotating accelerations, and reaction
power were independently checked with exact rational arithmetic.

All **18 bilingual tutorial blocks** passed actual-backend assertions outside the
checkout; deliberately missing backends retained pending checks. Strict builds
and language-switch checks passed for **22 pairs / 44 pages**. The 0.22.0 wheel
and source distribution passed metadata, licence, source-content and twine checks.
An isolated wheel installation discovered 944 resources and 72 Lean modules,
proved the spring, particle-system and observer-composition examples, and replayed
them with fresh backends. This used an explicitly selected existing pinned Lean
project; these development artifacts remain local.

## Public development source, December 4

The mechanics extension and shared model interfaces were pushed in commit
[`3dc1705`](https://github.com/SciMate-AI/PhysHorizon/commit/3dc17056e2d3413216c6920625a4407c5d523db1).
Its [Linux Python 3.9/3.12/3.13 and documentation CI](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47260859861)
passed, and the [bilingual Pages deployment](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47260859874)
succeeded. These CI jobs run without Lean; the actual formal verification is the
local 258-test and 72-module result recorded above.

Independent public HTTPS requests returned 200 for both homepages, both new
composition tutorials, and the committed architecture and specification sources.
The two source documents matched the checked files byte for byte. Version 0.22.0
source is public; its built distribution files have not been uploaded to PyPI,
where the published version remains 0.19.0.

## Development 0.23.0: mechanics flows and transport

This stage adds **22 Lean modules and 149 complete propositions**. The checkout
contains **715 mechanics templates, 751 total templates, 94 declaration modules
and 1190 discoverable resources**. The existing theorem, resource and replay
interfaces handle the additions; no agent runtime or default physical tolerance
was introduced. The public package remains 0.19.0.

The new library constructs global linear flows and nonlinear canonical
conjugate flows, combines finite collision histories, recovers Hamilton motion
from complete HJ integrals, constructs displacement from compatible strain,
and checks mass/Reynolds integrals over actual moving material images. Fluid
examples include both Couette–Poiseuille walls and exact flux, and a rotating
free surface. Each theorem retains its domain and analytic hypotheses.

The Lake build passed **6516 jobs**, and all **94 declaration modules** passed
independent `leanchecker` replay. All **149 new full propositions** passed
expected-type, kernel and transitive-axiom checks, followed by fresh-backend
replay. The concrete checks passed **21 valid propositions, eight completed
candidate-proof rejections and eight deleted-premise rejections**. A rejected
proof is not itself a proof of the proposition's negation; independent
counterexamples have their own checked statements.

The [mechanics library tutorial](../tutorials/mechanics-library.md) checks a
viscous flow, both wall values and flux **39/4**. The completed regression,
historical certificate regeneration, resource-type exports and documentation
results are recorded below. General KAM existence, bounded-domain weak
elasticity and every theorem in the reference books are not implied by these
catalogue counts.

Three new universal resources passed actual `match_theorem` application and
fresh-backend `replay_application`: collision-history conservation, complete-HJ
recovery of Hamilton motion, and Cauchy total energy. Removing the nonzero
viscosity premise retained an explicit obligation without a certificate.

With the backend deliberately unavailable, the suite ran **155 tests with 17
expected skips and no failures** in 51.638 seconds. The strict bilingual build
and language-switch checks passed for **23 pairs / 46 pages**. Local 0.23.0 wheel
and source-distribution checks passed, including all 94 Lean source modules;
an isolated wheel discovered all 1190 resources and actually proved and replayed
three shared-model examples and the new viscous-flow resource. An independent
wheel rebuild from the source archive matched all 154 verification/runtime
source files. Those wheel checks explicitly selected the existing
pinned local Lean project and do not claim a cold toolchain installation.

All **20 English/Chinese tutorial blocks** ran outside the checkout and passed
their actual-backend assertions and replay, including the new wall-flow
calculation. All 20 also ran with the backend deliberately unavailable. The
checker compares displayed code with its versioned runnable source.

The complete textbook matrix has now finished: **82 experiments, 72 concrete
Lean kernel instances and 114 rejection checks**, all with the current runtime
and formal environment. The report stores the actual checked propositions and
results in the repository.

All **751 full theorem types, premises, conclusions and transitive axioms**
have now been exported and kernel-checked, with a matching 1190-resource index.
The eight historical matrices were actually re-executed: **181 experiments,
194 rejection checks and 72 extra concrete Lean instances**. The shared-model
matrix adds three checked models and four rejections; composition adds six
checked models and ten rejections. Contest certificates, the independent
refutation, six rejection cases and fresh-backend replay were also regenerated
and archived from their actual outputs.

On the final stable sources,
`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`
passed **all 262 tests, with no skips, in 3577.089 seconds**. This run includes
the new complete propositions and fresh-backend replay, concrete accepted and
rejected candidates, deleted necessary premises and independent missing-backend
results. Design checks passed for **131 rebuildable bundles and 566 local
links**, including current input, generated-source and certificate bindings.
Python 3.9 syntax checks covered 106 files. These are local 0.23.0 development
results; this change has not been pushed or released.


## Analytic proof follow-up

The follow-up adds two Lean modules and 26 complete propositions. The current
checkout contains 777 theorem templates, including 741 mechanics templates,
96 declaration modules and 1228 discoverable resources. Hyperbolic scattering
is derived from the actual all-time Kepler orbit and its velocity limits. Korn
is proved using mixed derivatives and integration by parts, then extended to
the L² closure of actual smooth gradients. General bounded-domain weak
elasticity and nonlinear KAM remain separate unproved obligations.

All four targeted analytic tests passed without skips in 271.038 seconds:
complete expected types, actual kernel and transitive axioms, fresh-backend
replay, four concrete valid statements, four completed proof rejections, and
three deleted-premise rejections. Rejection of a candidate proof does not prove
the negation of its statement. No physical tolerance was introduced.

All 777 actual theorem types, premises, conclusions and transitive axioms were
exported and kernel-checked, with a matching 1228-resource index. The local
0.23.0 wheel/source archive passed source-content checks for all 96 Lean modules.
Outside the checkout, an isolated wheel installation discovered all resources
and proved and replayed three shared models and the viscous-flow resource. This
check explicitly selected the existing pinned Lean project. Rebuilding a wheel
from the source archive matched all 157 packaged verification/runtime files.

All 96 declaration modules passed independent leanchecker replay. All 20
English/Chinese tutorial blocks passed their actual-backend assertions and
replay outside the checkout; all 20 also ran with the backend deliberately
unavailable. The strict bilingual build and language-switch checks passed for
23 pairs / 46 pages.

With the backend deliberately unavailable, 156 tests completed in 28.438 seconds
with 18 expected skips and no failures. The textbook matrix completed 84
experiments, 76 concrete Lean statements and 118 rejection checks. Across the
eight historical matrices, actual re-execution completed 183 experiments and
198 rejections, plus those 76 concrete statements. Three shared models/four
rejections and six composed models/ten rejections are recorded separately.
Contest certificates, an independent refutation, six rejection checks and
fresh replay were also regenerated. Design checks passed for 133 rebuildable
bundles and 570 local links, including the current runtime, expected sources
and certificate bindings. All 266 methods in the current unittest discovery
set passed with the real backend required and no skips: 79 completed in the
standard discovery run, then the remaining 187 continued in five independent
processes. All five succeeded; the continuation took 1039.200 seconds. Exact
method-ID comparison confirmed complete coverage without omissions or
duplicates. This is a complete regression assembled from those runs, not a
single uninterrupted serial invocation. The final missing-backend test for
both analytic catalogs was also rerun successfully. These are development
validations, not a PyPI release.

Verified sources were pushed as commit 711f2c6060f82a4d1cad36c116376179e86b0bce.
GitHub run 47317175966 passed Python 3.9/3.12/3.13 and documentation CI; run
47317176081 successfully deployed the bilingual Pages site. Those ordinary CI
jobs do not install Lean; actual formal verification is the local evidence
described above. The public PyPI package remains 0.19.0.


## Electrodynamics and version 0.24.0

The 0.24.0 release candidate contains 805 universal theorem templates, including
741 mechanics and 28 electromagnetic statements, 98 Lean modules, 20 adapters
and checkers, and 1280 discoverable resources. Electromagnetic laws, potentials,
constitutive response and charged particles reuse the shared model interfaces.

All 272 discovered test methods passed with the real backend required and no
skips: 63 completed in standard discovery and 209 in explicit independent
shard/checkpoint continuations. Exact method IDs confirm no omissions or
duplicates; this is not one uninterrupted serial run. All 98 modules passed
independent leanchecker replay. All 805 complete types and transitive axioms
were exported and checked. The electromagnetic archive contains 28 statements
and 11 concrete probes: eight proofs and three rejected invalid submissions.
Six missing-premise cases are checked separately; rejecting a proof does not
prove its negation.

All 22 English/Chinese tutorial blocks passed actual-backend assertions and
replay outside the checkout, and also ran with the backend deliberately absent.
The strict bilingual build covers 24 pairs / 48 pages. Design checks cover
138 rebuildable bundles and 585 local links with exact evidence bindings.
Eight historical matrices were regenerated: 183 experiments, 198 rejections
and 76 additional concrete Lean statements. Shared models, compositions and
contest evidence are recorded separately.

These results come from the completed development validation. Publication-only
documentation edits do not change Python or Lean semantics. Public artifact
hashes and installation results are recorded after upload.


### Public package and source publication

[PhysHorizon 0.24.0](https://pypi.org/project/physhorizon/0.24.0/) was uploaded
on December 4, 2026 from commit `25bfaf26941a3e2232bfe3997be08d0a4d9a92d3`,
tagged `v0.24.0`. Both public file sizes and SHA-256 hashes match the checked
local wheel and source archive. The [release manifest](../assets/releases/0.24.0.json)
records those hashes and the verification scope.

A fresh environment installed the package without a cache from public PyPI.
It discovered 1280 resources and 98 packaged Lean modules, and actually proved
and freshly replayed charge continuity, induction approximation and the
plane-wave resource. This explicitly used the existing pinned local backend;
it was not a cold-network setup test. GitHub CI 47336398925 passed
Python 3.9/3.12/3.13 and documentation checks; Pages run 47336398933 deployed
both languages. Ordinary CI does not replace the local formal checks.
