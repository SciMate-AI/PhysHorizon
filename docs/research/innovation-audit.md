# 四项创新点实现审计与 FormalScience 对照

审计日期：2026-12-02。初次审计基线为 Python 0.5.0/spec 0.5/architecture 0.7；当前实现为 Python 0.17.0/spec 0.17/architecture 0.19。第 10 节保留 0.6 实施结果，第 11 节为 0.7，第四项闭环见第 12 节，实际领域对象及主教材推进见第 13 节，微宏联络与预测不相容见第 14 节；第 2–5 节和第 9 节保留初次审计证据，不能把历史缺口当作当前实现。实际接口见 [spec.md](../../spec.md)，历史实验见 [foundations.md](../experiments/foundations.md)。

## 1. 结论

已将前三项的核心语义与元定理、第四项无参考解残差认证落实为可执行接口与实际 Lean 证明。**当前具备形式化场景→带视域模型→可靠近似演算→独立计算候选认证的核心链。** 形式化前端是多类型关系 JSON，并有有限维张量/仿射图和多单元区间网格方言；一般强制弱形式定理、实际训练 ReLU 及完整运行工件对应也已接入；高阶张量、一般光滑流形和具体高维软件适配继续按需扩展。自然语言只作为未来可选候选 IR 输入，不开展 Agent 开发。

与 FormalScience 在“教材物理推导自动形式化、Lean 检查、语义对齐和人工审核”上明显重合。多 Horizon、非精确模型联络、定量证据组合、求解结果到观测保证的核心任务，在本次查阅的 FormalScience 论文和选定源码中未见同等实现。这个区别可以形成研究方向，但现有原型和已有数学工具本身尚不足以证明学术新颖性。

| 创新点 | 本轮完成的核心 | 当前扩展边界 |
|---|---|---|
| Horizon-aware Physical Modeling | 参数化 Model、realizes/behavior、builder_correct、Refinement 与非唯一 Approximation/组合；实际构造器检查全域定律/视域及非空实现 | 关系／多项式构造外已新增实际动系／刚体／质点与质心桥接；新理论仍需相应适配器 |
| Composable Approximation Certificates | 非负仿射误差代数，Derivation 与归纳 soundness；实际混合限制/三角/非线性/覆盖/一步演化；一般 Grönwall/recurrence 与测度概率传播；有限粒子→矩的闭合误差及条件轨迹界 | 统一证书程序运行时叶投影仍为 scalar_polynomial；微宏方言单独认证指定状态，任意异构物理链的统一编码与连续概率仍待扩展 |
| Formal Physical Scenario Language | 多类型关系签名、Formula/World、类型判定 sound/complete、实体解释保类型/保语义；量纲项推断；有限维张量/光滑仿射坐标图/Jacobian/cocycle | grounded 逻辑、n≤4/秩≤2 全局仿射图；量词/一般局部流形另行扩展 |
| Evidence-Carrying Scientific Computation | 一般 Hilbert 强制弱形式定理；Poisson/SymPy/P1/真实训练 ReLU 的全域误差、实际函数语义及输入/输出/权重/源码/运行记录绑定；验收不调用参考解 | 任意新问题仍需具体空间/强制性/残差插件；当前计算实例为一维 Poisson；高维 CFD/DFT、多层网络与硬件误差另行扩展 |

这些边界不会把已通过的样例重新降级。明确 Context 内的自由落体与现有证书链已有相应保证；无需反复追加视域外效应来否决视域内结论。这里审计的是软件是否实现了所宣称的语义和定理覆盖。

## 2. 初次审计：Horizon-aware Physical Modeling

实现入口是 [free_fall.py](../../src/physhorizon/free_fall.py) 的 `validate_scenario` 与 `FreeFallLink.validate`。运行时检查选择的 Package、Horizon、实体解释、参考系、方程、初值和事件是否符合已实现方言。改变初速度或方程后不能沿用原定理。原始 Scenario 的未知参数与独立建模 Context 没有混合。

