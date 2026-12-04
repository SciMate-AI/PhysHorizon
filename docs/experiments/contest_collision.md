# 四球碰撞的自写形式化交卷实验

本例以用户题图为场景输入，独立写下题目与验收规格，再提交完整 Lean 推导。无需先在教材目录安装本题定理，也没有给定物理参数的数值或容差。

[题目与运行说明](../../examples/contest_collision/README.md) · [完整交卷代码](../../examples/contest_collision/Submission.lean) · [独立验收命题](../../examples/contest_collision/Problem.lean)

实际执行命令：

```bash
python3 examples/contest_collision/build_bundle.py
python3 examples/contest_collision/run.py experiments
PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v
python3 tools/check_design.py
```

Horizon 固定为平面平动、瞬时弹性正碰、碰撞中柔绳有效、碰后无冲量断线及无外力运动，目标质心仅含 ABC。未知数值槽仍为 Unknown，参数域是所有正实数 `m/l/v0`。

| 检查 | 结果 |
|---|---|
| 冲量定律、非伸长／互补条件、碰撞解存在与唯一性、动量和能量守恒 | 实际 Lean 证书 pass |
| 任意合法碰后运动的全局唯一最近时刻，以及报告表达式等于已证明答案 | 实际 Lean 证书 pass |
| 新后端重新执行全部证明与 Assessment 重放 | pass |
| 系数改为 `1/2`，保留原题和交卷证明 | 答案证明 inconclusive，碰撞定律仍 pass |
| 等价系数 `2/8` | 实际 Lean 证书 pass，由 unittest 检查 |
| 错误时间比正确时间距离严格更大、错误最优性命题的否定 | 独立 Lean 反证 pass |
| 直接交换 B、D 速度违反 BC 绳的非伸长条件 | 独立 Lean 反证 pass |
| 换成 ABCD 质心、碰前断线、替换交卷源码摘要 | 3 项语义／绑定输入被拒绝 |
| 提交 `True` 的证明、`sorry` 或自设答案公理 | 3 项候选证明被拒绝 |
| 缺少实际 Lean checker | 保留输入检查 pass，定律与推导 pending |
| 改变答案后重放原报告 | stale |

证明输出为

\[
t_*=\frac{\sqrt3\,l}{4v_0},\qquad d_{\min}=\frac l6,
\]

并证明对每个合法运动、每个 `t≥0`，`d(t*)≤d(t)`，等号成立当且仅当 `t=t*`。构造出的合法碰撞和轨迹排除了空前提推理。最短距离是额外推导结果，不是预设验收数值。

每项通过证明都经过真实 Lean 类型检查、内核重查与传递公理审计；允许公理为 `propext/Classical.choice/Quot.sound`。候选证明失败本身不判命题为假，实际反证单独保存。竞赛示例自身不新增核心接口或已安装理论目录；核心运行时或 Lean 环境变化后，须重新执行本例证明和重放。

完整存档：[实际实验与反证证书](contest_collision.json)、[正确交卷 Assessment](../../examples/contest_collision/assessment.json)、[错误答案 Assessment](../../examples/contest_collision/wrong-answer.assessment.json)。实际重放会重做 Lean 检查，存档的摘要仅用于检查内容和版本一致。

实验摘要：`sha256:70f91e9f442d7e5c005b856baf4998f7842dc8fd9dbf881fad943047dd50d109`。

首次交卷阶段完整回归（历史记录）：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的 **194 项全部通过、无跳过**（1287.494 秒），其中新增 8 项。`python3 tools/check_design.py` 通过，覆盖 62 个可重建 bundle 和本题存档的源码／输入／证据绑定；原自由落体样例重新构建后摘要不变。完整回归日志保存在本地 `.physhorizon/contest-collision/full-regression.log`。

2026-12-03／v0.18运行时及新Lean环境下，已重新执行正确交卷、独立反证、错误答案分维保留、六项拒绝与新后端重放，并更新全部存档。答案主证书同时检查SubmissionSpec、一般ObservationSpec及报告表达式；Scenario／Model／Problem／Submission四层源码和provenance账本均绑定。本地方言0.2、共12工件。完整系统回归见architecture.md的v0.20记录。

2026-12-03 / v0.19 runtime distribution update: the two submission certificates, independent mathematical refutation, three semantic rejections, three proof rejections, wrong-answer independent results, and fresh-backend replay were actually rerun and archived. The source/model/submission semantics are unchanged. See architecture v0.21 for release validation.

2026-12-03 / 0.20.0 development mechanics expansion: actually regenerated both certificates, the independent refutation, six rejection checks and fresh-backend replay under the 69-module environment. The question, laws, proposed submission and acceptance statement are unchanged.

2026-12-04 / 0.21.0 公共力学核心：实际重跑两项主证书、独立反证、六项拒绝检查及新后端重放，并归档本次原始输出。采用71模块环境，题目和交卷语义保持。

2026-12-04 / 0.23.0 力学扩展：在94模块环境与当前运行时下重新执行两项主证书、独立反证、三项语义拒绝、三项证明拒绝及新后端重放，并原样归档输出。错误答案的碰撞定律pass和答案推导inconclusive分别保留。

2026-12-04 / 分析补证：在96模块环境与当前运行时下，再次实际执行两项主证书、独立反证、三项语义拒绝、三项证明拒绝和新后端重放。上方实验摘要对应本次原始输出；题目与交卷语义未改。

2026-12-04 / 电动力学基础：在98模块环境与0.24.0运行时下实际重执行全部交卷、反驳、拒绝与新后端重放，归档本轮原始结果；题目与交卷语义未变。
