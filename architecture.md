# PhysHorizon 基础架构设计

版本：0.27 / 2026-12-04 / 状态：0.24.0已发布至PyPI，源码标签v0.24.0。已实现 IR、类型/引用检查、插件派发、误差契约与证据 DAG、确定性验收和 CLI 重放；实际 Lean 4.36.0/Mathlib 检查场景与模型构造、统一近似演算、多步动力学／非线性／概率传播、张量／仿射图，以及 Poisson／弱形式／网格／真实训练网络认证。力学库现有741个全称模板；本轮新增光滑电磁场、Maxwell定律、势与规范、本构与界面、Lorentz耦合及可组合Horizon联络，共28个完整命题。全系统805模板、20插件／checker、98声明模块，1280项可发现资源。公共力学构造器已连接通用 Model，提供牛顿配置、独立候选，以及刚体／约束／观察系的可组合入口；电磁场模型沿用同一建模与证据接口。教材只作参考，不要求书名／页码台账或整书 OCR。已实现力学主线及尚未形式化的更广定理在[力学范围](docs/textbooks/textbook-mechanics.md)逐项说明，电动力学实际接口与边界见spec第4.26节。保证无需默认容差；实际接口见 [spec.md](spec.md)。

## 1. 架构结论

PhysHorizon 的核心任务有三项：**形式化物理建模、定律与推导；通过依赖定理和视域联络插件传递适用条件、误差与置信度；在调用方提供标准时确定性地验收结论。**

项目的一项长期原则是：**核心定义尽量少一点，模型和定理通过组合不断生长。** 公共核心承载稳定的建模语义、领域对象和组合规则；具体受力、约束、观察者及近似通过显式构件组合，已有证明沿依赖复用。新增模型先检查能否实例化或组合已有结构，只有出现新的物理语义时才增加核心定义；新的交换语言或认证方法才需要相应适配器。精简核心不要求不同理论共享同一种状态空间，也不能省去必要的适用条件和联络证明。是否复用以实际定义和证明项的依赖为准。

**核心团队负责可复用的形式化基础与跨Horizon联络；领域知识通过理论包和社区持续生长。**
时空结构、对象／场／状态、模型与定律语义、观测和有效域，以及联络与证据组合是优先工作。
教材用于选择基础与检验表达力；逐书收录、解析解大全及专项深定理不作为核心完成条件。
本轮范围决策见第18.3节；历史未证项继续如实保留，但不自动转为当前待办。

实现上采用“Python 编排与交换 IR + Lean 4 小型形式化库 + 外部计算与认证插件”。统一的是标识、引用、量纲、条件、转换契约和证据接口；不同理论保留各自的状态空间、方程语言与语义。已从自由落体闭环扩展到标量多项式和一维 Poisson 候选认证。完整纤维范畴、所有物理领域统一 AST 或通用物理本体不是前置条件。

当前已完成一条多步闭环：反平方重力→常重力→重力参数变化。每步重新检查物理与数学契约，Lean 对具体轨迹/事件建立有限路径并证明总误差，证据沿 DAG 绑定原工件和检查器；两步与三步请求均已实际验收。通用契约代数支持有限兼容标量路径；物理语义桥接按已实现方言逐条扩展。

通用内核没有默认物理容差。调用方可以只检查带量词的定理，也可以输入场景参数后取得误差保证，再按需要提供验收门槛。`guarantee` 保存保证成立的结果，`acceptance` 保存阈值判定；未请求阈值时后者为 null。旧自由落体样例的 10 mm/100 μs 是样例请求策略，定理对任意正 H/R/g 成立，证明和误差表达式不依赖这些门槛。

系统交付观测量结果、多维置信/保证指标，以及逐项和总体的验收判定：

> 在形式化场景 S 和视域 H 内，模型 M 对 Q 给出结果区间 I；建模一致性、定律实例化、推导、跨视域近似与数值计算各项检查得到哪些保证；若请求提供标准，再判断是否满足。

这是一项可执行的目标：输入、依赖工件和策略固定后，评估代码应返回可重放的确定性结果。数学检查可以给出严格成立/反驳；误差和统计维度可以给出有语义的数值及区间。采用的物理定律和视域条件进入判断上下文，由依赖图记录。场景已经明确的理想化属于有效上下文，不需要额外证明其为整个自然界的完整描述。

适用范围通过 Scenario、Horizon 和联络契约表达一次。义务生成器只检查请求及其传递依赖中的条件；若用户请求更广的视域，再调用对应联络插件扩展条件和预算。范围外效应不重复出现在每份结果报告中，也不因它们存在而否决视域内结论。

研究依据、论文、代码入口和项目边界见 [相关工作与来源](docs/research/related-work.md)。本文中的“应、必须”是目标要求；当前实现范围以 [接口规格](spec.md) 和第 20 节进度为准，不代表所有设计与第三方集成已经实现。

四项创新点的当前实现与研究边界见 [实现审计及 FormalScience 对照](docs/research/innovation-audit.md)。已完成参数化模型/场景语义与构造对应、受支持语法的类型与保语义编译、统一证书演算 soundness，以及无精确参考解的 Poisson 残差认证。张量／坐标图与网格、实际训练网络／弱形式及教材续章已增加，边界见第 6.4、15.3、15.4、18.1 节。

系统定位保持为形式化基础设施。自然语言扩展仅是未来的可选输入适配器：文本及来源定位 → 保留 Unknown 的候选 Scenario/Context IR → 显式类型、语义与证明义务检查。核心不依赖语言模型，也不开发 Agent 规划器、自主工具调用循环或自动把候选假设变成事实的接口。

教材收录与具体问题求解相互独立：形式化的 Horizon、基本对象和定律已经足够让使用者自行编写题解及中间引理，再由相同内核检查。本地自写证明的完整样例见 [四球碰撞](examples/contest_collision/README.md)：题目与验收命题独立于交卷代码，证明包含合法解存在、碰撞结果唯一，以及任意合法碰后运动的全局最优性。该样例通过显式本地插件接入现有证据与重放接口；默认 JSON CLI 的支持范围仍以已安装方言为准。

## 2. 研究给出的设计约束

