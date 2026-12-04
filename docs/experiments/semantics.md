# 四项创新点语义与认证实验

由 `python3 tools/experiment_semantics.py` 生成；每个通过的保证均含实际 Lean 内核证书。

| 实验 | 保证 | 总体 | 精确界 |
|---|---|---|---|
| semantic_metatheorems_19 | pass | pass |  |
| typed_model_speed=-3/2 | pass | pass |  |
| typed_model_speed=0 | pass | pass |  |
| typed_model_speed=7/3 | pass | pass |  |
| context_unknown | None | None |  |
| context_refuted | fail | fail |  |
| false_law_not_certified | inconclusive | inconclusive |  |
| triangle_restrict_cubic | pass | pass | program:value ≤ 7803/125000 1 |
| shared_domain_cover_cubic | pass | pass | program:value ≤ 7803/125000 1 |
| quartic_observable | pass | pass | program:value ≤ 132651/1562500 1 |
| three_step_affine_dynamics | pass | pass | program:value ≤ 17/500 1 |
| correlated_probability_slope=-3/2 | pass | pass |  |
| correlated_probability_slope=0 | pass | pass |  |
| residual_bubble_without_reference | pass | pass | poisson:value ≤ 3 1; poisson:gradient ≤ 3 1 |
| residual_exact_bernstein_without_reference | pass | pass | poisson:value ≤ 0 1; poisson:gradient ≤ 0 1 |
| loose_residual_cannot_certify_tolerance | pass | inconclusive | poisson:value ≤ 3 1; poisson:gradient ≤ 3 1 |
| external_sympy_order=1 | pass | inconclusive | poisson:value ≤ 3 1; poisson:gradient ≤ 3 1 |
| external_sympy_order=2 | pass | pass | poisson:value ≤ 0 1; poisson:gradient ≤ 0 1 |
| external_sympy_order=3 | pass | pass | poisson:value ≤ 0 1; poisson:gradient ≤ 0 1 |

前三项：多类型关系语言与量纲项、场景编译保语义、模型实现/行为语义、关系近似和统一演算 soundness。证书 DAG 的实际实例通过 Derivation.sound 与模型行为定理验收。

第四项：SymPy 1.14.0 独立解 Galerkin 线性系统，认证端只读候选系数并重建导数、边界、残差；连续解存在性和残差稳定性由 Lean 证明。认证期间禁止调用参考解构造器。

一阶候选残差界为 3，不能据此通过调用方的 1/100 规格，故验收 inconclusive；二/三阶候选残差为零并通过。高于阈值的宽松上界不作实际误差超限反证。

概率分布属于显式模型，相关事件共用空间；通用测度传播定理另含完整量词。场景前端是形式化 JSON，尚无自然语言解析。运行时模型/观测为受限标量多项式；向量/任意状态空间的元定理不表示已有所有物理方言适配器。

无后端保留独立结果；错误谓词、实体类型和单位被拒绝。未知上下文保留 pending，已被显式事实反驳的上下文 fail。

[完整实验数据](semantics.json) · [候选生成器](../../tools/candidates/sympy_galerkin.py)

实验摘要：`sha256:bb8dbc7812da3922cdbb0eff5fd3724cfbfa7b057531b32751652f65a8a222ac`