[Bridge.lean](../../lean/PhysHorizon/Bridge.lean) 将受限 RHS、引力参数和误差表达式与实际数学定义连接；[Trajectory.lean](../../lean/PhysHorizon/Trajectory.lean) 给出径向轨迹、首次落地、共同有效域与唯一性。这些是真实证明，不只是字段或哈希检查。

尚无 Lean 中通用的模型对象、解释/实现关系、模型满足关系，以及一般模型构造器的可靠性定理。`M=(S,A,H,L,O)` 可以帮助组织对象，但需要明确其指称和判定关系才能成为形式语义贡献。例如，应对已支持构造器规定：输入上下文和形式化场景满足哪些条件时，生成模型的状态、定律和观测解释保持哪些命题。此证明只涉及声明的物理语义，不要求证明模型是整个自然界的完整描述。

**判断：受限方言内已有实质证明；通用 Horizon 建模元理论尚未完成。**

## 3. 初次审计：Composable Approximation Certificates

核心证据分布于：

- [Composition.lean](../../lean/PhysHorizon/Composition.lean)：`scalar_triangle`、`BoundedPath`、`BoundedPath.bound`，以及实际重力参数比较和链端点命题。
- [contracts.py](../../src/physhorizon/contracts.py)：固定版本的模型/上下文/域/观测、精确上界、贡献与证据引用；`compose_chain` 检查兼容性和重复贡献，`push_forward` 计算带单位的 `Lε`。
- [Contracts.lean](../../lean/PhysHorizon/Contracts.lean)：区间运算、域限制、仿射/二次 Lipschitz 与 `propagate`。运行时另检查共同值域与具体多项式恒等式。
- [Probability.lean](../../lean/PhysHorizon/Probability.lean)：同一概率空间上的失败事件并集界与同时成功定理，不要求独立；[probability.py](../../src/physhorizon/probability.py) 认证有限枚举实例。

一般有限标量路径的数学界已证明，但当前实际动力学组合后端仍接受反平方重力→常重力→有序常重力参数变化。不同方言的证书并未成为可以任意拼接的统一演算。Python 契约代数明确不自行证明其输入前提；实际报告中的正式保证还要通过相应 Lean 检查器。

“非线性”目前为有共同值域证明的仿射/二次观测；“动力学”目前为专门的自由落体比较；“概率”输入目前为共享精确有限分布。尚无一般 Grönwall 型动力学误差、任意光滑模量、一般向量/算子误差或时空分片局部到全局定理。

**判断：四项中完成度最高，可作为当前系统的主要可演示成果。** 三角不等式、Lipschitz 传播、union bound 都是成熟数学；研究贡献需要落在语义条件、异构证书组合与可靠性证明，不能将公式本身称为新数学。

后续可统一考虑单调误差变换 `Φ(e)=L·e+δ`，让模型近似增量与观测敏感度共享组合接口，并证明恒等、结合、域覆盖和解释可靠性。这是待设计/待证明方向，不是现有能力。还须与抽象解释、近似模拟、定量推理和建模误差文献逐项比较，见 [相关工作](related-work.md)。

## 4. 初次审计：Formal Physical Scenario Language

[bundle.schema.json](../../schemas/bundle.schema.json)、[ir.py](../../src/physhorizon/ir.py) 与 [quantities.py](../../src/physhorizon/quantities.py) 提供交换结构、固定版本引用、量纲/量种/参考系检查等工程基础。[Syntax.lean](../../lean/PhysHorizon/Syntax.lean) 有实数代数表达式的深嵌入与解释；其注释也说明导数/方程节点由模型模板解码。

这不等于已有完整物理场景语言。尚无实体/场/相互作用的一般类型化语法、Lean 类型判定关系及可靠性定理，也没有从 Scenario 到 Model 的通用保语义编译器。对这种声明式语言，首先需要定义类型正确性与指称语义，再证明编译对应关系；不必机械套用编程语言的 progress/preservation 名称。

