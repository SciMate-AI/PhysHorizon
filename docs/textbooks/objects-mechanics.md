# 力学：基础对象、动系、刚体与分析力学

梁昆淼《力学 下册 理论力学》第4版、阿诺尔德《经典力学的数学方法》第4版为主要来源，朗道／栗弗席茨《力学》第5版用于检查与补充。本文保留对象层首批交付的范围：当时核对 38 页、7 组映射；[当前来源记录](local-mechanics.sources.json)已随[后续教材扩展](textbook-mechanics.md)增至 111 页、26 组映射。以下旧批次数量与“下一批”列表按该次交付阅读，当前覆盖及剩余项以新记录为准。教材仅作参考，出处／页码台账不属于形式化的默认验收。

## 物理概念成为实际对象

[Frames.lean](../../lean/PhysHorizon/Frames.lean) 与 [Bodies.lean](../../lean/PhysHorizon/Bodies.lean) 定义以下结构；每种构造的条件进入 Lean 类型或显式上下文。

| 对象 | 已实现语义 |
|---|---|
| `Entity / Scene / System` | 原场景实体身份、场景成员和研究系统边界；`Represents` 要求模型身份与原实体相同且属于场景 |
| `Event n / Galilei n` | 选定平凡化下的 Galilei 时空事件；时间平移、空间平移、正交变换与 boost；证明双向逆、时间间隔及等时距离保持 |
| `Frame n` | 原点的实际运动、时间依赖正交基及其两级导数；构造坐标正逆变换、观察／提升完整运动和动系方程变换 |
| `Frame.IsInertialOn D` | 对所有自由测试运动保持零加速度；实例以导数条件证明。单条粒子轨迹不用于认证整个参考系 |
| `Frame.IsNoninertialOn D` | 一个明确自由测试运动在该系变换后有非零加速度的见证；由此证明非惯性。缺惯性证据不自动得到该性质 |
| `PointParticle n` | 同一原实体、参考系、正质量及带两级真实导数的运动 |
| `Interaction n / FreeParticle` | 相互作用端点与力；外力相对于 System 边界。自由粒子要求声明清单中无外部相互作用，与多个外力平衡分开 |
| `RigidBody n Material` | 任意材料索引、参考位置的单射嵌入、平移与保定向正交姿态；证明任意时刻材料点间距离不变 |
| `MassDistribution n k` | 有限个严格正质量、精确总质量、质心及其实际位置／速度／加速度 |
| `RigidBody.asPoint` | 实际构造质点表示，保留实体、参考系与总质量；运动是各材料点运动的加权质心 |

基准惯性结构由独立 Context 选择，作为 Newton 模型的物理前提；这里不声称从纯数学证明现实存在惯性系。`Frame` 的一般定义要求两级导数存在，没有额外声称第二导数连续；JSON 的多项式原点与三角旋转构造则是光滑实例。

刚体位姿映射到选定基准坐标；材料点和质心轨迹随后变换到刚体对象绑定的观察系。该绑定实际进入构造和投影定理，不能只更换 frame 标签。相对于质量中心的参考构形，其质点运动精确等于在所声明参考系中观察到的位姿原点运动。

## 已收录的教材推导

四个独立安装目录在该批新增 38 项全称命题，沿用无参数 `formal_theorems` 入口。此前的 Newton、中心力、谐振子和一维自然分析力学目录保持其包签名；当时全系统 92 项，其中力学 62 项；当前 213／183 见[新记录](textbook-mechanics.md)。

| 目录 | 数量 | 实际证明与教材对应 |
|---|---:|---|
| `mechanics.frames` | 10 | 局部零合力时速度恒定且位置仿射；坐标逆、距离、三系复合；惯性充分条件、非惯性见证、第二定律运输、角速度矩阵反对称；Galilei 事件变换。梁 §1.2–1.3，阿诺尔德 §2、§27；朗道 §3、§39 核对 |
| `mechanics.bodies` | 13 | 实体映射保持、无外相互作用推出零合力、刚性距离、质心的仿射协变与第二定律、成对内力抵消、刚体到质点的构造、惯量张量对称与作用、转动动能恒等／非负、角动量 `J=Iω`。梁 §1.5.2、§6.1–6.2，阿诺尔德 §28；朗道 §32 核对 |
| `mechanics.analytical_nd` | 12 | 任意有限 Cartesian 维数的真实势梯度和 L/H 偏导；Newton↔Euler–Lagrange、Newton↔Hamilton、Legendre 能量、链式法则、保守能量；线性约束理想反力零虚功、达朗贝尔关系及循环坐标动量守恒。梁 §2.3.2、§3.1、§3.2.1–3.2.3、§7.1，阿诺尔德 §12–15 |
| `mechanics.variational_quadratic` | 3 | 对真实作用量积分作扰动参数的精确二次展开与一阶导数；一维二次势动力学解对所有满足正则性条件的固定端点变分驻值。梁 §8.2，阿诺尔德 §12；朗道 §2 核对 |

`local_first_law` 只要求在给定 `[a,b]` 上满足第二定律和零合力，结论同时给出 `v(t)=v(a)` 和 `x(t)=x(a)+v(a)(t−a)`；区间以外允许另有力学过程。本批不提供跨受力切换事件的自动拼接器。

非惯性方程由 `x_base=o+Rx` 的两次真实求导得到：

