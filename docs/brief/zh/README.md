# 中文项目说明 / Chinese project brief

The nine-page Chinese PDF is published at
`site_docs/assets/PhysHorizon-zh.pdf`. Its editable sources are in this directory.
It explains the modeling philosophy, actual interfaces, two worked physics
examples, evidence composition, and the reasons for community development.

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

The command actually runs both examples and their replay, checks the stricter
caller budget, independently recomputes key arithmetic, generates tables and
code snippets, compiles with Tectonic/Pygments, checks exactly nine pages, checks
font embedding and text bounds, and renders all pages for visual inspection.
Inspect `.physhorizon/project-brief/previews/`. Full example assessments and
bundles are stored locally under `.physhorizon/tutorial-showcases/`.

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
identities. `--self-test` demonstrates rejection of a fabricated result and a
manually changed table cell. Generated tables and source snippets must match
byte for byte under `--check`. Snippets use source markers, not fixed line numbers.

Body text is 13 pt with a 21 pt baseline; table text is at least 11 pt. CJK fonts
use Songti/Hiragino when present and the TeX-distributed Fandol family otherwise.
All actual PDF fonts must be embedded. Pygments runs only against this reviewed
local source; the build explicitly enables shell escape for that purpose.

`reader.yml` records the intended public audience and eight comprehension checks.
These are design assumptions, not fabricated survey answers. This is a public
project explanation rather than a personalized assessment of the requester.

中文说明：`parts/` 是逐页正文；`generated/` 是程序生成的数据、表格与源码片段。
要更新案例，请修改真实样例并重新执行构建，不要手动改表格、数值或证据状态。
PDF 的九页限制通过内容组织实现，构建器会拒绝溢出或页数变化。
