# 完整示例：粒子系统与质心

用质心表示同一个系统，会不会改变物理预测？在仿射加速度场中，质心加速度可以精确闭合；
在二次场中，答案会多出一个可以计算和检查的修正项。本例直接验证这个修正，而不预先假定它很小。

## 明确问题和两个视域

我们显式选择一维惯性模型、正的固定质量，以及采用 SI 单位的外部加速度场
`a(x) = 1 + 2x + 3x²`。三个系数的单位分别是 `m/s²`、`s⁻²` 和 `m⁻¹s⁻²`。

| 粒子 | 质量（kg） | 位置（m） | 速度（m/s） |
| --- | --- | --- | --- |
| A | 1 | −1 | 2 |
| B | 3 | 1 | −2 |

微观 Horizon 保留两个粒子的状态；宏观 Horizon 只保留质量加权的质心位置和速度。
两者指向同一个实体、精确状态、场和适用域。这里指定的是一个状态，没有把整段未来轨迹作为已知事实。

## 运行一条经过检查的联络

先按[安装指南](../getting-started/installation.md)安装并显式准备 Lean。
下面的完整代码也保存在
[examples/tutorials/micro_macro.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/micro_macro.py)。
安装 Python 包后即可使用，不依赖仓库内的相对路径输入文件。

```python
from physhorizon import evaluate, replay
from physhorizon.acceptance import policy
from physhorizon.coarse_graining import build_projection
from physhorizon.migration import with_acceptance

bundle = build_projection(
    masses=["1", "3"],
    positions=["-1", "1"],
    velocities=["2", "-2"],
    field=["1", "2", "3"],
)
assessment = evaluate(bundle)
print(assessment["moment_projection"]["moments"])
print(assessment["guarantee"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])

strict_bundle = with_acceptance(
    bundle,
    policy("context", {"acceleration": "m/s^2", "kinetic_energy": "J"},
           limits={"acceleration": "2", "kinetic_energy": "5"}),
)
strict_assessment = evaluate(strict_bundle)
print(strict_assessment["guarantee"])
print(strict_assessment["acceptance"])
```

实际后端就绪时，应得到以下结果：

| 物理量／判定 | 结果 | 含义 |
| --- | --- | --- |
| `center_position` | `1/2` m | 质量加权位置 |
| `center_velocity` | `-1` m/s | 质量加权速度 |
| `position_variance` | `3/4` m² | 质心表示丢失的位置分布信息 |
| `micro_acceleration` | `5` m/s² | 各粒子加速度的质量加权平均 |
| `macro_acceleration` | `11/4` m/s² | 在质心处直接计算的场值 |
| `closure` | `9/4` m/s² | 两种预测的有符号差 |
| `micro_energy`／`bulk_energy`／`internal_energy` | `8`／`2`／`6` J | 精确的动能分解 |
| 原始保证与重放 | `pass` | 联络经过检查，并实际重新执行 |
| 严格请求的保证／验收 | `pass`／`fail` | 定理正确，调用者的预算不够 |

`limits` 中的两个数是本例调用者提出的要求。系统没有默认物理容差。
不传入 `limits` 时，只报告保证，`acceptance` 为 `None`。

## 这些数为什么成立

质量加权平均与方差定义为

\[
M=\sum_i m_i,\qquad \langle f\rangle_m=\frac{1}{M}\sum_i m_i f_i,
\qquad \mathrm{Var}_m(x)=\langle (x-X)^2\rangle_m,\quad X=\langle x\rangle_m.
\]

对任意二次场 \(a+bx+cx^2\)，Lean 中的通用定理证明

\[
\langle a+bx+cx^2\rangle_m-(a+bX+cX^2)=c\,\mathrm{Var}_m(x).
\]

本例 \(X=1/2\)，左边为 \(5-11/4=9/4\)，右边为 \(3\cdot3/4=9/4\)。同样，

\[
\sum_i\frac{m_i v_i^2}{2}=\frac{MV^2}{2}+\frac{M\mathrm{Var}_m(v)}{2}=2+6=8\ \mathrm J.
\]

具体检查器会在同一个预期 Lean 命题中核对这些有理数和恒等式。
只在 Python 中算出一个数，不能替代对物理联络的证明。

## 按职责阅读代码

`build_projection` 先创建保留未知来源槽位的 Scenario，再单独创建显式模型状态、
两个 Horizon、对齐的视图、命题和请求。传入的数属于所选模型状态，
不会被悄悄写成 Scenario 中已经观测到的事实。

`evaluate` 检查这些对象的语义，并调用注册的检查器。`moments` 给出精确计算值；
`guarantee` 表示要求的证据检查是否完成；`replay` 会实际重新评估绑定的请求。
`with_acceptance` 创建带有调用者验收策略的新不可变请求，保留原证据和物理状态。

## 如果还要研究时间演化

0.20.0开发版中的完整动态例子见[两种实际运动及其误差界](dynamic-horizon.md)。

这个 JSON 方言检查指定状态。独立的通用定理 `center_dynamics` 和 `center_flow_bound`
研究实际运动，需要逐粒子 Newton 定律、内力抵消及明确的全时段条件。
单状态恒等式不能替代这些前提。一个真实反例是：在 \(a(x)=x^2-1\) 中，
位于 \(x=\pm1\) 的两个粒子可以始终静止，而放在它们质心处的单质点却会以 \(-1\) 加速。
非零方差修正解释了这个差别；候选证明失败本身不能证明物理命题为假。

继续阅读[形式化源码](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/CoarseGraining.lean)、
[实验记录](https://github.com/SciMate-AI/PhysHorizon/blob/main/docs/experiments/coarse_graining.md)
和[代码设计与含义](reading-the-code.md)。
