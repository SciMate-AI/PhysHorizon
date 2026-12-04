# 带证据计算与首批教材实验

由 `python3 tools/experiment_computation.py` 实际训练、Lean 检查并重放生成。

| 实验 | 保证 | 总体 | 误差上界 |
|---|---|---|---|
| general_coercive_hilbert_theorems | pass | pass |  |
| trained_relu_2_cells | pass | pass | poisson_mesh:value ≤ 27/8; poisson_mesh:gradient ≤ 15/4 |
| trained_relu_4_cells | pass | pass | poisson_mesh:value ≤ 5/32; poisson_mesh:gradient ≤ 11/16 |
| undertrained_relu_4_cells | pass | pass | poisson_mesh:value ≤ 274007717/48000000; poisson_mesh:gradient ≤ 70031227/12000000 |
| trained_relu_8_cells | pass | pass | poisson_mesh:value ≤ 11/256; poisson_mesh:gradient ≤ 23/64 |
| trained_relu_caller_strict | pass | inconclusive | poisson_mesh:value ≤ 5/32; poisson_mesh:gradient ≤ 11/16 |
| newton_textbook_universal | pass | pass |  |
| newton_model_dimension=1 | pass | pass |  |
| newton_model_dimension=2 | pass | pass |  |
| newton_model_dimension=3 | pass | pass |  |
| newton_model_dimension=4 | pass | pass |  |
| newton_zero_force | pass | pass |  |

网络采用固定 knot 的单隐层 ReLU，最小化中点积分的 Dirichlet Ritz 能量，执行真实全批梯度下降。以六位十进制保存权重并代数满足边界；认证解释这些存储权重为精确有理数。训练损失/梯度仅为诊断，数学证书重新证明网络在全部单元的函数恒等、内部导数及连续误差。折点梯度使用显式单侧约定。

输入、输出原文、权重、生成器源码、离散化和日志均用精确工件引用绑定。记录并非不可伪造的执行证明；结果可靠性依赖重新检查的数学契约，不能由退出码或日志替代。

通用弱形式包实际证明任意实 Hilbert 空间上连续强制双线性型的解存在唯一性、残差/观测界和重构转移；具体 PDE 的空间、强制性及残差对偶范数必须由相应实例提供，未宣称已有一般高维 Sobolev 后端。

牛顿首章节有八项全称命题；1–4 维实例含正质量、显式惯性 SI 参考系、定律、初态、时间域、功率/总能量守恒和 Galilei 变换。物理定律以谓词/前提表达，没有添加物理公理。

12 项错配/虚假证明尝试被拒绝。严格阈值是本实验调用方的选择；只有上界时超出预算返回 inconclusive。

[完整实验数据](computation.json) · [独立训练器](../../tools/candidates/train_relu.py) · [教材章节](../textbooks/newton-particle.md)

实验摘要：`sha256:2955e4b24c3569aac67169753d265ac602eae404185e99427a3e8fbad9de901a`
