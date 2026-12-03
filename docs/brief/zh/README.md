# 中文项目说明 / Chinese project brief

The nine-page Chinese PDF is published at
`site_docs/assets/PhysHorizon-zh.pdf`. Its editable sources are in this directory.
The second edition is an essay, **物理，为什么不能形式化？** It develops the
founder's distinction between reality and its mathematical models, ontological
bracketing through Horizons, observable-based links, and why AI changes the cost
of formalization and the basis of scientific authority. Pages 1, 3, and 8 use
continuous prose. The two worked examples establish the stakes: a certified
free-fall approximation and a nonlinear micro/macro projection that loses the
information needed for a closed equation of motion.

## Rebuild

Install Tectonic and the Python documentation dependencies in an environment
with the checkout package installed:

```sh
brew install tectonic
python -m pip install -r docs/brief/zh/requirements.txt
```

From the checkout root, with the pinned Lean backend explicitly provisioned:

```sh
python3 docs/brief/zh/build.py --require-lean
```

The command actually runs the public tutorial examples and the brief's two-state
counterexample, checks the stricter caller budget, and replays their results.
It also checks five existing full theorem propositions, including the all-time
stationary microscopic witness and the failed uncorrected center law, plus
general closure/dynamics/trajectory bounds. It independently recomputes key
arithmetic, generates tables and source snippets, compiles with Tectonic/Pygments,
checks exactly nine pages, checks
font embedding and text bounds, and renders all pages for visual inspection.
Inspect `.physhorizon/project-brief/previews/`. Full example assessments and
bundles are stored locally under `.physhorizon/tutorial-showcases/`.
To rerun the evidence without typesetting, use:

```sh
python3 tools/run_showcases.py --require-lean --closure-counterexample
```

For a layout-only rebuild from the checked teaching data already in the repo:

```sh
python3 docs/brief/zh/build.py --reuse-results
```

This last mode is explicitly archived-data typesetting; it does not claim a new
formal verification run. It still checks the runtime digest, regenerates the
tables, and validates the PDF. The public teaching summary is not a substitute
for checking the exact certificates.

## Reproducibility and layout

`generate.py` derives all printed example results from the actual example output.
Free-fall enclosures are cross-checked using exact fractions and high-precision
square roots; particle results are checked using the closure and energy
identities. The counterexample's moments are independently checked against
mass-weighted sums. `--self-test` demonstrates rejection of a fabricated result,
the incorrect center acceleration, and a manually changed printed table cell.
Generated tables and source snippets must match
byte for byte under `--check`. Snippets use source markers, not fixed line numbers.

Body text is 13 pt with an actual 21 pt baseline (ctex's additional line spread
is explicitly reset); table text is at least 11 pt. CJK fonts
use Songti/Hiragino when present and the TeX-distributed Fandol family otherwise.
All actual PDF fonts must be embedded. Pygments runs only against this reviewed
local source; the build explicitly enables shell escape for that purpose.

`reader.yml` records the intended public audience, the author's actual criticism
of the first edition, the resulting editorial choices, and eight comprehension
checks. These are design assumptions, not fabricated survey answers. This is a
public project essay rather than a personalized assessment of the requester.

中文说明：`parts/` 是逐页正文；`generated/` 是程序生成的数据、表格与源码片段。
要更新案例，请修改真实样例并重新执行构建，不要手动改表格、数值或证据状态。
PDF 的九页限制通过内容组织实现，构建器会拒绝溢出或页数变化。
