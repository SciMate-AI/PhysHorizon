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
| universal_mechanics.hamilton_flow | pass | pass |
| universal_mechanics.euler_angles | pass | pass |
| universal_mechanics.heavy_top | pass | pass |
| universal_mechanics.continuum_integral | pass | pass |
| universal_mechanics.moment_dynamics | pass | pass |
| universal_mechanics.perturbation | pass | pass |
| universal_mechanics.resonance | pass | pass |
| universal_mechanics.bifurcation | pass | pass |
| universal_mechanics.constraint_domain | pass | pass |
| universal_mechanics.control_volumes | pass | pass |
| universal_mechanics.differential_forms | pass | pass |
| universal_mechanics.elastic_boundary | pass | pass |
| universal_mechanics.implicit_generating | pass | pass |
| universal_mechanics.hamilton_existence | pass | pass |
| universal_mechanics.manifold_dynamics | pass | pass |
| universal_mechanics.memory_link | pass | pass |
| universal_mechanics.rigid_nonlinear_escape | pass | pass |
| universal_mechanics.nonlinear_stability | pass | pass |
| universal_mechanics.orbit_period | pass | pass |
| universal_mechanics.parabolic_kepler | pass | pass |
| universal_mechanics.spectral_floquet | pass | pass |
| universal_mechanics.strain_compatibility | pass | pass |
| universal_mechanics.top_quadrature | pass | pass |
| universal_mechanics.hyperbolic_kepler | pass | pass |
| universal_mechanics.composition | pass | pass |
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

60 项实际实验，98 项错误模型或错误证明被拒绝。

另有 51 项完整命题的实际 Lean 实例，覆盖非线性正则变换／Galilei boost／SO(3) 主轴、椭圆时间律、含时坐标、碰撞、真实作用积分和预测不相容，以及Hamilton流、Euler角／重陀螺、控制区间／驻波、动态闭合误差、平均化、共振和叉形分岔。新增一般流形局部运动、Hamilton非零初态解、隐式母函数、真实非线性中间轴失稳、椭圆最小周期、抛物线／双曲线全时间运动、Hopf周期轨道、移动边界质量、多维边界通量、真实位移应变相容、固定端杆强解、精确粒子记忆联络和三阶矩非闭合。

零耦合、球形惯量、反向自转／公转、零动量和零振幅均实际证明；单时刻域与分数时间域保留精确语义。

删除 Noether 对称／运动定律、积分支配／固定端点、真实驻值、HJ PDE、正密度／正定质量与刚度、同初速度、矩阵对称、Kepler／非零角动量、Bernoulli 保守力／稳恒压强、出流非负速度或 Venturi 流量条件均被 Lean 拒绝。删除Hamilton运动律／初始恒等、章动规则域、波动色散、非共振频差和分岔参数域也被拒绝；新增检查奇异Gram逆、转向点冒充正则章动支、正能量双曲线冒充零能量、忽略移动边界通量、错误杆端点和仅用均值／方差关闭三次力。错误候选证明的执行状态为 completed，判定为 inconclusive；独立反例另有实际命题证明。

按正式定义、模型定律、完整前提、实际证明和重放验收；不依赖 PDF、页码或目录台账。

缺检查器保留结构一致性 pass、动力学／推导 pending；来源改版使旧证据 stale。报告中的观察量常数与 SI 类型进入同一审核命题，没有预设容差。

[完整记录](textbooks.json) · [收录范围](../textbooks/textbook-mechanics.md)

实验摘要：`sha256:321411d425e137cbb79c408359ffc25aded883104c60db808f92525a5d0ac7a9`