### 本轮实际结构探针

以存储的自由落体 bundle 为基准，用 `revise_bundle` 替换完整 payload 并重新绑定下游 digest，之后调用 `check`。没有绕过哈希检查，也没有将结构检查冒充 Lean 证明。

| 修改 | 实际结果 |
|---|---|
| Scenario 的 `subject_to_earth_gravity` 改成 `undeclared_predicate_probe` | `completed / pass`，方法为 `structural_and_dialect_validation` |
| Horizon 保留状态由 `z,v` 改为仅 `z` | 拒绝：`horizon_mismatch` |
| 径向模型初始速度从 `0` 改成 `1` | 拒绝：`law_mismatch` |
| Context 的参考系改成 `rotating` | 拒绝：`unsupported_context` |
| 反平方加速度 RHS 改成 `g0` | 拒绝：`law_mismatch` |

原因可在 `validate_scenario` 直接看到：`predicate` 当前只要求非空字符串；实体、来源、极性和冲突另有检查。**`check=pass` 尚不认证场景谓词具有已注册解释，也不认证原场景语义已被模型保持。** 此探针没有否定独立 Context 内的重力定理；显式建模 Context 仍然给出了其数学问题。

完整替换负载、重绑定请求和结果保存在 [innovation_local_probes.json](data/innovation_local_probes.json)。这是源码审计的结构实验，不是外部科学验证或新的形式化证明。

**判断：工程 IR 基础已建立；作为“形式化语言”贡献的核心语义与可靠性定理仍是主要缺口。**

## 5. 初次审计：Evidence-Carrying Scientific Computation

[poisson.py](../../src/physhorizon/poisson.py) 实际处理 `[0,1]` 上无量纲强形式 `-u''=f` 与 Dirichlet 边界；先由 `solve_exact` 构造精确多项式参考解，再生成 Lean 证明，检查它满足问题，并由 [Poisson.lean](../../lean/PhysHorizon/Poisson.lean) 的 `unique` 连接到所有受支持强解。候选的一/二阶导数、边界、残差恒等式、全域值/梯度误差都获得检查。

当前两个适配器分别是单个二次 `H1_0` Galerkin bubble 和 Bernstein 多项式控制点。后者没有神经网络训练。它们的候选均由相同连续问题检查器验收；producer 名称和成功标志不是证明。

关键边界是：**误差来自对 `u−v`、`u'−v'` 的直接包围，残差作为另一个已检查量输出；现有误差证明没有通过稳定性定理以残差为前提。** 因而现有实现应称“带精确参考解的多项式候选认证”，尚不能称完整的 `AI prediction → residual → error certificate`。

下一个有辨识度的实验应固定同一个连续问题，让真实独立求解器或训练后的候选网络产生结果；认证端不依赖精确参考解，仅根据边界、残差、正则性和稳定性常数推导观测误差。网格重构、积分/浮点误差若属于该路线，也需要进入证书。现有候选认证可以作为基线保留。

**判断：窄问题已有真实认证闭环；通用外部科学计算证书链尚未完成。**

## 6. FormalScience 实际做了什么