```text
a_base = o'' + R'' x + 2 R' v + R a
F_observer = Rᵀ [F_base − m(o'' + R'' x + 2 R' v)]
```

这包含 Coriolis 项的系数 2；角速度矩阵 `RᵀR'` 的反对称性由正交条件求导证明。实例用真实 sin/cos 构造绕 z 轴旋转系，并证明有非零角速度时的非惯性反例。一般矩阵运输已证明；没有把矩阵结果写成未经证明的任意三维角速度向量 ODE。

惯量统一采用 `Iᵢⱼ=Σₐmₐ(δᵢⱼ|rₐ|²−rₐᵢrₐⱼ)`。梁书将正惯量积另行定义，在矩阵中放负号；与阿诺尔德／朗道的惯量算子比较时按这一规则转换。实际核对了此处的非对角符号。

多维分析力学限 `L=m|v|²/2−U(x)` 与 `H=|p|²/(2m)+U(x)`，固定质量、时间无显含。势梯度使用实际 Fréchet 导数。线性完整约束为 `Ax=b`，虚位移为 `Aδ=0`，反力为 `Aᵀλ`；零虚功和达朗贝尔关系在这些条件下证明。循环坐标结果是自然系统的一种守恒推论，未称为一般 Noether 定理。

变分部分使用 Mathlib 的真实区间积分和分部积分，不是给一个名为“action”的代数表达式。已证明二次势方程的解是固定端点变分的驻值路径这一充分方向；没有声称驻值一定是最小值，也没有声称完成任意 Lagrangian 的变分逆向定理。

## 同一物体的两种表示与可执行样例

[对象方言实现](../../src/physhorizon/bodies.py) 通过 `physhorizon.mechanical_objects/0.1` 绑定原场景实体、系统、参考系、相互作用清单、刚体、质点与表示联络。Scenario 中钢球的 mass／shape／material／interactions 仍为 Unknown；建模参数放在独立 Context 与视图中。JSON 构造当前支持三维、1–16 个不同材料点、严格正质量、恒加速度质心候选、静态 SO(3) 或绕 z 轴匀角速姿态。任意输入材料点按实际质量精确重定心。

刚体到质点的联络只对质心位置、速度精确；没有将转动能或接触几何误当成质点可保留观测。有限质量分布是显式模型，不是尚未认证的连续体离散化。给定 body_spin 只证明自转运动学与刚性，没有把它当作满足任意力矩的刚体动力学解。

| 样例 | 认证内容 |
|---|---|
| [同一钢球](../../examples/objects/body.bundle.json) | 原实体→刚体→质点，质心投影、完整无外相互作用清单、局部惯性运动 |
| [加速观察系](../../examples/objects/accelerated.bundle.json) | 同一自由运动在非惯性系中的轨迹与运输后的运动方程 |
| [旋转观察系和刚体](../../examples/objects/rotating.bundle.json) | 真实三角旋转、非惯性见证、刚性与质心投影 |
| [外力平衡](../../examples/objects/balanced.bundle.json) | 合力为零且惯性运动成立；存在外相互作用，故不标为自由粒子 |
| [未知相互作用](../../examples/objects/unknown.bundle.json) | 几何、惯量与投影证明 pass；合外力 Unknown，自由／零合力状态 null，动力学判定 pending |
| [不等质量四面体](../../examples/objects/tetrahedron.bundle.json) | 精确重定心、全部惯量分量、非轴对称质量分布和给定自转 |

未知清单时，候选轨迹的加速度仍可由建模者指定用于检查几何；其含义在 Context 的 `candidate_acceleration` 中明确记录。它不能确定合外力，也不产生第二定律／自由粒子证明。缺检查器时，计算出的候选 frame 分类由 `observer_property_result=pending` 标明，不冒充通过。

```sh
python3 examples/objects/build_bundle.py
PYTHONPATH=src python3 -m physhorizon run examples/objects/body.bundle.json --output /tmp/physhorizon-body.json
PYTHONPATH=src python3 -m physhorizon replay examples/objects/body.bundle.json /tmp/physhorizon-body.json
PYTHONPATH=src python3 -m physhorizon run examples/objects/frames.theorems.bundle.json --output /tmp/physhorizon-frames.json
PYTHONPATH=src python3 -m physhorizon run examples/objects/variational.theorems.bundle.json --output /tmp/physhorizon-action.json
python3 tools/experiment_objects.py
```

独立的 [实际实验](../experiments/objects.md) 包括四组目录、动系／旋转／外力／不等质量／未知／单点／单时刻实例、逐项重放、语义错配与绕过 Python 的错误证明拒绝。精确质心的平移、排列和旋转协变，以及惯量的旋转协变和非负性还经生成式测试核对。所有数值是精确有理数，无默认物理容差。

## 后续物理内容

这批已完成对象层、动系、有限材料刚体运动学／惯量、自然分析力学、线性约束及二次变分原理的规定范围。后续已有一般 Lagrangian／Noether／变分、Euler、完整简正坐标和混合谱、Kepler／HJ、正则变换和连续介质扩展；实际覆盖与未完成项统一见 [力学范围](textbook-mechanics.md)。

教材仅作可选参考，不要求逐条出处／页码或整节清单。后续交付概念、条件、实际证明和可重放实例，不以转录数量表示形式化完成。
