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

## 从这里开始

1. 按照[安装指南](getting-started/installation.md)准备环境。
2. 运行[快速上手](getting-started/quickstart.md)示例。
3. 检查[第一个定理](tutorials/first-theorem.md)。
4. 理解[场景与模型的区分](tutorials/model-and-horizon.md)。
5. 贡献一个[定义、定理、联络或教程](contributing/contribution-map.md)。

## 以小组件共建共享理论库

物理学的范围超出单个团队的能力。贡献单位是可评审的语义组件，无需一次覆盖
整个学科或教材。扩展通过显式注册、稳定资源 ID、版本化契约和实际检查器结果
接入。独立包也可以使用 Python 与 Lean 接口。

当前发行版包含 406 个全称定理模板、19 个内置适配器和检查器，以及 45 个 Lean
声明模块。这些数量不表示全部力学主题或求解器均已支持。
具体范围见[架构](reference/architecture.md)和[证据与信任](reference/evidence.md)。