一手论文：[FormalScience: Scalable Human-in-the-Loop Autoformalisation of Science with Agentic Code Generation in Lean](https://aclanthology.org/2026.acl-long.1057/)，Jordan Meadows、Lan Zhang、André Freitas，ACL 2026，23059–23077；[官方 PDF](https://aclanthology.org/2026.acl-long.1057.pdf)、[arXiv:2604.23002](https://arxiv.org/abs/2604.23002)。代码为 [jmeadows17/formal-science](https://github.com/jmeadows17/formal-science)。

论文的方法是人参与的科学推导自动形式化：推导材料→问答拆分→LLM 生成 Lean→编译反馈修复→语义分析和专家审核→证明拆分与数据集。它明确研究语义对齐与漂移，不能简化为“只检查公式能否编译”。

论文原始 FormalPhysics 包含 200 个大学物理问题。本次读取公开 JSON 的实际计数为量子力学 88、电磁学 77、其他 35。论文 Table 2 报告 Formal Validity 为 100%，Formal Quality 为 73.5%，Logical Preservation 为 72%，Mathematical Consistency 为 72.5%。**后面三项由 LLM-as-a-judge 评估，不是形式化概率或结论置信度。** 论文第 5 节主动分析记号塌缩、抽象提升、策略替换和隐式前提选择。

### 不能忽略论文后的更新

本次观察仓库 commit：`89b1e0ee60a346039107279dd109d00dfe8e8252`。它的 [README](https://github.com/jmeadows17/formal-science/blob/89b1e0ee60a346039107279dd109d00dfe8e8252/README.md) 明确说明已改进流水线，增加多阶段人工复核、结构化 QA 后处理、提取证明的定理边界验证与审计记录。

读取 [src/app_data/formal_qa_data.json](https://github.com/jmeadows17/formal-science/blob/89b1e0ee60a346039107279dd109d00dfe8e8252/src/app_data/formal_qa_data.json) 实际得到 **215** 项。README 和 [comparison note](https://github.com/jmeadows17/formal-science/blob/89b1e0ee60a346039107279dd109d00dfe8e8252/legacy/formalphysics_comparison.md) 将其称为 FormalPhysics_v2，报告较高的语义评分，并指出剩余 premise-loading。评分属于仓库自报，不等于本次独立复现，也不能直接与论文旧指标混算。[Hugging Face](https://huggingface.co/datasets/jmeadows17/FormalPhysics) 另有更新数据入口。

选查的 `compile_lean.py` 调用 `lake env lean`；`postprocessing_pipeline.py` 检查定理边界、片段/辅助定义对应及提取后的编译。后处理具有实际意义，但没有证明自然语言到 Lean 的一般语义保真。

例如 v2 的 `C1_gauss_integral_to_volume` 显式假设高斯定律、散度定理与电荷积分关系，随后证明积分等式。它是合法条件推导；进一步使用时，需要知道这些前提在当前理论包中来自定律、已证明定理还是尚待消解条件。不能仅因结果通过编译就认为所有前置物理内容已被独立证明。

本次未安装或重建 FormalScience 的环境，没有复现其语义评分；未发现能力不等于证明整个仓库不存在该能力。比较范围为上述固定快照、论文相关章节和所选实现文件。抓取记录见 [formalscience_sources.jsonl](data/formalscience_sources.jsonl)。

## 7. 重合程度与可成立的区别

| 问题 | FormalScience 已展示/报告 | PhysHorizon 当前与目标 | 重合判断 |
|---|---|---|---|
| 教材推导→Lean、生成/修复与专家审核 | 核心任务，200 项论文集与 215 项更新集 | 当前为人工实现并按主教材原页核对，已收录明确命题族；整书系统收录持续推进 | 该方向明显重合，不宜单列为我们的核心新颖性 |
| 物理语义忠实度 | 明确研究漂移，人工/LLM 评估；更新版加强审计 | 多类型关系语法、实体编译和模型构造的实际语义定理；未做自然语言前端 | 研究问题部分重合；当前区别已落实为受支持语言的元定理 |
| 前提和证明依赖 | 显式 Lean 假设、审核和证明片段审计 | 固定版本 Claim/Context/证据 DAG 与逐维判定 | 有交集，不能声称对方没有前提管理 |
| 多 Horizon 与非精确联络 | 本次所读材料中未见通用实现 | 参数化模型/行为、总覆盖的非唯一 Approximation 与组合；重力和多项式运行时 | 有实际内核和实例，仍需更多理论适配器 |
| 误差/概率证书组合与显式验收 | 本次所读材料中未见相应通用演算 | Derivation.sound、Lε+δ、分域、动力学/概率传播与显式阈值 | 有可执行实例的系统区别 |
| 外部求解结果→连续问题→观测保证 | 本次所读材料中未见此认证框架 | 独立 SymPy Galerkin→候选重构→残差→稳定性→所有解的观测保证 | 关键闭环已完成，范围限单位区间强解 |

因此，“物理版 Lean / AI 自动形式化物理”这一宽泛定位会撞；“视域条件下的模型语义与可组合近似/计算证书”有可区分的研究目标。此判断只相对 FormalScience，不代表已经排除整个相关领域的先例。证据携带计算、模型语言和可组合误差也都有既有工作。

两者可以接在一起：将 FormalScience 类生成器作为 Theory Package / Claim 的候选来源，在 PhysHorizon 中对期望定理类型、前提依赖、域、观测和近似证书重新验收。这里只提出集成方式，尚未实现导入适配器。

## 8. 初次审计后的实施顺序（前三项与残差试点现已完成）

1. **先补语义内核（第一、三点）。** 为最小 Scenario 词表、Horizon 条件、模型解释与观测定义类型和指称；对现有受限模型构造器证明语义对应。未解释谓词与已理解断言需要可区分，不能让结构检查承担保语义承诺。
2. **把现有证书统一成有可靠性定理的演算（第二点）。** 明确非精确变换、域覆盖、单位、概率空间和依赖共享，证明组合相对于各模型解释可靠；保留现有重力/标量/概率样例作实例。
3. **完成无参考解的残差认证实验（第四点）。** 证明具体连续问题的稳定性/观测误差定理，用独立候选后端检查“错误的候选被拒绝、足够精度的候选被接受”，再扩展真实 FEM 或训练网络。
4. **再扩大教材库。** 教材规模用于检验扩展能力；优先对比语义保持、前提消解、证书组合和独立候选验收，而不是只比较 Lean 编译率或题目数。

## 9. 初次审计验证记录

- `PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`：74 项通过，无跳过，101.611 秒；执行了项目真实 Lean 后端。
- `python3 tools/check_lean.py`：9 个本地声明模块分别重查通过，包含 Audit、Bridge、Composition、Contracts、FreeFall、Poisson、Probability、Syntax、Trajectory。
- 五项结构探针结果如第 4 节；未对其宣称自然语言忠实度或新 Lean 证明。
- 本轮仅新增研究审计及文档澄清，没有扩展运行时接口或修改样例语义。运行时源码摘要仍为 `sha256:72b7282ef3c8edc2f10e86f8dbc61e8910859f3985dbe5d8d87cc6461b91fabf`。
- `python3 tools/check_design.py` 通过：116 个本地链接、九个可重建 bundle、归档实验源码新鲜度与 104 项资料索引一致；它与上面的实际 Lean 重执行属于不同验证。

## 10. 本轮实施后的复审（Python 0.6.0）

- 第一/三项源码：[Scenario](../../lean/PhysHorizon/Scenario.lean)、[Typed](../../lean/PhysHorizon/Typed.lean)、[Modeling](../../lean/PhysHorizon/Modeling.lean) 与 [Python 构造器](../../src/physhorizon/modeling.py)。模型实现、指称、类型与实体编译可靠性已有实际 Lean 声明；每个请求重新检查原始 AST 的类型/解释和域内定律，未知事实不补值。初次探针的未注册自由落体谓词现在抛 `undeclared_predicate`，原探针 JSON 留作历史对照。
- 第二项源码：[Approximation](../../lean/PhysHorizon/Approximation.lean) 与 [证书程序](../../src/physhorizon/calculus.py)。形式化归纳演算的 leaf/triangle/restrict/weaken/transport/cover 每条规则携带域、实际映射与误差；`.sound` 直接用于运行时输出。通用模型行为近似也进入实际接受命题。局部覆盖、共享贡献、多步动力学、三/四次观测、相关事件和常值映射均有实验。
- 第四项源码：[Poisson](../../lean/PhysHorizon/Poisson.lean)、[残差插件](../../src/physhorizon/residual.py)、[外部 SymPy 生成器](../../tools/candidates/sympy_galerkin.py)。`exists_solution` 用连续载荷证明存在，`residual_stability` 只依赖方程/边界/候选导数/残差。运行时不调用 solve_exact，实验在调用即抛错的 guard 下仍完成实际证明和重放。
- 25 个安装的通用定理模板（默认六项+新增十九项）均有完整类型/量词/公理审计。101 项必需真实 Lean 的测试全部通过，无跳过；13 个模块分别重查；[22 项基础实验](../experiments/foundations.md)按当前源码重跑，另有[19 项语义与计算实验和 3 项拒绝用例](../experiments/semantics.md)。
- 外部 SymPy 的一阶 Galerkin 残差界为 3，无法认证调用方 1/100 规格，返回 inconclusive；二/三阶为零并通过。未将宽松上界大于阈值写成实际误差超限的反证。证据同时绑定问题、候选、producer 与检查器。

现在可以将四项的**核心实现**作为系统成果演示；“任意物理理论/任意外部求解器已全部覆盖”仍不是当前声明。FormalScience 对照维持第 6–7 节固定来源范围；本轮增加了可检验区别，不据此直接宣称已经证明学术首创。

## 11. 张量、坐标图与多单元计算扩展（Python 0.7.0）

- [Geometry.lean](../../lean/PhysHorizon/Geometry.lean) 与 [geometry.py](../../src/physhorizon/geometry.py) 为输入的全局仿射图证明双向逆、光滑性、Jacobian、显式 transition 及全部三图一致性；坐标绑定的秩≤2 张量按全部指标组合变换，并证明 dual pairing、双线性量、trace 和作用不变量。它是普通实流形 ℝⁿ 的实际语义子集，不把仿射实例冒充任意曲率流形。
- [Mesh.lean](../../lean/PhysHorizon/Mesh.lean) 与 [mesh.py](../../src/physhorizon/mesh.py) 接入 Mesh/Discretization/Run/Candidate 版本链，精确积分、P1 组装和实际代数缺陷。连续保证来自光滑重构残差稳定性与逐单元重构差；覆盖单元内部全部点，非零代数缺陷也保持独立状态。折点梯度有明确单元选择语义。
- [独立 SymPy 网格生成器](../../tools/candidates/sympy_mesh.py) 实际组装/求解非均匀网格；认证和重放阶段禁用 solve_exact 与 solve_p1 仍通过。[10 项实际 Lean 实验及 9 项拒绝用例](../experiments/geometry_mesh.md) 均保存精确结果和版本绑定，包含非零重构残差与非零离散缺陷。
- 输入、实验和测试保持形式化系统定位；自然语言候选解析不要求引入 Agent。教材理论批量形式化仍暂不开展。最新总体验证见架构进度。


## 12. 第四项闭环与教材首章节（Python 0.8.0）

第四项的核心工程验收现已完成：独立候选、连续问题/边界/离散化/运行工件对应、存储函数语义、连续误差保证、调用方策略、证据闭包与重放均有实际实现；范围和验证见 [架构第 15.4 节](../../architecture.md#154-已实现一般强制弱形式定理与实际训练网络)与 [12 项实际训练/教材实验](../experiments/computation.md)。不以“支持任意求解器”的口号代替具体插件。

- [WeakComputation.lean](../../lean/PhysHorizon/WeakComputation.lean) 证明参数化实 Hilbert 问题存在唯一、残差界、连续观测和重构缺陷转移，5 项完整类型通过同一审核接口。此处数学工具是成熟理论，贡献在准确语义与证书接口；具体 PDE 仍需提供其条件。
- [独立训练器](../../tools/candidates/train_relu.py) 真实执行 Ritz 能量梯度下降。认证器在 Lean 中重新证明精确存储 ReLU 的全单元函数恒等、内部导数及全区间误差，不依赖损失下降或采样残差。两/四/八单元和欠训练候选均取得各自保证；四单元值界 5/32、八单元 11/256。
- [运行工件适配器](../../src/physhorizon/learned.py) 固定问题/网格/方法、输入、stdout、权重、重构、生成器源码和运行日志，逐项检查对应；哈希只作绑定，成功退出只作执行记录。记录不构成不可伪造执行证明，数学保证来自独立实际证明。12 项错配或虚假命题被拒绝。
- 教材计划已经实际启动 [牛顿首章节](../textbooks/newton-particle.md)，有 8 项带物理定律前提的全称定理和 SI/初态/域/参考系的实例证书。与 FormalScience 在教材形式化方向的重合保持原结论；没有因为新增题目就声称新的学术优先权。自然语言/Agent 未列入本轮实现。

更大物理范围继续通过 Theory Packages 扩展；当前没有宣称所有 PDE、仿真软件、网络架构或教材已经形式化。


## 13. 实际领域对象与本地主教材（Python 0.10.0）

已补齐 Entity／Scene／System／Interaction／Frame／PointParticle／RigidBody／MassDistribution 的实际 Lean 定义，惯性性质对所有自由测试运动量化，非惯性提供反例。专用对象方言保持原 Scenario 身份，实际构造刚体到质点的加权质心运动与精确观测联络；未知清单不填合力。原关系解释保持 sort，没有以改标签替代跨表示构造。

本轮按梁昆淼和阿诺尔德为主、朗道核对，建立三本本地 PDF 版本与已核对原页映射，增收 38 项动系／刚体／多维自然分析力学／线性约束／二次作用量命题；力学累计 62 项，全系统 92 项。来源审阅绑定完整定理类型及 Lean 定义版本，与实际内核证明独立。范围、实验和剩余章节见 [教材交付记录](../textbooks/objects-mechanics.md)、[对象实际实验](../experiments/objects.md)。此次未重新检索 FormalScience；第 6–7 节对它的判断仍限原固定快照。

## 14. 跨 Horizon 联络、闭合与可验证冲突（Python 0.17.0）

当前力学共 370 项全称模板、全系统 400 项；19 插件／checker、43 声明模块。数量描述覆盖规模，研究价值仍要由具体联络是否包含真实动力学、适用条件与误差检验。

[CoarseGraining.lean](../../lean/PhysHorizon/CoarseGraining.lean) 提供任意有限正质量粒子到质量加权矩的真实联络。从每个粒子的第二定律及成对反内力推出质心方程；对外加速度场 a+bx+cx²，宏观缺陷严格等于 c Varₘ(x)。给出全时段方差上界、共同状态管、场的 Lipschitz 界和初态差后，再推导实际轨迹差的 Grönwall 界。耦合弹簧两粒子的质心方程对每条合法解精确闭合。

反例也形式化为命题：同质心的微观状态可有不同平均加速度；更强的全时间反例构造 x=±1 在场 x²−1 中的静止粒子解，证明质心不满足朴素点模型。由此能定位“保留状态不足以闭合”，而不是只说一次数值计算没有通过。具体 [微宏 JSON 方言](../../examples/coarse_graining/README.md) 验收同一状态的投影／闭合／内部动能，尚不接受任意时间曲线输入；它与通用动力学定理的范围独立记录。

`incompatible_predictions` 与 `incompatible_coverage` 认证对齐观测后的确定性／概率声明不相容，覆盖概率自身需要独立证据。它们可以服务于未来区分实验与新旧理论比较，但尚无新的实验数据认证器、相对论极限或通用范式发现器。本轮没有开发 Agent。

这些结果补强第一、二项创新的物理实例；有限矩、Grönwall、动能分解和预测区间判别均为已有数学与物理。潜在贡献在于将同一对象、源动力学、闭合前提、观测损失、反例和证据组合成可核验联络。没有重新检索 FormalScience，本报告对它的比较仍限第 6–7 节固定快照；不能据新增实现断言它当前没有同类进展。
