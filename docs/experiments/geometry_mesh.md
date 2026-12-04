# 张量、仿射坐标图与网格认证实验

由 `python3 tools/experiment_geometry_mesh.py` 实际运行 Lean 并重放生成。

| 实验 | 保证 | 验收总体 | 连续误差界 |
|---|---|---|---|
| three_chart_all_tensor_variances | pass | pass |  |
| uniform_mesh_cells=2 | pass | pass | poisson_mesh:value ≤ 27/8; poisson_mesh:gradient ≤ 15/4 |
| uniform_mesh_cells=3 | pass | pass | poisson_mesh:value ≤ 7/27; poisson_mesh:gradient ≤ 8/9 |
| uniform_mesh_cells=4 | pass | pass | poisson_mesh:value ≤ 5/32; poisson_mesh:gradient ≤ 11/16 |
| uniform_mesh_cells=6 | pass | pass | poisson_mesh:value ≤ 2/27; poisson_mesh:gradient ≤ 17/36 |
| nonuniform_mesh | pass | pass | poisson_mesh:value ≤ 81/500; poisson_mesh:gradient ≤ 63/100 |
| nonzero_dirichlet | pass | pass | poisson_mesh:value ≤ 4/9; poisson_mesh:gradient ≤ 2/3 |
| caller_strict_tolerance | pass | inconclusive | poisson_mesh:value ≤ 7/27; poisson_mesh:gradient ≤ 8/9 |
| inexact_discrete_candidate_actual_continuous_bound | pass | pass | poisson_mesh:value ≤ 1/3; poisson_mesh:gradient ≤ 13/9 |
| external_sympy_nonuniform_mesh | pass | pass | poisson_mesh:value ≤ 81/500; poisson_mesh:gradient ≤ 63/100 |

张量实例包括向量、协向量、(0,2)/(2,0)/(1,1) 及另一指标顺序，保留 SI 量纲和坐标图。Lean 重查光滑性、Jacobian、逆映射、全部三图复合与变换/收缩不变量。运行时为维数 1–4、秩≤2 的实仿射空间。

网格证书覆盖闭区间内全部点。P1 单元梯度在顶点按明确左侧单元选择，不宣称顶点处存在经典导数。认证路线为光滑重构的连续残差稳定性，加每个单元的值/梯度重构差；不计算精确参考解。刚度/载荷由精确积分重建，实际积分、装配数字和离散缺陷也进入 Lean 命题。

单独输出离散缺陷；故意扰动节点后仍可取得相应连续误差保证，但不会被标作离散方程精确解。严格调用方容差返回 inconclusive，上界过大不是反证。

外部候选由 SymPy 独立组装和解 P1 系统，再从节点插值得到重构；验收期间禁止调用项目内参考求解器及候选求解器。

两单元三次解问题的光滑重构残差界为 3，实际执行非零残差稳定性＋单元差组合；更多单元可重构出该实例的三次解，残差为零。此行为由候选重构决定，不要求认证器知道参考解。

9 项语义错配用例均被拒绝；错误张量目标和低报重构界的 Lean 拒绝另由集成测试覆盖。自然语言只保留未来候选 IR 适配入口，当前未开发 Agent。

[完整实验数据](geometry_mesh.json) · [外部网格候选生成器](../../tools/candidates/sympy_mesh.py)

实验摘要：`sha256:dff686c9b5a04653282bfc256feacc510ccc1abcf7e72b6fd2823c7300add37f`
