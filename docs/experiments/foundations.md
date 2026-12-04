# 核心接口实验记录

由 `python3 tools/experiment_foundations.py` 生成。每项均调用真实 Lean；无默认物理容差。

表中的 pass 表示请求目标完成；guarantee 与 acceptance 分别保存。概率模型的分布由场景显式声明。

| 实验 | 保证 | 验收 | 总体 |
|---|---|---|---|
| universal_library_no_parameters | pass | 未请求 | pass |
| free_fall_report_H=1 | pass | 未请求 | pass |
| free_fall_report_H=100 | pass | 未请求 | pass |
| free_fall_report_H=10000 | pass | 未请求 | pass |
| gravity_chain=9.8066 | pass | 未请求 | pass |
| gravity_chain=9.80663,9.8066 | pass | 未请求 | pass |
| gravity_chain=9.80665 | pass | 未请求 | pass |
| quadratic_delta=0 | pass | 未请求 | pass |
| quadratic_delta=1/1000000 | pass | 未请求 | pass |
| quadratic_delta=1/1000 | pass | 未请求 | pass |
| quadratic_delta=1/10 | pass | 未请求 | pass |
| scalar_units_and_domain | pass | 未请求 | pass |
| caller_tolerance=1/100 | pass | pass | pass |
| caller_tolerance=1/100000 | pass | inconclusive | inconclusive |
| poisson_fem_f=2 | pass | 未请求 | pass |
| poisson_fem_f=0,6 | pass | 未请求 | pass |
| poisson_fem_f=2,-2,1 | pass | 未请求 | pass |
| poisson_bernstein_exact | pass | 未请求 | pass |
| poisson_nonzero_boundaries | pass | 未请求 | pass |
| probability_correlated | pass | 未请求 | pass |
| probability_strict_rejection | pass | fail | fail |
| probability_disjoint_failures | pass | 未请求 | pass |

| 故意破坏输入 | 拒绝原因 |
|---|---|
| domain_extension | domain_not_covered |
| coefficient_dimension | dimension_mismatch |
| poisson_boundary | boundary_mismatch |
| probability_not_normalized | invalid_probability |

无后端的四类请求保留已完成检查，证明项为 pending。关键请求已确定性重放。

Poisson 当前用精确多项式重构与参考解对比认证整区间误差；未声称已完成通用弱形式/FEM 网格或神经网络认证。

完整精确参数、界、证书摘要和环境见 [foundations.json](foundations.json)。

实验摘要：`sha256:ea47bbed6e5cb693b26364910b9a0f1fe0669460454f8c1fd030e7071a3fc715`