| 研究线索 | 已有能力 | 对 PhysHorizon 的直接影响 |
|---|---|---|
| [Physlib](https://github.com/leanprover-community/physlib)、[HepLean](https://arxiv.org/abs/2405.08863)、[化学物理形式化](https://arxiv.org/abs/2210.12150) | 在明确起点下形式化物理定义、推导和定理 | 复用数学与物理库；形式化定理与场景适用性分别记录 |
| [量纲形式化](https://arxiv.org/abs/2509.13142)、Physlib Units | 类型化量纲、单位和部分物理量运算 | 独立量系统接口；审计不同量纲基底与计算表示之间的映射 |
| [Diagrammatic equations](https://arxiv.org/abs/2204.01843)、[Decapodes](https://arxiv.org/abs/2401.17432) | 方程图、组合、DEC 离散化与代码生成 | 借鉴图式组合；不能把 Catlab 的类型检查当成证明证书 |
| [Modelica](https://specification.modelica.org/maint/3.6/)、[ModelingToolkit](https://arxiv.org/abs/2103.05244)、[FMI](https://fmi-standard.org/) | 方程建模、符号变换、组件交换与协同仿真 | 借鉴组件与端口设计；接口兼容与数值可靠性分别验收 |
| [MIRA](https://github.com/gyorilab/mira)、[SKEMA](https://github.com/DARPA-ASKEM/skema)、[ASKEM AMR](https://github.com/DARPA-ASKEM/Model-Representations) | 本体关联模板、知识抽取与模型交换 | 自然语言先产生带来源的候选 IR，不能直接产生“已验证事实” |
| [Institutions](https://doi.org/10.1145/147508.147524)、[Hets](https://github.com/spechub/Hets) | 异构逻辑、理论翻译与证明义务管理 | Theory Package 声明自己的语言、语义和可信边界 |
| [Abstract interpretation](https://doi.org/10.1145/512950.512973)、[近似模拟关系](https://doi.org/10.1109/TAC.2007.895849) | 保守抽象、行为关系与定量比较 | 跨模型边携带关系、适用域与观测误差；不假定可逆或构成全序 |
| [Isabelle ODE](https://www.isa-afp.org/entries/Ordinary_Differential_Equations.html)、[Gappa](https://gappa.gitlabpages.inria.fr/)、[FPTaylor](https://github.com/soarlab/FPTaylor) | 特定问题的严格数值与舍入分析 | 允许独立认证插件；不同证明内核的结果显式标注，不自动转为 Lean 证明 |
| [DWR](https://doi.org/10.1017/S0962492901000010)、[PINN/PDE 认证](https://arxiv.org/abs/2502.20336) | 目标量误差估计、特定条件下的误差界 | 残差必须连同稳定性、边界误差与积分误差一起使用 |
| [Oden–Prudhomme 建模误差](https://doi.org/10.1006/jcph.2002.7183) | 比较粗细模型并控制目标量上的建模误差 | 将模型选择与近似误差纳入契约，而不只控制求解器误差 |
| [AiiDA](https://arxiv.org/abs/2003.12476)、[PROV](https://www.w3.org/TR/prov-overview/)、[RO-Crate](https://www.researchobject.org/ro-crate/specification/1.2/) | 计算过程、数据依赖与可交换溯源 | 复用计算工作流；额外建立“此证据究竟支持哪个命题”的语义依赖 |

截至检索日，HepLean / PhysLean 的旧仓库重定向至 `leanprover-community/physlib`；Physlib README 说明它由 PhysLean 与 Lean-QuantumInfo 合并形成，并保留不同成熟度的部分。不要在依赖清单中把它们当成互相独立的四套基础库。

## 3. 最小对象模型

### 3.1 四个一等对象

| 对象 | 含义 | 关键边界 |
|---|---|---|
| `Scenario` | 关于研究对象、配置、干预、环境和观察的结构化描述 | 可以不完整、互相冲突或有多种解释；不等于现实本身 |
| `Horizon` | 本体范围、尺度、保留自由度、理想化、参数认知状态和有效条件 | 范围以可引用谓词表达；“小”“低速”“可忽略”不能只写成文字 |
| `ModelView` | 特定 Scenario 与 Horizon 下的理论实例及其数学表示 | 明确桥接：哪个实体映射到哪个模型对象，哪个观测映射到哪个函数 |
| `Claim` | 在明确条件下，关于观测量或模型性质的陈述 | 证据支持这个陈述及其精确版本，不支持整个模型的抽象“可信”标签 |

另外引入 `EvaluationRequest`：指定问题、观测量、参数/时间范围、证据要求和可选误差预算。Horizon 可以给出能力范围；Request 给出本次需求。同一个模型可用于多个目标，无需把每次改变的容差写成模型定律。无参数的定理请求则将适用参数与假设保留在全称命题中。

Scenario 也不可能完全“无理论”：实体划分、参考系、测量协议都可能依赖概念体系。因此 Scenario 支持领域词表和多种解释，但禁止在解析时把匀强引力、真空、惯性系等模型选择伪装成用户提供的场景事实。

### 3.2 开放世界与独立状态轴

下列维度分别保存，不能揉成一个枚举：

```text
Scenario assertion:
  proposition       : TypedProposition
  declared_polarity : positive | negative
  epistemic_role    : user_asserted | measured | estimated | inferred | proposed
  source_refs       : SourceRef[]

Model effect decision:
  effect_ref        : EffectRef
  treatment         : included | approximated | omitted | unresolved
  reason_ref        : ClaimRef?
  obligation_refs   : ObligationRef[]

Evidence assessment:
  claim_ref         : ClaimRef
  outcome           : supports | refutes | inconclusive
  evidence_ref      : EvidenceRef
```

“未提及”是没有相应断言；“不知道”可显式建立未决问题；负断言是一个独立命题。正负断言同时出现时保留冲突、阻止相关已确认结论发布，不通过经典逻辑爆炸推出任意结果。当前新场景方言以 Strong Kleene 三值解释显式有限事实，缺事实保留 unknown；冲突事实拒绝，选择一致上下文后才送入证明器。它不把当前未知关系补成假。

数值参数的目标联合类型包括 `Exact`、`Interval`、`Distribution`、`Symbolic`、`Unknown`；当前 QuantityValue 实现 Exact/Interval/Unknown，有限概率分布另由 probability_space 工件表达。`Unknown` 无数值运算实例；不得默认变成 `0`、均值、真空或独立随机变量。区间须声明报告范围或严格包围等含义与来源；置信/后验区间需要额外统计语义，不能仅凭端点解释。

效应处理进入 ModelView 与 Horizon。评估时按请求计算依赖闭包：已由视域定义处理的因素直接沿用其语义；影响所请求精度的跨视域近似由联络插件给出保证。未被请求依赖引用的因素不生成额外否决项。

### 3.3 领域基础对象、概念与具体物品

第 3.1 节的四个对象组织建模过程；领域内的参考系、粒子、刚体、场和相互作用也需要正式语义。Theory Package 交付类型／结构、合法构造条件、性质和定律。本轮已实现下列力学对象及其 Scenario 桥接，实际接口见 spec 4.17；其他领域随 Theory Package 扩展。

对象身份、模型表示和动力学性质分别记录。Scenario 中“实验钢球 A”的身份、原有属性、来源与 Unknown 不因建模改变；质心平动视图把它构造成质点，转动视图构造成刚体。无需为每种日常物品创建物理基类，也不从“钢球”一词自动推出刚体。

| 领域概念 | 当前正式语义与交付 | 实际边界 |
|---|---|---|
| 实体／场景／系统 | `Entity/Scene/System/Represents` 保存身份、成员和显式模型实体对应；外力相对于系统边界定义 | JSON 对象构造当前为单个原物体的两个表示；组合系统和连续介质后续扩展 |
| 参考系 | `Frame n` 为原点运动、正交基及两级导数，带坐标正逆和完整运动变换 | 通用定理任意有限维；JSON 为三维恒加速原点＋静态 SO(3) 或真实轴向旋转；基准惯性结构由 Context 选择 |
| 惯性／非惯性性质 | `IsInertialOn D` 对所有自由测试运动量化；`IsNoninertialOn D` 提供具体运动／时刻的非零加速度见证；证明运输方程、角速度反对称和坐标复合 | 缺惯性证明不等于非惯性；没有声称任意时空／域上的完整必要充分分类；一般结构只要求二阶可微，不额外要求二阶导数连续 |
| 质点 | `PointParticle n` 实际绑定原实体、Frame、正质量和 Motion | 不把运动学轨迹单独称为完整物理对象；旧 Newton 适配器保持原语义 |
| 相互作用／自由粒子 | `Interaction/External/NoExternalInteraction/FreeParticle/netExternal` 显式定义端点、边界和作用清单；无外相互作用推出零合力 | “多个力平衡”与“无外部作用”分开；未知清单下合力 Unknown、自由／零合力状态 null、定律 pending |
| 刚体／质量分布 | `RigidBody n Material` 为单射材料嵌入、保定向姿态和距离保持；有限 `MassDistribution` 给出正质量、质心运动、惯量、动能与角动量 | 刚体运动先变换到所绑定 Frame；对象 JSON 限有限材料及给定自转运动学。通用目录另有一般力矩 Euler 动力学／主轴变换与部分自由刚体稳定性，尚无连续质量积分 |
| 刚体→质点 | `RigidBody.asPoint` 实际构造，同一实体／Frame／质量、加权质心轨迹与全部运动导数；单独 representation_link 绑定观测 | 仅质心位置／速度精确，不自动保留转动能、形状或接触；有限材料模型不暗含连续体离散化误差保证 |

[Frames.lean](lean/PhysHorizon/Frames.lean) 与 [Bodies.lean](lean/PhysHorizon/Bodies.lean) 实现对象和关系；[bodies.py](src/physhorizon/bodies.py) 将工件编译为实际 Lean 构造，Expected 同时审核实体成员、姿态约束、投影、惯量和适用时的动力学。关系场景解释器原有保持 sort 的约束不变；`PhysicalBody → PointParticle/RigidBody` 使用显式构造证明，没有把类型检查放宽为任意改标签。

[对象样例](examples/objects/body.bundle.json) 以及加速／旋转系、平衡／未知作用、不等质量四面体覆盖首批验收条件。未知清单可以检查指定候选运动的几何和质心投影，但不生成合外力／第二定律证明。输出分类与数值须连同 construction_result／law_result 读取，缺后端保留独立结构通过。

目标链已在本力学子集中实现：`Scenario 实体 → 显式建模解释 → 领域对象 → 定律实例 → 推导与证据`。沿其扩展的 [教材记录](docs/textbooks/objects-mechanics.md) 另交付多维自然 Lagrange／Hamilton 系统、线性约束和真实二次作用量变分，精确范围与余下章节分开记录。

### 3.4 来源事实、建模选择与求解结果

当前新增 `StatementLedger` 将 given／observed、model_assumption、unknown、candidate、derived 独立记录，并检查显式依赖的传递角色约束。来源事实不得回指解，建模前提不得依赖求解结果；未知定律可保留为 unknown，候选定律与状态不自动成为已知条件。账本只审核已声明依赖，不理解自然语言或证明证据，实际证明仍进入 Claim／checker 链。

四球实例已分成 Scenario／Model／Problem／Submission：Scenario 只存来源构形和初态；Model 显式声明 Dynamics 及教材冲量／无外力实例；Problem 定义对所有合法解的观测目标；Submission 提出碰后候选并证明。旧交卷仍兼容，额外证明较强规格蕴含一般观测目标。

[Behavior.lean](lean/PhysHorizon/Behavior.lean) 以非空合法行为集合表达结果：完整状态可以不唯一，所问观测仍可唯一或有界。多候选定律只有在所有允许定律都满足共同观测性质时才得到共同保证；未选定律不能任意推出答案。未来边界观测允许作为有来源输入，不能仅凭时间标签判定信息泄漏。详见 spec 6.6。

### 3.5 少数核心、可复用理论与常用配置

已交付质点／粒子系和刚体／约束／观察系两批公共构造，后续理论沿这些依赖扩展。现有 751 个模板是已固定完整类型的定理、引理与实例的目录，不是 751 条基本原理，也不是 751 种需要用户逐一选择的建模方法。降低新模型的重复工作，应靠参数化定义与通用已证规则；已有推论仍是有用的库内容，不必为减少目录条数而删除。

| 层次 | 当前可复用基础 | 公共入口与余下工作 |
|---|---|---|
| 建模语义 | `Model` 的场景解释、独立假设、Horizon、定律、观测与合法行为；`CertifiedObservation` 的非空性与全行为保证 | `Context.withLaws/pullback/restrict` 接通 `Particle/ParticleSystem/Rigid.model` 及 `constrainedModel`；JSON 定义／初态与候选／结果独立 |
| 领域对象与定律 | `Entity/System/Frame/PointParticle/RigidBody/MassDistribution`、真实导数的 `Motion`、Newton／Lagrange／Hamilton／Euler 定律谓词 | `Kinematics` 独立且保留原命名空间，`Particle.asObject/Rigid.asObject` 复用原物理对象；约束复用 `Constraint`，观察系复用 `Frame`。其它理论及旧适配器继续迁移 |
| 通用推导 | 导数运输、坐标拉回、Newton／EL／d’Alembert 对应、Noether、局部解与唯一性、残差稳定性 | 任意已给实际梯度的势能获得 Newton／Lagrange／Hamilton 双向联络；理想约束与可微观察系复用同一上下文及定律运输，具体证明沿用旧解与守恒定理 |
| 视域联络与证据 | `Refinement/Approximation`、关系及误差组合、实际质心投影／动态闭合／记忆消元 | 粒子系与刚体的质心联络要求合力闭合；刚体→质心→观察系使用 `Refinement.comp`。更多近似／记忆联络接入公共模型仍属后续 |
| 面向使用者的配置 | `newtonian()` 生成有版本、默认项／覆盖项的确定性配置，`particle/particles/rigid_body` 构造定义，`constrained/observed_by` 组合构件，`request` 另建候选与请求 | 已支持常力、正刚度各向同性弹簧、恒外力有限粒子系、仿射约束、笛卡尔／轴向观察系及稳态轴向刚体候选；其它力／参考结构可用 Lean，JSON 编译范围见 spec 4.22–4.23 |

新 **Model** 通常是定义／构造：给出状态或行为空间、参数、定律条件、观测与场景对应。关于它的结论才是 `theorem`；新的 **Theory Package** 是概念、结构、定律模式、构造器、已证结果和联络的集合。采用新的物理定律意味着在该模型中使用显式条件，不需要新增全局 Lean 公理。仅实例化旧模型或推论时，也不要求创建新插件／checker；交换语言或认证方法变化时再增加对应适配。

复用已有可执行实例：`TopQuadrature.nutation_equation` 直接调用 `HeavyTop.conserved_quantities`；`MemoryLink.particle_projection_memory` 把通用隐藏振子消元定理用于 `MomentDynamics` 已有真实质心与内部运动；`Coordinates.naturalJet` 对任意具有实际导数的势能构造自然 Lagrangian，`natural_euler_lagrange` 证明其与 Newton 方程的对应。后续章节应沿这些依赖继续证明，而非复制前章或把所需结论当成输入。

常用配置要求如下。首个已实现入口为 spec 4.22 的牛顿惯性 Cartesian SI 子集；其余理论／时空配置继续扩展：

1. 用户选择“牛顿力学”，即可采用其绝对时间、Euclidean／仿射空间、惯性参考结构和动力学语义的公共配置；默认展示可用三维 SI 坐标。参考系选择与单位约定是可覆盖的配置，不能据此把任意运动观察者都判成惯性系。
2. “牛顿力学”之下可选质点、有限粒子系、刚体等构造配置，也可提供常重力等常用子配置。刚性、保守力、相互作用清单或具体引力模型来自所选子配置或显式输入；质量、初态、未知力可按问题保留符号／Unknown，不要求一开始求出轨迹。
3. 配置确定性展开为既有或后续支持方言的 Context／Horizon／Model 工件；记录所选配置、版本、展开选择及覆盖项，绑定实际内容。它们是用户采用的建模条件，不回填为原 Scenario 的观测事实。展开发生冲突时报告，不按优先级静默抹去来源事实。
4. 选择常用配置不增加确认流程；正常使用者只需选择理论和对象、填写题目给定条件及所问观测。公共接口负责复用定义与生成义务，证明器负责检查，核心无需 Agent。配置本身不隐含解存在、守恒结论、碰后状态、误差保证或系统默认物理容差。

验收重构的标准是：新模型实际需要补多少定义和证明、旧定理是否在实际证明项中复用、同一模型能否经公共入口切换表示并生成联络证据，以及旧输入／证书兼容性；目录条数不作为重构成效。当前 `TheorySignature` 仅比较名称签名，定理匹配支持一次应用，不等于已经提供语义包继承、通用场景实例化或多步自动推理。

## 4. 系统结构与数据流

```mermaid
flowchart TB
  U[自然语言 / 文献 / 测量 / 现有模型] --> P[候选解析与来源定位]
  P --> S[Scenario IR 与未决问题]
  S --> B[Horizon 与 ModelView 构造]
  T[Theory Packages] --> B
  R[EvaluationRequest] --> B
  B --> M[Physical Model IR]
  M --> A[Mathematical IR]
  A --> N[Numerical IR]
  N --> X[外部求解器与数据服务]
  M --> O[验证义务生成器]
  A --> O
  N --> O
  O --> V[证明 / 认证 / 估计 / 反例插件]
  X --> C[结果与语义对应检查]
  V --> C
  C --> E[Evidence IR 与证据依赖图]
  E --> Q[有条件结论与可追溯报告]
  E --> B
```

有两种不同的图：

1. **模型关系网络**可以有环、双向关系和多条转换路线。不同路线的结果、条件与误差可能不同。
2. **某次结论的证据依赖图**是有向无环图。校准、求解、验证迭代通过新版本展开，不能让结论间接成为自己的证明或独立验证数据。

不要强制七层 IR 成为一条只能向下的编译流水线：数学检查可以反过来要求修正模型，实验可以否定 Horizon；解析解可以绕过 Numerical IR；外部已有模型可从适当层导入，但缺少的语义桥接必须成为未决义务。

## 5. 七层 IR 的职责和最小字段

| 层 | 最小内容 | 必须进行的检查 |
|---|---|---|
| Physical Ontology | 命名空间、概念签名、实体/场/相互作用/过程引用、QuantityKind、时空与参考系概念 | 标识与签名一致；概念映射有来源；不从本体标签推出物理定律 |
| Scenario IR | 实体与关系、场景断言、观察/测量协议、环境、配置、初始状态描述、来源片段、缺失项与冲突 | 不补齐未知事实；数据、估计和建模建议分开；几何与参考系选择可追溯 |
| Horizon IR | 理论包、尺度谓词、保留自由度、效应处理、假设、参数范围、失效条件、可支持的观测/精度 | 条件类型正确；范围非空或明确待证；不能因模型名称直接认定适用 |
| Physical Model IR | 系统/子系统、状态与参数、定律实例、本构关系、端口/耦合、理想化、Scenario 解释映射 | 量纲、量种、参考系、因果/守恒接口；定律前提与 Package 版本 |
| Mathematical IR | 类型化表达式 DAG、函数空间、微分/积分、约束、强/弱形式、IC/BC、观测算子、语义引用 | 定义域、正则性、可解性、边界与初始条件、推导等价或近似关系 |
| Numerical IR | 网格/几何、函数空间、离散算子、求积、时间推进、线性/非线性求解、容差、精度、事件定位 | 离散问题与连续问题对应；容差含义；稳定性/CFL；重构和误差来源 |
| Evidence IR | Claim、Obligation、Artifact、检查运行、假设依赖、数据/模型版本、证据方法与输出 | 精确命题绑定、检查器身份、条件覆盖、证据新鲜度、矛盾与独立性 |

所有节点共享一个小型 envelope：

```text
ArtifactEnvelope {
  schema_uri, schema_version,
  artifact_id, content_digest,
  kind, package_refs[], input_refs[],
  payload, source_refs[], created_by
}
```

`artifact_id` 是逻辑标识；`content_digest` 绑定某个不可变版本。逻辑名称可以指向新版本，证书只能引用精确 digest。日期、作者、位置等审计元信息与语义负载分离；二者各有哈希，避免更新时间使数学内容无意义地失效。元信息若影响命题含义，例如测量日期，则必须进入语义依赖。

首期公开 JSON Schema 作为交换格式契约，Python 严格解析器执行结构、引用、类型和数据流检查；现已接入 Lean 后端检查选定的形式化命题。**通过 JSON Schema 仅意味着符合交换格式**。SHACL 或 OWL 的一致性也不等于动力学正确。[SHACL](https://www.w3.org/TR/shacl/) / [OWL](https://www.w3.org/TR/owl2-overview/) 作为可选知识图谱接口，不作为数学推理内核。

v0.1 envelope 的落地字段名为 `id/dialect/input_refs/payload/digest/metadata`，精确规则见 spec。领域对象先共用该 envelope，保留独立 payload；尚未实现的七层语法不提前创建空壳模块。

## 6. 类型与表达式内核

### 6.1 物理量

```text
QuantityType = {
  dimension_basis_ref,
  rational_exponents,
  quantity_kind_ref,
  scalar / tensor / differential_form shape,
  frame_or_bundle_ref,
  value_space: linear | affine
}
```

单位是值的表示方式；量纲、量种和空间类型决定合法运算。能量与力矩量纲相同，仍需量种约束；位置是仿射点，位移是向量；绝对温度与温差不能共享所有运算。向量必须明确参考系，角度/弧度的语义也不因 SI 中无量纲而丢失。

当前交换与物理数值运算使用精确字符串/Fraction，不接收 JSON float。字面量 `9.80665` 可以是定义常数，也可以是报告值，认知角色由参数节点决定。单位维度已实现 SI 七基本量及常见派生单位；隐式缩放/仿射换算未实现。后续外部浮点工件须独立声明精度和误差语义。自然单位制、CGS、ISQ 之间的基底变换必须显式声明；不能因设置 `c = 1` 静默抹除量纲。

Physlib 当前 Units 源码支持可参数化基底，默认包含长度、时间、质量、电荷、温度的五个生成元，并指出这不是 SI/ISQ 基本量全集；其部分单位接口仍为实验性。首期以自己的交换层 `DimensionBasisRef` 隔离后端差异，选择一个实现桥接，而不是复制多个单位库。

### 6.2 表达式与语义

最小 Mathematical IR 包含 `Var`、精确常数、`Add/Mul/Pow`、函数应用、导数、积分、等式/不等式、量词、受约束域和函数空间引用。每个扩展算子带完整限定名、签名与语义版本。公式字符串、LaTeX 和 SymPy 对象均为视图或适配器对象，不是跨工具唯一语义。

标量 ODE 子集保持原入口；张量/实仿射坐标图与多单元区间网格已通过独立方言扩展。一般 PDE 的 `FunctionSpace`、`Trace`、`WeakForm` 与一般流形/量子算子继续按需增加，不要求各领域共享某个“宇宙状态数组”。可参考 [UFL 的不可变表达式节点](https://github.com/FEniCS/ufl/blob/main/ufl/core/expr.py)，但不把 UFL 直接作为所有理论的语言。

交换与 Lean 的桥接需要两层保证：

1. schema/类型通过，不代表 Python → Lean 编译器语义正确。
2. 首期采用小型、可审计的受限 AST 解码器；让 Lean 在深嵌入 AST 的解释上陈述和检查定理。命题声明、AST digest 和参数环境一起进入证书。优化过的原生表达式需附桥接定理。

Lean 内核证明的仍是其解释后的命题。自然语言到场景、外部本体到内部概念的忠实度属于单独的语义检查义务。

当前已经实现 [Syntax](lean/PhysHorizon/Syntax.lean) 的实数标量代数 AST 解释及 [Bridge](lean/PhysHorizon/Bridge.lean) 的方程 RHS、`mu` 参数和 `Δg` 对应定理。Python 解码器只接受白名单变量/构造器和精确字面量；动态输入不会成为 Lean 源码。导数、初值与事件仍由固定领域模板核对，再对应到 Lean 的轨迹谓词；完整通用 ODE AST 的编译正确性尚未实现。

### 6.3 已实现的场景、模型与类型语义

[Scenario.lean](lean/PhysHorizon/Scenario.lean) 定义 Theory Package 参数化的多类型关系签名、grounded Formula、HasType 与指称 World；证明 typecheck_correct、compile_typed、compile_semantics 和 elaborate_sound。[Typed.lean](lean/PhysHorizon/Typed.lean) 定义 SI 七维整数指数的标量项、可判定类型推断及 sound/complete，解释值域为实数；[Syntax.lean](lean/PhysHorizon/Syntax.lean) 另有代数项替换解释定理。

[Modeling.lean](lean/PhysHorizon/Modeling.lean) 将 Model State Observable 定义为场景解释、假设、视域、定律和观测；realizes 要求它们同时成立，behavior 收集可实现观测。builder_correct 证明实体解释编译后的实现等价于原场景的拉回语义及独立上下文。Refinement 保持实现/观测并推出行为包含；Approximation 用非唯一关系、源实现总覆盖和误差界，证明行为近似及联络组合，不会以空关系给出空泛保证。

运行时 [modeling.py](src/physhorizon/modeling.py) 接受形式化关系 JSON、实体解释、带来源的事实/未知参数，以及坐标/状态多项式、带单位的定律和视域约束。逐输入生成 Lean 公式/原始项，检查类型、编译语义、解释等式、导数、全域定律/约束；对所有满足显式事实的世界证明实现，并给出非空见证。域本身也进入模型 horizon，不只写在调用方描述中。具体接口见 spec 4.8。

当前前端是形式化 JSON，模型构造器限标量多项式与一阶导数；Lean 模型与关系按任意状态/观测类型参数化。它提供可扩展的语义内核，新增理论仍须定义自己的概念与构造器，不把任意物理对象自动压成现有标量 AST。

### 6.4 已实现的张量和光滑仿射坐标图

[Geometry.lean](lean/PhysHorizon/Geometry.lean) 定义 `Vec n`、`Mat n`、`AffineChart n`：每张图带两个矩阵逆等式，coord(x)=Ax+b。证明双向逆、C∞ 光滑性、真实 Fréchet Jacobian、transition 光滑性和 cocycle。运行时 [geometry.py](src/physhorizon/geometry.py) 接收维数 1…4、2…4 张全局图、全部有向 transition；每条输入变换重新证明等于图复合，所有三图复合都进入实际审核命题。

张量分量包含维数、显式 up/down 指标、SI 单位和源/目标坐标图，支持秩 0、1、2 的所有指标组合。转换矩阵 J 由图语义决定，并证明是所选 transition 的 Jacobian；逆变使用 J，协变使用 J⁻ᵀ。每个目标分量重新计算并由 Lean 检查。通用定理证明 dual pairing、协变二阶双线性值、混合 trace/作用的坐标不变性；`contractType` 只接受对偶指标并保持物理量纲。

这提供一般流形的一个有实际形式语义的子集：普通 ℝⁿ 的全局光滑仿射 atlas。一般局部图、非线性 transition、曲率/联络、度规升降指标和高阶张量表达式仍需独立方言扩展。系统不会把无后端的结构通过结果标为已形式化认证。[样例](examples/geometry/bundle.json) 含三张带偏移的图和七种张量声明。

## 7. Theory Package

一个 Package 是版本化、可测试、可被引用的理论扩展，而非一组自然语言提示词。

```text
TheoryPackage {
  package_id, version, digest, compatible_ir_versions,
  dependencies[{package_id, version, digest}],
  concept_signatures, operator_signatures,
  mathematical_semantics,
  law_templates, applicability_predicates, dependency_theorems,
  model_builders, transformation_templates,
  obligation_generators, checker_capabilities,
  assumptions_and_axioms, trusted_components,
  conformance_examples, citations, licenses
}
```

例如 `classical.particle@0.1` 提供粒子、质量、位置、牛顿动力学、匀强引力和球对称引力模板；它声明哪些属于模型定律，哪些是定理以及它们的依赖。定律有形式化陈述和适用域，实例化规则检查当前场景与参数是否满足前提；推导逐步引用这些定律和依赖定理。采用牛顿视域是合法起点。

依赖定理是可执行证书链的组成部分：`前提 P → 结论 C + 误差/概率契约`。当所需前提已由当前上下文或已检查证书提供时，检查器实例化定理、消解依赖，产出本次 Claim 的证书。物理定律、实例化正确性、数学推导和数值实现因此都能有独立检查结果。

Package 代码和定律模板产生的义务必须可枚举、可检查。LLM 可以建议新增义务或候选证明，不能静默删除 Package 要求的检查。插件生成器若未经形式化，其**义务覆盖完整性**依然是可信边界，不能因最终某个命题通过 Lean 就声称“整个建模过程已形式化”。

包之间的依赖与命名空间冲突要拒绝隐式合并；相同术语、不同定律或不同单位基底通过显式映射关联。包升级导致语义变动时生成新 digest 和受影响证据清单。

当前落地的 `TheorySignature` 给概念、定律、定理与观测名称提供版本化签名及增删比较；它没有宣称检查全部算子类型或语义等价。实际语义仍由固定方言与定理完整类型绑定。[无参数定理请求](examples/library/bundle.json) 已对六项全称定理执行真实内核/类型/公理检查，可以作为后续包收录入口；新增模板需要实现适配器并做相同审核。包收录步骤见 [准入清单](docs/library-admission.md)。

### 7.0 已实现的可复用资源层

[discovery.py](src/physhorizon/discovery.py) 统一索引概念、定律、定理、模型构造、联络和计算：当前735项，其中478项为带完整Lean命题／证明的定理。描述对象绑定包／实现版本，调用方通过普通Python／CLI显式注册、查询和构造请求。概念／定律的签名描述不是新增证明，搜索命中不代表适用。

[Discovery.lean](lean/PhysHorizon/Discovery.lean) 对模板实际导出完整类型、隐式参数、命题前提和结论；应用接口执行一次Lean统一／apply，局部假设不能满足的条件作为义务返回，完成后才产出内核／类型／公理审计证书。新后端重放重新执行。词元搜索、单次应用和有限契约路径枚举均有明确边界，不含agent、自动选律或自动多步规划。

显式prepare覆盖全部单定理、五类精确教材模型与有限矩投影；其他已索引适配器按各自接口使用。路径枚举仅对调用者提供的精确兼容契约进行，证据仍须实际验证。示例见[资源复用](examples/reuse/README.md)，接口见spec 6.5。

### 7.1 视域联络插件

视域联络插件把一条已定义的模型关系执行成可验收的转换：

```text
HorizonLinkPlugin {
  source_horizon, target_horizon,
  applicability_predicate,
  parameter_and_observable_maps,
  dependency_theorem_refs[],
  domain_certificate, error_and_confidence_contracts,
  instantiate_and_check(context, request),
  compose(previous_link_certificate)
}
```

一次调用完成：匹配源/目标及观测量 → 检查参数域 → 实例化依赖定理 → 计算误差或概率保证 → 返回带 digest 的联络证书。多条联络通过第 9 节规则组合，结果直接输入第 10.4 节的判定器。插件因此承担从模型网络到确定性结论的实质工作。

视域内命题只需当前定律和上下文；跨视域精度声明需要相应联络。是否要求某条经验适用性证据由 Request 指定，不能把所有视域内任务统一变成无限向下的现实验证任务。

### 7.2 已实现的微观—宏观联络及其验证义务

跨 Horizon 的联络是核心物理命题：需要证明投影如何作用于状态、动力学和观测，而不仅是两套公式有接口对应。本轮 [CoarseGraining.lean](lean/PhysHorizon/CoarseGraining.lean) 交付有限正质量粒子到质心／矩的实例，统一 [JSON 插件](src/physhorizon/coarse_graining.py) 认证指定微观状态的实际投影和误差。任意有限粒子的动力学定理另经已安装全称目录验收。

对外加速度场 `a+bx+cx²`、总质量 M 和质量加权质心 X，从逐粒子第二定律与成对反对称内力实际推出：

\[
\ddot X=a+bX+cX^2+c\,\operatorname{Var}_m(x),\qquad
T_{\rm micro}=\tfrac12M\dot X^2+\tfrac12M\operatorname{Var}_m(v).
\]

线性外场 c=0 时质心方程精确闭合；二次场的闭合误差由方差决定。给出全时段方差上界 B、共同状态管、场的 Lipschitz 界与初态对齐后，`center_flow_bound` 用 Grönwall 将残差 `|c|B` 传到实际轨迹差。这是选定相空间坐标及范数的数学保证；形成分别带 SI 单位的位置／速度 JSON 契约还需相应编码。调用方不能用单时刻方差替代全时段条件。

联络并不默认存在：`nonlinear_closure_not_identifiable` 给出同一保留质心、不同方差的两个微观态；`equilibrium_cloud_laws` 进一步构造满足全时间微观律的静止粒子，证明朴素宏观律不成立。它指出必须增加宏观状态、引入闭合关系或接受误差。`coupled_center_exact` 则证明任意合法两粒子弹簧运动的质心精确满足独立振子方程，不需重建被丢弃的相对运动。

每条新联络应逐项交付：同一对象与观测对齐、实际投影／关系、源动力学到目标动力学的推导、所需闭合前提及其范围、误差或失败事件、非空解／适用性见证、失效反例，以及证据组合／重放。微观—宏观不是唯一方向；相对论低速／弱场极限、连续体极限、热统／动理学／流体和 EFT/RG 后续按这份义务清单建设，尚无自动通用联络器。

### 7.3 理论冲突、实验判别与候选新范式

系统可以形式化检查冲突。先对齐同一实验协议、可控条件、参数域、时间／参考系和观测量，再求两理论的预测集合及误差。`incompatible_predictions` 已证明：若 `|p−q|>ε₁+ε₂`，不存在同时落入两个预测带的同一观测。`incompatible_coverage` 在共同概率空间上证明，此时两份覆盖保证的失败概率之和至少为 1，无需假定独立。数值或证明候选被检查器拒绝本身仍不构成物理反证；这里的否定结论有独立 Lean 证明。

预测带不相容只证明两组声明无法同时成立。要判别哪组与实验不符，须加入测量协议／误差及校准数据依赖；要定位责任，须沿证据图回到理论定律、联络／闭合假设、参数或数据处理。新理论也可能在旧 Horizon 上重现旧预测、在扩展域产生不同预测，这应记录为条件极限联络与区分实验，而不强行合并为同一组全域公理。

相对论方向的后续判别例可从参考系变换入手：Galilei 变换给出 `u′=u−v`，若对齐的光速观测要求两个惯性系均为 c，则对非零相对速度，相关声明不能同时精确成立；有误差时应比较实际预测带是否分离。这里应输出被共同使用的假设及不相容命题，而非仅报告推导失败。该物理实例和 Lorentz→Galilei 的低速误差联络仍是待实现目标；当前通过的是通用预测带定理及人工构造的精确实例，没有宣称已经从真实光学实验发现相对论。

未来外部 LLM Agent 可以提出候选理论／联络、寻找反例和区分实验，再交给本系统确定性验证。有限数据通常不能唯一决定理论，未观测条件也无法凭数据全集名称消失；因此可以辅助发现并认证不相容性，不能保证自动发现相对论或唯一正确的新框架。本轮保持形式化基础设施范围，没有开发 Agent；真实实验数据的覆盖认证器和相对论—牛顿联络仍待实现。

## 8. 模型关系网络及数学结构

### 8.1 转换契约

```text
Transformation {
  source_view_ref, target_view_ref,
  kind: exact | abstraction | approximation | calibration | discretization,
  parameter_relation, state_or_trajectory_relation,
  observable_alignment,
  precondition, source_domain, target_domain,
  error_contract_refs[], loss_of_information,
  obligation_refs[], evidence_refs[]
}
```

关系可以连接状态、轨道、解集或概率分布；不是所有边都有总函数实现。GR → Newtonian 与 Newtonian → 匀强引力应是不同转换，各自有极限/尺度和观测对应；“同一场景”本身不构成误差定理。

每条关系还必须声明量词与覆盖方向：对请求范围内的每个源状态/解，是否存在满足条件的目标见证，或是否要求所有允许见证都满足结论。仅证明“关系中的每一对误差小”可能因关系为空而空泛成立。非空性、所需覆盖性与目标解存在性应生成独立义务；部分关系要明确未覆盖的请求输入。

### 8.2 何时使用哪种数学结构

| 结构 | 合适用途 | 使用前提和限制 |
|---|---|---|
| 带类型有向多重图 / 关系 | 第一版的 ModelView 网络与一对多对应 | 最小实现基础；每种边明确其自身语义 |
| Galois connection | 区间、状态集合等偏序域上的保守抽象 | 必须给出偏序、单调映射 `α, γ` 与伴随律；不是任意物理粗粒化都会满足 |
| Simulation / approximate simulation | 源轨道能由目标轨道模拟，观测偏差受控 | 需要初态、动力学、输入、时间和输出对应；对称性不能自动假定 |
| Lens | UI/数据库视图与模型参数的有约束更新 | 需要 `get/put` 与相应律；微观重建可能要隐藏补充状态或集合值解，不提供默认唯一逆 |
| Profunctor | 已定义范畴之间具有左右作用的关系化接口 | 单纯二元关系先使用 Relation；没有作用与一致性证明时不标成 Profunctor |
| Indexed category / fibration | 研究 Theory/Horizon 变化时模型如何重新索引 | 必须先定义基范畴、重索引和相应律；不是第一版实现依赖 |
| 度量富集结构 | 对同类条件和观测，研究转换组合与误差代数 | 非扩张/灵敏度条件、度量及单位先明确，不能仅因边带 epsilon 就宣称成范畴 |

纤维化的基础参考是 Jacobs 的 [Categorical Logic and Type Theory](https://www.cs.ru.nl/B.Jacobs/CLT/bookinfo.html)；开放动力系统的多方向组合可进一步研究 Myers 的 [Double Categories of Open Dynamical Systems](https://doi.org/10.4204/EPTCS.333.11)。二者提供数学研究路线，当前实现先保存所需数据与局部证明义务，不预先假定整套公理已经满足。

“模型范畴”容易与 Quillen model category 混淆。本文使用“模型关系网络”或“理论内模型范畴”；没有弱等价、纤维化、余纤维化等公理时不使用 Quillen 意义的名称。

例如具体状态集合 `C = P(X)` 与区间域 `A`，可令 `α` 为区间包、`γ` 为取区间内状态。若满足

\[
\alpha(S)\sqsubseteq a\iff S\subseteq\gamma(a),
\]

就得到保守抽象。它确保不漏掉具体状态，不确保区间足够紧，也不确保模型与实验相符。

## 9. 可组合的误差契约

### 9.1 误差必须属于一个具体命题

```text
ErrorContract {
  compared_artifacts,
  observable_alignment,
  metric_or_seminorm, output_unit,
  quantified_domain, time_window, parameter_relation,
  assumptions,
  bound_expression,
  guarantee_kind,
  sensitivity_or_modulus,
  probability_context?,
  evidence_refs
}
```

`guarantee_kind` 至少区分 `deterministic_bound`、`validated_enclosure`、`asymptotic_order`、`a_posteriori_estimate`、`frequentist_coverage`、`bayesian_credible_region` 与 `empirical_error`。`O(ε²)` 没有给常数和有效域，不能和 `≤ 0.01 m` 一样执行预算验收。

不同状态空间的模型可以通过公共观测空间比较。给定可接受配对关系 `R(a,b)`，契约陈述：

\[
\forall(a,b)\in R\cap D,\quad
d_Y\bigl(q_A(a),q_B(b)\bigr)\leq\epsilon(a,b).
\]

若缺少同一观测量的对齐、统一单位或共同有效域，组合器必须拒绝相加。

粗粒化还可能产生记忆核、噪声和依赖初始分布的项；不能假定投影后的状态仍满足自治 Markov ODE。参见 [Zwanzig 的记忆效应工作](https://doi.org/10.1103/PhysRev.124.983)。Transformation 应允许历史/轨道关系与随机过程语义；首期对不支持的记忆模型明确返回 `unsupported`，不擅自封闭成低维 ODE。

### 9.2 组合规则

**相同观测空间中的三角组合。** 若两个契约通过同一个中间见证 `b` 连接，则在关系复合 `R_AB ; R_BC` 上：

\[
d(q_A(a),q_C(c))\leq\epsilon_{AB}(a,b)+\epsilon_{BC}(b,c).
\]

边际上“存在某个 b”不能被偷换成两个不同的中间对象；参数映射与中间版本必须匹配。对变量界取上确界时要包含其计算/证明义务。

**经过下游敏感映射。** 若 `\|f(x)-\hat f(x)\|≤ε_f`，`g` 在覆盖二者输出的区域为 `L_g`-Lipschitz，且 `\|g(y)-\hat g(y)\|≤ε_g`，则：

\[
\|g(f(x))-\hat g(\hat f(x))\|\leq L_g\epsilon_f+\epsilon_g.
\]

`L_g` 的单位由输入/输出量决定；不能把不同单位的误差直接相加。更一般可用单调模连续函数 `ω_g(ε_f)+ε_g`。

**动力学误差。** 在共同不变区域内、向量场满足 Lipschitz 常数 `L≥0`、缺陷上界 `δ(s)` 时：

\[
\|e(t)\|\leq e^{Lt}\|e(0)\|+
\int_0^t e^{L(t-s)}\delta(s)\,ds.
\]

状态包含不同单位分量时先选择有量纲权重的范数或无量纲化。长时间混沌问题可能得到极松界，应改为验证统计量、吸引集或有限时间观测，不能把误差放大藏在“近似有效”中。

**概率误差。** 两事件在同一概率空间与参数条件下分别以至少 `1-δ₁`、`1-δ₂` 成立，可由 union bound 得同时成立概率至少 `1-δ₁-δ₂`，无需独立性。平方和/RSS 需要相应独立或相关性模型；非线性传播不能只保留一阶协方差而忽略余项。贝叶斯可信区间不能自动解释为重复实验覆盖率；多个后验区间也不能仅凭相同 `95%` 标签组合。

### 9.3 误差预算与重复计算

误差来源可包括模型理想化、参数/测量、边界/几何、离散化、迭代求解、求积、事件定位、浮点和代理模型。每一项保存来源 ID 与依赖，防止已包含离散/舍入的认证包围又被重复计入。模型差异通常不能无条件和经验分布混成一个确定性总界。

预算由请求的视域和观测量定义。若误差具有经检查的区间 `[L,U]`，容差为 `τ`，则 `U≤τ` 得到 `within_budget`，`L>τ` 得到 `exceeds_budget`，其余为 `inconclusive` 并可请求细化。仅有宽松上界 `U>τ` 时，不能据此声称实际误差超限。未完成的检查用执行状态 `pending` 表示；有证据支持的其它维度仍可独立通过。

### 9.4 已实现的有限路径与证据组合

运行时 `horizon.scalar_triangle_chain` 接受有序、固定版本的步骤请求，逐一派发联络插件，收集真实检查产生的契约。组合前核对相邻 source/target 的工件及 digest、相同 context/domain、观测与单位、度量和保证语义；不允许重复误差贡献。该重力链入口仍要求完全相同的域引用；独立闭区间限制接口及多项式证明见第 9.5 节。任一不相容项抛出结构错误。

[contracts.py](src/physhorizon/contracts.py) 的 `compose_chain` 用 Fraction 依序精确相加；它是独立代数接口，不自行解除前提。[Composition.lean](lean/PhysHorizon/Composition.lean) 定义归纳命题 `BoundedPath a b errors`，每个 `cons` 要求前后两边使用完全相同的中间实数，`BoundedPath.bound` 证明任意有限路径的 `|a-b|≤sum(errors)`。当前实际组合后端还在每次请求中证明各边的物理界、平方根包围和有理数总和，再将存在性与最终端点界纳入接受命题。

```mermaid
flowchart LR
  T[实际 Lean 定理证书] --> E1[步骤一的位置与时间契约]
  U[实际 Lean 参数联络证书] --> E2[步骤二的位置与时间契约]
  E1 --> C[Lean 多步组合证书]
  E2 --> C
  C --> B[总误差界与独立容差验收]
```

证据由原定理节点、每步每观测的 `checked_error_contract` 节点、`scalar_triangle_composition` 根组成。节点绑定请求闭包、契约、前提证据、检查器和结果；共享定理按摘要去重，误差贡献 ID 独立检查。最终契约引用组合根；根保存加入自身引用前的契约，避免循环。`validate_evidence_closure` 只校验摘要和依赖闭包的完整性，真实证明仍由注册检查器执行。

每步的结构、定律、推导、联络与数值包围须通过才能正式组合；缺参数/后端时保留其它步骤结果和可计算的条件总界。各步预算和总预算独立：一个已证明的界不会因不满足局部更严格的容差而失效。最终预算不足而只有上界时返回 inconclusive；不会误判物理结论为假。实际链及数值结果见第 14.6 节。

### 9.5 已实现的域限制、敏感度与概率组合

`ClosedIntervalDomain/restrict_contract` 检查固定上下文、坐标、单位与闭区间包含，只把保证限制到子域，保留原界与贡献 ID。`SensitivityContract/push_forward` 检查输入模型/观测的精确版本和覆盖证据，将 ε 传为 Lε，L 的量纲为输出量纲除以输入量纲。这两个代数 API 保留前提，不会仅凭证据引用认定前提已证明。

[多项式方言](src/physhorizon/scalar.py) 已实际解除相应义务：模型次数≤8、观测为仿射或二次函数，证明域与请求域为非空闭区间。Lean 检查差多项式、区间 Horner 运算、子域包含、两个模型的共同值域以及 `L=|a|+2|b|M` 的二次 Lipschitz 传播。[样例](examples/scalar_pipeline/bundle.json) 将速度差 `1/1000 m/s` 传到 `q(v)=v²/2`，证明能量/质量观测误差≤`0.001001 J/kg`，无容差要求。限制子域当前复用原界，未实现自动寻找最紧界。

[有限概率方言](src/physhorizon/probability.py) 对共享固定概率空间的 2–15 条边组合误差与失败概率，支持相关事件。精确枚举叶失败事件、端点事件，Lean 检查各概率和及上界；保证为误差之和与 `min(1,Σδ)`，不要求独立性。通用测度概率空间的 union-bound 定理也已内核检查，当前请求解析器限于最多 64 个有限结果。分布由场景明确给出，后续数据拟合/覆盖率校准须另接证据。

[概率实验](examples/probability/bundle.json) 中两条边共享 1/10 的尾部事件：总误差门槛 1/50 m、union 上界 1/5、端点实际失败概率 1/10。调用方若要求失败概率≤1/20，系统保留 guarantee=pass，返回 acceptance=fail。概率契约与确定性 ErrorContract 分开存储。

### 9.6 已实现的统一证书演算与局部到全局

[Approximation.lean](lean/PhysHorizon/Approximation.lean) 定义非负仿射误差变换 Φ(e)=L·e+δ，证明单调、恒等、结合及复合解释。Bound 定义任意集合上、伪度量观测空间中的点态界；Derivation 将叶、三角、子域、放宽、观测传输和分域覆盖作为有类型的证明规则，按归纳证明 soundness。transport 显式要求共同值域/敏感度/观测近似；cover 要求全部请求点被局部证书覆盖。mapModel/modelApproximation 将这些界连接到前述模型实现和行为语义。

[calculus.py](src/physhorizon/calculus.py) 实际执行证书 DAG：重新派发叶 scalar_polynomial 请求、核对实际多项式投影，限制域/合并局部覆盖、组合误差、传到次数≤8 的非线性观测；也支持有限仿射一步演化，按 abs(gain)e+abs(offset差) 迭代，重查每步状态和贡献。每个节点生成 Lean Derivation，最终审计同时包含 derivation、soundness 后的界和模型行为近似。其它方言加入 DAG 必须实现有语义的叶投影，当前不能凭哈希/字段直接混接所有证书。

新增实例：[triangle→restrict→cubic](examples/certificate_program/bundle.json) 与[左右闭域覆盖](examples/certificate_program/cover.bundle.json) 总界为 7803/125000；[三步仿射动力学](examples/certificate_program/dynamics.bundle.json) 总界为 17/500。界由请求参数算出，无统一容差。分域共享叶贡献取集合，三角和本地误差贡献禁止重复。

另已证明通用离散 recurrence、向量 Grönwall、可微实函数导数到 Lipschitz、概率 Lε+δ 传播及失败事件测度界，假设完整保留在定理类型中。有限概率运行时新增仿射 postprocess，保持同一结果耦合，重新枚举变换端点事件。以上元定理可通过 19 项新增全称请求逐项审计；这不表示已有任意向量/连续概率的 JSON 解码器。

## 10. Claim、验证义务和证据

### 10.1 Claim 与 Obligation 分离

```text
Claim {
  statement_ast, context_refs, quantified_scope,
  observable_refs, assumption_refs, artifact_digest
}

Obligation {
  goal_claim_ref, generated_by_rule,
  antecedent_refs, required_capability,
  required_assurance_profile,
  state: pending | running | discharged | refuted | inconclusive | stale,
  evidence_refs
}
```

Claim 可以是“方程量纲一致”“在真空、低速等条件下的位置误差 ≤ 1 cm”“这个实验支持阻力模型”。Obligation 是本次任务要求解决哪个 Claim 的调度对象。缺少前提、超时和找不到证明分别保存；都不能被解释为反证。

### 10.2 证据是多维记录

每份 Evidence 保存 `method`、`outcome`、`claim_ref`、输入/输出 digest、工具与环境版本、检查器、逻辑公理/外部假设、适用域、残余义务、重放方式和原始工件。

| 证据维度 | 可支持什么 | 不能自动推出什么 |
|---|---|---|
| `formal_proof` | 指定逻辑与上下文内的定理 | 现实满足前提；自然语言译文忠实 |
| `validated_numerics` | 特定数值语义下的严格包围或界 | 所有外部数值库已被 Lean 内核检查 |
| `a_posteriori` | 特定估计方法与条件下的误差信息 | 可靠常数/积分未认证时的严格误差界 |
| `empirical` | 特定数据、测量协议和统计模型下的支持 | 全域有效、唯一真实模型或独立验证 |
| `adversarial` | 明确反例或搜索覆盖记录 | 搜索未找到反例就证明为真 |
| `assumption_audit` | 条件来源、缺口与适用性分析 | 缺少支持的假设已经被消除 |

这些方法分别为各个置信/保证维度供给证据。严格后验界可以同时拥有 `a_posteriori` 和 `validated_numerics` 标签。每个维度保存数值或逻辑结论、语义、证据引用与判断结果，由固定规则计算。

### 10.3 调度与验收

1. 从 ModelView、Request、转换和数值方法生成完整的义务集合，并记录生成器版本。
2. 先做结构检查：引用、单位、类型、IC/BC、参数缺失与域非空。
3. 根据目标数学结构匹配插件，而非根据“EFT”“CFD”关键词选工具。
4. 插件输出候选工件；独立检查器/认证路径验收工件与精确 Claim 的对应。
5. 聚合本次 Request 的依赖闭包，计算多维保证并执行预设验收标准；未完成项单独记录。
6. 若输入版本、假设、观察目标或检查器策略改变，相关检查运行变为 `stale`，需要重放或补充包含关系证明。

Package 根据请求生成建模、定律实例化、推导、联络和计算义务。本构关系的适用条件、参数区间及近似条件沿依赖链检查；Request 包含实验判定时才加入相应数据与统计义务。缺少指定证书时该项保持 `pending`，其它已完成维度保留结论。

### 10.4 多维置信度与确定性判定

这里的“各方面置信度”用带语义的指标向量实现：

```text
AssessmentDimension {
  kind: model_consistency | law_instantiation | derivation |
        horizon_link | numerical_error | statistical_coverage | empirical_fit,
  context_ref, observable_ref,
  metric_semantics,
  value: LogicalResult | ExactValue | Enclosure | ProbabilityBound,
  evidence_refs[],
  execution_state: pending | completed | unsupported | stale,
  verdict: pass | fail | inconclusive | null
}

AcceptanceSpec {
  required_dimensions[],
  allowed_result_region,
  absolute_or_relative_error_limits,
  minimum_probability_or_coverage?,
  evidence_profile,
  aggregation_rule
}
```

数学证明用逻辑结论表示；误差用相应量纲的界表示；有概率模型的维度用条件概率界、覆盖率或后验区间表示。它们都可由确定性程序验收，无需把“有证明”人为换成 `99.9%`。若产品需要总评分，应同时固定其算法和语义，并保留原始维度供解释。

设经检查证据确定结果集合 `B`，预先给定允许集合 `A`：

- `B ⊆ A`：`pass`，证据覆盖的结果全部符合规格。
- `B ∩ A = ∅`：`fail`，证据覆盖的结果全部违反规格。
- 两者交叠且未包含：`inconclusive`，继续细化或增加证据。

对于覆盖率下界 `p_min` 与阈值 `p*`，用 `p_min≥p*` 验收。预设区间能直接判定**本次规格**是否满足；一个区间落在阈值两侧时，执行仍是确定性的，返回的是“当前证据尚不能决定”。用户也可规定更保守的策略：任何未获通过的结果都拒收，此时保存 `accepted=false` 及原因，区分已证伪和证据不足。

总体 `pass` 要求所有必需维度通过；确定反例导致相应命题 `fail`；检查尚未执行时总体执行状态为 `pending`。选择哪些维度属于问题规格的一部分。例如，已声明牛顿视域的解析推导可完成建模与推导验收；若进一步请求实验一致性，再添加该维度。

实际接口将无容差请求分为 `formal_theorems`、`formal_guarantees` 和 `numeric_guarantees`；此时没有 error_budget 维度或隐式阈值，overall=pass 表示所请求的定理/保证已完成。预算 profile 才要求全部观测的显式阈值。`guarantee` 与 `acceptance` 独立聚合，收紧容差不撤销已经通过的推导。区间精度是计算资源选项，也不替代物理容差。

同一组输入、证书和 `AcceptanceSpec` 必须产生同一 Assessment。报告默认展示当前视域引用、逐项指标、区间/容差及总体判定；完整依赖和前提可展开查看。

## 11. 可信边界

| 组件 | 默认地位 | 如何接受其结果 |
|---|---|---|
| LLM、检索、符号发现、e-graph 重写搜索 | 提议者 | 生成 IR、变换步骤和候选证明；逐项验收 |
| Schema、Python 类型/引用检查器 | 工程检查 | 记录检查器版本；不冒充 Lean 定理 |
| Lean 4 + 固定依赖与受审计语义桥接 | 选定形式化命题的检查基础 | 检查证明、定理类型与传递公理依赖 |
| Isabelle / Rocq / HOL Light / KeYmaera X | 独立证明域 | 标记原生内核及翻译边界；没有重放到 Lean 就不能称 `Lean-checked` |
| 区间库、残差与误差估计程序 | 带配置的认证/估计后端 | 检查舍入模式、算法前提、数据与积分范围；记录尚需信任的软件 |
| 外部求解器与 Scientific ML | 候选解生成器 | 重构解、验证对应、残差/误差认证；`exit=0` 只表示进程完成 |
| 实验和文献 | 有来源的经验依据 | 保存测量协议、误差模型、校准/验证分割与统计程序 |

Lean 接受检查的策略必须拒绝 `sorryAx`，审计传递依赖中的新增公理；`propext`、`Classical.choice`、`Quot.sound` 等可按清晰策略接受。仅搜索源文件中的 `sorry` 不够；仅看到 `lake build` 成功也不够。涉及 `native_decide` 或编译器辅助反射时记录相应信任依赖，严格配置使用可由声明内核重放的路径。定理陈述的忠实度、前提一致性和义务生成完整性仍是独立问题。

经验数据进入校准后不能又以“独立验证”的身份为同一个模型背书。训练数据、调参数据、验证数据和共享数据源均有 lineage；多个相关来源不能被计数为独立支持。

## 12. 求解器与验证插件协议

### 12.1 能力协商

```text
Capability {
  accepted_ir_dialects,
  supported_equation_classes,
  supported_domains_and_boundary_conditions,
  supported_observables,
  produces: candidate_solution | estimate | enclosure | proof | counterexample,
  certificate_format, checker_id,
  numerical_semantics, resource_requirements,
  unsupported_features, trust_dependencies
}
```

`unsupported` 是正常结果，不能把非支持项丢掉后继续运行。当前使用显式注册的进程内插件与 JSON capability，插件属于可信边界。请求可用 `plugin_requirements` 固定方言、能力及可选精确版本/源码摘要，注册表给出缺项；这不是证明，也不触发动态安装。外部求解进程和大规模 RunManifest 仍需适配器实现。数据大时用 HDF5 等二进制工件引用，不通过 stdout 传输数组。

### 12.2 计算生命周期

```text
validate_request → negotiate → prepare → execute → collect
                 → reconstruct → check_correspondence → certify → archive
```

`RunManifest` 至少绑定数学问题、边界标签、材料/本构版本、参数、网格、离散方法、求积、容差语义、浮点精度、事件策略、求解器/适配器 digest、环境、随机种子及模型权重。线性残差容差不是目标量误差容差，不能共用未标注的 `tolerance` 字段。

适配器生成源 IR → 后端输入的映射报告。独立读回检查、单位检查、边界积分/标签检查和基准算例提高可信度，但不等于形式化编译正确性。若能提供变换证明就记录证明；否则保留适配器在可信边界内的事实。字节哈希只能保证同一工件，不能证明方程等价。

验收应读取实际执行输入与日志，而不只读取请求；防止模板覆盖、默认边界、坐标排序、单位转换或求解器自动改写导致偏离目标。连续误差认证需要将离散解通过明确 `Reconstruction` 放回函数空间；只有网格节点误差不能代表全域误差。

### 12.3 领域扩展需要的具体义务

| 领域 | 触发结构与义务 | 候选工具 / 证据边界 |
|---|---|---|
| ODE/混合事件 | 局部适定性、不变域、状态误差、事件存在/唯一/横截性与定位误差 | Lean 定理、Isabelle ODE、区间/可达集工具；普通自适应积分误差控制不等于严格认证 |
| 椭圆 PDE | 函数空间、边界迹、强制性/inf-sup、重构、残差对偶范数、稳定常数与求积误差 | FEniCSx/MFEM + 独立估计器；DWR 默认是后验估计，是否为界另查 |
| 神经 PDE/算子 | 精确权重、参数域、连续残差与边界误差、稳定性、训练/验证分离、分布变化 | neuraloperator 等产生候选；采样残差/测试集误差不升级成全域界 |
| EFT | 对称性、算符基、方案与尺度、matching、幂次计数、展开域、低能常数及截断误差语义 | SymPy / 专用物理工具 + Package；power counting 一般不足以证明确定性余项界 |
| 湍流 / Background / SOS | 能量恒等式、可容许场、边界项、长期平均条件、谱约束、优化证书 | SumOfSquares.jl/SOSTOOLS 生成候选；浮点 SDP 需有理重构/区间 PSD 与无限维尾部控制 |
| 断裂 / 相场 | 能量泛函、载荷历程、不可逆性、解概念、局部/全局极小、长度尺度与网格、失稳判据 | FEM 与领域 Package；驻点不等于全局极小，网格收敛不等于已量化正则化误差 |
| DFT/材料 | XC 泛函、赝势/基组、k 点、截断、SCF、温度/自旋与观测定义 | AiiDA + VASP/OpenMX/NOMAD；SCF 收敛不认证物理泛函或实验吻合 |
| 浮点与算术 | 具体算子、舍入模式、FMA/重排、溢出/下溢、表达式域 | Gappa/Flocq/VCFloat/FPTaylor/Daisy；每条认证路径单独核对支持集 |

## 13. 溯源、存储、变更与可重放

当前 v0.1 采用 JSON bundle 和评估文件，按内容哈希绑定工件；文件对象库与 SQLite 索引在依赖/重放接口稳定后加入。大规模计算可交给 AiiDA，PhysHorizon 保存其节点引用与本地语义契约；不重新实现 HPC 调度器。

建议工件布局：

```text
.physhorizon/
  objects/sha256/…          # 不可变语义对象与二进制数据
  index.sqlite             # 逻辑标识、引用、依赖和状态索引
  runs/<run-id>/           # 输入、日志、环境、检查运行与输出清单
  packages.lock.json       # 精确 Package / 工具 / Lean 依赖版本
  assessments/<id>.json    # 特定策略下的证据评估快照
```

序列化要定义规范化：UTF-8、键排序、精确数字表示、无 NaN/Infinity、schema 与 Package digest、外部数组内容哈希。字节规范化不负责数学等价；两个不同公式只有在显式等价证明后才可以互换。可使用既有规范化方案或定义受限 JSON profile，避免自行拼接字符串作为签名对象。

依赖边区分 `derived_from`、`assumes`、`supports`、`refutes`、`checked_by`、`calibrated_on`、`validated_on`、`generated_by`。PROV 导出描述活动与来源，额外扩展才能表达“条件化支持哪条命题”。重现同一数值与得到同一严格包围是不同 replay profile；GPU 浮点结果可能不逐位复现，不能通过相同随机种子承诺逐位确定性。

新数据与已验证假设冲突时：旧条件定理仍可成立，但当前场景适用性改变；旧证书不能被删除，也不能继续充当当前适用性背书。请求缩小适用域可能复用证据，但须检查域包含；扩大域或放松假设不能直接复用。

当前 `revise_bundle` 接收完整替换 payload，按既有依赖 DAG 重新绑定下游 digest，返回新 bundle 与 before/after 修订记录；原对象不变，旧评估对新输入为 stale。它提供显式内容迁移，不自动证明包版本间语义等价；需要改变对象/引用拓扑时由调用方显式构造新 bundle。

## 14. 首个端到端样例：自由落体

### 14.1 解析阶段

输入：“一个质点在地球重力场中自由下落。”

可提取：研究对象、地球引力关联、运动过程；“质点”“自由下落”作为用户的理想化用语和解释线索保存。不能因此认定大气不存在、初速为零、地球静止、引力匀强或高度已知。

初始候选应包含：环境、初始高度、初速、参考系和目标量等未决项。系统仍可生成符号模型或列出条件模型。若明确请求落地时间的可信数值，这些缺失项必须解析，或者输出明确的条件示例。

### 14.2 多个 Model Views

| ModelView | 方程/对象 | 需要显式记录的条件 |
|---|---|---|
| 常重力、真空、径向一维 | `z'' = -g₀` | 常重力近似、无阻力、坐标方向、时间定义、地面事件 |
| 球对称牛顿引力、真空、径向 | `z'' = -μ/(R+z)²` | 球对称源、测试粒子、地球半径、固定源/旋转处理 |
| 有阻力的竖直模型 | 如 `m z'' = -m g(z) - ρ C_D A v|v|/2` | 密度、几何、阻力律、速度/雷诺数范围、质量等 |
| GR ModelView | 时空度规、测地线及观测者 | 具体时空、时间与高度的观测定义，不能直接把坐标时间与实验钟读数相等 |

这些视图是同一问题族的候选，不保证天然互为有证书的精化。“质点”不能同时提供有限迎风面积，阻力视图应引入有效几何参数并记录其理想化。

### 14.3 一个可手算与后续形式化的近似契约

本例选择明确的建模上下文：真空、固定球对称源、径向从静止释放、`0≤z≤H`、`R>0`、`g₀>0`、`μ=g₀R²`。原句到这些选择的来源记录在 IR 中。当前验收问题即为这个视域内的模型比较。

在此区域内：

\[
g(z)=g_0\left(\frac R{R+z}\right)^2,\qquad
0\leq g_0-g(z)\leq
\Delta g=g_0\left[1-\left(\frac R{R+H}\right)^2\right].
\]

同一初始条件下，在两个轨道均未落地的共同时间段，由加速度差积分可得：

\[
|v_{\mathrm{inv}}(t)-v_{\mathrm{const}}(t)|\leq\Delta g\,t,
\qquad
|z_{\mathrm{inv}}(t)-z_{\mathrm{const}}(t)|\leq\tfrac12\Delta g\,t^2.
\]

这一步之所以可以直接积分，是因为常重力轨道的加速度恒定、另一条轨道的加速度在同一区间有界；不能把它泛化成所有两个非线性系统都直接积分向量场点态差。

令 `T₀=√(2H/g₀)`，`g_min=g₀(R/(R+H))²`。在证明轨道单调与首个地面交点存在后，可由比较估计：

\[
T_0\leq T_{\mathrm{inv}}\leq\sqrt{2H/g_{\min}}
=T_0(1+H/R),\qquad
0\leq T_{\mathrm{inv}}-T_0\leq T_0H/R.
\]

此处落地时间用了独立的动力学比较，**不是**从某时刻的位置误差自动推出。一般事件误差需要根隔离、唯一性与横截性下界；擦碰事件可能极不稳定。

原验收样例取模型参数 `H=100 m`、`R=6,371,000 m`、`g₀=9.80665 m/s²`，调用方明确选择位置容差 `1 cm`、时间容差 `100 μs`。也可省略这两个门槛直接返回保证；相应界为：

| 量 | 示例计算 |
|---|---|
| `Δg` | `3.0784552 × 10⁻⁴ m/s²` |
| `T₀` | `4.51600756 s` |
| 在 `T₀` 的位置差上界表达式数值 | 约 `3.13915 mm` |
| 落地时间差上界表达式数值 | 约 `70.8838 μs` |

当前 [数值契约检查器](examples/free_fall/recompute.py) 用精确有理数计算这些表达式，并以整数平方不等式检查平方根包围，随后对预设容差执行确定性验收。它为**表达式数值包围及其容差比较**给出 `pass`；模型定律到误差界的依赖定理接入状态单独列出。证据类型由实际完成的检查决定，`illustrative_unverified` 不是这个例子的必然状态。

### 14.4 必须产出的义务和结果

本例必需维度为：建模/量纲一致、定律实例化、区域引力界与依赖推导、共同时间域与事件比较、视域联络、表达式包围和误差预算。它们都引用已声明上下文；不再额外要求为同一上下文提交一遍实验存在性证明。

当前依赖定理和联络证书均已接入，原请求输出为：

```text
scope: 真空球对称牛顿视域，100 m 径向静止释放
model_consistency: pass
law_instantiation: pass
derivation: pass
horizon_link: pass
position_error: <= 3.140 mm < 10 mm                 pass
impact_time_error: <= 70.884 μs < 100 μs           pass
overall: pass
```

这是原轨迹请求的实际验收结果。结构/类型、定律模板实例化、共同区域、轨迹/首交点存在唯一性、位置/事件界、精确表达式包围和容差比较均已接通；四项依赖 claim 各有实际 Lean 证书，整体 pass。

[轨迹定理库](lean/PhysHorizon/Trajectory.lean) 用有界 Lipschitz 辅助场与 Mathlib Picard–Lindelöf 构造有限时段解，证明速度截断不生效、轨迹严格下降且穿过地表；落地前场截断等于原重力场。随后证明原 ODE 解在重叠区域唯一、首次落地时间唯一、交点速度为负，常重力首次落地 `T0` 位于径向解有效域内。常重力显式轨迹、方程和唯一性也经内核检查。辅助构造用于证明，不进入物理模型 IR。

可执行交换工件见 [自由落体 bundle](examples/free_fall/bundle.json)，包含 17 个带内容哈希的对象、双视图、四项定理依赖和验收请求；格式为 v0.1。原 [设计草案](examples/free_fall/design_fixture.json) 保留供来源与演进对照，通过 [构建脚本](examples/free_fall/build_bundle.py) 产生可执行 bundle。

### 14.5 已完成的 Lean 场界验收链

同一上下文另有 [加速度场界请求](examples/free_fall/acceleration.bundle.json)：观测为 `0≤z≤H` 内两重力场差，容差 `0.0004 m/s²`。联络插件从观测结构生成只包含 `acceleration_comparison` 的义务计划；这条静态场界不依赖轨迹存在性。

Lean 对任意正 H/R/g 证明区域不等式，适配器按精确模型参数实例化，并检查实际 RHS/`mu`/`Δg` AST 的语义对应。整数/有理数数值验收得到：

```text
scope: context:vacuum_radial
evidence_profile: scoped_formal_and_numeric
model_consistency: pass
law_instantiation: pass
derivation: pass                   # 实际 Lean kernel/type/axiom 检查
horizon_link: pass
numeric_enclosure: pass
error_budget: pass                 # <= 0.000307845523 < 0.0004 m/s²
overall: pass
```

原轨迹请求的参数、模型和容差保持原样；两个请求独立保留，使用相同双视图和不同观测义务闭包。库中的 `PositionComparison/EventComparison` 作为可复用条件定理保留；运行时改为验收 `CertifiedPositionBound/CertifiedFirstCrossingBound`，将 `CommonPreimpactDomain` 和实际见证纳入命题。位置界还在 Lean 中将 `T0²` 化为 `2H/g`，与数值求值表达式对齐。

### 14.6 已完成的多步视域联络与证据链

[chain.bundle.json](examples/free_fall/chain.bundle.json) 保留原 Scenario 的未知值与来源，在独立上下文中追加一个常重力参数视图，形成：

```text
反平方重力 → 常重力 g=9.80665 → 常重力 g=9.8066 m/s²
```

第一步复用原轨迹/首次落地证书链；第二步由新插件 `newtonian.uniform.parameter_change` 检查同一释放高度、参考系、实体解释、IC 和事件，只改变显式参数。所有位置在同一 `T0=sqrt(2H/g_reference)` 比较，首次落地观测始终是各模型自身的首次地表交点。

对重力从 `a` 改为 `b`，当前条件为 `0<b≤a≤g_reference`。Lean 证明两条常重力轨迹与事件、参考时刻覆盖，以及：

\[
|z_a(T_0)-z_b(T_0)|=(a-b)H/g_{\rm reference},\qquad
|T_a-T_b|=\sqrt{2H/b}-\sqrt{2H/a}.
\]

时间表达式用整数平方检查产生的有理数包围，在组合 wrapper 中再次由 Lean 验证。相同参数的额外误差严格为零。当前样例 `H=100 m, R=6371000 m` 的结果为：

| 观测 | 反平方→常重力界 | 参数变化界 | 总界 | 容差与判定 |
|---|---|---|---|---|
| `position`，同一 T0 | 约 3.139151 mm | 约 0.509858 mm | 约 3.649009 mm | 10 mm，pass |
| `impact_time`，首次交点 | 约 70.883810 μs | 约 11.512659 μs | 约 82.396470 μs | 100 μs，pass |

表中数字是显示用的近似值，实际求和、判定和证书均绑定精确有理数。26 个工件的请求在完整 profile 下各维度及整体 pass；证据闭包含 5 个定理证书、4 个叶契约证书与 1 个组合根。根检查命题为 `CertifiedChainPosition/CertifiedChainImpact`，包含实际轨迹/事件见证及最终界。

[build_chain.py](examples/free_fall/build_chain.py) 可重建样例；`build_chain(gravities=("9.80663", "9.8066"))` 生成三步链，已通过真实 Lean 检查。只请求位置/只请求落地时间也可执行。错误顺序、不同中间版本/域/单位、重复贡献、缺失证据和低报总界均有拒绝测试；未知参数、缺步骤/组合检查器时保留已完成结果。

首个形式化后端覆盖“反平方→常重力→一个或多个有序常重力参数变化”。闭区间限制、二次 Lipschitz 与有限概率已有独立实现（第 9.5 节）；尚不能在重力链中任意混接这些方言。未来跨方言路线须建立实际语义桥接和组合检查器。

[guarantees.bundle.json](examples/free_fall/guarantees.bundle.json) 使用完全相同的物理模型与参数，只去掉请求中的容差；轨迹、定理、误差保证仍通过，acceptance=null。实验还扫描 H=1、100、10000 m，以及两步/三步/零参数变化链，全部完成无容差保证。原含阈值例子继续保留作验收对照。

## 15. 第二个样例：PDE 候选共用验收

### 15.1 当前已实现：多项式强解与两种候选

[Poisson 方言](src/physhorizon/poisson.py) 固定无量纲闭区间 `[0,1]` 上 `-u''=f` 和 Dirichlet 两端值，f 次数≤6、候选次数≤8。参考解由精确双重积分构造；Lean 检查导数、方程、边界、解存在性，并证明任意满足所定义强解条件的两个解在区间上相同。候选端点不匹配直接拒绝；其一/二阶导数、残差及全域值/梯度误差由实际证明认证。

同一检查器接收两种候选：[单二次 H1_0 Galerkin bubble](examples/poisson1d/fem.bundle.json) 用有理精确载荷/刚度积分求系数；[Bernstein 控制点多项式](examples/poisson1d/surrogate.bundle.json) 转为幂基重构。后者未经过神经网络训练。`solver_evidence` 绑定实际问题、候选、producer、参考解/残差系数和边界检查；producer 的成功声明不作证明。

对 f=6x，精确解 x−x³：bubble 系数为 3/2，当前简单 Horner 包围给出值误差≤1、梯度误差≤5/2，界较松；Bernstein 控制点 `[0,1/3,2/3,0]` 重构精确解，两界为零。两种请求均不含容差。已实验不同 forcing、非零边界及确定性重放。

### 15.2 已实现：无参考解的残差认证与独立 SymPy 候选

[residual.py](src/physhorizon/residual.py) 新方言直接根据候选的残差 r=f+v'' 及边界，给出值/梯度误差。[Poisson.lean](lean/PhysHorizon/Poisson.lean) 证明连续载荷的解存在和 residual_stability：对任意满足同一问题的解 u，在 [0,1] 内有 |u−v|≤R、|u'−v'|≤R。常数 1 是单位区间上保守稳定性定理；验收阈值仍由请求提供。误差证明不输入/计算精确多项式解。旧参考解路线作为独立方言保留。

外部 [SymPy Galerkin 生成器](tools/candidates/sympy_galerkin.py) 在隔离环境调用 SymPy 1.14.0，实际积分并求解刚度/载荷线性系统。认证端不信任 producer 成功声明，而是用输出多项式重查连续问题。对 f=6x，一阶候选残差界 3，不能满足调用方 1/100 规格；二/三阶候选残差为零，实际通过。宽松上界过大返回 inconclusive，不能伪称实际误差被证伪。实验将参考解函数替换成“调用即报错”，确认验证依赖不经过它；这项测试与 Lean 的残差稳定性证明分别记录。

详见 [语义与计算实验](docs/experiments/semantics.md)。这条路线已闭环；当前仍限光滑多项式重构和单位区间强解。

### 15.3 已实现：多单元 P1 网格与重构认证

[mesh.py](src/physhorizon/mesh.py) 新增明确 Mesh、Discretization、SolverRun 与候选依赖：严格有序区间节点、全部单元、边界标签、连续 P1 基、精确积分、Dirichlet 实施和单元选择。producer 可以来自项目内精确消元或独立 [SymPy 网格生成器](tools/candidates/sympy_mesh.py)，认证端不导入或调用它们。相同输入协议接受任意实际节点值及一个满足边界的光滑多项式重构，不靠候选工具名称识别可信度。

[Mesh.lean](lean/PhysHorizon/Mesh.lean) 定义带域覆盖证明的有限区间 mesh，并证明 `reconstruction_transfer`。先用已有 Poisson 残差稳定性，对重构 w 取得 R=包围|f+w''|，再逐单元检查 V=包围|w−pᵢ|、G=包围|w'−pᵢ'|；对任意连续强解、域内每个点得到值误差≤R+V、梯度误差≤R+G。Lean 同时验收解存在、网格覆盖、单元端点值/导数、载荷/刚度实际积分、装配值和代数缺陷。P1 梯度在折点取左单元斜率，不误称经典可微。

离散系统是否精确满足单独保存；错误节点也可能获得更宽但正确的连续误差保证。常规 solver exit、代数残差或节点采样不替代此证书。当前 2…16 单元、载荷次数≤6、重构次数≤16、精确有理数，支持非均匀网格和非零端点。[网格实验](docs/experiments/geometry_mesh.md) 记录实际外部求解、全部域误差保证与重放。

### 15.4 已实现：一般强制弱形式定理与实际训练网络

[WeakComputation.lean](lean/PhysHorizon/WeakComputation.lean) 对任意完备实 Hilbert 空间定义连续双线性型/载荷、严格正的定量强制性常数 `α` 与残差。Lax–Milgram/Riesz 证明解存在，内核证明唯一性以及：

\[
\|u-v\|_V\leq\|\ell-a(v,\cdot)\|_{V'}/\alpha.
\]

连续线性观测 `J` 满足 `|J(u)−J(v)|≤‖J‖ρ/α`；任意外部候选类型 S 经 admissible reconstruction 加观测缺陷 delta，可得 `|J(u)−observe(s)|≤‖J‖ρ/α+delta`。五项完整类型以 [安装理论目录](src/physhorizon/theory_catalog.py)实际验收，量词保留空间/载荷/强制性/残差条件。具体 Sobolev PDE 的空间、形式与常数仍须由领域实例证明；通用定理不等于已装好任意高维 PDE 适配器。

[实际训练器](tools/candidates/train_relu.py) 用固定 knot 的单隐层 ReLU 和弱 Dirichlet Ritz 能量，执行全批梯度下降，再导出精确十进制权重与代数边界。它由用户/实验显式执行，认证不导入、不运行候选源码。运行时 [learned.py](src/physhorizon/learned.py) 复用多单元重构证明，额外在 Lean 中证明实际存储网络在每个单元的函数恒等、内部导数及网络本身的连续值误差。网格覆盖全部激活 knot；在折点明确报告选中单元斜率。

计算链保存 Problem/Mesh/Discretization、输入、完整 stdout、Weights、重构、生成器源码和日志的固定引用，逐项核对输出与输入/候选的对应。退出码和训练损失只表示运行记录和诊断，不替代数学证书；记录本身也不被称为不可伪造执行证明。该机制与现有 SymPy/FEM 候选共享连续问题及证据验收路径。

[12 项实验](docs/experiments/computation.md) 实际执行训练和内核检查并重放，12 项语义错配/虚假证明被拒绝。4 单元值保证 `5/32`，8 单元 `11/256`；只训练一轮仍给出正确但更宽的保证，严格调用方预算返回 inconclusive。一般 Hilbert 定理与网络的 Poisson 实例是两条已证明路线；当前网络实例经已有强解重构稳定性，不冒充为一般 Sobolev 后端。

本轮完成第四项核心验收闭环：独立候选→精确函数语义→问题/边界/离散化/运行工件对应→连续误差→独立阈值判定→证据重放。FEniCSx/UFL、高维网格/CFD/DFT、其它网络结构与浮点硬件推理按新增语义方言继续扩展，不构成当前闭环的统一前置条件。

## 16. 实现模块、技术栈和接口

### 16.1 建议目录

当前已落地的目录：

```text
spec.md                          # 实际接口及兼容性约定
pyproject.toml                   # Python ≥3.9，无运行依赖
src/physhorizon/
  canonical.py                   # 精确 JSON profile 与 digest
  ir.py                          # 不可变 envelope、固定引用、依赖闭包
  quantities.py                  # 精确/区间/未知量与标量 ODE 类型
  contracts.py                   # 有限路径、敏感度传播与贡献检查
  domains.py                     # 固定版本闭区间与域限制
  acceptance.py                  # 无容差保证与显式预算策略
  packages.py                    # 名称签名、版本和能力需求
  migration.py                   # 不可变 payload 修订与下游重绑定
  polynomial.py                  # 精确多项式与区间代数
  assessment.py                  # 多维状态、三态判定与聚合
  plugins.py                     # 能力、注册表、依赖定理派发
  free_fall.py                   # Theory dialect 与视域联络实现
  uniform_gravity.py             # 有序常重力参数视图与联络
  composition.py                 # 多步调度、证据 DAG 与总预算
  scalar.py                      # 多项式、域限制与二次敏感度方言
  poisson.py                     # 连续 Poisson 问题与重构候选验收
  probability.py                 # 同一有限概率空间的路径组合
  library.py                     # 六项默认+十九项语义/演算/残差全称定理
  scenario.py                    # 多类型关系语法、开放世界与实体解释
  modeling.py                    # 带类型的模型构造与逐输入 Lean 语义证明
  calculus.py                    # 统一证书程序与精确误差变换
  residual.py                    # 不调用参考解的 Poisson 残差稳定性认证
  geometry.py                    # 有限维张量、全局光滑仿射图与逐输入证明
  mesh.py                        # 区间网格/组装/运行绑定与连续重构证书
  learned.py                     # 存储 ReLU 全单元语义、运行工件与连续保证
  theory_catalog.py              # 安装的弱形式与教材全称定理目录
  newton.py                      # 惯性 SI 质点模型与实际教材定律实例
  profiles.py                    # 固定版本的牛顿常用配置与显式覆盖
  mechanical_models.py           # 公共质点/粒子系定义、独立候选与实际证明编译
  mechanics_components.py        # 独立观察系与仿射约束构件、精确量及未决参数
  composed_mechanics.py          # 刚体/约束/观察系组合、独立候选与联络证明编译
  oscillator.py                  # 精确谐振子、初态唯一性、守恒与一维 L/H 视图
  bodies.py                      # 实际实体/系统/动系/刚体/质点和精确质心构造
  mechanics_catalog.py           # 动系/刚体/多维自然分析力学/二次变分四目录
  mechanics_extended_catalog.py  # 扩展力学的完整量词命题入口
  mechanics_advanced_catalog.py  # 九个目录100项轨道/约束/几何/微宏联络命题
  mechanics_composition_catalog.py # 八项完整量化的观察系/约束/刚体联络命题
  textbook_models.py            # 五类精确SI教材模型
  coarse_graining.py            # 有限粒子到质心/矩、闭合与丢失动能证书
  discovery.py                   # 资源索引、显式构造、实际类型与前提匹配
  provenance.py                  # 来源角色和显式依赖边界检查
  engine.py                      # 执行、绑定与确定性重放
  lean_backend.py                # 锁定 Lean 子进程、AST wrapper、内核/公理证书
  lean_composition.py            # 参数联络及具体路径的实际 Lean 检查器
  lean_scalar.py                 # 精确多项式/区间/导数证明编码
  cli.py                         # 验收／重放／资源／类型／前提／账本命令
schemas/bundle.schema.json
examples/free_fall/bundle.json
examples/free_fall/acceleration.bundle.json
examples/free_fall/chain.bundle.json
examples/free_fall/guarantees.bundle.json
examples/free_fall/build_chain.py
examples/scalar_pipeline/         # 带单位、子域与二次观测
examples/poisson1d/               # FEM/Bernstein 候选与构建器
examples/probability/             # 相关尾部事件与失败概率
examples/library/                # 默认六项与十九项扩展全称定理
examples/typed_model/             # 场景编译、定律与 horizon 实现
examples/certificate_program/     # 混合证书 DAG、覆盖与多步动力学
examples/geometry/                # 三图 atlas 与七类张量分量
examples/mesh/                    # 均匀/非均匀/外部多单元候选
examples/computation/             # 真实训练、完整运行记录和弱形式通用请求
examples/newton/                  # 教材首章节的通用命题与 SI 实例
examples/mechanics/               # 中心力/谐振子/分析力学目录及三个 SI 实例
examples/objects/                 # 六个对象实例与四组全称目录
examples/textbook_mechanics/      # 46个扩展目录及五类精确模型
examples/composable_mechanics/    # 物体／约束／观察系组合与实际联络
examples/coarse_graining/         # 二次场、仿射场与冷粒子三类可重建联络
examples/mechanical_models/       # 常力、无理频率弹簧、有限粒子与未知定义
tests/test_core.py
tests/test_lean.py                # 实际 Lean 成功与拒绝路径
tests/test_composition.py         # 路径不变量、证据闭包与实际多步 Lean
tests/test_foundations.py         # 无容差、域/单位、迁移、PDE、概率及库接口
tests/test_semantics.py           # 语义/演算不变量、实际证明与拒绝
tests/test_geometry_mesh.py       # 张量/坐标/网格生成不变量与 Lean 证书
tests/test_computation_newton.py  # 独立 oracle、运行错配、真实网络与教材证明
tests/test_mechanics.py           # 精确相位不变量、初态/定律/守恒真实拒绝
tests/test_bodies.py              # 身份/未知/协变不变量、对象构造和实际证明拒绝
tests/test_reuse.py               # 复用、Lean前提、角色与路径不变量
tests/test_coarse_graining.py     # 实际微宏证书、预算分离、错配与伪造拒绝
tests/test_mechanical_models.py   # 公共模型、配置、来源不变量与实际正反证明
lean/PhysHorizon/                 # 72个声明模块，含运动学、公共力学及构件联络
tools/setup_lean.py               # 显式安装/缓存/构建
tools/check_lean.py               # 逐模块 Lean 重放
tools/experiment_foundations.py   # 原 22 项真实 Lean 实验矩阵
tools/experiment_semantics.py     # 语义/证书/外部候选实验
tools/experiment_geometry_mesh.py # 张量/坐标图/网格/外部候选实验
tools/experiment_computation.py  # 独立训练、运行证据及首章节真实验收
tools/experiment_mechanics.py     # 三个教材目录与谐振子实际证明/重放
tools/experiment_objects.py       # 原物体/动系/刚体/约束/变分与真实拒绝
tools/experiment_textbooks.py     # 扩展目录、精确模型与完整正反实例审核
tools/experiment_coarse_graining.py # 微宏投影、闭合误差、语义/数值伪造拒绝
tools/experiment_reuse.py         # 全部602类型导出、实际应用与来源角色审计
tools/experiment_composed_mechanics.py # 六项组合／十项错误候选的实际证明与重放
tools/experiment_core_models.py   # 公共模型实现、表示/质心联络与错误候选拒绝
tools/check_textbooks.py          # 可选历史教材参考审计，不属于默认验收
tools/candidates/                 # 可选 SymPy 及标准库梯度训练候选产生器
docs/experiments/                 # 实验结果、环境与证书摘要
docs/library-admission.md         # 首批理论包准入清单
docs/textbooks/                  # 已收录章节语义、来源与所需 PDF
```

规模扩大后可按以下目标布局拆分；未创建的模块属于后续开发范围：

```text
architecture.md
docs/research/                    # 检索、比较、来源与决策依据
examples/free_fall/               # 当前有设计 fixture 与复算脚本
packages/                        # 后续：版本化 Theory Packages
src/physhorizon/
  ir/                            # envelope、类型与七层 IR
  semantics/                     # 类型、域、命名空间与解释映射
  modeling/                      # Horizon、View、转换和候选选择
  contracts/                     # 观测对齐、误差类型与组合
  obligations/                   # 生成规则、能力匹配和调度
  evidence/                      # 工件、检查、策略与失效
  adapters/                      # 符号、证明、求解器和数据适配器
  storage/                       # 内容寻址、索引、查询和导出
  cli/                           # inspect、check、run、explain
schemas/                         # 版本化 JSON Schema
lean/PhysHorizon/
  Syntax/                        # 受限 AST 与解释
  Contracts/                     # 度量、条件与组合定理
  Classical/                     # 自由落体及比较定理
  Certificates/                  # 工件绑定与检查入口
tests/                           # 语义不变量、反例和适配器符合性
```

### 16.2 技术选择

| 层 | 第一版选择 | 原因与替换边界 |
|---|---|---|
| 编排与 Python API | 当前 Python ≥3.9，标准库数据模型与 JSON Schema 契约；后端可独立要求更高版本 | 本机 3.9.6 可直接运行；接口不依赖环境升级；Python 验证器的工程语义与数学内核分开 |
| 数学验证 | 已安装 Lean 4.36.0 + 固定 Mathlib commit；按需桥接 Physlib | 已检查轨迹/首交点、有限路径、统一演算、概率、仿射图/有限维张量、Poisson 强解和网格重构定理；一般流形/算子域随新方言扩展 |
| 符号计算 | 当前自有精确多项式算术；独立 SymPy Galerkin/网格候选已接入 | 候选公式仍需约分、开方、支路与定义域义务 |
| 数值示例 | 当前解析重构 + 精确区间；普通 ODE 后端待接入 | 数值解与认证实现分开 |
| PDE | bubble/Bernstein、外部 SymPy、多单元 P1 和实际训练 ReLU；后续 FEniCSx/UFL、MFEM | 已验收全域连续误差、存储网络和运行对应；一般强制 Hilbert 定理已证，高维具体实例继续扩展 |
| 组合建模 | 先自有最小图接口；Decapodes 实验适配器 | 尊重 DEC 与弱形式之间的区别，不强迫归一 |
| 计算溯源 | 当前 JSON 工件与证据；SQLite／AiiDA 按需求加入 | 先保证端到端语义，再扩大执行规模 |
| UI | CLI + 可导出的 Markdown/HTML 解释报告 | 第一阶段优先可审阅、可重放；图界面随后添加 |

外部工具采用进程接口与清晰许可证边界。已查 Physlib/SciLean 为 Apache-2.0、Decapodes/Catlab/ModelingToolkit/AiiDA/FPTaylor 为 MIT、MIRA 为 BSD-2-Clause；这不代替依赖锁定版本时的传递许可证检查。VASP 依赖用户自己的授权安装，适配器不打包其二进制或受限数据。SKEMA 应优先评估 [ml4ai/skema](https://github.com/ml4ai/skema) 的维护状态；不能把已归档的 DARPA-ASKEM 镜像当作维护主线。

### 16.3 当前 API 与 CLI

以下调用已可运行，完整签名和结果字段见 spec：

```python
from physhorizon import Bundle, evaluate, replay

bundle = Bundle.load("examples/free_fall/bundle.json")
assessment = evaluate(bundle, precision=60)
replayed = replay(bundle, assessment)
```

```sh
PYTHONPATH=src python3 -m physhorizon inspect examples/free_fall/bundle.json
PYTHONPATH=src python3 -m physhorizon check examples/free_fall/bundle.json
PYTHONPATH=src python3 -m physhorizon run examples/free_fall/bundle.json --output /tmp/physhorizon-result.json
PYTHONPATH=src python3 -m physhorizon explain /tmp/physhorizon-result.json
PYTHONPATH=src python3 -m physhorizon replay examples/free_fall/bundle.json /tmp/physhorizon-result.json
PYTHONPATH=src python3 -m physhorizon run examples/free_fall/chain.bundle.json --output /tmp/physhorizon-chain.json
PYTHONPATH=src python3 -m physhorizon explain /tmp/physhorizon-chain.json
PYTHONPATH=src python3 -m physhorizon replay examples/free_fall/chain.bundle.json /tmp/physhorizon-chain.json
PYTHONPATH=src python3 -m physhorizon run examples/library/bundle.json --output /tmp/physhorizon-library.json
PYTHONPATH=src python3 -m physhorizon run examples/free_fall/guarantees.bundle.json --output /tmp/physhorizon-guarantees.json
PYTHONPATH=src python3 -m physhorizon run examples/scalar_pipeline/bundle.json --limit value=1/100 --bundle-output /tmp/physhorizon-effective.json --output /tmp/physhorizon-scalar.json
PYTHONPATH=src python3 -m physhorizon replay /tmp/physhorizon-effective.json /tmp/physhorizon-scalar.json
```

`check` 验收工程结构和方言契约；`run` 还执行数值与定理插件。`replay` 的 pass 表示重执行一致，保留原评估各维度状态。进程成功不等于领域验收通过，自动化读取 `overall.verdict`。

运行 `python3 tools/setup_lean.py` 显式安装/获取缓存并构建，`--build-only` 复用已安装依赖。默认执行器注册真实 Lean checker；无后端时相关项 pending。评估不触发下载或隐式构建。工具链、Mathlib 和传递依赖的精确版本见 [锁文件](lean/requirements.lock.json) 与 [Lake manifest](lean/lake-manifest.json)。

以下候选 IR 输入接口仍属于后续设计，不属于当前 Agent 开发任务：

```python
candidate = parse_candidate_ir(text, source_spans=True, preserve_unknowns=True)
bundle = elaborate_candidate(candidate, explicit_model_context)
assessment = evaluate(bundle)
```

输入适配器只返回候选及缺失项，不提供一个 `auto=True` 开关让未决环境条件成为事实。是否使用 LLM 解析由适配器决定，不改变已实现的形式语义、检查器和证据接口。

## 17. 验证策略与阶段验收

首期评估按第 10.4 节输出多维置信/保证和总体验收结果：

1. **建模与定律检查**：场景、Horizon、量纲、映射、定律适用谓词和实例化结果。
2. **推导与联络检查**：依赖定理、观测对齐、误差/概率组合，以及对应证书。
3. **数值与统计验收**：结果区间、精度、覆盖率和请求需要的实验指标是否满足阈值。

实现后必须包含以下可失败用例：

| 用例 | 期望结果 |
|---|---|
| 自然语言没有提大气 | Scenario 保持未决；候选真空模型只能是显式条件分支 |
| Unknown 密度参与阻力计算 | 返回缺失参数义务，不能以零密度继续 |
| 改变参考系、单位或量种但保持数值 | 类型/映射检查拒绝，或要求明确变换 |
| 两个误差界使用不同观测、不同中间版本或不重叠有效域 | 拒绝组合 |
| 某项是经验 RMSE / 贝叶斯区间，Request 要确定性上界 | 证据要求未满足 |
| 后端默认 BC 与请求不同 | 运行完成但语义验收失败 |
| 低残差但稳定性常数未知、或边界误差未计 | 不颁发严格目标量误差证书 |
| `sorryAx`、新增未许可公理或定理类型错配 | 不接受为指定形式化证明 |
| dReal 返回 `δ-sat` | 保存为扰动公式的候选见证，不认定原命题存在精确反例 |
| 浮点 SOS 求解成功但 PSD/余项未认证 | 仅候选优化结果 |
| 相场求解达到驻点却声称全局极小 | 义务未解决，不能升级结论 |
| 网格、模型参数、权重或 Package 变更 | 依赖此输入的检查状态失效，旧工件仍保留 |
| 校准数据再次作为独立验证集 | lineage 检查标记依赖与证据不足 |
| 前提互相矛盾 | 不发布现实适用性已确认结论；显示不一致上下文 |
| 关系为空或未覆盖请求输入，却声称“所有配对误差为零” | 非空/覆盖义务未解决，不验收模型转换 |
| 已声明视域内全部必需证书通过，某视域外因素未出现在请求依赖闭包 | 正常通过该请求，报告保留视域引用 |
| 仅数值检查完成，定理接入尚未运行 | 数值维度可通过，总体执行状态为 pending |
| 结果包围跨过允许区间边界 | 判定 inconclusive，按策略细化或拒收；不伪称已证伪 |

重点验证具有实际语义的性质：条件集合不被丢弃、未知值不变零、量纲解释一致、证据不越过版本、误差组合条件不被放宽。当前 unittest 包含实际标量端点距离、多项式直接求值和敏感度的独立 oracle，检查组合界、重新分组、序列化往返、七维单位、域限制、共享证据与迁移；抽样不替代 Lean 证明。[实验报告](docs/experiments/foundations.md) 保存 22 项实际 Lean 验证与 4 项破坏输入检查。

## 18. 分阶段建设顺序

| 阶段 | 交付物与退出条件 | 当前状态 |
|---|---|---|
| P0：冻结最小语义 | 受限 schema、来源/未知、Claim/Obligation；无静默补值 | 当前方言范围完成，预稳定接口仍可显式修订 |
| P1：自由落体闭环 | 两牛顿 View、Typed AST、真实 Lean、数值保证与重放 | 完成；无容差、显式验收及多步请求均有实验 |
| P2：证书组合与工程验收 | 域/观测/单位、敏感度、概率、失效、manifest、迁移与拒绝测试 | 最小接口完成：闭区间标量、二次观测、有限概率；一般集合/向量随理论包扩展 |
| P3：PDE 与代理解 | 相同连续问题/观测下验收不同候选、边界和全域误差 | 完成 Poisson/SymPy/非均匀 P1/真实训练 ReLU 闭环及一般强制弱形式定理；高维软件和具体 Sobolev 实例按需扩展 |
| P4：领域试点 | 选一个研究问题，Package 给出完整局部义务和证书 | 后续计划，尚未开始 |

后续理论库扩展以跨 Horizon 的可验证联系作为核心验收之一，而不仅累计独立定理：对已收录的同一对象表示，优先补精确动力学对应、受控闭合／近似界及联络失效反例。当前有限粒子—矩联络已交付第7.2节所述实例，MomentDynamics另有实际双振子动态闭合、方差与轨迹误差。后续将更多全时段前提实例化、带单位的位置／速度误差接入专用请求，再按依赖扩展动理学—流体、统计物理及相对论极限。每项按实际完成记录，计划中的联络不计作已验证能力。

### 18.1 教材理论基础与可选扩展（力学主线已扩展）

系统接口较成熟后，从成熟教材择取可复用的时空观、基本对象、模型、定律及代表性推导，观察它们在统一场景、视域和验收接口下形成的模型与定理网络。这是一条跨阶段的基础理论建设线，不以收完任何教材或穷尽某领域定理为退出条件；专项扩展由实际使用需求或社区贡献驱动。

启动条件已按当前方言建立 [教材收录准入清单](docs/library-admission.md)：真实定理与多步联络可重放，无参数定理请求可用，概念/定律/定理/观测名称签名可版本化，精确定理类型由检查器绑定；IC/BC、七基本量、域、观测与证据兼容有反例测试，payload 修订会重绑下游并使旧证据失效。语义、残差、张量/仿射图和网格链进一步补齐收录接口，测试与实验记录见第 20 节，具备开始首批受限理论包的基础。此前按用户授权已启动并交付 [牛顿质点首章节](docs/textbooks/newton-particle.md)：八项全称定理、定义/物理定律条件、SI 模型实例与精确 Galilei 关系，全部进入同一内核/证据/重放入口。本轮继续交付 [中心力、谐振子与一维分析力学](docs/textbooks/mechanics.md)：新增 16 项全称命题，精确三角解析解、存在的构造与同初态唯一性、能量／角动量守恒，一维 Newton／Lagrange／Hamilton 视图同模型审核。下一批仍逐章准入；[教材 PDF 清单](docs/textbooks/materials.md) 仅说明可选参考材料。

新增内容只依赖自身需要的语义：标量代数/定理无需等待通用 CFD 或网络认证；向量/张量、流形、算子域与连续随机过程则先增加相应方言和桥接。名称签名比较不代表语义兼容，显式 payload 迁移也不代表自动证明包等价。先收录一个边界清晰的章节，按准入规则验证后再扩展。

第 3.3 节的基础对象与 Scenario 桥接已交付，见 [对象与教材记录](docs/textbooks/objects-mechanics.md)。按梁／阿诺尔德为主、朗道核对，已扩展一般含时 Lagrangian／有限准不变性到 Noether、含时非线性坐标、约束 ODE、作用量驻值双方向、Euler 刚体与部分稳定性、正定质量／任意对称刚度谱模态、Poisson Jacobi／相空间体积、椭圆 Kepler 时间解、HJ／谐振子作用角、冲量／变质量、连续介质和非线性证书；后续增加 Hamilton 流、Euler 角／重陀螺、微扰／共振／分岔，以及流形／Hamilton 局部解、约束秩域、隐式母函数、微分形式、非线性失稳／吸引、三类 Kepler 时间轨道、重陀螺求积、Floquet、控制体／弹性与记忆联络，截至0.23.0共有68个扩展目录／653项，另增加完整线性流／条件全局流形运动、滚动／碰撞历史、HJ完全积分、接触结构、相容应变充分性及材料／流体能量输运。有限粒子—矩联络同时提供跨视域的精确约化／闭合误差／反例与实际轨迹误差，详见 [收录范围](docs/textbooks/textbook-mechanics.md)。五类精确运动模型与指定状态的微宏投影接入同一确定性审核与重放。

理论库按实际建模与联络依赖选择扩展，不按整书 OCR、逐页映射或目录关闭数验收。教材只用于核对内容和约定，出处可选；既有书签／来源／章节证据留作历史参考，默认实验与检查不依赖它们。核心交付仍是物理定义、定律谓词、完整前提、实际 Lean 证明、Theory Package 和可重放证书。当前准确覆盖及可选领域边界见 [力学范围](docs/textbooks/textbook-mechanics.md)。历史的“下一章”“待补”安排由第18.3节的新优先级取代，不要求先完成所有力学深定理才能开展另一理论的基础语义。

| 理论范围 | 未来 Package 内容 | 观察与验收目标 |
|---|---|---|
| 牛顿力学与理论/经典力学 | 已收录质点、动系／刚体对象、自然与含时 L/H、有限对称性／Noether／变分双方向、含时非线性坐标／约束 ODE、SO(3) 主轴／Euler／部分稳定性、一般正定 M 模态、椭圆 Kepler／HJ／Poisson／保辛体积／谐振子作用角、冲量／变质量及有限粒子矩联络；局部／条件全局流形运动、HJ完全积分、标准接触、刚体椭圆求积和连续体输运；更广全局／KAM／Sobolev属于可选专项包，当前不主动推进 | 同一系统多种建模方式；定律、变分和守恒推导互相衔接；跨 Horizon 的精确／近似动力学与反例 |
| 电动力学 | 电磁场、Maxwell 方程、边界条件、介质本构与适用视域 | 场与物质耦合、连续/离散表达和观测契约 |
| 量子力学 | 态/算子、测量、Schrödinger 演化、近似方法 | 算子域与态空间、概率语义和经典极限条件 |
| 热力学与统计物理 | 平衡态、热力学势、系综、宏观量与涨落 | 微观到宏观的关系、极限、闭合和统计保证 |
| 狭义相对论 | Minkowski 时空、Lorentz 变换、相对论动力学 | 参考系与观测一致性、低速极限的联络契约 |
| 广义相对论 | 流形/度规、联络、曲率、Einstein 方程与测地线 | 坐标/观察者语义、弱场/慢速等受控联络 |
| 其它成熟教材理论 | 连续介质、弹性/流体、光学、声学、固体物理等，按可复用性逐项选取 | 检验方言可扩展性、跨理论复用与计算后端接入 |

“四大力学”按常见教材分类组织为理论力学、电动力学、量子力学、热力学与统计物理；牛顿力学作为经典部分的基础，避免重复建设。优先复用 Physlib/Mathlib 已有定义和定理。每个包交付形式化概念/定律、代表性教材推导、适用域、至少一个可执行样例；有已实现联络时增加跨视域比较。范围细分到章节与命题后，再排具体顺序和工期。

预期观察指标包括：同一 Scenario 可构造的 Model Views、可复用定理比例、联络链数与误差组合结果、义务自动消解比例、精度变化引发的模型选择、后端替换后的验收一致性。它们用于评估系统能力，不预先承诺所有教材内容已经形式化。

在完成 P1/P2 前，不把自动 GR→Newton、通用 RG、全尺度 CFD 或自动物理本体构造列为承诺能力。时间评估应在 AST、Lean 桥接与第一条认证链完成技术试验后给出；目前不能据文献列表可靠估算开发周期。

### 18.2 公共核心与理论配置：已实现范围与下一步

在继续增加力学目录之前，先按第 3.5 节减少构造与适用条件的重复工作。本轮沿下列顺序交付了首批入口：

1. 审核现有运动学、参考系、定律和模型表示的依赖，把底层结构与具体求解样例解耦；共享定义保持原命名空间可引用，避免只为目录统一而破坏已有证明。
2. 为质点与有限粒子系统建立到通用 `Model`／合法行为的公共构造器；从现有 Newton、自然 Lagrangian 与 Hamilton 定理建立可检查的表示桥接。未知定律和未给定的运动仍可作为参数，构造模型不要求先有答案。
3. 实现版本固定、可覆盖、可审计的牛顿理论配置；把原有示例的默认时空／坐标展开收敛到共享入口，再逐步迁移其他构造器。先选一个明确方言完成真实输入、证明、重放和冲突拒绝，之后扩展覆盖范围。
4. 用至少两个不同力／势能实例和一个粒子—质心联络检验复用；检查改配置会更新工件与失效旧证据，原 Scenario 来源／Unknown 保留。证明内容变化时运行实际 Lean 审计，并重执行受影响实验。

上述首批实现见 [MechanicalModels.lean](lean/PhysHorizon/MechanicalModels.lean) 和 [mechanical_models.py](src/physhorizon/mechanical_models.py)。验证覆盖常力、二维无理频率弹簧及三粒子质心模型、四个错误轨迹和配置失效。原常力／谐振子适配器已复用公共配置与模型实现检查，旧 bundle 字节保持；完整证据随运行时／环境实际重跑。

第二批已将刚体、理想约束和非惯性观察系接入同一公共入口，见
[MechanicalComposition.lean](lean/PhysHorizon/MechanicalComposition.lean) 和
[composed_mechanics.py](src/physhorizon/composed_mechanics.py)。模型仍以全部可能运动为状态空间，
约束乘子属于未知状态，刚体姿态与角速度需要满足兼容关系及Euler定律；模型规格不要求预先求解。
观察系变换同时携带外力、约束、反力和上下文，证明基准观测行为等价。
刚体经质心到观察系通过原 `Refinement.comp` 组合，质心闭合和实际力矩不能省略。
位置约束保留积分常数，移动约束使用反力功率／能量平衡，而非一律宣称守恒。

Python新入口沿用同一adapter／checker，通过独立方言支持常力下的常系数满行秩仿射约束、
笛卡尔／轴向旋转观察系，以及有限材料刚体的稳态轴向候选。一般力、光滑约束、完整约束和
任意可微观察系可在Lean构造器中使用；JSON范围不等于完成全部适配器迁移、任意刚体ODE求解
或刚体接触／滚动约束。`TheorySignature` 语义依赖、自动多步定理应用仍未增加。
8个实际联络命题已通过普通资源目录暴露；既有库以Lean imports和受支持请求复用。0.23.0进一步复用该路径接入22个新目录／149项：滚动、有限碰撞事件、线性及非线性共轭流、完全积分和连续体输运等。它们没有放宽上述有限JSON候选语言。

### 18.3 核心职责、领域扩展与停止条件

2026-12-04按用户重新明确的目标调整优先级。本节是当前范围决策，取代历史进度中
以“完成整套力学／教材”为前置条件的继续项，不改变现有声明的数学类型和已验证范围。

| 层次 | 核心团队优先交付 | 扩展边界 |
|---|---|---|
| 通用语义 | Scenario／来源／Unknown、Horizon／有效域、Model／合法行为、Claim、数量与单位 | 不把任一理论的对象和时空结构强制成所有理论的唯一底层本体 |
| 基础理论包 | 各理论的时空结构、对象／场／状态、相互作用和定律谓词；可组合构造与代表性推导 | 选择能复用的少数基础，不复制每道题、每种势、每本教材的专用模板 |
| Horizon联络 | 同一对象／观测对齐、定义域与单位、精确关系／受控近似、适用前提、误差与证据组合 | 联络结论须有实际证明；尚无具体联络时明确留义务，不能靠元数据或通用接口冒充 |
| 验证与计算 | 独立完整命题、实际内核与公理审计、求解候选认证、重放／失效及精度判定 | 只为请求实际使用的保证要求相应存在性、唯一性、稳定性、边界或误差定理 |
| 开发与社区 | 版本化理论包、资源发现／复用、明确注册、文档与可运行例子 | 深入的领域证明和求解器后端可独立贡献，检查标准相同；没有Agent运行时 |

一般非线性KAM、任意初态刚体的完整全局椭圆／姿态重构、任意Cartesian初态到圆锥轨道的
完整全局表示，以及一般带边界Sobolev弱弹性，均保留为**尚未实现的可选领域扩展，当前不排期**。
它们不再属于框架验收欠项；已有相关定义、定理和实际证书继续保留并可复用。

形式化一个模型可以先给出状态空间、定律和合法行为，构造定义不要求先求出所有初态的闭式解。
若某次结论要求合法解非空、全时间存在、唯一预测或连续数值误差界，就必须在该请求的依赖中
证明或显式保留相应条件；推迟领域定理不能放宽正在声明的保证。
例如通用弱形式与残差接口可复用；要认证某个具体有界域弹性问题时，仍须补齐该问题的
空间／边界实现和所需强制性，不把抽象假设冒充具体物理模型的已证性质。

新增工作先回答：它是否补齐跨模型可复用的语义／构造，证明或组合Horizon联络，
修复证据可靠性，或完成一个代表性端到端用例所需的最小依赖？若都不是，则归入可选理论包，
不为关闭覆盖表而主动深挖。核心能力按语义清晰、组合可复用、前提不丢失、证据真实和
用户能构造并验证新模型来验收，不按模板总数验收。该判断是工作选择准则，不宣称核心已全部完成。

## 19. 关键风险与待决问题

| 问题 | 设计处理 | 仍需验证的部分 |
|---|---|---|
| 场景不是中性的现实镜像 | 保留来源、解释候选、测量协议与未决项 | 各领域最小概念集及人与 AI 的审阅成本 |
| 全局统一 IR 过重 | 小 envelope、共同契约、可扩展方言 | 何种语义桥接足以支持跨领域组合 |
| 正确证明了错误或空泛陈述 | 定理类型绑定、假设审计、域非空与语义忠实度检查 | 形式化检查之外仍需要领域审阅 |
| 误差界很松或根本不可得 | 保留证据种类、改用合适观测、支持条件结论 | 是否对实际科学问题有足够价值 |
| 证书对应不了实际后端输入 | 读回、映射工件、独立残差/重构检查 | 适配器语义正确性与计算链 TCB |
| 经验支持不可简单相加 | 数据 lineage、统计方法、共同概率语义 | 模型差异、可识别性和外推证据 |
| 形式化成本吞没收益 | 从可复用契约与窄样例开始 | 哪些定律/证书最值得上游贡献到 Physlib |

架构是否成功，应由一条可重放的结论链来判断：输入、假设、模型、转换、计算、误差与证据能否被独立检查，遇到缺失条件或超出适用域时能否明确停止认证。论文数量和工具数量都不能替代这项验收。

## 20. 每轮进度与文档维护

每轮根据实际修改同步本架构与 [spec.md](spec.md)：架构记录能力、决策和未完成工作；spec 记录接口、语义和兼容性。该约定已写入 [AGENTS.md](AGENTS.md)，供后续轮次读取。进度按结果填写，不将计划勾成完成。

### 2026-12-01：v0.3，首版接口与自由落体执行链

- 新增可运行 Python 包、bundle schema、`spec.md` 和 CLI，运行要求 Python ≥3.9，无第三方运行依赖。
- 17 个不可变工件表达来源、未知原场景、独立建模上下文、理论包、双视图、域、四个依赖定理、联络、验收和请求；引用固定 digest，检查悬空、环、篡改与陈旧版本。
- 实现标量 ODE 类型与定律模板检查、同观测误差三角组合、重复误差拒绝、精确有理数/平方根包围、多维独立判定、内容绑定和重执行。原复算脚本复用公共 API。
- 默认自由落体评估：`model_consistency/law_instantiation/numeric_enclosure/error_budget_given_dependency_claims` 通过；位置和时间上界满足既定容差。实际 Lean 后端尚未接入，相关维度保留 pending；只验收条件表达式的数值 profile 可正常完成。
- 验证：28 项 unittest 全部通过，包含输入域不变量与 CLI 子进程执行/重放/结构化报错；覆盖引用/版本、未知值、单位/参考系、方程/实体/域错配、容差边界、契约组合、确定性重放。文档与 17 工件 bundle 一致性检查通过。测试替身只检查派发机制，不作为物理定理证据。
- 已纳入后续教材理论形式化计划，本轮未开展批量理论形式化。下一实施重点是受限 AST/定理语义与实际 Lean 检查器的桥接，随后完善域包含与多步联络。

### 2026-12-01：v0.4，实际 Lean 后端与首条完整证书链

- 安装 Elan/Lean 4.36.0，锁定 Mathlib `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` 和传递依赖。新增可重复运行的 setup 脚本，不修改默认 toolchain 或 shell profile。
- 实现实数代数深嵌入、方程/参数/界表达式桥接，证明任意正参数下的重力差界、满足 ODE/区域前提的轨迹位置界、给定交点的时间差界。
- 真实 checker 调用 Lean 内核重新检查证明，核对 theorem 的精确 Expected 类型，审计传递公理；仅接受 `propext/Classical.choice/Quot.sound`。证书记录目标工件、wrapper、源码/编译产物/可执行文件及锁版本。
- 联络插件按观测生成义务计划；新增 acceleration 请求，完整 profile 全维度及整体 pass。原 position/impact_time 请求保留具体共同域/存在性残余义务，已完成的加速度与数值结果正常保留。
- 验证：启用必需 Lean 后端的 36 项 unittest 全部通过，无跳过；覆盖成功验收/重放、参数重实例化、错误类型、sorry、自定义公理拒绝和无后端降级。文档/样例检查通过；完整安装脚本、`--build-only`、`lake build PhysHorizon` 及 `lake env leanchecker PhysHorizon` 均成功。加速度请求的 CLI 证书重放通过。
- 下一重点为共同域、轨迹/首交点存在性与覆盖证书，然后扩展多步联络。教材理论批量形式化仍暂不展开。

### 2026-12-01：v0.5，完整自由落体轨迹证书链

- 新增 `Trajectory.lean`，证明任意正 H/R/g 下的轨迹和正首次落地时间存在、有效域覆盖、交点速度为负、解在重叠域内唯一、落地时间唯一，以及常重力显式解/事件/唯一性。
- checker 0.3.0 对共同域执行真实证明；位置/事件改为包含存在性见证的精确命题，保留已有条件比较定理供复用。原 17 工件 bundle、模型与容差不变，位置/时间请求现已整体 pass。
- 新增“仅条件比较不能代替存在性”拒绝测试和大 H/R 参数验收；可证明模型成立而误差界不足时输出 inconclusive。文档检查同时核对两个 bundle，并按实际后端状态验收。
- 验证：必需真实 Lean 后端的 38 项 unittest 全部通过，无跳过；Lake 构建、setup `--build-only`、文档/双 bundle 检查与原位置/时间请求的 CLI 确定性重放通过。按脚本重建样例，工件语义与哈希保持原样。
- 额外库检查：本机 Lean 4.36.0 的 `leanchecker PhysHorizon` 在前缀批量并行导入时 SIGSEGV；新增 `tools/check_lean.py` 逐一启动检查进程，五个实际声明模块全部重放通过。根模块仅有 imports，已通过 Lake 构建。该检查与运行时逐 claim 的内核/类型/公理检查各自保留，未把崩溃计为通过。
- 下一重点为多步联络、一般域包含与证据组合，再推进一维 Poisson；教材理论系统形式化仍按接口成熟后的计划开展。

### 2026-12-01：v0.6，多步视域联络与证据组合

- Python 包升级至 0.4.0；交换 envelope 与原方言保持 0.1。新增常重力参数方言、多步链方言、联络/组合检查器，原双模型与加速度样例语义不变。
- 新增 `Composition.lean`：证明任意有限标量路径的三角总界、正有序重力参数的轨迹/事件比较，以及平方根包围和含实际见证的端点命题。实际后端为每次请求构造具体 BoundedPath，校验各边和最终有理总界。
- `horizon_link_chain` 固定有序叶请求，逐步重新执行插件，检查中间工件及 digest、同域/同观测/同单位和不重复贡献。证据形成定理→叶契约→组合根的 DAG，可检查内容与依赖闭包、重放及版本失效。Claim 推理调度改为仅沿显式 premise_refs，语义输入与推理前提分别处理。
- 新增 26 工件多步样例：反平方→常重力 9.80665→常重力 9.8066；位置/时间总界约 3.649009 mm/82.396470 μs，满足原定 10 mm/100 μs 容差，完整 profile 全项及整体 pass。三步、零参数变化、单观测请求亦通过实际 Lean。
- 局部和最终预算独立，局部 inconclusive 不否定已证明的误差界；缺参数、缺步骤/组合 checker 时保留其它结果。总界不足时输出 inconclusive；证据闭包完整性校验本身不冒充形式化证明。
- 验证：必需实际 Lean 的 52 项 unittest 全部通过、无跳过；覆盖有限路径抽样不变量、错误顺序/域/中间版本、重复贡献、证据篡改与缺失、独立预算、缺工具与未知值、低报总界被 Lean 拒绝、确定性重放。Lake 构建、六个声明模块的 Lean 重查、文档/三个 bundle 一致性及多步请求 CLI 重放通过。
- 下一重点为一般域包含/限制、Lipschitz 敏感度组合，再推进一维 Poisson；概率组合和其它物理路线按相应语义与证书扩展。教材理论系统形式化仍在后续计划，当前继续完善核心接口。

### 2026-12-02：v0.7，无默认容差与理论库收录基础

- Python 包 0.5.0。保证生成、全称定理与显式阈值验收分开；输出独立 guarantee/acceptance。原三个自由落体 bundle 的物理语义及 digest 保持不变，新增无容差请求与 CLI 策略覆盖/有效 bundle 保存。
- SI 标量量纲扩展为七基本量；增加包名称签名、精确能力需求、不可变 payload 迁移与下游重绑定。签名/哈希均未作为数学证明使用。
- 新增 Contracts/Poisson/Probability 实际 Lean 模块。闭区间域限制与带单位二次敏感度逐项检查；Poisson 证明强解存在唯一性、候选导数/边界/残差/全域误差；有限概率路径支持相关事件与 union bound，能够严格判定概率门槛超限。
- 无参数通用定理请求实际检查六项带完整量词/前提的命题；不需要设定物理参数或容差。新增多项式、两个 Poisson 候选、概率与通用定理样例，九个存储 bundle 均有可重建入口。
- 验证：74 项必需真实 Lean 的 unittest 全部通过、无跳过；Lake 构建、九个声明模块重查通过。[22 项实际 Lean 实验及 4 项拒绝用例](docs/experiments/foundations.md) 覆盖参数扫描、零误差、单位与子域、不同候选、非零边界、相关事件、无容差/宽严门槛、缺后端和关键请求重放。
- 文档/样例检查覆盖九个可重建 bundle、证据闭包和实验记录的源码新鲜度；通用定理及显式策略覆盖后的 CLI 执行/重放通过。归档实验摘要的完整性检查与真实 Lean 重执行分别标注。
- [准入清单](docs/library-admission.md) 把首批理论包所需条件落到现有接口与证据；教材系统形式化尚未开始。剩余通用向量/张量/流形/算子域、弱形式网格、真实神经网络和外部求解软件属于按需扩展，不声称已实现。

### 2026-12-02：四项创新点审计与 FormalScience 专题比较

- 新增 [审计报告](docs/research/innovation-audit.md)，将 Horizon 建模、可组合近似证书、场景语言、证据携带计算的源码、实际证明和未完成项分别列出。当前第二项最扎实；第一/四项为受限闭环，第三项尚缺通用指称语义和编译可靠性。
- 本轮五项结构探针确认：未注册 Scenario 谓词仍能通过结构检查；错误保留状态、初值、参考系与定律 RHS 被拒绝。该结果说明结构通过不认证场景保语义，不影响独立 Context 内已有定理；完整记录见审计报告。没有修改运行时或样例语义。
- 澄清 Poisson 路线：目前直接包围精确参考解与候选之差，残差另外检查；尚无残差→稳定性→观测误差的独立认证链。spec 同步此边界，无接口版本变化。
- 核对 FormalScience ACL 2026 论文、固定仓库快照和选定源码；区分论文 200 项与更新版 215 项数据，以及 Lean 有效性、LLM 语义评分和人工/后处理审计。宽泛教材自动形式化明显重合；多视域与定量证书是可区分方向，尚不声称全领域优先权。
- 重新执行必需真实 Lean 的 74 项 unittest 全部通过、无跳过；九个本地声明模块分别重查通过。运行时摘要与上一轮实验保持一致。文档/样例检查通过，核对 116 个本地链接、九个可重建 bundle、归档实验源码新鲜度与 104 项资料索引。
- 后续研究优先级：最小模型/场景语义与构造可靠性→统一证书演算及组合可靠性→无参考解残差认证与独立候选后端。教材系统形式化继续保留在这些接口成熟之后的计划中。

### 2026-12-02：v0.8，四项创新点核心实现

- Python 包 0.6.0，spec 0.6；新增 typed_model、certificate_program、poisson_residual 三种方言；有限概率增加仿射观测传播。Scenario/未知值/来源、独立 Context、执行/判定以及无默认容差规则保留。
- 第一/三项：参数化模型的实现/行为语义、构造正确性、精确 refinement 与非唯一 approximation 及组合；多类型关系语法、类型判定可靠/完整、保类型/保指称的实体编译；逐输入检查原始量纲项、导数、全域定律/视域和非空实现。旧方言未注册谓词探针现被拒绝。
- 第二项：统一的仿射误差代数、带域/映射/误差索引的 Derivation 与 soundness，运行时实际执行限制/三角/非线性/覆盖/多步动力学，输出连接到模型行为保证；通用 Grönwall/recurrence/概率测度传播均已有实际全称证明。
- 第四项：单位区间 Poisson 的无参考解残差稳定性、连续解存在性、两类原候选及实际外部 SymPy Galerkin 验收；保留旧参考解基线。本阶段尚无网格/弱解/CFD/DFT/训练网络；网格后续进展见下一条。
- 验证：101 项必需真实 Lean 的 unittest 全部通过，无跳过；Lake 构建和 13 个声明模块分别重查通过。原 22 项真实 Lean 实验与 4 项拒绝用例已用当前源码重跑；[新增 19 项语义/外部候选实验和 3 项拒绝用例](docs/experiments/semantics.md) 均完成；文档/20 个可重建 bundle、两份实验报告的当前源码与候选生成器绑定检查通过。

### 2026-12-02：v0.9，张量/仿射流形子集与多单元网格

- Python 0.7.0/spec 0.7，新增 `physhorizon.affine_tensor/0.1`、`physhorizon.interval_mesh/0.1`；公共注册表为 12 插件/12 实际 Lean checker。自然语言规划收敛为候选形式化 IR 输入适配，本轮没有开发 Agent。教材理论批量形式化继续暂不启动。
- [Geometry.lean](lean/PhysHorizon/Geometry.lean)/[geometry.py](src/physhorizon/geometry.py)：维数 1…4、秩≤2，显式上下指标/SI/坐标；全局仿射图双向逆、C∞、Jacobian、显式转换与全部三图 cocycle。实际分量等式、对偶配对/双线性/trace/作用不变量和收缩类型进入审核命题。样例含三图和七类张量；一般局部非线性流形/曲率/高阶张量仍待相应语义扩展。
- [Mesh.lean](lean/PhysHorizon/Mesh.lean)/[mesh.py](src/physhorizon/mesh.py)：Mesh/Discretization/Run/Candidate 固定引用，2…16 单元非均匀区间网格；边界、形函数端点/导数、真实刚度/载荷积分、装配值和代数缺陷由 Lean 重查。光滑重构残差 R＋单元重构差 V/G 对每个连续解和每个域内点证明值误差≤R+V、梯度误差≤R+G；顶点斜率有明确左单元语义。没有使用参考解或把离散残差当作连续误差。
- [独立 SymPy 网格工具](tools/candidates/sympy_mesh.py) 实际组装、求解非均匀多单元问题并输出同一候选协议。[10 项新实验](docs/experiments/geometry_mesh.md) 和 9 项错配拒绝用例完成，保证全部通过并重放；两单元 R=3 也通过实际残差组合；三/四/六单元值上界 7/27、5/32、2/27。错误节点报告非零离散缺陷并保留相应连续保证；严格限值 inconclusive。原 22 项基础实验/4 项拒绝、19 项语义实验/3 项拒绝均按最终运行时重新执行。
- 验证：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的 117 项全部通过、无跳过（最终轮 252.585 秒）；Lake 构建（5772 jobs）、15 个声明模块逐一 leanchecker 重查、24 个可重建 bundle、三份实验的当前源码绑定与文档链接均通过。张量及外部网格的 CLI 重放通过；显式严格 --limit 的有效请求重放仍通过并保留 acceptance=inconclusive。


### 2026-12-02：v0.10，第四项闭环与教材首章节

- Python 0.8.0/spec 0.8；新增 theory_catalog、relu_candidate、newton_particle 三方言，公共注册表 15 插件/15 实际 Lean checker，旧 25 模板与已有 bundle 语义不变。
- [WeakComputation.lean](lean/PhysHorizon/WeakComputation.lean)：任意完备实 Hilbert 空间、连续强制双线性型下解存在唯一、残差范数→解/线性观测误差、任意候选的可容许重构＋观测缺陷转移；五项带完整条件的通用请求实际内核检查。
- [Relu.lean](lean/PhysHorizon/Relu.lean)/[learned.py](src/physhorizon/learned.py)：真实梯度训练，精确存储权重、每个单元网络恒等/内部导数、连续全域误差。输入/输出原文/权重/源码/运行日志逐项对应并固定引用，训练损失和成功退出不作证明。[12 项实际实验](docs/experiments/computation.md)全部保证通过且重放，12 项错配或虚假证明拒绝；严格阈值保留已证保证。
- 教材计划从预留进入实施：[牛顿质点章节](docs/textbooks/newton-particle.md)收录 8 项全称命题，任意有限维 Lean 状态/定律和推导，JSON 支持 1–4 维惯性 SI 实例。实际证明质量条件、初态、位置系数、第二定律、动量/功率/总能量及 Galilei 关系，量纲同时绑定到审核命题。来源/章节/许可边界与后续章节列于准入记录。
- 已完成第四项核心验收路径；高维 FEM/CFD/DFT、具体 Sobolev 空间/强制性证明、多层网络及硬件推理误差继续作为插件扩展，未列为已实现能力。下一教材顺序为中心力/角动量、谐振子及一般 ODE，再推进 Lagrange/Hamilton 与其它成熟理论。
- 验证：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的 135 项全部通过、无跳过（292.053 秒）；Lake 构建 5786 jobs、18 个声明模块逐一 leanchecker 重查通过。四组真实实验共 63 项（原 22＋19＋10、本轮 12）全部符合预期，28 项语义错配/虚假证明拒绝；原三组已按最终源码实际重跑，四份报告绑定同一运行时。28 个存储 bundle 与构建器一致，文档/证据闭包/报告新鲜度检查通过；实际网络、严格预算有效请求、一般弱形式目录及 SI Newton 模型的 CLI 重放通过。


### 2026-12-02：v0.11，教材续章与主教材准备

- Python 0.9.0/spec 0.9，新增 `physhorizon.harmonic_motion/0.1`，公共注册表为 16 插件／16 实际 Lean checker。原 25 核心模板、弱形式 5、Newton 8 的包签名不变；新增 16 项后共 54 个全称模板。
- [Mechanics.lean](lean/PhysHorizon/Mechanics.lean) 增加中心力／力矩与任意有限维反对称角动量、双体总动量区间守恒、真实 sin/cos 运动、两级导数、Hooke 定律、两初态、弹簧能量及同初态唯一性。唯一性以两解差的正定能量证明，不当作构造前提。
- 一维自然分析力学计算实际 `L=mv²/2−U(x)`／`H=p²/(2m)+U(x)` 的偏导，证明 Newton↔Euler–Lagrange／Hamilton、Legendre 能量关系和空间势的链式法则。当前限 Cartesian 一自由度、固定质量、时间无显含；一般作用量变分、广义坐标与约束列入下一章节。
- [oscillator.py](src/physhorizon/oscillator.py) 将 n=1…4 的实际系数、SI、无量纲相位、频率关系、两初态、唯一性、能量和全部角动量常数绑定同一实际审核命题；n=1 同时认证三种描述。Scenario Unknown／来源和独立 Context、执行／判定、无默认容差规则保留。新增六个可重建 bundle 与 [章节说明](docs/textbooks/mechanics.md)。
- [教材 PDF 清单](docs/textbooks/materials.md) 按经典／理论力学→电动力学／量子／热统→狭义／广义相对论组织。现在优先一本用户选定的经典力学主教材；当前按标准主题原创实现，未宣称已读取建议书目或逐页收录。OpenStax 两主题页已取得，Tong PDF 返回 403、未导入；待提供主教材后补版次／章节／页码映射。
- 最终验证：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的 148 项全部通过、无跳过（397.829 秒）。Lake 构建 5788 jobs、19 个声明模块逐一 leanchecker 重查通过；新增 11 项实际实验／18 项拒绝，连同按最终运行时真实重跑的原四组，共 74 项实验／46 项拒绝均符合预期。五份报告绑定相同运行时与 Lean 环境。文档检查核对 34 个可重建 bundle、证据闭包、报告新鲜度和 293 个本地链接；谐振子实例与一维分析力学目录的 CLI 执行／重放通过。

### 2026-12-02：惯性定律的对象语义说明

- 对照实际 `Motion`、`SecondLaw`、`first_law` 和 `inertial_motion` Claim，说明运动学对象、模型定律、适用条件、数学推导与证据绑定的关系。净外力为零允许多个外力互相抵消；未声明外力不推定为零。
- spec 明确现有边界：惯性系由 Context 选择，惯性运动在 Newton 动力学下作为条件推论；现有模板要求全时间零合力，直接结论是区间速度恒定。独立惯性系语义／存在性、只要求局部区间零合力、一般位置仿射定理及作用力切换事件仍待对应扩充。没有修改运行时、包签名或样例。
- 本轮单独执行 `build_catalog("mechanics.newton_particle", ["inertial_motion"])`，完整量词／前提类型与实际 Lean 内核审核通过，`overall=pass, acceptance=null`；传递公理为原允许集合。文档／样例检查通过；本轮无运行时变更，沿用前轮 148 项回归记录。

### 2026-12-02：领域对象设计复核与扫描教材

- 对照第 3、5、6.3、7 节及源码，补充第 3.3 节：区分场景实体身份、质点／刚体等模型表示、惯性／自由等带条件性质；给出 Frame、系统边界、相互作用及刚体构形的语义交付要求。现有关系编译器要求保持 sort，完整领域对象及跨表示构造桥接仍未实现，没有把设计计作能力。
- 调整下一批教材优先级：先补领域对象及 Scenario 映射，再扩展广义坐标／刚体等章节。每个包须交付定义／构造／性质／定律与实例对应，概念签名字符串不替代语义。
- [教材材料说明](docs/textbooks/materials.md) 补充扫描 PDF 的按章处理流程：原件与页图定位、OCR 候选、公式／图注与前提回看、版次／页序／印刷页码绑定。识别状态与数学证书独立；Lean 不能证明转录忠实于原书。本轮未收到 PDF、未处理教材；本机存在页图渲染工具，尚无安装好的通用 OCR 引擎或项目 OCR 流水线。
- 本轮仅调整设计、实际能力说明和材料流程；无运行时、包签名或样例语义变化。文档／样例检查通过，沿用前轮 148 项运行时回归记录。


### 2026-12-02：v0.12，架构缺口补齐与梁／阿诺尔德主教材首批

- Python 0.10.0/spec 0.10。对照第 3.3、5、6.3、7 节，先补实际领域对象与跨表示构造；保留旧关系编译器的 sort 约束和旧 Theory Package 签名。公共注册表 17 插件／17 Lean checker、92 项全称模板（新增 38，力学合计 62）。
- 新增 Frames／Bodies／Analytical 三个 Lean 声明模块。参考系包含正交基与两级真实导数、正逆变换与坐标复合；惯性性质量化所有自由测试运动、非惯性以具体反例见证。局部惯性运动定理同时推出速度恒定和位置仿射；动系力学含实际惯性项和系数 2 的 Coriolis 项。
- 实体／场景／系统／相互作用／质点／刚体／正质量分布成为实际对象。刚体材料嵌入证明单射、姿态 det=1、点间距离保持；质心、成对内力抵消、惯量、转动动能及角动量关系已证明。asPoint 实际保留实体／Frame／总质量并构造质心运动；运动先转换至绑定参考系，投影仅承诺质心观测。
- 新对象方言绑定原 Scenario 的同一物体、两种表示和来源。未知作用清单保留合力 Unknown，候选加速度只用于明确运动学；不生成第二定律／自由粒子证明，动力学 pending 与几何／投影 pass 分别保存。完整清单中多个外力平衡不标自由；系统内部作用不算外力。
- 按梁昆淼《理论力学》第4版与阿诺尔德《数学方法》第4版为主、朗道《力学》第5版检查，核对三份 PDF 的版本／ISBN／字节摘要及 38 个原扫描页，建立 7 组命题映射。source manifest 与 tools/check_textbooks.py 独立记录来源忠实度，未将文件哈希或页图核对称为 Lean 证明，也未传播书籍资产。
- 新收录多维 Cartesian 自然系统实际 L/H 偏导、Newton/EL/Hamilton 等价、Legendre／能量、线性完整约束零虚功／达朗贝尔、循环坐标，以及真实积分上的二次变分展开／导数与固定端点驻值充分定理。来源／范围见 [教材记录](docs/textbooks/objects-mechanics.md)。
- 当前继续项：一般曲坐标动能与非线性／时变约束、一般变分的必要充分方向和 Noether；连续质量模型、刚体 Euler 动力学／主轴／陀螺、耦合小振动、Kepler／Hamilton–Jacobi／辛及 Poisson 理论。现有有限材料和给定自转是明确子模型，不把选定命题族称为三本教材已全部完成。
- 最终验证：Lake 构建 5800 jobs、22 个声明模块逐一 leanchecker 重查通过；源码稳定后完整执行 `PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`，164 项全部通过、无跳过（398.792 秒）。六组实际实验全部按最终运行时重跑，共 90 项／70 项拒绝，报告绑定同一 Lean 环境；新对象组 16 项／24 项拒绝，未知清单两例按预期保留动力学 pending。来源核对和文档检查通过，44 个 bundle 可重建、331 个本地链接有效。旋转系、未知清单和二次作用量目录的 CLI 执行与重放通过。


### 2026-12-02：v0.13，主教材十个扩展目录与完整书签索引

- Python 0.11.0/spec 0.11；新增十个目录、79 项全称模板，力学 141／全系统 171；18 插件／checker、32 声明模块。一般含时 L/Noether、非线性约束、Euler 刚体、给定模态及正定谱、Poisson Jacobi、Kepler、HJ、连续介质和非线性证书进入安装目录。
- 五类精确模型为耦合振子、自由对称陀螺、圆形 Kepler、自由 HJ、Noether 谐振子，均通过同一确定性验收和重放。Scenario Unknown、独立 Context、执行／判定和无默认容差保持。
- 三本书 386 项书签完整索引；88 页复核、21 组范围映射。该阶段 285 indexed／101 partial／0 formalized，目录和选定定理未称为整书完成。合计 59 个存储 bundle 均可重建。
- 阶段验证：180 项必需真实 Lean 的 unittest 全通过（680.883 秒），32 模块逐一重查；七组实际实验 114 项、102 项拒绝检查完成。后续追加证明与最终源码的验证见下条。

### 2026-12-02：v0.14，必要方向、跨模型推导与整节证据验收

- Python 0.12.0/spec 0.12；扩展目录增加至 109，力学 171／全系统 201。增加真实紧支撑作用量驻值→开区间 EL；连续函数变分基本引理和支配条件完整保留。一般正定 M,K 的质量白化、任意初态解构造及区间唯一性不再以给定模态代替。
- 真实 Jacobian 保辛的梯度 kick／逆和三次母函数实例；极坐标两级导数、Binet 与偏心率／能量分类；圆轨道返回与正周期律；物质加速度及当地偏导差商极限、稳恒旋转非零加速度见证；Euler 动量→沿流 Bernoulli，显式截面条件→Torricelli／Venturi。
- 覆盖账本 schema 0.2 接入独立完整清单和完整 Assessment。关闭必须先审阅整节源范围／内容项，绑定精确安装命题，然后实际运行及重放；重算哈希、自报通过、缺 Lean 和旧环境均不能关闭。梁 §12.1.3 的 9 内容项／10 正式义务完成；父章节保持 partial。
- 该阶段 111 原页／25 范围映射；386 目录为 276 indexed／109 partial／1 formalized，仍有大量整书义务未闭合。
- 稳定源码验证：184 项必需真实 Lean 的 unittest 全部通过、无跳过（807.467 秒）；Lake 构建 6290 jobs，32 声明模块逐一 leanchecker 重查。七组实际实验全部按最终源码重跑，114 项实验／112 项拒绝符合预期；59 可重建 bundle、386 本地链接、来源和章节实际重放、文档检查均通过。验证日志在本地 `.physhorizon/mechanics-admission-*.log`，实验记录为版本化 docs/experiments 文档。

### 2026-12-02：v0.15，完整简正坐标与所有解的表示

- Python 0.13.0/spec 0.13；耦合振动目录从 13 扩至 25 项，扩展目录 121／力学 183／全系统 213。Lean Lake 元数据与 Python 包版本同步；原交换格式保持，18 插件／checker 和 32 声明模块不变。
- 实际二次型 Fréchet 微分构造 `quadraticJet`，证明 EL 与矩阵律双向等价；正定谱构造同时合同 S,T 及双向逆，把真实 L 化为独立振子之和。运动变换逐项带两级导数，证明可逆动力学等价与逐分量解耦。
- 构造各坐标频率不同的 `diagonalMotion`，恢复任意初态；由差能量导数为零证明全实时间唯一性，再证明所有解具有振幅／相位形式，零振幅亦覆盖。同一变换对原耦合系统的每条解都适用，不只验证候选解。
- 梁 §5.3.2 全节原文与公式复核，8 内容项／14 正式义务保存实际证据并重放；与 §12.1.3 合计 2 节／24 义务。111 原页、26 组映射，386 条目录为 275 indexed／109 partial／2 formalized。没有把上一节 Taylor 近似、后续特征行列式及非正定刚度扩张为已完成。
- 当前整套教材仍未完成。一般流形及动能度量、非完整约束、更多变分例题、零模／极值与 Floquet、Euler 角与一般陀螺、完整轨道时间解、Liouville 体积／作用角／微分形式、平均化／微扰／KAM／附录，以及连续介质控制体／边界问题仍逐项开放；准确条目见逐节覆盖和教材记录。
- 本次新增六类关键前提删除拒绝检查；185 项必需真实 Lean 的 unittest 全通过、无跳过（929.591 秒），Lake 构建 6294 jobs、32 声明模块 leanchecker 重查通过；七组当时源码实验共 114 项／118 项拒绝完成。下条改变默认参考流程并继续扩展物理，最终状态以新记录为准。

### 2026-12-02：v0.16，混合谱力学与可选教材参考

- 按用户纠正停止整书 OCR；去掉默认实验、unittest 与文档校验中的 PDF／出处／逐节清单依赖。既有参考数据和显式审计工具可选保留，不再作为物理能力或进度指标；旧环境证据需要单独重认证。保留 Scenario 输入来源和建模上下文的实际语义。
- Python/spec 0.14；正定质量与任意对称刚度的同时合同构造、零模仿射漂移、负模双曲函数、混合谱真实 Motion、任意初态存在／全局唯一／全部解表示，以及半正定刚度的非负模态共新增 11 个安装模板。扩展132／力学194／全系统224；18 插件／checker、32 声明模块、五种精确 JSON 模型种类不变。
- 三坐标正／零／负特征值的实际 Lean 实例通过，并拒绝把零模初速度抹成零、把不稳定模加速度符号写反；新增五类必要前提删除检查。附加实验禁止读取 books 及五份教材参考台账时，通用混合模态、刚体对象和精确 HJ 模型的实际 Lean 验收／重放均通过，参考读取次数为零。本阶段 179 项必需真实 Lean 的 unittest 全部通过、无跳过（862.153 秒），Lake 构建 6300 jobs、32 声明模块重查通过；七组实验 114 项／120 项拒绝完成，59 个可重建 bundle 和文档检查通过。下一条新增能力后的验证另记。
- 整套力学尚未完成：一般坐标／动能度量、非完整约束、完整刚体／轨道解、体积流与作用角／微分形式、扰动与 KAM，以及连续介质控制体／边界问题继续按物理依赖推进。

### 2026-12-02：v0.17，非线性坐标与非完整约束

- Python/spec 0.15，新增 `Coordinates.lean` 与 `Nonholonomic.lean` 及两个全称目录：19 个非线性坐标模板、25 个非完整约束模板。扩展176／力学238／全系统268；34 个声明模块，18 插件／checker，原交换 envelope 与五种精确模型保持。
- 有限维定常非线性 Map 带真实 Jacobian／Hessian，实际构造两级运动和拉回 L；证明加速度 Hessian 项、动量余切拉回、精确能量、EL 推送及满秩下反向对应、自然系统 Newton／EL 和动能度量正定性。全局 shear 与自由直线运动在曲坐标下的真实轨迹检验二次速度项和度量交叉项。
- 线性仿射速度约束将允许速度、虚位移、反力和 d’Alembert 定律分别定义；真实微分推出加速度条件，Gram 逆构造乘子／约束加速度并证明唯一性。能量变化保留非齐次约束功率，未默认零功率。接触约束有实际非对合 Lie 括号、完整运动和受约束定律；移动约束有非零功率反例。
- 本阶段验证与后续有限对称性／正则变换合并进行，最终数字与范围见下一条；没有将构建中的测试或未完成检查计作通过。一般流形图册、含时非线性坐标、约束 ODE 存在唯一仍未交付。

### 2026-12-02：v0.18，有限对称性、正则动力学对应与 SO(3) 主轴

- Python/spec/Lake 0.16；现有 theory_catalog 增加 32 项完整命题，扩展208／力学270／全系统300。新增模板和概念签名改变相应目录包与 bundle digest；五种 JSON 模型、18 插件／checker、34 声明模块不变。教材作为可选参考，不进行整书 OCR，不要求为每个对象登记书名／页码；原场景输入与建模条件的语义来源继续保留。
- `FiniteVariation` 保存变换参数和时间的实际导数，先证明有限 `L dt` 的参数微分，再由准不变性推导无穷小 Noether 恒等式，结合 EL 证明守恒。实际平移／时间平移／轴向旋转群分别给出动量、能量与角动量。Galilei boost 的非零 gauge 密度来自真实全导数边界项，最终电荷为 `p·tu−mq·u`；没有把严格不变性或守恒结论当作输入事实。
- 非线性正则 Jacobian 的可逆性由保辛及非退化证明；在准确 `K∘f=H` 下，Hamilton 向量场、实际 Curve 的方程双向对应和两组 Poisson 观测对应均已证明。梯度 kick 后的 `kickHamiltonian` 带完整联合导数及 Hessian 项；实际轨迹 `Q=1+2t,P=2+3(1+2t)²` 验证新 H／方程／守恒量及括号，错误新 H 和删 Hessian 候选被拒绝。
- 从实对称谱基构造 det=1 的主轴 Q，正定惯量得到全部正主惯量。叉积 cofactor 恒等式保留 determinant 因子，SO(3) 下实际转换角速度、力矩与惯量并证明 Euler 方程等价。反射矩阵的实际反例显示正交性不能替代 det=1。
- 新实例和反例由 `tools/mechanics_probes.py` 提供完整命题，实际 Lean 审计结果存入教材实验报告；不把 Python 测试替身、候选 hash 或书页记录称为证明。
- 已完成的验证：Lake 构建 6310 jobs、34 个声明模块逐一 leanchecker 重查通过。七组实际实验按最终源码重跑，合计 116 项实验、144 项错误输入或候选证明拒绝，另有 9 项完整命题的实际 Lean 实例，全部符合预期；报告绑定同一运行时与 Lean 环境。未知相互作用的两例仍保留独立几何／构造 pass 和动力学 pending，严格调用方阈值的预期 fail／inconclusive 也分别保留。文档检查核对 61 个可重建 bundle、373 个本地链接及实验工件绑定；有限对称性、正则动力学和 SO(3) 主轴三组 CLI 在独立进程中实际执行与重放均通过。禁止读取教材与参考台账的三项实验也已按最终源码通过，参考读取次数为零。
- 稳定源码完整回归：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的 186 项全部通过、无跳过（1541.597 秒）。验证日志为本地 `.physhorizon/mechanics-transport-*.log`，实际实验存于 [实验记录](docs/experiments/textbooks.md)。
- 整套力学尚未完成，待补内容按物理依赖列于[力学理论库](docs/textbooks/textbook-mechanics.md)：一般图册／含时坐标、约束 ODE、Euler 角／非对称和重陀螺、完整轨道时间解、体积流／作用角／微分形式、平均化／KAM，以及连续介质全局积分与边界问题。本轮完成项没有覆盖这些剩余理论。

### 2026-12-02：本地交卷证明与四球竞赛题

- 新增 [题目／交卷样例](examples/contest_collision/README.md)。`Problem.lean` 独立描述四球、两根理想柔绳、等质量和初始几何，明确先碰撞后断线及 ABC 质心；`SubmissionSpec` 只要求解存在、碰撞唯一和全局唯一最近时刻，不预设答案公式。Scenario 数值槽保持 Unknown，Context 对正的 m/l/v0 全称量化。
- `Submission.lean` 从向量冲量方程、单向柔绳非伸长／互补条件和弹性恢复关系推出两根正张力冲量与唯一速度，验证总动量和能量。碰撞使用速度跳变状态；后续阶段复用实际 `Newton.Motion` 与 `Bodies.MassDistribution`，由无外力定律证明所有合法运动的质心／相对轨迹和配方恒等式。答案 `sqrt(3)*l/(4*v0)` 对所有正参数成立，最短距离 `l/6` 为额外推导结果。
- [本地插件](examples/contest_collision/local_plugin.py) 显式注册进既有 `Registry/evaluate/replay`，11 个工件形成题目—交卷—碰撞 Claim—答案 Claim 的内容／证据 DAG，产生两项真实 Lean 内核／类型／传递公理审计证书。JSON 提交的精确系数另证与 Lean 答案一致，不通过 Python 答案表验收；未增加默认容差或已安装理论模板。核心 Python 包、18 个内置插件／checker、34 个声明模块和 300 个目录模板保持原版本。
- 实际实验已通过正确交卷与新后端重放；错误系数不能通过所交证明，正确的碰撞项仍保留 pass，等价系数 `2/8` 可通过。`Counterexamples.lean` 另证错误时间严格更差及直接交换 B/D 速度违反绳约束；3 项语义／源码绑定变更与 3 项错误证明（公理、sorry、证明其它命题）均被拒绝。完整证书和反证见[实际实验存档](docs/experiments/contest_collision.md)。
- 最终验证：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 共 194 项全部通过、无跳过（1287.494 秒），含本轮新增 8 项。原自由落体 bundle 已按构建器重建，语义摘要不变；`python3 tools/check_design.py` 检查通过，覆盖 62 个可重建 bundle、本题两项主证书／独立反证／6 项拒绝实验与全部历史报告绑定。核心运行时和 Lean 编译环境摘要保持原值。日志存于本地 `.physhorizon/contest-collision/`。
- 当前是本机开发者 Lean 代码与明确注册的题目适配器，不是任意题目 JSON 编译器或不可信交卷隔离服务。教材库是复用路径，不是自写证明的准入条件；无需教材 OCR、出处台账或 Agent。

### 2026-12-02：四球 Problem 代码语义复核

- 按实际源码逐段核对 `Ball/Parameters/ImpactState`、初始构形、向量冲量、柔绳非伸长与互补、恢复关系、独立碰后 Motion、ABC 质心和 `SubmissionSpec` 的量词结构。柔绳瞬时约束由本题 `ImpactLaws` 显式定义；碰后断线无冲量由初始速度对接及无外力方程表达。`ImpactState` 本身不保证定律，合法性须有 `ImpactLaws` 证明。
- 本轮仅解释与文档进度更新，无接口、题目或交卷源码变更；此前 194 项完整回归仍属上一轮实际结果，本轮不重复计作新执行。

### 2026-12-02：v0.19，微宏联络与力学后续理论

- Python/spec/Lake 0.17；新增九个 Lean 模块与九个全称目录、100 个完整命题。扩展目录308／力学370／全系统400，19插件／checker、43声明模块。新增 JSON 方言 `physhorizon.finite_moment_projection/0.1`；CLI 显式预算支持 acceleration／kinetic_energy，通用定理和系统均无默认物理容差。
- 联络从实际逐粒子定律推导：成对反内力抵消、二次外场闭合项 c Varₘ(x)、质心／内部动能精确分解；在显式初态、共同管、Lipschitz 和全时段方差条件下证明实际轨迹误差。弹簧耦合两粒子的质心有精确联络，非线性场另有真实全时间静止解反驳朴素宏观律。指定状态 JSON 证明与通用时间演化定理分开，不把单状态数值当轨迹证书。
- 同一实验和观测下，预测带分离推出不存在兼容观测；共同概率空间上，两份不相容覆盖保证的失败概率和至少为1，无独立性假设。已用具体预测带验证兼容／不兼容，并拒绝把重叠带称为冲突；概率覆盖本身仍需单独证据。第7.2–7.3节记录跨视域义务、区分实验和外部LLM候选发现的角色；没有开发Agent。
- 力学新增真实椭圆 Kepler 反演／时间解／面积与残差，含时非线性坐标的混合加速度／L/EL，约束ODE局部解与真实接触实例，冲量／拉直绳互补／恢复系数／内部冲量网络，开系质量流与火箭积分，最小／最大轴横向稳定／中间轴线性增长，C¹正则局部逆／含时kick／实际保辛体积，以及谐振子作用角／作用积分。完整类型及边界见spec4.19与[力学范围](docs/textbooks/textbook-mechanics.md)。
- 人工语义复核纠正微宏反例中宏观力的总质量因子，修正后实际重建并通过内核。九个新增目录的100命题均已按最终源码执行类型／内核／公理审核及重放；Lake构建6328 jobs、43声明模块逐一leanchecker通过。微宏专项9项测试通过，包括完整目录、伪造数值拒绝、缺后端分维状态、来源stale，以及CLI保存显式阈值请求后的独立进程重放。另对4／8／16粒子的非线性外场投影逐一实际验收与重放，均pass；16为当前JSON方言的显式容量上限，通用Lean定理的有限粒子数不受此接口上限限制。八组实验均已按最终运行时和同一Lean环境实际重跑：134项实验／157项拒绝检查符合预期，另18项完整命题的具体Lean实例通过。四球交卷的两份主证书、独立反证、六项拒绝及新后端重放也已在新环境重新认证并归档。文档／工件检查通过，74个可重建bundle、426个本地链接有效；该检查核对存档绑定，不把存档摘要当证明。稳定源码下完整执行 `PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`：203项全部通过、无跳过（1760.525秒）。完整回归、构建、模块重查和实验日志保存在本地 `.physhorizon/mechanics-next/`。
- 仍未完成：一般流形图册／全局约束流、完整Euler角／重陀螺和中间轴非线性不稳定、所有Kepler初态完备性／散射、一般Hamilton流保辛／HJ完全积分／一般作用角／微分形式、平均化／KAM／分岔，以及连续介质全局积分和边界问题。微宏联络尚限有限粒子与矩，不宣称已完成动理学→流体／统计物理／RG。根据“力学完成后电动力学”的顺序，本轮尚未启动电动力学。

### 2026-12-03：v0.20，模块复用与输入／模型／结果分层

- Python/spec/Lake0.18；新增不可变资源描述、安装索引／请求构造、真实Lean类型导出及一次apply前提匹配；625资源／406模板／45声明模块。命中不自动通过，缺前提保留义务，完整应用绑定实际证书并由新后端重放。
- 新增来源角色账本及传递依赖检查；四球Scenario／Model／Problem／Submission分层、12工件、本地方言0.2。保留Unknown，模型采用条件明确；碰后结果只在交卷候选中提出并证明；答案主证书同时检查一般观测规格。账本不认证自然语言含义或证据句柄。
- 六项合法行为／观测定理完成实际内核验收及重放；允许隐藏状态不唯一、未知候选定律关系和调用者指定区间。四项独立Lean实例覆盖空解不可认证、可区分观测不可唯一确定、不同定律共享观测及预测分歧阻止唯一确定。
- 406个完整模板已逐一实际导出类型／前提／结论并检查内核；新增17项专项测试通过，包括版本绑定、真实惯性定律缺前提、契约路径和来源污染拒绝。Lake构建6332 jobs通过。45声明模块已逐一内核重查通过，四球专项9项通过；八组历史实验134项／157项拒绝及额外18项Lean实例已在新环境重跑符合预期。四球两项主证书、反证、六项拒绝和新后端重放已重新归档；文档／样例检查通过，75个可重建bundle、448个本地链接有效。最终完整回归以PHYSHORIZON_REQUIRE_LEAN=1执行221项，全部通过、无跳过（1818.362秒）；新增18项，其中复用专项17项、竞赛分层1项。CLI资源查询／准备／验收／独立重放／缺前提／账本均实际跑通。日志保存在本地.physhorizon/reuse/。实验见[复用审计](docs/experiments/reuse.md)。
- 未开发agent、自动选律、自然语言事实提取、语义搜索或任意多步证明器。前提匹配是受信本地开发者源码接口，未新增不可信代码执行服务。

### 2026-12-03: v0.21 — public distribution and community foundation

- Python/Lake/spec 0.19.0/0.19. Public README, searchable English tutorial site, installation/API/trust guides, contribution tracks, governance, Apache-2.0 license/notices, citation metadata, issue forms, and pull-request template added. Repository and site targets use scimate-ai/PhysHorizon. Existing historical engineering records remain intact.
- Source-only Lean project and schemas are included in a small pure-Python wheel. setup-lean explicitly provisions a writable pinned project from either checkout or wheel; doctor only reports readiness. Cache/project environment overrides support installed use outside a checkout. No implicit build/download during evaluation, no agent work.
- Independent impulse-theorem example registers its own descriptor, builder, adapter and actual checker without editing the built-in catalogue. Actual kernel proof/replay and retained missing impulse-balance premise passed. Seven installation/protocol tests plus one actual community theorem test passed; copy/fingerprint/idempotence/mismatch and pending behavior checked.
- Initial wheel/sdist passed content/license/twine checks; fresh-venv wheel install outside the repository discovered625 resources, materialized45 source modules, preserved pending results without checker, and actually verified/replayed a theorem against the explicitly configured backend. English MkDocs strict build passed. Existing formal runtime/archive validation is rerunning after installation changes; final results are recorded below when complete.
- GitHub Actions files cover multi-Python package tests, actual Lean validation, English Pages, and explicitly selected package uploads. Release upload targets require a matching version tag and actual formal verification. Public GitHub creation/push, Pages enablement and PyPI publisher/account configuration have not been performed. No claim that pip install from the public index or the hosted site is live.

- Additional completed distribution checks: all 45 declaration modules were independently replayed by leanchecker; all four public tutorial blocks ran outside the repository working directory with the actual backend. An installed wheel also materialized and built its own writable cache project, then verified/replayed a theorem without selecting the checkout backend. This test reused already locked dependency checkouts; a cold network installation has not been tested. The independent community distribution was installed and its actual proof/replay passed. Full regression and historical report refresh remain in progress.

- The documented wheel setup-lean command also completed its explicit network-enabled cache/download/build path successfully. The test used the already installed locked toolchain and dependency checkouts, so it does not claim a fresh-machine installation. Ordinary CI was tested with the backend deliberately unavailable: 136 tests ran successfully in 20.959 seconds, with 14 expected backend-related skips; this is separate from the required-Lean full regression. CI now installs the independent community distribution before invoking its own command.

- Release artifact inspection now compares packaged Python, Lean, locks and schema bytes with the current sources and derives the module set from source files. Public local-validation scope is recorded in site_docs/reference/validation.md, including untested platforms and the distinction between local checks and remote CI/publication.

- Historical experiment refresh completed for all eight matrices: 134 actual experiments and 157 rejection checks, plus 18 concrete Lean kernel instances. The resource reuse audit re-exported all 406 full theorem types across 625 resources, checked complete/missing-premise applications and fresh replay, and refreshed its bound archive. Final contest archiving and required-Lean regression are still in progress.

- Final archive/design check passed with 75 rebuildable bundles and 429 valid local links. The contest certificate pair, independent refutation, six rejection cases and fresh replay were actually regenerated and archived under the final v0.19 runtime. All archived experiment runtime bindings now match the implementation; the final required-Lean suite is completing its remaining tests.

- Final stable-runtime validation completed: PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v passed all 229 cases, no skips, in 1977.224 seconds. The 45-module leanchecker replay, four strengthened actual tutorial checks, backend-free tutorial run, 15-page strict English site build, exact-source wheel/sdist/twine checks, independent sdist rebuild, isolated wheel proof/replay, wheel-owned cache build, explicit setup command and independently installed community example all passed. Eight experiment matrices (134 experiments / 157 rejections / 18 extra kernel instances), all 406 type exports and contest certificates/refutation/rejections/fresh replay were actually regenerated under the final runtime. Design checks passed for 75 bundles and 429 links. Logs are .physhorizon/open-source/.
- Distribution artifacts are physhorizon-0.19.0-py3-none-any.whl (325,903 bytes) and physhorizon-0.19.0.tar.gz (318,596 bytes). Public English validation detail is [recorded here](site_docs/reference/validation.md). Remote Linux/multi-Python CI, a fresh-machine install and public release remain unexecuted; repository creation/push, Pages enablement and PyPI Trusted Publisher configuration/upload are the remaining external release steps. No agent was implemented.

### 2026-12-03: initial public source publication

- The user explicitly authorized pushing the open-source project to https://github.com/SciMate-AI/PhysHorizon. The target is an existing empty public repository and the authenticated account has write access. Local Git tracking is initialized on main; textbooks, dependency/build caches, virtual environments and local configuration remain excluded.
- Public English instructions now provide a direct clone-and-install path. No Python, Lean, schema or formal-semantic interface changed. The preceding 229-test actual-backend result remains the latest full regression; publication checks cover documentation consistency, artifact contents and the exact staged source set. The public PyPI release remains pending.
- Initial source commit 33896a259fbadf23e9d8bc7e6e996d1bbc1b4051 was successfully pushed to main and confirmed through the GitHub API. The published tree contains 371 files; no textbook PDFs, dependency/build caches, virtual environments or local credentials were staged. This round's design check passed for 75 rebuildable bundles and 429 local links; the English site passed strict build. These checks do not repeat the preceding full formal regression.
- First remote CI executed: the Linux documentation job passed, while the Python matrix stopped because ubuntu-latest resolved to Ubuntu 26.04, which has no Python 3.9 setup artifact. Python jobs are now pinned to Ubuntu 22.04 and fail-fast is disabled. The first Pages build reached configuration before Pages was enabled; the repository has since been configured for workflow-based Pages and deployment is being rerun. Final remote results are recorded after completion; PyPI remains unpublished.
- Remote checks for cab6f6a266ca2712612c95b848cabe88cd231bf6 completed successfully: Python 3.9, 3.12 and 3.13 on Ubuntu 22.04 plus documentation CI, including ordinary tests, design consistency, release artifact inspection, installed wheel smoke tests and the independent community package. These jobs intentionally run without provisioned Lean; the preceding 229-test local formal regression remains the actual-backend validation. [CI run](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47001982214).
- Workflow-based Pages deployment succeeded. The English website at https://scimate-ai.github.io/PhysHorizon/ and public raw package metadata both returned HTTP 200 on independent unauthenticated requests. README now links to the hosted tutorials. [Deployment run](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47001682939). Source publication and hosted tutorials are complete; public PyPI upload remains pending.

### 2026-12-03: first PyPI release

- The user explicitly authorized publishing physhorizon as a new PyPI project. The project endpoint returned 404 before upload; an upload-service token exists in the macOS keyring. Credential presence was checked without printing the secret. Release 0.19.0 is prepared with direct install instructions, release/citation metadata and absolute README links suitable for the PyPI project page.
- Python and Lean sources are unchanged from the previously validated public source. Release verification will rebuild wheel/sdist, inspect exact contents, run the isolated installed-wheel proof/replay and confirm public-index metadata and installation after upload. These release checks are separate from, and do not repeat, the prior 229-case actual-backend regression.
- Published both checked artifacts to https://pypi.org/project/physhorizon/0.19.0/ using the existing keyring credential; the first upload created the new physhorizon project. Remote metadata reports the exact local SHA-256 values: wheel bc09a899b642fb003d894b42dbdcc6dfc3ac33ad173e0582954de1810ef79da8 (325,920 bytes), source archive 32645c1b3906537dfd98407fac62f415586f87129827a7bbeefe1e5736936acd (318,613 bytes). No credential was printed, committed or packaged.
- Source commit bc450ffd4ad4354aeecd58c41be726866e9a440f passed Linux Python 3.9/3.12/3.13 package/docs CI and English Pages deployment. A fresh virtual environment installed 0.19.0 from the public PyPI index without cache or checkout imports, discovered 625 resources / 45 Lean source modules, preserved independent checks with no formal checker, and passed actual theorem verification/replay against the explicit existing pinned local backend. Runtime and formal-environment digests match the preceding 229-test validated implementation. This is not a new full regression or cold-toolchain installation.
- The public [release manifest](site_docs/assets/releases/0.19.0.json) records file hashes, source commit/tag and actual verification scope. README, English install/tutorial pages, changelog, citation and specification now describe the published package. Final steps for this release are publishing the source tag and refreshed verification pages; no further package upload is needed.
- Annotated tag v0.19.0 was pushed at the exact release source commit. Final publication checks passed: 75 rebuildable bundles, 416 local links (README links are now absolute for PyPI), strict English site build and exact-source wheel/sdist/twine inspection. This round changes release documentation/metadata only; there is no new runtime interface or agent component.

### 2026-12-03: bilingual documentation and organization label

- The user requested the canonical SciMate-AI organization label and English/Chinese switching on GitHub and the tutorial site. Corrected repo_name/repo_url and public organization labels; the lowercase GitHub Pages hostname remains the actual URL.
- Added a full Chinese README and contribution guide, reciprocal language links, and translations of all 15 tutorial/reference pages. MkDocs preserves English URLs and generates /zh/ counterparts with page-specific language switching, translated navigation and UI, shared release assets and Chinese search segmentation. Documentation-only i18n/jieba dependencies do not change the Python runtime.
- Added a bilingual consistency checker for source coverage, identical fenced code, generated language links, labels, local links and search entries; tutorial execution now covers both languages. CI, release checks and Pages run the consistency checker. Actual validation and hosted deployment results are recorded after completion. The existing PyPI 0.19.0 artifacts and v0.19.0 tag are not replaced.

- Local validation completed: strict bilingual build and translation checks passed for 15 page pairs / 30 generated pages, paired READMEs and contribution guides, reciprocal language links and segmented bilingual search. All eight tutorial blocks passed both actual-Lean assertions and a deliberately unavailable-backend run. The design check passed for 75 rebuildable bundles and 436 local links; runtime/Lean sources and prior proof bindings remain unchanged. Workflow YAML validation passed. Hosted verification follows the push.
- Public deployment completed for source d727f6fe1728b273539ba4bb6d282348a870b725: [Linux Python 3.9/3.12/3.13 and documentation CI](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47007351429) and [bilingual Pages deployment](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47007351278) passed. Independent unauthenticated HTTPS checks returned 200 for all 30 hosted pages, the bilingual search index and four repository README/contribution documents. All hosted pages display SciMate-AI/PhysHorizon and have reciprocal page-specific English/Chinese links and correct language metadata; Chinese navigation and segmented search were also checked. The Chinese entry point is https://scimate-ai.github.io/PhysHorizon/zh/. Local verification details are recorded in .physhorizon/open-source/bilingual-hosted.json. No runtime interface or published package artifact changed.

### 2026-12-03：开发 Skill、具体案例与九页中文说明

- 新增可分发的 `skills/physhorizon-development/`，包含 Skill、按贡献类型组织的工作流参考和可选界面元数据。外部编程助手从实际接口出发开发，保留场景／模型／候选／结果分层，使用真实检查与重放；不开发 Agent 运行时。AGENTS、贡献指南与双语教程给出入口和安装方法。
- README 与网站首页增加二次外场中粒子—质心的具体输入、精确修正和动能分解。新增自由落体、微宏联络、代码设计与含义、Skill 使用四组双语页面；代码设计页面直接解释实际 `Motion`／`SecondLaw` 定义及后端职责。公开站点现在为19对页面，加入数学公式渲染。
- 九页中文说明包含理念、视域建模、实际架构、两组案例、代码含义、证据／预算组合及开源协作。Tectonic 源码和构建器随库提供；数值表格来自实际案例，关键算术有独立核对，片段按源码标记提取；伪造数值与手改表格的拒绝检查已执行。构建器检查九页、字体嵌入、文本边界和溢出，并生成逐页预览供人工复核。
- 本轮不修改 Python 运行时或 Lean 源码，不替换 PyPI 0.19.0 工件或发布标签。实际案例、完整双语教程、版面及部署的最终结果在完成后续记；此前229项实际后端回归仍属于原有验证记录。
- 最终本地验证完成：19对／38个页面严格构建与翻译检查通过；12段中英文教程从仓库外工作目录逐一通过实际 Lean 断言，并通过刻意缺少后端时的运行。两项完整案例的真实证书与重放已执行，严格预算保留保证 pass／验收 fail。`build.py --require-lean` 完整跑通，生成九页中文 PDF，25个字体全部嵌入，无溢出或缺字，九页逐一渲染并人工复核。数值生成器独立核对有理数／高精度平方根，伪造结果与手改表格均被拒绝；公开数值与代码片段可逐字节重建。Skill 结构校验、YAML 解析、开发工具语法检查通过；设计检查覆盖75个可重建 bundle、475个本地链接。Python／Lean 源码与此前证明环境绑定保持原值。日志位于 `.physhorizon/open-source/worked-*`、`.physhorizon/open-source/project-brief-build.log` 和 `.physhorizon/project-brief/`；托管部署在推送后单独核对。
- 公开部署完成：功能提交 `73e30711fcca2bc521005bbbd641cdf9dc3e5bfa` 的[Linux Python 3.9/3.12/3.13 与文档 CI](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47014276041)和[双语 Pages 部署](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47014276166)全部通过。独立 HTTPS 检查38个页面、PDF、搜索与公式资源共42个地址均返回200；核对对应页语言切换、公式标记、实际定律片段、双语搜索及首页下载入口。线上九页 PDF 与本地已检查的280064字节文件完全一致；Skill、两版 README 和示例源码也与公开提交逐字节相同。验收摘要保存于 `.physhorizon/open-source/worked-hosted.json`。

### 2026-12-03：中文长文第二版，按创始理念重写

- 按用户指出的三项问题整体重写九页 PDF：案例未能传达意义、文字刻板、核心思想缺失。第二版《物理，为什么不能形式化？》从 Lean 的问题意识与理论／计算科学的形式化愿景出发，区分现实苹果与可定义的质点／刚体模型，展开本体悬置、Horizon 与可观测量联络。第1、3、8页以连续论述为主，第8页完整讨论 AI 改变代码成本、叙述的“矫饰”与科研权力向代码和开源共同体转移的愿望，第9页讨论公共知识、批评与社区协作。实际实现与研究方向在末页集中说明。
- 新的主要反例采用同一个二次外场中两个总质量、质心位置与速度相同的微观状态，其质心加速度不同。复用现有方言与定理，未增加物理能力声明。两份状态投影、五项完整通用命题和实际重放已经通过真实 Lean；全时间静止解反例与瞬时状态证书分开记录。保留自由落体的参数化近似保证，不给系统增设默认容差。
- 文档构建新增可选 `tools/run_showcases.py --closure-counterexample`，PDF 的 fresh 模式启用该项。表格来自实际检查数据，质量加权和另行精确核对；生成器拒绝伪造数值、错误质心加速度与手改印出表格。编辑反馈记录到 `reader.yml`，未虚构问卷答案。排版恢复安静的长文样式，正文13pt、实际基线21pt；九页已生成并逐页视觉复核，最终集成构建、双语检查与部署结果随后记录。
- 本轮不修改 `src/` 或 `lean/`，不开发 Agent，不替换 PyPI 工件或 `v0.19.0` 标签。原229项实际后端回归属于此前验证，本轮不将其当作新执行结果。
- 最终本地集成验证完成：`build.py --require-lean` 实际重跑原教程、两个反例状态、五项完整通用命题与重放，并完成独立数值核对和三类生成器拒绝检查。第二版 PDF 为9页、290245字节，27个字体全部嵌入，无缺字或排版溢出，逐页预览已复核；SHA-256 为 `4d36922b8310cdacb343f871e894237e04e37502caf0012334fdf408047c5ff0`。19对／38页严格双语构建与翻译检查通过，设计检查覆盖75个可重建 bundle、475个本地链接，编辑配置 YAML 与构建工具语法检查通过。日志为 `.physhorizon/open-source/project-brief-second-edition.log`、`second-edition-site.log` 与 `second-edition-translations.log`；托管副本在推送后单独核对。
- 第二版已公开：提交 `ab614dfa2703d1a6de123e2ba4f5fec23b8e41ee` 的[Linux Python 3.9／3.12／3.13 与文档 CI](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47023142192)和[双语 Pages 部署](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47023142144)全部通过。独立未登录 HTTPS 核对 PDF、中英文首页、两版 README、思想正文与反例源码共7个地址，均返回200。线上 PDF 与本地已检查文件逐字节相同，九页及核心论述词句已从线上文件复核；首页下载入口显示新标题。摘要保存于 `.physhorizon/open-source/second-edition-hosted.json`。
- 按用户要求将第二版 PDF 逐页直接渲染为300 DPI、2481×3508像素的无损 RGB PNG，共9张，另提供包含全部原图的 ZIP，输出到本机下载目录 `PhysHorizon-zh-pages-300dpi/`。未使用截屏或图片放大；逐张核对尺寸与 DPI，ZIP 完整性及解压字节一致性通过。源 PDF 保持不变，导出清单记录于本地 `.physhorizon/project-brief/page-export-300dpi.json`。无接口变更。


### 2026-12-03：力学动态证明链，开发版 0.20.0

- 新增 HamiltonFlow、EulerAngles、HeavyTop、ContinuumIntegral、MomentDynamics、Perturbation、Resonance、Bifurcation 八个实际 Lean 模块与72个完整命题。全部接入已有 theory_catalog、资源发现和请求构造器，29个扩展目录共380项，力学442项／全系统478项，53个声明模块、735个资源；19个插件／checker和原JSON方言不变。每条模板冻结完整类型，不以声明名或哈希替代证明。
- 从 Hamilton 方程和实际混合导数推出变分方程、辛配对守恒、初始恒等条件下的保辛性，以及单射／可测域下体积保持；实际构造自由粒子全局流与群律。一般流存在与光滑依赖仍属另外的义务，没有把保辛性作为流对象输入。
- 固定 ZXZ Euler 角并证明姿态实际导数、体角速度和极点奇异；从体惯量／高度构造对称重陀螺真实 L，证明EL、循环动量／能量守恒、章动有效势和进动条件。连续性实际积分到一维控制区间质量通量；真实驻波同时检查时空导数、色散、边界和初态。
- 重点补齐跨视域的非空动态实例：两个频率w±d的实际Hooke运动经已有质心投影得X；内部变量Y与X构成精确闭合系统，方差界Y²≤A²也从解推导。近似为A cos(wt)时得到全时间位置／速度误差和任意T≥0的统一位置界；没有预设物理容差。未解析频差改变加速度的反例与既有同一定律隐藏状态反例分别说明。
- 摆线性化残差、带真实平均化修正导数的二阶残差／条件轨迹界、强迫振子的共振／非共振实际解、叉形平衡与Lyapunov导数已实现。没有将这些结果称为一般KAM／混沌／非线性渐近稳定性或完整连续介质理论。整套力学的明确缺项仍列于[物理内容范围](docs/textbooks/textbook-mechanics.md)。
- 八个新目录已通过实际完整命题、内核／传递公理检查和重放；所有478个模板已在本轮实际导出类型与公理并检查。独立具体例子覆盖错符号、必要前提、坐标奇点、共振分母、边界和隐藏自由度。完整回归、53模块逐一重查、历史实验重跑和最终文档检查正在执行，收尾后追加实际结果；先前229项不作为本轮结果。公开PyPI 0.19.0工件／标签不变，本轮无发布或Agent运行时。

- 阶段验证收尾：53个声明模块已由leanchecker逐一重查通过；478个模板的实际完整类型／前提／结论／公理导出完成。八组实际实验合计142项／171项拒绝，另33项完整命题的具体Lean实例，全部按当前源码与环境重跑；四球两项主证书、独立反证、六项拒绝和新后端重放也重新归档。新的动态联络中英文教程实际运行并重放，全部14个双语教程代码块通过要求真实Lean的断言；严格站点构建和20对／40页翻译／语言切换检查通过。完整unittest仍在执行，最终数字后记。
- 本地0.20.0 wheel／源码包通过构建、元数据／许可证／源码逐字节比较与twine检查；wheel包含全部53个Lean模块。在隔离目录安装该wheel，并从仓库外导入，735项资源可发现，新动态联络的微观定律／精确闭合／方差界／时间区间界通过真实后端和新后端重放。此检查显式使用已有锁定Lean项目，未宣称冷安装或已公开发布。补充双语验证记录后，设计检查覆盖83个可重建bundle、495个本地链接。
- 最终稳定源码完整回归：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的229项全部通过、无跳过，耗时1962.954秒，包含八个新目录和具体动力学／错误候选的子测试。日志为 `.physhorizon/mechanics-continuation-all-tests.log`；最终文档检查为83个bundle、496个本地链接，53模块重查、全部类型导出、实验重跑、教程、双语站点和安装包验证结果如上。本轮完成八个方向的明确命题与动态联络，整套力学的剩余内容仍按[物理范围](docs/textbooks/textbook-mechanics.md)推进，未以模板数量认定教材全部完成；电动力学尚未启动。

### 2026-12-04：力学缺项，16个目录／116个完整命题

- 本轮沿旧缺项逐项推进，新增16个实际Lean声明模块和116个冻结完整类型的目录模板，接入原有请求、资源发现／准备、前提匹配与证书重放。现有69个声明模块、45个扩展目录／496项，力学558项／全系统594项；索引927项（定理594、概念220、定律90、模型构造9、联络5、计算9）。19个插件／checker、原JSON方言和调用者自定容差语义保持。概念／定律索引是语义声明，不冒充独立证明。
- 约束满行秩推出Gram正定并实际构造双边逆；约束保持只要求所经域内满秩。流形使用实际Mathlib图册／切空间／无边界条件，证明局部运动存在／唯一；Hamilton场C¹给出局部解、唯一解芽和共同邻域解族。type-II母函数从真实偏导及混合Hessian非退化推出局部逆／诱导微分保辛。微分形式使用实际交替连续多线性映射，证明d²=0、拉回自然性、恰当形式路径积分和开凸域闭一形式有势。
- 中间轴失稳构造任意严格递增正主惯量的完整非线性Euler解，证明任意小初扰动在未来离开固定邻域；使用单位轴向转速归一化。重陀螺从实际守恒量推导高度三次式／许可域／转向点，重构循环角速度并证明正则支求积的局部逆和实际时钟。椭圆证明最小正周期；抛物线反演Barker时钟，双曲线反演e sinh u−u，分别构造全实时间无碰撞两级运动，证明Newton律及零／正比能量。
- 谱能量界、Rayleigh局部极值模态、实际基解矩阵monodromy／解运输已实现。Floquet要求给定实B并检查exp(TB)=F(T)，再推导周期因子与分解；另构造标量完整实例，未声称任意实monodromy存在实对数。非线性部分证明指数能量界、负参数叉形衰减／渐近性、Hopf标准形的实际周期轨道／周期及环带径向吸引。
- 连续介质从实际空间微分连接多维盒面散度／局部连续性积分；具有真实混合导数的原函数支持移动一维控制区间的Reynolds相对通量。实际三阶位移导数推出Saint-Venant必要相容；强制Hilbert容许空间的弱问题有唯一解和残差界；固定端杆给出真实位移／应力导数与强解唯一性。未宣称一般Sobolev弹性或任意移动多维域已经完成。
- 重点扩充可验证的Horizon联络：从实际耦合Motion消去隐藏振子，以FTC得到初始隐藏态与历史卷积，再应用于已有两粒子的真实质心投影。另证给定状态包络下的记忆积分界、三阶中心矩恒等式／三次力精确闭合，以及同均值方差仍有不同平均三次力的具体反例。教程新增这条实际联络，代码与中英文页面同步；无Agent运行时。
- Lean构建6464 jobs通过，69个声明模块已由leanchecker逐一重查。16个新目录／116命题均通过实际完整类型、内核、传递公理审计与重放。具体实例与拒绝检查覆盖非零初态、秩缺失、周期系数不等于周期解、转向点、完整非线性失稳、三类轨道、Hopf轨道、移动边界、盒面通量、真实位移、固定杆和三阶矩。完整回归、受运行时／环境影响的历史实验重跑、594项类型导出、最终双语文档检查正在执行，完成后追加实际结果；不将前一轮229项记录当作本轮结果。
- 未完成内容已重写进[力学覆盖清单](docs/textbooks/textbook-mechanics.md)：全局延拓／光滑初态依赖、任意初态轨道完备重构／散射、一般刚体与章动拼接、HJ完全积分／一般作用角、流形Stokes／接触结构、一般平均化／KAM／混沌、Sobolev弹性／一般移动体／边界流及连续动理学极限。新增局部定理不代替这些全局结果。公开PyPI0.19.0／标签不变；电动力学尚未启动。

- 收尾检查：新增25个独立具体命题中18项实际证明通过，7项错误候选均为completed／lean_rejected_candidate；无解析失败或超时充当拒绝。14段双语教程在仓库外的真实Lean断言／重放通过，刻意缺后端时仍保留pending。20对／40页严格构建、翻译／语言切换检查通过。0.20.0本地wheel／sdist通过元数据、许可证、69模块与Python源码逐字节一致及twine检查；隔离wheel导入发现927项资源，明确选用已有锁定Lean项目，实际证明并用新后端重放粒子记忆定理。没有把安装包检查称为冷工具链安装或公开发布。四球两项主证书／独立反证／六项拒绝／新后端重放已按最终运行时重新归档。完整回归及全部历史实验仍在执行。

- 实验与归档收尾：八组矩阵已按当前运行时和Lean环境实际重跑，合计158项实验、178项拒绝检查，另51项完整命题的具体Lean实例；其中教材矩阵为59项实验／98项拒绝／51项实例。复用审计重新导出全部594个定理的完整类型、前提、结论和公理并通过内核检查，927项资源快照与当前安装索引一致。16个新目录还逐一用新建后端重新证明并重放，116项全部通过。文档／样例／工件绑定检查通过99个可重建bundle和501个本地链接；完整unittest仍在运行，最终结果另记。日志为 `.physhorizon/mechanics-gaps-experiments.log`、`mechanics-gaps-fresh-replay.log` 和 `mechanics-gaps-design-final.log`。

- 最终稳定源码完整回归完成：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的229项全部通过、无跳过，耗时2569.612秒。本轮新增16个目录和25项具体正确／错误候选检查进入已有测试方法的子测试，未把模板数当作独立unittest数量。最终严格双语构建与翻译检查、99个bundle／501个链接的设计检查均通过，Python3.9语法及`git diff --check`通过。最终运行时为 `sha256:12ace6c833f6a3abfffe1bbe6bcc3384aa416c5969a0de6f6a235d3706e12293`，Lean环境为 `sha256:ff9cebaa55005087331195376bef21859c3a3e4b1ec94eb400e321e38f62c53d`。日志为 `.physhorizon/mechanics-gaps-all-tests.log`、`mechanics-gaps-site-final.log`、`mechanics-gaps-translations-final.log` 和上述设计日志。已完成范围与更广的剩余理论仍以力学覆盖清单为准；未发布开发包或启动电动力学。

### 2026-12-04：复用边界、公共核心与牛顿常用配置设计

- 按实际源码核对后续理论复用：重陀螺求积调用已有守恒量；粒子记忆联络复用真实质心／内部运动及通用消元；任意可微势能可复用自然 Lagrangian 与 Newton／EL 对应。现有 Lean 定义和证明可以跨模块引用，但并非每个目录命题都已由统一 Scenario／Model 构造入口接通。
- 第 3.5 节明确模型定义、理论包与已证命题的区别，提出共享建模语义、领域对象／定律、通用推导、视域联络与常用配置五层。用户选择理论后可采用公共时空／参考／单位约定，具体选择展开到独立建模上下文并保留版本和覆盖项；不重复询问，也不把配置当作原场景事实或求解结果。
- 第 18.2 节记录下一阶段先整理公共构造与理论配置的实施顺序，统一配置／公共构造 API 尚未实现；本轮没有迁移模板或改变实际接口。修正架构首页、目录图和教材进度的旧计数，与已完成的 594 个模板／69 模块／927 资源一致。`spec.md` 保持实际接口记录，无需修改签名。
- 本轮仅修改架构文档；不改变 Python／Lean、交换方言、已归档证据或公开发布。`python3 tools/check_design.py` 通过，覆盖 99 个可重建 bundle、501 个本地链接及现有实验工件绑定；`git diff --check` 通过。之前完整回归不计作本轮重跑。

### 2026-12-04：公共力学核心与牛顿配置，开发版 0.21.0

- 按上述方向实际实现首批公共入口。将 `Motion/Vec` 下沉至独立运动学模块，保留原 `Newton` 名称与导入兼容；`MechanicalModels` 提供共享 Context、以定律约束全部运动的 Particle／ParticleSystem、既有 PointParticle 构造、自然 L／H 表示及双向 Refinement。质心联络要求合力闭合证明，观测认证要求合法行为非空，不把解或所求结论塞进模型定义。
- 新增固定版本 `mechanics.newtonian` 配置与 Python `MechanicalScene/MechanicalModel/newtonian` 接口。默认采用伽利略时空、三维惯性笛卡尔坐标和 SI，可显式覆盖维数与参考标识；质量、初态、力律和容差无默认数值。定义保留来源、Unknown、区间与简单符号值；调用 request 才生成独立候选及验收请求。已知场景数量与建模值冲突时拒绝，来源工件保持。
- 一个新方言、适配器／checker 复用常力与正刚度各向同性弹簧（允许无理频率），以及恒外力有限粒子系。已有常力／谐振子适配器复用公共配置和 Model 实现检查，原 bundle 保持。新增两项可发现资源，现有 929 资源／20 插件与 checker／71 声明模块；594 个目录模板保持，没有把构造器数量冒充新增物理定理数。
- 实际 Lake 构建6468 jobs通过；71个声明模块逐一leanchecker重查通过。新增17项测试要求真实Lean，全部通过、无跳过；覆盖精确输入生成不变量、来源冲突／未知、配置失效、通用上下文桥接、错误候选、缺闭合和空模型拒绝。独立实验的3个模型实际证明／重放通过，4个错误候选均为completed／lean_rejected_candidate。完整回归、历史实验重新归档及最终文档／安装包验证仍在收尾，结果完成后追加。
- 新增配对的公共模型教程和可运行源码。底层运动学拆分后，旧定律教程的源码核对脚本改为分别读取两模块，并维持与展示片段逐字一致。实际新增／修改接口及当前范围见 spec 4.22；刚体／一般约束／非惯性配置及更多联络尚未迁移到公共 Python 入口，不声称已完成全库重构。未新增 Agent 或公开发布。
- 历史实验已按最终运行时／71模块环境全部实际重跑：八组矩阵158项实验、178项拒绝、51项额外完整Lean实例符合预期；资源审计重新导出并内核检查全部594个定理类型、前提、结论和公理，929资源快照与当前索引一致。四球主证书／独立反证／六项拒绝／新后端重放亦已重新归档。16段双语教程在仓库外通过真实后端断言与重放，刻意缺后端时保留pending；21对／42页严格站点与翻译／语言切换检查通过。0.21.0本地wheel／sdist通过源码字节、元数据、许可证及twine检查；隔离wheel发现929资源／71模块，并实际证明弹簧和有限粒子模型，用新后端重放。安装包检查显式选用已有锁定Lean项目，不声称冷安装或发布。完整unittest及最终设计检查仍在收尾。
- 最终稳定源码完整回归完成：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的246项全部通过、无跳过，耗时2373.584秒。设计检查通过102个可重建bundle、526个本地链接及当前实验源码／输入／证书绑定；Python3.9语法与`git diff --check`通过。运行时摘要为 `sha256:e90f069ac0a2ab176b36566c8b1e169267cae04e29a7c3eaa2b294cac2f54153`，Lean环境为 `sha256:7167bd9088e6eb6fa159b1d099006b32ee79ea416b99d9e2696ce0852d356705`。本轮日志为 `.physhorizon/core-models-all-tests.log`、`core-models-module-check.log`、`core-models-experiments.log`、`core-models-historical-experiments.log`、`core-models-design-final.log`、`core-models-tutorials.log`、`core-models-site-final.log`、`core-models-translations-final.log`、`core-models-package-final.log` 和 `core-models-wheel-smoke-final.log`。首批重构完成；余下迁移范围见第18.2节，未推送或发布。


### 2026-12-04：可组合刚体、约束与观察系，开发版 0.22.0

- 将“核心定义尽量少一点，模型和定理通过组合不断生长”写入首页原则；新增模型优先实例化或组合既有结构，真正新增物理语义才增加核心。
- 公共MechanicalComposition层复用Motion、Frame、MassDistribution、Constraint、RigidBody和Spin，提供受约束Newton／d’Alembert联络、力／约束／反力的观察系传输、刚体Euler／基准角动量平衡及刚体—质心联络。约束乘子和刚体姿态为待求状态，初态与定律独立。
- Python新增Observer、AffineConstraint、RigidModel、ComposedModel，沿用原core_models适配器／checker。构件顺序不影响基准系含义，重复构件明确拒绝；保留来源、Unknown与独立候选。具体编译范围是常力＋常系数满行秩仿射约束、Cartesian／轴向观察系及有限材料稳态轴向刚体；一般约束／刚体接触和任意转动求解未冒称完成。接口见spec4.23。
- 8项完整联络命题进入普通定理目录：当前602模板（力学566）、72声明模块、20插件／checker、944资源。完整Lake构建6470 jobs通过，72模块逐一leanchecker通过。
- 新增12项测试已在真实Lean下全部通过、无跳过，56.843秒；六项组合模型实际证明／重放及十个错误提案的completed／lean_rejected_candidate通过。涵盖反力、双边Gram逆、位置积分常数、能量平衡、旋转惯性项、非零刚体力矩、姿态／角速度一致与组合联络；更换观察系令旧证据stale。完整回归及历史证书归档仍在运行，完成后追加实际结果。
- 增加双语组合教程和对应可运行源码，样例／实验保存完整工件及实际证明源。未新增Agent，未推送或发布；公开PyPI仍为0.19.0。
- 独立复核三项全称命题：任意上下文／观测中的参考系行为等价、受约束模型的参考系行为等价，以及带合力闭合前提的刚体—质心—观察系组合；均通过实际Lean内核与传递公理检查。该复核不依赖六个具体样例的参数，源与结果保存于 `.physhorizon/composable-mechanics/generic-context-probes.json`。公开示例的乘子−4 N、基准加速度(0,0,2) m/s²、旋转系零时刻加速度(4,−12,2) m/s²及反力功率−16 W另由Fraction算术核对。
- 18段双语教程在仓库外通过真实后端断言与重放；刻意缺后端时保留pending。22对／44页严格构建、翻译与语言切换检查通过。本地0.22.0 wheel／sdist通过源码字节／元数据／许可证及twine检查；隔离wheel从仓库外导入，发现944资源／72模块，实际证明并用新后端重放弹簧、粒子系和观察系组合。工具链检查显式使用已有锁定Lean项目。日志为 `.physhorizon/composable-mechanics/tutorials.log`、`tutorials-missing.log`、`site.log`、`translations.log`、`package.log` 和 `wheel-smoke.log`；完整回归和历史归档继续执行。
- 历史归档已完成实际重执行：八组矩阵159项实验／178项拒绝／51项额外完整Lean实例，另有公共模型3项／4项拒绝及本轮组合6项／10项拒绝。复用审计导出并内核检查全部602个定理的完整类型、前提、结论和公理，资源快照944项；四球主证书／独立反证／六项拒绝和新后端重放均重新归档。设计检查通过109个可重建bundle、546个本地链接及当前输入／源码／证书绑定。日志为 `.physhorizon/composable-mechanics/historical-experiments.log`、`contest.log` 和 `design-final.log`。完整unittest尚在执行，当前未将其记为通过。
- 最终稳定源码完整回归完成：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的 **258项全部通过、无跳过，耗时2500.696秒**，日志为 `.physhorizon/composable-mechanics/all-tests.log`。新增联络 `mechanics.composition/constrained_frame_law_iff` 还通过原 `match_theorem` 实际应用与新后端 `replay_application` 重放，结果保存于 `composition-resource-application.json`。Python3.9语法、最终严格双语构建／翻译与设计检查、`git diff --check` 均通过。最终运行时摘要为 `sha256:aec2d6542860ef5d98c6e3d02f546aa1ba397b6a25187ba13f9a3f86748b9193`，Lean环境为 `sha256:a1d5d61cbea998988ab9dc71605e0716e4eb204e0a73211e91158bd14379face`；最终文档日志为 `site-final.log`、`translations-final.log`、`design-final.log`。本阶段公共入口与证书链完成，更多旧适配器迁移、刚体接触／滚动及任意转动候选等仍以第18.2节与spec4.23的明确范围为准；未推送或发布。

### 2026-12-04：0.22开发源码推送与托管校验

- 按用户要求将已完成的力学扩展、公共模型及组合接口连同样例、实际证据归档和中英文教程提交至 `SciMate-AI/PhysHorizon` 的 `main`。推送前已fetch核对远端无分叉；私人教材、工具链缓存、本地日志和发行包保持在忽略目录中。
- 本轮无接口或运行时代码修改；核对运行时摘要仍与前轮258项真实Lean测试一致，不将该测试记为本轮重新运行。重新执行 `python3 tools/check_design.py` 通过109个可重建bundle／546个本地链接；刻意缺后端的兼容性回归为154项、16项预期跳过、无失败，14.569秒。`git diff --check`通过。日志为 `.physhorizon/composable-mechanics/pre-push-design.log` 与 `pre-push-backend-free-tests.log`。
- GitHub CI与Pages部署的实际结果在推送后核对并追加；开发版0.22.0未发布到PyPI，公开包仍为0.19.0。
- 源码已推送，提交为 [`3dc17056e2d3413216c6920625a4407c5d523db1`](https://github.com/SciMate-AI/PhysHorizon/commit/3dc17056e2d3413216c6920625a4407c5d523db1)。该提交的[Python3.9／3.12／3.13与文档CI](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47260859861)全部通过；[双语Pages构建与部署](https://github.com/SciMate-AI/PhysHorizon/actions/runs/47260859874)成功。远程CI未安装Lean，实际形式化回归仍指前轮本地258项／72模块记录，不将普通CI称为内核证明。
- 独立未登录HTTPS核对中英文首页、中英文组合教程，以及该提交的architecture／spec源码共6个地址，全部返回200；两份设计文件与本地已提交文件逐字节一致，教程包含0.22接口及组合原则。结果保存在 `.physhorizon/composable-mechanics/hosted-publication.json`。本次收尾只追加发布记录，不改变运行时、Lean源码、历史证书或PyPI工件。

### 2026-12-04：力学主线补齐与统一验收，开发版0.23.0

- 延续已有实现，新增22个Lean模块／149个完整量化命题并接入原有theory_catalog、资源发现／prepare、完整类型导出和单步前提匹配。当前68个扩展力学目录／653项，力学715项／全系统751项，94个声明模块、1190项可发现资源。20个插件／checker及原交换方言保持，不增加Agent或默认容差。
- 全局运动方面从实际算子指数构造任意Banach初态的线性流、初态导数、唯一性及局部解延拓；线性Hamilton流实际构造空间／混合导数，再复用HamiltonFlow推导保辛／Liouville。另有真实流形区间拼接、统一局部寿命前提下全局存在唯一；H(J)的实际全局流经非线性正则kick共轭，并证明群／逆、解对应和观测运输。
- 约束／事件方面复用非完整约束与d’Alembert构造全域滚动圆盘，零偏航采用独立直线候选；复用Impacts定义有全飞行排序与接触几何的有限碰撞历史，证明动量／耗能组合、首次接触及分离。三粒子两次碰撞由初态和事件律计算得到，隐藏更早碰撞的错误飞行另有实际反例。
- 刚体／轨道方面从一般非对称Euler守恒量推导四次约化、符号重构和正则椭圆积分时钟；任意非碰撞Cartesian Kepler初态有实际局部解／唯一及不变量分类，另构造有限时径向碰撞与极限；Rutherford截面使用真实导数和显式偏心率／角关系，不称为完整渐近散射轨道重构。
- HJ完全积分包含主函数参数族和实际参数微分，由β常量与混合微分单射导出速度和Hamilton运动；自由粒子实例验证这条推导。标准接触一形式的实际微分、Levi非退化／Reeb唯一和严格接触提升已证明。不变参数化轨道、有限Fourier同调／小除数与共振障碍有明确证书；未冒称一般KAM迭代存在。
- 连续体方面从旧Saint-Venant必要方向扩展开凸域充分性，实际构造旋转势与位移；三维Deformation有真实时空／混合导数及Jacobian，证明积分换元、物理移动域质量与Reynolds求导。非零膨胀实例验证密度和体积共同变化。可压缩动量、黏性动能及一般Cauchy应力总能量由质量／动量／内能律推导，本构可保持未指定。Couette–Poiseuille双墙面／精确通量和旋转自由表面／涡量均有实际场实例。
- Duffing轨迹补足位置与速度在正负无穷都趋零，因此完成同宿轨道命题；logistic结果为精确迭代和零点附近任意小初扰动分离，名称不扩张到全部混沌性质。
- 新目录专项实际检查的149个完整命题及新后端重放通过；29项具体候选中21项内核证明通过、8项按completed／lean_rejected_candidate拒绝，另8项必要前提删除检查均被拒绝。缺后端测试最初误读空证书数组，已改为检查claims中的pending并断言不生成证书；独立结构结果保持pass。
- 新增配对的力学库教程及可运行源码，展示真实NS、双墙面和39/4通量；规格4.24记录所有新目录及范围。力学覆盖清单按完整命题重写，保留一般KAM、Sobolev／Korn、完整任意初态坐标重构与全部章动转向等尚未形式化的更广结果；不以目录数或特例称全部教材已完成。
- 当前正在执行94模块内核重查、完整要求Lean回归、历史实验的真实重执行、751项完整类型导出、四球证书重放、双语教程／站点和开发包检查，最终结果完成后追加。公开PyPI仍为0.19.0，未启动电动力学或发布。
- 收尾已完成Lake构建6516 jobs和94模块独立leanchecker重查。三个新资源（碰撞历史守恒、HJ完全积分恢复Hamilton运动、Cauchy总能量）均通过原match_theorem实际应用及新后端replay_application；删除黏度非零条件后留下明确义务且不生成证书，记录为 `.physhorizon/mechanics-final-application.json`。刻意缺后端回归执行155项、17项预期跳过、无失败（51.638秒）；23对／46页严格构建及翻译检查通过。安装包检查和隔离wheel实际证明／重放已通过，完整要求Lean回归和教材全库证据归档仍在执行。
- 20段中英文教程已全部从仓库外执行，通过实际后端的预期结果断言与重放；刻意缺后端时同20段也完成执行。新教程以独立命题同时检查NS、两墙面与39/4积分通量，源码与两种语言展示片段逐字一致，日志为 `.physhorizon/mechanics-final-tutorials.log` 和 `mechanics-final-tutorials-missing.log`。本地wheel验证再增加新增黏性流定理的公开资源prepare／证明／新后端重放，不只依赖旧模型证明。
- 教材全库重执行已完成全部68个扩展目录／653个命题的实际证明与重放；具体精确模型、实例及拒绝检查继续执行。源码归档另在独立临时目录重建wheel，154份运行时／验证源码与原wheel逐字节一致，日志为 `.physhorizon/mechanics-final-sdist.log`。新增模块共2405行Lean，无sorry或新axiom声明；该源码扫描是补充审阅，实际可靠性仍由完整类型／内核／公理检查给出。
- 教材矩阵现已完整执行并写回 `docs/experiments/textbooks.json`：82项实验、72项具体Lean内核实例、114项拒绝检查全部符合预期。包括Duffing位置／速度双向无穷极限、HJ常量恢复运动、连续碰撞完整飞行几何和三维移动物理域质量；没有以进程成功代替定理验收。751项全库类型导出和完整262项回归仍在运行，最终结论待实际完成。
- 全库复用审计已实际导出751项完整类型／前提／结论／传递公理并检查内核，1190资源快照与安装索引一致；八组历史矩阵按当前实现重执行，合计181项实验／194项拒绝／72项额外具体Lean实例。公共模型3项／4项拒绝及组合模型6项／10项拒绝另记。四球例子的两项主证书、独立反证、三项语义拒绝、三项证明拒绝与新后端重放已完整重新执行，原始输出写回存档，修正了收尾串行命令只运行verify而未更新实验归档的遗漏。运行时为 `sha256:599b4df2557becddf507d3607ba1392b7b7f45b38daed77a50e5d233f09dd0ff`，Lean环境为 `sha256:e699537ee6f22be6fdb50eac9b9b284a3d3cc9931573d182dae136d9f86c67b3`。
- 当前源码的设计与归档完整性检查通过131个可重建bundle、566个本地链接，以及全部当前工件／候选源码／证书绑定；日志为 `.physhorizon/mechanics-final-design.log`。该检查校验实际实验存档的来源与完整性，不将摘要本身作为证明。Python3.9语法检查覆盖106个文件；严格双语构建与翻译检查再次通过。完整回归继续实际执行，未把运行中结果标记为pass。
- 本轮最终稳定源码完整回归已完成：`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v` 的 **262项全部通过、无跳过，耗时3577.089秒**，日志为 `.physhorizon/mechanics-final-all-tests.log`。其中新增目录的完整命题／新后端重放、具体正确与错误候选、删除必要前提及缺后端独立结果四项测试全部通过。此前记录的运行中状态到此关闭；新增22模块／149命题、全库类型导出、94模块内核重查、历史实验重执行和开发包／双语教程验收均已完成。一般KAM、Sobolev／Korn等更广定理仍按力学范围表如实保留，未将本轮交付表述为所有教材的每条命题。开发版为0.23.0；未推送、发布或启动其他物理领域。


### 2026-12-04：补证真实散射渐近与Korn分析

- 本批复用原小核心增加HyperbolicScattering与Korn两模块、26个完整目录命题；开发版仍为0.23.0。
  实际总计777模板（力学741）、96声明模块、1228资源；70个扩展力学目录含679个命题。
  构造器和定理使用已有Lean对象及资源接口，不增加Agent、未知量默认值或物理容差。
- 对真实双曲Kepler运动，从反演时钟证明异常角趋于无穷，再用指数表达式证明速度在正负无穷的极限。
  将观测散射角定义成极限速度夹角，实际推出θ=2arcsin(1/e)，以角动量／极限速率恢复碰撞参数，
  再连接原截面Jacobian和μ/v∞²物理尺度；旧条件半角结果现在有真实轨道提供前提。
- 对任意有限维快速衰减光滑位移，从真实二阶导数交换和两次全空间分部积分证明Korn恒等式，
  进而推出Korn不等式及正Lamé参数下的梯度能量下界。构造实际梯度的L²像与闭包，
  借连续性将恒等式和下界延拓；闭包定义没有预设待证不等式。
- Lake完整构建7862 jobs通过；两个目录的完整期望类型与实际Lean声明独立定义。
  具体有理参数、错误方向／半角、错误材料参数及缺少梯度相容前提的探针已加入测试与教材实验。
  当前正在执行稳定源码的完整回归、96模块独立leanchecker、全库类型导出和历史实验重新认证。
  本段不把运行中检查计作通过；完成数字和推送结果随后追加。
- 准确边界：当前为吸引型标准双曲轨道的真实散射链和全空间光滑／齐次梯度L²完成空间Korn。
  一般非线性KAM、任意Cartesian圆锥全局坐标重构、任意初态刚体姿态及全部章动拼接、
  一般有界域迹／Poincaré／Sobolev弱弹性边值理论仍未证；没有用这两项进展冒充这些更广定理。

- 阶段验收：4项分析专项实际测试全部通过、无跳过，271.038秒；覆盖26项独立完整类型与内核／传递公理、新后端重放、4项正确具体命题、4项错误候选拒绝，以及3项删除必要前提的拒绝。777项完整类型已实际导出并检查，96个声明模块全部由leanchecker独立重查。两个新增资源分别通过原match_theorem实际应用及新后端replay_application；缺后端仍保留结构pass与推导pending。日志位于.physhorizon/proof-followup/。
- 20段配对教程已在仓库外通过真实后端断言／重放，并在刻意缺后端时再次运行；23对／46页严格站点构建与切换检查通过。缺后端回归执行156项、18项预期跳过、无失败（28.438秒）。本地wheel／源码包逐字节核对96模块；隔离wheel发现1228资源、实际证明并重放3项公共模型和黏性流资源；源码包重建wheel核对157份运行时／验证文件一致。完整要求Lean回归及教材矩阵仍在执行，最终结果后记。
- 教材矩阵已实际完成84项实验／76项具体Lean命题／118项拒绝检查并写回原始输出；八组历史矩阵合计183项实验／198项拒绝／76项额外具体命题。公共模型3项／4项拒绝、组合6项／10项拒绝以及四球主证书／独立反证／六项拒绝与新后端重放另记，均按当前源码重执行。设计检查通过133个可重建bundle与570个本地链接，以及777项类型／1228资源、候选源码和证书绑定。运行时为sha256:766b6871fffdcdac63ea085feeee0e1efdfddcd953b30deb36b76304159644f6；Lean环境为sha256:fc601c45f4379594b64395a345bea6e3883a8d1f1944242caefce010cfa08ab5。完整回归已覆盖大部分方法，剩余批量重放仍在运行。
- 最终回归已完成：当前unittest discovery发现的266个方法全部通过，无跳过。先以要求真实Lean的标准discovery执行并保留79项完成记录，再将未完成的187项按模块分为5个独立进程续跑，全部进程退出0；续跑耗时1039.200秒。以完整方法标识重新核对当前discovery集合，覆盖恰好266项，无遗漏或重复；这不是一次未中断的串行命令，不把并行时长冒充总耗时。缺后端专项在收尾明确覆盖两个新分析目录并单独复跑通过。记录为.physhorizon/proof-followup/regression-final.json、regression-manifest.json及各分片日志。
- 本轮实际完成175项新增完整命题／24个模块、96模块独立重查、777项实际类型与公理导出、当前环境的历史实验／证书重执行，以及双语教程、严格构建和本地包验收。此前运行中记录到此关闭。按用户授权将上述已验证源码提交并推送；一般KAM、任意初态完整重构和一般带边界弱弹性等独立义务仍如实保留，公开PyPI仍为0.19.0。
- 源码已推送到main，提交711f2c6060f82a4d1cad36c116376179e86b0bce，远端分支SHA与已检查本地提交一致。GitHub运行47317175966的Python3.9／3.12／3.13与文档CI全部成功；运行47317176081的双语Pages构建和部署成功。远程普通CI未安装Lean，实际形式化证据是前述本地266项／96模块与完整类型审计，不把普通CI当作新增证明。本条仅记录发布，不改变运行时、Lean源码、证书或PyPI工件。

### 2026-12-04：回到通用形式化基础与Horizon联络

- 按用户最新范围决策新增第18.3节，并同步第1节／18.1节、spec范围说明、AGENTS和中英文公开架构／贡献指引。核心优先时空结构、物理对象／场／状态、模型与定律、Horizon联络及证据组合和扩展接口；既有“核心定义尽量少一点，模型和定理通过组合不断生长”原则继续执行。
- 一般非线性KAM、任意初态完整刚体／圆锥轨道全局重构、一般带边界弱弹性改为当前不排期的可选领域扩展。保留尚未形式化的事实及已有证明，不将其列为框架验收欠账或下一理论基础建设的前置条件。具体请求所声明的存在／唯一／全局／误差保证仍须完成相应义务；没有以范围调整放宽证明标准。
- 力学覆盖页改为能力与可选扩展记录，修正首页旧计数为741力学／777总模板、70扩展目录／679项。未来贡献按通用语义、可复用联络、证据可靠性或代表性例子最小依赖选择，不以模板数／教材关闭数衡量核心完成。
- 本轮仅改文档与工作约定，Python／Lean接口、运行时／环境指纹、定理及证书不变。设计／证据绑定检查通过；23对／46页严格双语构建与切换检查通过；20段教程在刻意缺后端时从仓库外执行通过，核对源码／展示代码一致。本轮未重跑实际Lean全库，也不把此前266项称为本轮新证明。日志为.physhorizon/core-scope-design.log、core-scope-docs.log、core-scope-tutorials.log。

### 2026-12-04：电动力学可复用基础与Horizon联络

- 新增Electromagnetism／ElectromagneticExamples两模块。固定三维笛卡尔时空上C∞场、场源、本构、势、界面跳跃和Lorentz耦合分离；复用Continuum时空、公共Model／Refinement／Approximation与Particle／Motion，不为每个问题新建模板。
- 实际证明Maxwell电荷连续性、常数各向同性介质Poynting能量平衡、势的齐次方程与规范不变性、静态双向联络、静电Poisson对应、磁力不做功及Newton能量推导。静态模型组合保留base原定律。
- 固定势表示下感应观测误差与电场力误差，接入已有近似组合；阈值不预设，近似目标不被冒认为完整静态Maxwell解，完整E／B规范不变与拆分误差依赖规范分别说明。
- 五目录28个完整命题接入既有资源发现、独立期望类型、内核／公理审计和重放；全库805模板、741力学、98模块、1280资源。已构建锁定Lean项目；具体非零平面波、带电界面、Newton带电运动及感应反例已实际检查。最终完整回归、历史归档及双语教程验收执行中，完成后追加结果，不将运行中计为通过。
- 本轮开发版0.24.0；公开PyPI仍0.19.0，未发布或推送。不开展Agent或领域解大全。实际边界见spec第4.26节。
- 电动力学专项已在稳定源码上实际通过6项测试（377.457秒，无跳过），覆盖28项独立完整期望类型／内核／传递公理、五目录新后端重放、11项具体探针及6项必要前提删除检查。11项中8项是实际证明（含感应不等式反例和原定律保留），3项是完成执行后拒绝错误证明；二者分别记录。实际输入与输出见docs/experiments/electromagnetism.json。
- Lake构建7866 jobs通过；全库805项真实完整类型及传递公理导出通过，资源索引为1280项。22段配对教程已从仓库外在刻意缺后端时执行通过；24对／48页严格双语构建与切换检查通过。本地wheel／sdist包含98模块且与源码核对一致，隔离wheel的实际Lean证明与重放通过。完整要求Lean回归、逐模块独立leanchecker及真实后端的双语教程／历史实验收尾仍在执行，尚未计作完成。
- 98个声明模块已全部由独立leanchecker进程重查成功，日志为.physhorizon/electrodynamics-kernel.log；该项运行中状态关闭。
- 22段中英文教程已全部在仓库外通过真实Lean断言及新后端重放，与此前刻意缺后端的22段执行分别记录。新增教程同时验收三条全称联络定理和精确1/7场误差、3/7电场力误差；两种语言展示片段与examples/tutorials/electromagnetism.py逐字一致。日志为.physhorizon/electrodynamics-tutorials.log及electrodynamics-tutorials-missing.log。
- 最终要求真实Lean的回归已完成：当前unittest discovery的272个方法全部通过，无失败或跳过。标准discovery保留63项完成记录，余下209项按独立模块分片续跑；其中一个分片在20项成功后保留检查点，再分为9／21／27项续跑。以完整方法ID核对当前发现集合，覆盖恰好272项，无遗漏或重复；不称为一次未中断串行运行。结果为.physhorizon/electrodynamics-regression-final.json，执行计划及各日志同目录保存。
- 历史八组矩阵已在当前源码／98模块环境实际重执行：183项实验、198项拒绝及76项额外具体Lean命题；公共模型3项／4项拒绝、组合模型6项／10项拒绝、四球两项主证书／独立反证／六项拒绝与新后端重放另记。电动力学28项完整命题／11项探针独立归档；缺前提拒绝另由专项和全回归实际检查。教材矩阵复用原实验断言，以本轮本地辅助脚本对无依赖的定理预检使用至多4个真实Lean进程，再由原evaluate／replay验收并按原格式输出，没有改写证书或摘要伪造重跑。
- 最终设计与证据绑定检查通过138个可重建bundle、585个本地链接及全部运行时／环境／源码／证书绑定；日志为.physhorizon/electrodynamics-design-final.log。运行时为`sha256:2c1ae7920c042eefbe275094856e1d80679e550bf00289e40e926ed67c08425f`，Lean环境为`sha256:11e306219d85bc3a4c89e49ec9fa85e79b51b3a94a70d0712cc4d0b22b1f9028`。本批所有运行中验收到此关闭；仅交付电动力学可复用基础与代表性证书链，后续协变／弱解等扩展按需求选择。未提交、推送或发布0.24.0。


### 2026-12-04：0.24.0发布准备

- 用户授权推送GitHub并发布PyPI。核对main与origin/main同步；现有OS keyring中的PyPI凭证可用，只检查可用性，不输出密钥。PyPI实际版本为0.19.0，目标0.24.0尚未发布。
- 沿用稳定源码272项真实Lean回归、98模块独立重查和805项类型导出；本轮只准备发布文档、版本标签与工件，不把既有检查冒充重新执行。中英文README、首页、教程版本门槛与发布流程按0.24.0同步；Python／Lean／锁文件语义保持。构建、远端CI、上传与公开安装结果完成后追加。

- 发布前最终wheel／sdist已重新构建并通过Twine元数据、98模块源码与隐私工件排除检查；最终wheel在仓库外隔离安装后实际证明并重放3项公共模型及黏性流资源，发现1280资源。24对／48页严格双语构建、22段缺后端教程、138个可重建bundle和证据绑定再次通过。运行时与Lean环境摘要均与上轮完整验收一致；凭证未写入仓库或工件。下一步推送此候选提交并检查远端CI，之后上传同一工件。

- 发布完成：源码25bfaf26941a3e2232bfe3997be08d0a4d9a92d3已推送main，带注释标签v0.24.0指向该提交；远端SHA已核对。GitHub运行47336398925的Python3.9／3.12／3.13与文档CI成功，47336398933双语Pages构建部署成功。普通CI不安装Lean，实际形式化验收来自已记录的本地内核与回归。
- PyPI已接收0.24.0的wheel和sdist，两个远端SHA-256与大小同已检查候选完全一致。全新venv从公开索引无缓存安装成功，发现1280资源／98Lean源码模块；电荷连续性、感应近似、非零平面波均实际内核检查并用新后端重放通过。显式使用既有锁定Lean项目，不称冷启动下载验证。中英文首页与电动力学教程均HTTP200且包含0.24.0。发布清单见site_docs/assets/releases/0.24.0.json。
- 发布记录和引用元数据提交不改变已上传工件、Python／Lean源码或v0.24.0标签。CITATION.cff在实际发布后更新至0.24.0／2026-12-04，规格同步公开版本，无新增接口。Twine读取既有OS keyring凭证，密钥未进入代码、日志或工件。
