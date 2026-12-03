# 微观—宏观联络实际实验

通过 `python3 tools/experiment_coarse_graining.py` 执行真实 Lean 审核及重放。

| 实验 | 判定 |
|---|---|
| quadratic_closure | pass |
| affine_exact_acceleration | pass |
| coincident_cold_particles | pass |
| caller_budget_fails_link_still_proved | fail |
| caller_budget_endpoint | pass |
| nonclosure_equilibrium_microstate | pass |
| same_center_different_variance | pass |
| single_particle_exact_limit | pass |
| negative_curvature_preserves_signed_closure | pass |

9 项请求保留已证明联络；调用方严格阈值一例 fail。6 项语义错误与4项伪造数值被拒绝。

方言认证指定微观状态的观测约化，完整 Assessment 保存在[JSON](coarse_graining.json)。全时间动力学约化、真实静止粒子反例与带条件的轨迹误差另由[力学目录](../textbooks/textbook-mechanics.md)审核。

实验摘要：`sha256:efe2a1c02dcab633c4c156448c1e8acd2a84b4db3d12364981704da7a16b75eb`
