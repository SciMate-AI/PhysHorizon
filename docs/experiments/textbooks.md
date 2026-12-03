# 教材扩展实际实验

由 `python3 tools/experiment_textbooks.py` 执行真实 Lean 检查及重放。

| 实验 | 判定 | 重放 |
|---|---|---|
| universal_mechanics.coordinates | pass | pass |
| universal_mechanics.nonholonomic | pass | pass |
| universal_mechanics.lagrangian | pass | pass |
| universal_mechanics.coupled_oscillations | pass | pass |
| universal_mechanics.rigid_dynamics | pass | pass |
| universal_mechanics.canonical | pass | pass |
| universal_mechanics.continuum | pass | pass |
| universal_mechanics.variational_general | pass | pass |
| universal_mechanics.kepler | pass | pass |
| universal_mechanics.hamilton_jacobi | pass | pass |
| universal_mechanics.nonlinear | pass | pass |
| universal_mechanics.textbook_instances | pass | pass |
| universal_mechanics.kepler_time | pass | pass |
| universal_mechanics.time_coordinates | pass | pass |
| universal_mechanics.constrained_flow | pass | pass |
| universal_mechanics.impacts | pass | pass |
| universal_mechanics.open_systems | pass | pass |
| universal_mechanics.rigid_stability | pass | pass |
| universal_mechanics.phase_geometry | pass | pass |
| universal_mechanics.action_angle | pass | pass |
| universal_mechanics.coarse_graining | pass | pass |
| coupled_pair | pass | pass |
| symmetric_top | pass | pass |
| circular_kepler | pass | pass |
| free_hamilton_jacobi | pass | pass |
| noether_oscillator | pass | pass |
| uncoupled_degenerate_modes | pass | pass |
| coupled_zero_motion | pass | pass |
| spherical_top | pass | pass |
| reversed_top_spin | pass | pass |
| reversed_kepler_orientation | pass | pass |
| stationary_hj_characteristic | pass | pass |
| zero_noether_charge | pass | pass |
| principal_inertia_triangle_endpoint | pass | pass |
| fractional_time_interval | pass | pass |

35 项实际实验，77 项错误模型或错误证明被拒绝。

另有 18 项完整命题的实际 Lean 实例，覆盖非线性正则变换／Galilei boost／SO(3) 主轴，以及椭圆时间律、含时坐标混合项、弹性／非弹性碰撞、真实作用积分、预测带不相容、全时间微宏非闭合反例、耦合粒子的精确质心联络和概率覆盖不相容。

零耦合、球形惯量、反向自转／公转、零动量和零振幅均实际证明；单时刻域与分数时间域保留精确语义。

删除 Noether 对称／运动定律、积分支配／固定端点、真实驻值、HJ PDE、正密度／正定质量与刚度、同初速度、矩阵对称、Kepler／非零角动量、Bernoulli 保守力／稳恒压强、出流非负速度或 Venturi 流量条件均被 Lean 拒绝。错误候选证明的执行状态为 completed，判定为 inconclusive。

按正式定义、模型定律、完整前提、实际证明和重放验收；不依赖 PDF、页码或目录台账。

缺检查器保留结构一致性 pass、动力学／推导 pending；来源改版使旧证据 stale。报告中的观察量常数与 SI 类型进入同一审核命题，没有预设容差。

[完整记录](textbooks.json) · [收录范围](../textbooks/textbook-mechanics.md)

实验摘要：`sha256:9dcf386161ca72b86f5e9bf92dd64baa1cb8c0929d3a7104654979d126a00843`
