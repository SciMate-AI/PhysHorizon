# 教材续章实际实验

由 `python3 tools/experiment_mechanics.py` 执行真实 Lean 检查与确定性重放。

| 实验 | 保证 | 重放 | 认证结果 |
|---|---|---|---|
| universal_central_force | pass | pass | 全称量词、定律前提与结论完整检查 |
| universal_harmonic_oscillator | pass | pass | 全称量词、定律前提与结论完整检查 |
| universal_analytical_1d | pass | pass | 全称量词、定律前提与结论完整检查 |
| oscillator_dimension=1 | pass | pass | E=8 J；视图=newton,lagrange,hamilton |
| oscillator_dimension=2 | pass | pass | E=9 J；视图=newton |
| oscillator_dimension=3 | pass | pass | E=13 J；视图=newton |
| oscillator_dimension=4 | pass | pass | E=30 J；视图=newton |
| fractional_parameters_and_initial_state | pass | pass | E=2221/5292 J；视图=newton,lagrange,hamilton |
| nonzero_planar_angular_momentum | pass | pass | E=8 J；视图=newton |
| zero_state | pass | pass | E=0 J；视图=newton,lagrange,hamilton |
| singleton_time_domain | pass | pass | E=4 J；视图=newton,lagrange,hamilton |

11 项实际实验均通过；12 项语义错配和 6 项绕过 Python 检查的错误证明尝试被拒绝。后者包括错误初速度、质量／刚度／频率关系、低报能量或角动量，以及删除唯一性初速度条件或中心力条件的全称命题。Lean 拒绝候选证明记为 inconclusive，不以此冒充物理命题反证。

谐振子采用 Lean 实数 sin/cos 函数，证明两级导数、定律、两初态、存在的解析解及同初态唯一性。总能量与反对称角动量的数值为输入参数推出的精确有理数，定理覆盖整个显式时间区间；未引入误差容差或以采样替代全域证明。

一维的 L/H 视图限于固定质量、时间无显含的自然系统，审核真实偏导、方程等价和 Legendre 关系；一般广义坐标仍继续扩展；多维自然系统、线性约束与二次势作用量驻值已由独立对象／分析目录和对象实验提供。

[完整实验记录](mechanics.json) · [章节语义](../textbooks/mechanics.md) · [教材 PDF 清单](../textbooks/materials.md)

实验摘要：`sha256:fcdfe06d02af0c45548bc004cb3b58089a244f7694a4ecb35a3a66312fbe7536`
