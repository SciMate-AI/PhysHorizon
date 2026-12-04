# PhysHorizon

[English](https://github.com/SciMate-AI/PhysHorizon/blob/main/README.md) | **简体中文**

**适用范围明确的物理模型，证据可检查的物理推导。**

PhysHorizon 是一个面向物理建模、物理定律、模型联络与计算验证的开源形式化框架。
它将结构化物理场景与选定的 **Horizon（视域）** 联系起来，明确模型的状态空间、
定律、假设、适用域和目标观测量。Lean 检查系统支持的数学命题；显式契约则在
模型边界之间传递近似误差和计算误差。

项目面向 **SciMate-AI** 社区开发。一个定义、一条定理、一项模型联络、一个求解器
适配器或一篇清楚的教程，都可以成为独立贡献，无需先形式化整本教材。

> **发布版本：**[PhysHorizon 0.24.0](https://pypi.org/project/physhorizon/0.24.0/)
> 已发布到 PyPI。源码位于
> [SciMate-AI/PhysHorizon](https://github.com/SciMate-AI/PhysHorizon)。

阅读[中文教程与文档](https://scimate-ai.github.io/PhysHorizon/zh/)，
或切换到 [English documentation](https://scimate-ai.github.io/PhysHorizon/)。

包内提供[物体、约束与观察系的组合](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/composable-mechanics/)。
项目遵循“核心定义尽量少一点，模型和定理通过组合不断生长”的原则。

0.24.0新增可复用电磁场、Maxwell定律、Lorentz耦合及已验证静态／感应Horizon联络，
见[电动力学教程](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/electromagnetism/)。

## 安装

```sh
python -m pip install physhorizon
physhorizon doctor
```

也可以从当前公开源码安装：

```sh
git clone https://github.com/SciMate-AI/PhysHorizon.git
cd PhysHorizon
python -m pip install -e .
physhorizon doctor
```

需要 Python 3.9 或更新版本。Python 核心没有第三方运行时依赖。
形式化验证还需要锁定版本的 Lean/Mathlib 项目，请显式安装：

```sh
physhorizon setup-lean
physhorizon doctor
```

安装命令会下载并构建锁定的工具链和依赖。执行验证时不会自动安装软件。
后端未就绪时，依赖证明的结果保持待验证，已完成的独立检查保留自己的结果。
源码、wheel、平台、缓存及排障说明见[安装指南](https://scimate-ai.github.io/PhysHorizon/zh/getting-started/installation/)。

## 具体示例：质心模型会丢失什么信息

两个粒子的质量分别为 1 和 3 kg，位置为 −1 和 1 m，速度为 2 和 −2 m/s。
显式选定采用 SI 单位的加速度场 `a(x) = 1 + 2x + 3x²`。
如果只保留质心，预测究竟会改变多少？

```python
from physhorizon import evaluate
from physhorizon.coarse_graining import build_projection

bundle = build_projection(
    masses=["1", "3"], positions=["-1", "1"],
    velocities=["2", "-2"], field=["1", "2", "3"],
)
assessment = evaluate(bundle)
print(assessment["moment_projection"]["moments"])
print(assessment["guarantee"])
```

| 预测／检查 | 实际 Lean 后端就绪时的结果 |
| --- | --- |
| 质心位置／速度 | `1/2` m／`-1` m/s |
| 粒子平均加速度／质心处场值 | `5`／`11/4` m/s² |
| 精确修正 `c × position_variance` | `9/4` m/s² |
| 微观动能 = 整体平动 + 内部运动 | `8 = 2 + 6` J |
| 联络证明保证 | `pass` |

数值属于显式模型输入，修正项与能量分解则由定理推导，并由 Lean 检查，无需预设容差。
即使调用者给出的严格预算不通过，联络定理仍然可以通过。
[完整示例](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/micro-macro/)
逐步解释代码，并展示重放和严格预算对照。另见
[两种重力模型](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/free-fall/)
与[代码设计与含义](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/reading-the-code/)。

## 第一个经过检查的定理

检查全称命题不需要指定物理参数值或容差。下面通过三角不等式验证两个绝对误差界的组合。

```python
from physhorizon import evaluate, installed_index, replay

index = installed_index()
bundle = index.prepare("core.certified_theorems/scalar_triangle", {})
assessment = evaluate(bundle)
print(assessment["overall"])
print(replay(bundle, assessment)["verdict"])
```

后端就绪时，评估与重放均通过。进程退出码或资源搜索命中本身不构成数学证书。

```sh
physhorizon resources "quadratic closure" --kind theorem
physhorizon describe mechanics.newton_particle/inertial_motion
```

继续阅读[第一个定理](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/first-theorem/)、
[场景、模型与视域](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/model-and-horizon/)，
以及[复用与缺失前提](https://scimate-ai.github.io/PhysHorizon/zh/tutorials/reuse/)。

## 已实现的能力

- 不可变、内容绑定的场景、建模上下文、命题与证据 DAG。
- 精确有理数输入与显式单位；未知值保持未知。
- 带有适用域、观测量和误差契约检查的多步视域联络。
- 对受支持命题进行实际 Lean 类型检查、内核检查和传递公理审计。
- 0.24.0包含805个全称定理模板，其中力学741项、电动力学28项；共有1280项可发现资源。
- 牛顿质点、参考系、刚体、分析力学、有限粒子矩投影，以及多种精确模型构造器。
- 对受支持的 Poisson 候选解、网格、残差估计和已存储 ReLU 候选提供连续误差保证。
- 面向程序复用的显式资源发现与前提匹配。

库内提供实际 Hamilton 流证明、中间轴非线性失稳、轨道时间解、弹性边界问题，
以及微宏真实轨迹误差与精确记忆联络。安装0.24.0并构建锁定Lean项目后，可以运行
[动态视域示例](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/dynamic_horizon.py)。

包内还提供[公共模型接口](site_docs/tutorials/mechanical-models.zh.md)：选择
`newtonian(dimension=2)`，用质量、初态和力律定义质点，再调用
`model.request(duration="3")` 创建独立候选。弹簧案例检查精确无理频率、解存在、
所有合法轨迹、能量及 Newton／Lagrange／Hamilton 表示对应。信息不足时可以先保存定义，
保留未知量，无需候选；常力和有限粒子模型复用同一核心。

这些能力有明确边界。广义相对论、全部物理学、任意自然语言解题和通用求解器认证
尚未实现。项目没有 Agent 或自主规划循环。

## 与社区共同建设

从[贡献指南](https://github.com/SciMate-AI/PhysHorizon/blob/main/CONTRIBUTING.zh-CN.md)、
[贡献方向](https://scimate-ai.github.io/PhysHorizon/zh/contributing/contribution-map/)
和[外部扩展示例](https://github.com/SciMate-AI/PhysHorizon/tree/main/examples/community_package)开始。
贡献一个可评审的语义组件即可，不必等待整本教材或整个学科完成形式化。

项目区分可发现性与证明、来源事实与建模假设、候选结果与认证结论。
教材引用可选；输入来源和精确证明工件绑定必须保留。

编程助手可以遵循受版本管理的
[开发 Skill](https://github.com/SciMate-AI/PhysHorizon/tree/main/skills/physhorizon-development)
及其[使用指南](https://scimate-ai.github.io/PhysHorizon/zh/contributing/agent-development/)。
[九页中文长文《物理，为什么不能形式化？》](https://scimate-ai.github.io/PhysHorizon/assets/PhysHorizon-zh.pdf)
从现实与模型的区分、视域联络和一个经过验证的建模反例，谈到 AI 时代的科学判断与开源共同体。仓库同时提供
[可编辑源码与构建说明](https://github.com/SciMate-AI/PhysHorizon/tree/main/docs/brief/zh)。

0.23.0开发源码继续增加全局线性流、连续碰撞事件、滚动约束、HJ完全积分、
应变相容充分性和移动材料体／连续体输运。[力学库教程](site_docs/tutorials/mechanics-library.zh.md)
实际检查黏性流方程、两个墙面和精确通量。这些内容复用已有定律和运动对象，
通过同一定理与重放接口使用。分析补证从真实Kepler速度极限推导观测散射角，
并从导数与积分证明Korn不等式，再延拓至光滑梯度的L²闭包。

## 开发与测试

```sh
python -m pip install -e '.[dev,docs]'
python -m unittest discover -s tests -v
python tools/check_design.py
python tools/check_release.py
mkdocs serve
```

需要实际后端的测试：

```sh
physhorizon setup-lean
PHYSHORIZON_REQUIRE_LEAN=1 python -m unittest discover -s tests -v
python tools/check_lean.py
```

[中文文档](https://scimate-ai.github.io/PhysHorizon/zh/)与
[公开架构说明](https://scimate-ai.github.io/PhysHorizon/zh/reference/architecture/)介绍当前接口。
详细工程规格与历史进度保留在
[spec.md](https://github.com/SciMate-AI/PhysHorizon/blob/main/spec.md) 和
[architecture.md](https://github.com/SciMate-AI/PhysHorizon/blob/main/architecture.md) 中。

## 许可证与引用

原创贡献采用 [Apache-2.0](https://github.com/SciMate-AI/PhysHorizon/blob/main/LICENSE)。
依赖保留各自许可证；教材扫描件和缓存不进入发布包。另见
[NOTICE](https://github.com/SciMate-AI/PhysHorizon/blob/main/NOTICE)、
[GOVERNANCE.md](https://github.com/SciMate-AI/PhysHorizon/blob/main/GOVERNANCE.md)
和 [CITATION.cff](https://github.com/SciMate-AI/PhysHorizon/blob/main/CITATION.cff)。
论文或 DOI 正式发布前，不声明不存在的出版记录。
