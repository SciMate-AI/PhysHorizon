# 代码设计与含义

建议先运行[粒子系统示例](micro-macro.md)，再读本页。这里把物理含义与实际对象、函数逐项对应，
让读者能解释一次成功运行，也能判断一次贡献是否正确。

## Bundle 是一个带依赖的问题

`Artifact` 是不可变的语义对象，kind 和 dialect 说明 payload 应如何解释，
输入引用用内容固定其依赖。`Bundle` 汇集这些对象，并指定一个 `evaluation_request`。
它的意义不依赖系统自行猜测一堆公式之间的关系。

在粒子系统构建器中，关键对象如下：

| 对象 ID | 职责 | 不会因此默认得到的结论 |
| --- | --- | --- |
| `scenario` | 原始系统与尚未确定的来源槽位 | 模型数值不会变成观测事实 |
| `context` | 参考系、SI 单位、正的固定质量、二次场选择 | 建模选择不会变成普遍物理事实 |
| `state`、`field` | 明确指定的模型状态与加速度系数 | 没有预先提供未来运动解 |
| `micro_horizon`、`macro_horizon` | 保留的自由度与共同适用域 | 粗粒化表示不必可逆 |
| `micro`、`macro` | 同一实体、状态和场的两个视图 | 名称相似不能代替观测对齐 |
| `claim` | 需要检查的准确投影命题 | 候选计算结果不是证明 |
| `link` | 对齐关系及其依赖的命题 | 不能借用另一个状态的证书 |
| `acceptance`、`request` | 所需证据与可选的调用者预算 | 不产生系统默认物理容差 |

具体构造见
[coarse_graining.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/coarse_graining.py)。
`build_projection` 创建这些对象；`FiniteMomentLink.validate` 检查实体、状态、场、
单位、适用域、理论包和固定内容引用。

## 沿着一次调用理解实现

1. `evaluate(bundle)` 首先执行结构与方言检查。不支持的语义会给出独立执行状态。
2. 显式请求选择注册的适配器；适配器根据目标观测生成必需命题。
3. 精确算术计算候选值与保守界。本例的 `projection_source` 将具体数值、
   闭合恒等式与动能分解放入完整 Lean 命题。
4. Lean 后端检查预期类型、内核证明与传递公理。证明了其它类型，或依赖 `sorry`，都会被拒绝。
5. 误差契约绑定源／目标视图、上下文、适用域、观测、单位、误差界、命题和证书；验收另外计算。

分发逻辑见 [engine.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/engine.py)，
形式化恒等式见
[CoarseGraining.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/CoarseGraining.lean)。

## 物理定律本身也是有类型的命题

下面是 [Kinematics.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Kinematics.lean)
和 [Newton.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Newton.lean)
在已声明的牛顿惯性笛卡尔结构中使用的实际定义：

```lean
structure Motion (n : ℕ) where
  position : ℝ → Vec n
  velocity : ℝ → Vec n
  acceleration : ℝ → Vec n
  position_derivative : ∀ t i, HasDerivAt (fun s => position s i) (velocity t i) t
  velocity_derivative : ∀ t i, HasDerivAt (fun s => velocity s i) (acceleration t i) t

def SecondLaw {n} (m : ℝ) (q : Motion n) (force : ℝ → Vec n) : Prop :=
  ∀ t i, m*q.acceleration t i = force t i
```

`Motion` 保存随时间变化的函数，以及速度、加速度确实是相应导数的见证。
它们不能只是三个名称好看的无关数组。`SecondLaw` 是关于该运动、质量和力的一个命题。
所选模型需要提供候选运动满足定律的证明；这里没有把它写成一个新的 Lean 公理。

在区间内质量为正、合力为零等前提下，独立定理 `Frames.local_first_law`
证明速度不变、位置随时间呈仿射变化。所选参考结构属于建模上下文；
运动参考系和惯性性质在
[Frames.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Frames.lean)
中另外定义。这样，物理陈述就对应到具体对象、前提与可检查的结论。

## 阅读结果时，保持不同含义

| 字段 | 回答的问题 |
| --- | --- |
| `moment_projection.moments` | 计算出了哪些精确值？ |
| `dimensions` | 哪些独立检查完成、失败或仍待验证？ |
| `guarantee` | 请求要求的非预算证据检查是否通过？ |
| `acceptance` | 显式预算是否满足，还是根本没有要求预算？ |
| `overall` | 该请求的全部必需维度是否满足？ |
| `theorem_certificates` | 证明绑定了哪些准确命题、检查器和环境？ |
| `contracts` | 在什么适用域内，哪两个视图的哪个观测满足什么界？ |

`execution_state="completed"` 不等于 `verdict="pass"`。
没有检查器时，精确算术可能已经完成，推导却仍待验证；严格预算也可能失败，
而联络定理仍然通过。这两种情况都应保留已经独立得到的结果。

## 显式修改问题

`with_acceptance(bundle, policy(...))` 创建修改后的不可变 Bundle。
`revise_bundle` 可替换指定 payload，并重新固定下游引用。
语义输入改变后，原评估就属于旧版本。`replay` 先核对已存评估的完整性与输入，
再实际重新执行；重新算一个哈希不能代替重放证明。

## 如何开始自己的贡献

先写清物理命题和有用的观测。复用定理时，按完整类型处理必要前提；
引入新表示或求解器时，先定义语义，再给出显式、可检查的联络。
[独立社区包](https://github.com/SciMate-AI/PhysHorizon/tree/main/examples/community_package)
展示了如何注册资源、构建器、适配器和检查器，而不修改内置目录。
[开发 Skill](../contributing/agent-development.md) 可以引导外部编程助手完成同样的流程。
