# 可以检查的物理推理

PhysHorizon 将物理场景、模型选择、定律、推导和近似契约表达为显式代码对象。
系统检查选定模型能够推出什么，并让结论保留其成立条件。

**Horizon（视域）** 明确模型使用的实体、状态空间、尺度、定律、适用域和观测量。
同一系统可以拥有不同视域。经过验证的联络说明：哪些观测量在何种条件下相符，
误差有多大。

!!! info "从 PyPI 安装"
    运行 `python -m pip install physhorizon` 安装
    [0.19.0 版本](https://pypi.org/project/physhorizon/0.19.0/)。
    源码位于 [SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon)。

## 先看一个具体物理结果

在二次加速度场中，两个粒子的平均加速度为 `5 m/s²`，而在质心处直接计算场值得到
`11/4 m/s²`。经过检查的联络把精确修正 `9/4 m/s²` 表达为“二次项系数 × 位置方差”，
并验证微观动能、整体平动动能与内部动能的分解 `8 = 2 + 6 J`。

运行[完整粒子系统示例](tutorials/micro-macro.md)，实际检查证明与重放，
并观察“联络定理通过、显式预算失败”的对照。接着比较
[两种重力模型](tutorials/free-fall.md)，再读
[代码设计与含义](tutorials/reading-the-code.md)，理解这些调用背后的对象。

## 从这里开始

1. 按照[安装指南](getting-started/installation.md)准备环境。
2. 运行[快速上手](getting-started/quickstart.md)示例。
3. 检查[第一个定理](tutorials/first-theorem.md)。
4. 理解[场景与模型的区分](tutorials/model-and-horizon.md)。
5. 贡献一个[定义、定理、联络或教程](contributing/contribution-map.md)。

[九页中文长文《物理，为什么不能形式化？》](assets/PhysHorizon-zh.pdf)
从现实与模型的区分、视域联络和一个经过验证的建模反例，谈到 AI 时代的科学判断与开源共同体。
可复用的[开发 Skill](contributing/agent-development.md)
帮助外部编程助手遵循同样的贡献和证据流程。

## 以小组件共建共享理论库

物理学的范围超出单个团队的能力。贡献单位是可评审的语义组件，无需一次覆盖
整个学科或教材。扩展通过显式注册、稳定资源 ID、版本化契约和实际检查器结果
接入。独立包也可以使用 Python 与 Lean 接口。

公开0.19.0发行版包含406个全称定理模板、19个内置适配器和检查器，以及45个Lean声明模块。
0.23.0开发版源码含777个模板和96个声明模块，包括[动态视域联络](tutorials/dynamic-horizon.md)和
[公共力学模型与配置](tutorials/mechanical-models.md)，以及[物体、约束和观察系组合](tutorials/composable-mechanics.md)。
[力学库教程](tutorials/mechanics-library.md)检查带双墙面的黏性流和精确通量。
这些数量不表示全部力学主题或求解器均已支持。
具体范围见[架构](reference/architecture.md)和[证据与信任](reference/evidence.md)。
