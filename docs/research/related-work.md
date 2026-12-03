# PhysHorizon 相关工作、代码与技术取舍

检索截止：2026-12-02（本轮补充 FormalScience；其余研究地图截至 2026-12-01）。对应 [基础架构设计](../../architecture.md)。四项创新点的实现审计见 [专题报告](innovation-audit.md)。

## 1. 调研结论

这一设想的大部分组成技术已有坚实先例，但分布在不同社区：物理形式化、方程建模语言、应用范畴论、抽象解释、数值验证、建模误差估计、V&V/UQ、知识图谱和计算溯源。值得实现的连接点是：**让场景、假设、模型转换、观测误差与证据拥有共同的可检查引用和组合规则**。

不能据本次检索声称“没有任何人做过”，也不能将“所有相关论文”理解为已经穷尽整个领域。本文是一份覆盖用户各层框架的研究地图和候选依赖评估，附可继续检索的原始记录。它不是执行了完整引文网络、所有数据库与所有语言文献筛选的系统综述。

最应先读的八组工作：

1. Physlib / HepLean：先从合适起点形式化物理结论，不要求物理终极公理树。
2. Patterson 等的 diagrammatic equations 与 Decapodes：物理方程如何模块化表示、组合并生成计算。
3. Oden–Prudhomme 的建模误差：控制目标量上的**模型选择误差**，与本项目最直接相关。
4. Cousot 的抽象解释与 Girard–Pappas 的近似模拟：保守抽象和行为误差关系。
5. Institutions / Hets / MMT：异构理论、逻辑翻译与证明管理。
6. Isabelle ODE、Gappa / FPTaylor、机械化 PDE 程序证明：计算与数学之间如何建立可信链。
7. MIRA / SKEMA / ASKEM：知识抽取、领域概念关联、模板模型与交换格式。
8. AiiDA / PROV / RO-Crate：运行和数据的依赖如何保留；在其上增加命题级证据关系。

## 2. 检索方法与证据粒度

检索来源包括 arXiv API 与论文页面、Crossref 元数据、作者/项目官网、GitHub 仓库 README、许可证、依赖文件和少量核心源码。使用主题词检索后，沿论文中的项目链接、README 的参考文献和仓库重定向补查。搜索引擎的静态页面部分不可用，GitHub 搜索 API 和 arXiv API 也出现限流，后续改用已识别的一手论文页面与直接仓库地址。未访问成功的页面保留失败记录，不作为内容已核实的证据。

本文标记：

| 标记 | 实际完成的检查 | 不能据此声称 |
|---|---|---|
| P | 论文摘要/元数据核对 | 已阅读全文、复现证明或实验 |
| H | 阅读论文 HTML 的相关部分 | 整篇论文与全部补充材料已审计 |
| R | 官方文档或仓库 README 核对 | 软件已安装、构建、验证全部功能 |
| C | 查看相关源码或 schema | 完成源代码级正确性审计 |
| L | 核对许可证文件 | 完成传递依赖与商用法律评估 |

保留的 JSONL 有检索词、原 URL、最终 URL、获取时间、状态、响应体摘要与哈希。查询结果并非全部纳入；Crossref 可能返回近似匹配，必须核对题名和 DOI。论文“声称已证明”与本机独立运行证明检查器是不同证据，本次未构建任何外部形式化库或求解器。

原始索引在 [data](data/)，主要清单为 [arXiv 查询](data/arxiv_queries.txt)、[一手来源](data/primary_urls.txt)、[源码入口](data/code_urls.txt)、[生态扩展](data/ecosystem_urls.txt)。可重用抓取脚本为 [collect_sources.py](../../tools/research/collect_sources.py)。[repository_heads.json](data/repository_heads.json) 保存九个候选仓库在检索时观察到的 HEAD；这些是快照线索，**不是已经通过兼容性验证的依赖锁文件**。

当前整理 104 组资料，包含 169 个去重来源链接；“组”可同时含论文、实现和标准，不表示 104 篇论文全部精读。保留 411 次来源/API 获取记录，其中 308 次 HTTP 200；这个状态包含元数据页、重定向页或已注明排除的内容，不等于 308 个相关项目。精确清单见 [catalog.json](catalog.json)。

## 3. 物理形式化、量纲和科学计算

| ID / 论文或项目 | 已核对内容与关联 | 采用建议与限制 |
|---|---|---|
| F01 — [HepLean: Digitalising high energy physics](https://arxiv.org/abs/2405.08863)，2024 预印本 / 2025 CPC；[Physlib](https://github.com/leanprover-community/physlib)（P/R/C/L） | CKM、反常消除、Higgs 等物理结果的 Lean 形式化；现有物理库可复用 | 第一批上游依赖候选；不能以库中已有某理论证明现场场景满足它 |
| F02 — [Digitalizing Wick's theorem](https://arxiv.org/abs/2505.07939)，2025（P） | Wick 定理及相关版本的 Lean 4 形式化 | 说明研究级符号推导可进入定理库；不覆盖数值仿真或实验对应 |
| F03 — [Formalization of physics index notation in Lean 4](https://arxiv.org/abs/2411.07667)，2024（P） | 基于范畴结构实现可验证的物理张量指标记号 | 后续张量方言/Einstein 求和的直接参考 |
| F04 — [Formalizing Chemical Physics using the Lean Theorem Prover](https://arxiv.org/abs/2210.12150)，2022–2023（P/H） | Langmuir/BET、气体定律、运动学；把科学前提与数学约束显式化 | 与条件建模思想高度一致；论文中使用 Lean 3.51.1，代码迁移不是自动完成 |
| F05 — [Formalizing dimensional analysis using the Lean theorem prover](https://arxiv.org/abs/2509.13142)，2025；[LeanDimensionalAnalysis](https://github.com/ATOMSLab/LeanDimensionalAnalysis)（P/H/R） | 量纲群、SI、Buckingham Pi、Lennard–Jones 实例 | 评估交换层量纲设计；不应与 Physlib/lean-units 三套类型同时硬绑定 |
| F06 — [A Formalization of the Generalized Quantum Stein's Lemma in Lean](https://arxiv.org/abs/2510.08672)，2025（P/R） | Lean-QuantumInfo 的研究级量子信息基础 | 现已与 PhysLean 合并进 Physlib 仓库；合并不等于内部 API 已统一 |
| F07 — [Lean-Quantum: Toward AI-Assisted Formalization of Quantum Information](https://arxiv.org/abs/2607.05492)，2026（P） | 有限维系统、态、通道、算子不等式与 DPI | 作为量子 Package 后续参考；本次未确认其与 Physlib 的 API/构建兼容性 |
| F08 — [Formalizing the stability of the two Higgs doublet model potential into Lean: identifying an error in the literature](https://arxiv.org/abs/2603.08139)，2026（P/H） | 作者报告形式化中发现稳定性结论错误，并给出反例 | 验证不应只接受“成功证明”；失败、边界案例与反例应有一等地位。未在本机重放其证明 |
| F09 — [SciLean](https://github.com/lecopivo/SciLean)（R/C/L） | 符号/不可计算规格、自动微分、计算变换与数值代码 | 与 Mathematical→Numerical 桥接相近；README 明确为早期 proof of concept，不作为通用求解器底座 |
| F10 — [Mathlib](https://github.com/leanprover-community/mathlib4)（R） | 分析、ODE、测度、代数与范畴基础 | Lean 内核上方的主要数学依赖；具体可用定理须在选定版本逐项确认 |
| F11 — [PhysProver](https://arxiv.org/abs/2601.15737)；[代码](https://github.com/hanningzhang/PhysProver)（P/H/R/C） | 物理定理数据、RLVR、Lean 检查管线；公开代码包含 EvaluationKit | 可作为候选证明生成器；数据/基准中的“物理”主要是已有形式化命题，不提供场景建模可靠性 |
| F12 — [LeanExplore](https://arxiv.org/abs/2506.11085)；[代码](https://github.com/justincasher/lean-explore)（P/R） | 定理声明的混合检索与 API/MCP | 用于发现可复用定理；检索命中不是证明，也不能假定索引对应当前锁定版本 |
| F13 — [FormalScience](https://aclanthology.org/2026.acl-long.1057/)；[arXiv](https://arxiv.org/abs/2604.23002)，ACL 2026；[代码](https://github.com/jmeadows17/formal-science)；[数据](https://huggingface.co/datasets/jmeadows17/FormalPhysics)（P/H/R/C） | 人参与的科学推导自动形式化、Lean 编译反馈、语义对齐与漂移评估；论文 200 项，所读更新版 215 项 | 教材自动形式化明显重合；可作候选生成器。LLM 语义评分、人工/后处理审计与形式化保语义证明分别对待；未在本机复现其结果 |

**生态更名已核实。** [Physlib README](https://github.com/leanprover-community/physlib/blob/master/README.md) 明确说明：PhysLean 原名 HepLean，后来与 Lean-QuantumInfo 合并为 Physlib；现有 `Physlib`、`PhyslibAlpha` 和 `QuantumInfo` 部分有不同审阅/维护状态。本次读取的 `lean-toolchain` 是 Lean `v4.35.0`，但这只是观察值。PhysProver README 指向 PhysLean `v4.20.0`，SciLean README 示例也有自己的版本要求，不能拼接为一套已兼容环境。

**量纲实现存在真实差异。** 已查看 Physlib 的 [Dimension.lean](https://github.com/leanprover-community/physlib/blob/master/Physlib/Units/Dimension.lean) 和 [Basic.lean](https://github.com/leanprover-community/physlib/blob/master/Physlib/Units/Basic.lean)：支持参数化量纲基底，默认五个生成元包含电荷而非电流，且明确区别于 ISQ；部分单位实现基于实数、偏理论用途，源码也称其仍为实验性。交换 IR 必须保留基底 ID，不能硬编码七维指数后认为所有库天然一致。

## 4. 可组合方程、模型语言和异构理论

| ID / 论文或项目 | 已有能力与设计关联 | 缺口或边界 |
|---|---|---|
| M01 — [A diagrammatic view of differential equations in physics](https://arxiv.org/abs/2204.01843)，Patterson、Baas、Hosgood、Fairbanks，2022（P/H） | 用图和图态射处理方程、解与多物理组合 | 很接近 Model IR 的数学组织方式；图态射的物理近似意义仍需单独契约 |
| M02 — [Decapodes](https://arxiv.org/abs/2401.17432)，Morris 等，2024；[代码](https://github.com/AlgebraicJulia/Decapodes.jl)（P/H/R/L） | 方程图 + DEC，将空间 PDE 组合并编译为计算 | 优先做实验适配器；DEC 子语言不等于任意弱形式 FEM 或全部物理理论 |
| M03 — [DiagrammaticEquations.jl](https://github.com/AlgebraicJulia/DiagrammaticEquations.jl)（R/C） | 方程表示、类型推断、组合、重写、JSON 和边界接口 | 可参考其 schema 与组合接口；自带 type checking 不构成 Lean 正确性证明 |
| M04 — [Catlab.jl](https://github.com/AlgebraicJulia/Catlab.jl)（R/L） | 广义代数理论、ACSets、wiring diagrams、模型数据操作 | 官方 README 明确“不是 theorem prover / proof assistant”，不输出形式化证明 |
| M05 — [Operadic Modeling of Dynamical Systems: Mathematics and Computation](https://doi.org/10.4204/EPTCS.372.14)，2022；[AlgebraicDynamics.jl](https://github.com/AlgebraicJulia/AlgebraicDynamics.jl)（P/R） | operad 与动力系统组合，Euler 方法的特定函子性 | 可参考组合语义；不要据某个离散法的函子性推广到所有算法或误差控制 |
| M06 — [GATlab: Modeling and Programming with Generalized Algebraic Theories](https://doi.org/10.46298/entics.14666)，Lynch 等，2024（P） | 广义代数理论、理论映射、计算模型迁移 | Theory Package 的可选实现参考；不是物理证据认证器 |
| M07 — [A Compositional Framework for Passive Linear Networks](https://arxiv.org/abs/1504.05625)，Baez–Fong，2015 预印本 / 2018 发表（P） | 开放系统、组合与外部行为 | 说明共享观测/边界行为比强求内部状态相同更自然 |
| M08 — [A compositional framework for reaction networks](https://doi.org/10.1142/S0129055X17500283)，Baez–Pollard，2017（P） | 开放反应网络及其组合 | 领域特定组合先于全物理统一底层结构 |
| M09 — [EPHS: A Port-Hamiltonian Modelling Language](https://arxiv.org/abs/2202.00377)，2022；[Exergetic Port-Hamiltonian Systems: Modelling Basics](https://arxiv.org/abs/2008.04091)（P） | 能量/熵端口与多物理系统耦合 | 未来守恒/耗散义务的良好领域基底；端口兼容仍需单位与本构条件 |
| M10 — [Modelica 3.6](https://specification.modelica.org/maint/3.6/)；[OpenModelica](https://openmodelica.org/)（R） | 非因果方程组件、多领域连接与仿真 | 必须研究其方程平衡、连接和 DAE 语义；编译成功不保证现实适用性或指定精度 |
| M11 — [ModelingToolkit](https://arxiv.org/abs/2103.05244)；[代码](https://github.com/SciML/ModelingToolkit.jl)，2021（P/R/L） | 方程图变换、结构分析、DAE 简化、Jacobian 生成 | 适合 Numerical lowering；符号变换、支路与约束保持仍需验收 |
| M12 — [Modia.jl](https://github.com/ModiaSim/Modia.jl)、[SciML](https://sciml.ai/)（R） | Julia 中的方程/组件建模和科学计算 | 作为相邻实现路线；MVP 不同时支持所有生态 |
| M13 — [FMI](https://fmi-standard.org/)、[SSP](https://ssp-standard.org/)、[Open Simulation Platform](https://open-simulation-platform.github.io/)（R） | FMU、系统结构/参数化与协同仿真 | 可交换执行接口；不能自动保证模型物理语义一致、耦合稳定或误差受控 |
| M14 — [preCICE](https://precice.org/)；[论文](https://doi.org/10.1016/j.compfluid.2016.04.003)，2016（P/R） | 分区多物理求解器耦合、映射和通信 | 耦合库值得复用；映射守恒、固定点与时间耦合误差需单列 |
| M15 — [Institutions: abstract model theory for specification and programming](https://doi.org/10.1145/147508.147524)，Goguen–Burstall，1992（P） | 逻辑无关的签名、句子、模型与满足关系 | 比笼统“纤维范畴”更直接回答多理论语义如何并存 |
| M16 — [Hets](https://github.com/spechub/Hets)；[论文](https://doi.org/10.1007/978-3-540-71209-1_40)，2007（P/R） | 异构逻辑翻译、development graph、证明义务管理 | 应借鉴逻辑桥接与依赖；多内核结果不自动归约为 Lean 证明 |
| M17 — [MMT](https://github.com/UniFormal/MMT) / [OpenMath](https://openmath.org/)（R） | 理论模块、逻辑框架、带内容字典的数学语义交换 | 研究 Package 签名与数学交换；MVP 无需先引入完整框架 |
| M18 — [Algebraic Model Management: A Survey](https://arxiv.org/abs/2301.04846)，Schultz–Spivak–Wisnesky，2023；[CQL](https://github.com/CategoricalData/CQL)（P/R） | 代数规范下的 schema/模型管理与迁移 | 适合模型元数据、概念与 schema 迁移；数据模型迁移不等于物理近似正确 |
| M19 — [Double Categories of Open Dynamical Systems](https://doi.org/10.4204/EPTCS.333.11)，David Jaz Myers，2021（P） | 开放动力系统的双范畴结构，区分系统互连和系统间关系 | 比单一树结构更贴近多维模型网络；本次核对元数据与摘要，不宣称现成实现覆盖本项目 |
| M20 — [Categorical Semantics of Cyber-Physical Systems Theory](https://doi.org/10.1145/3461669)，Bakirtzis–Fleming–Vasilakopoulou，2021（P） | 网络物理系统的范畴语义 | 跨系统语义组合的后续数学参考 |
| M21 — [Categorical Logic and Type Theory](https://www.cs.ru.nl/B.Jacobs/CLT/bookinfo.html)，Bart Jacobs，1999（P/R） | 纤维化、依赖类型和范畴逻辑的基础书 | 在确需重索引、依赖语义时使用；本次未完成书内证明研读，不作为第一版实现门槛 |

## 5. 抽象、跨尺度、误差组合与建模误差

| ID / 来源 | 核心贡献 | 本架构如何使用 |
|---|---|---|
| A01 — [Abstract interpretation: a unified lattice model for static analysis of programs by construction or approximation of fixpoints](https://doi.org/10.1145/512950.512973)，Cousot–Cousot，1977；[作者页](https://www.di.ens.fr/~cousot/COUSOTpapers/POPL77.shtml)（P/R） | 偏序域、保守抽象、程序分析与不动点 | Galois connection 必须给偏序与伴随律；不能把所有物理粗粒化贴成同一种结构 |
| A02 — [Approximation Metrics for Discrete and Continuous Systems](https://doi.org/10.1109/TAC.2007.895849)，Girard–Pappas，2007（P） | 连续/离散系统的定量行为近似 | 模型间首先比较轨道与可观测输出，不要求状态空间可逆映射 |
| A03 — [Approximate Simulation Relations for Hybrid Systems](https://doi.org/10.1007/s10626-007-0029-9)，2007（P） | 混合系统的近似模拟关系 | 处理事件与控制系统时的转换契约参考；模拟不自动对称 |
| A04 — [Metric spaces, generalized logic, and closed categories](https://doi.org/10.1007/BF02924844)，Lawvere，1973（P） | 度量与富集范畴的联系 | 研究误差组合代数的远期数学基础；非第一版工程依赖 |
| A05 — [Quantitative Algebraic Reasoning](https://doi.org/10.1145/2933575.2934518)，Mardare–Panangaden–Plotkin，2016（P） | 带误差的方程推理 | “约等于”可有形式规则，但需要具体度量与非扩张/灵敏度前提 |
| A06 — [Combinators for bidirectional tree transformations: A linguistic approach to the view-update problem](https://doi.org/10.1145/1232420.1232424)，Foster 等，2007（P） | Lens 与双向视图更新 | 用于参数/UI/数据库视图同步；不保证宏观状态有唯一微观逆 |
| A07 — [The renormalization group and the ε expansion](https://doi.org/10.1016/0370-1573(74)90023-4)，Wilson–Kogut，1974（P） | RG、尺度与有效描述的基础综述 | Horizon 的物理动机；不能泛化为任意跨尺度模型都有自动 RG 映射 |
| A08 — [Renormalization and effective Lagrangians](https://doi.org/10.1016/0550-3213(84)90287-6)，Polchinski，1984（P） | 有效拉格朗日量和重整化的经典基础 | EFT Package 明确截断、尺度、方案及余项的语义 |
| A09 — [Memory Effects in Irreversible Thermodynamics](https://doi.org/10.1103/PhysRev.124.983)，Zwanzig，1961；[1972 修正推导](https://doi.org/10.1103/PhysRevA.5.2680)（P） | 降维投影可能产生历史/记忆项 | Transform 允许轨道与历史关系；不能默认粗粒化后仍为自治 Markov 系统 |
| A10 — [Estimation of Modeling Error in Computational Mechanics](https://doi.org/10.1006/jcph.2002.7183)，Oden–Prudhomme，2002（P） | 计算力学中的建模误差、层次模型与目标量控制 | 这是近似契约的重要直接先例；建模误差与离散化误差分别管理 |
| A11 — [An optimal control approach to a posteriori error estimation in finite element methods](https://doi.org/10.1017/S0962492901000010)，Becker–Rannacher，2001（P） | 目标导向后验误差、伴随/DWR | 以用户真正关心的观测量驱动精度与义务；估计是否严格另行核对 |
| A12 — [pyMOR](https://pymor.org/)；[代码](https://github.com/pymor/pymor)（R） | 模型降阶、参数模型、后验估计接口 | ROM/模型简化的后续适配候选；需要稳定性常数和参数域 |

这些工作共同提醒：源模型对目标模型的误差界只在两者共享的条件中成立；这不是“目标模型与现实的距离”。若源模型也有物理适用性缺口，证书必须传递该缺口。

## 6. 形式化数值、反例和外部认证

| ID / 来源 | 能力与核对状态 | 接入时必须保留的边界 |
|---|---|---|
| N01 — [Isabelle AFP: Ordinary Differential Equations](https://www.isa-afp.org/entries/Ordinary_Differential_Equations.html)（R）；[Formally Verified Computation of Enclosures of Solutions of Ordinary Differential Equations](https://doi.org/10.1007/978-3-319-06200-6_9)，2014（P） | 存在唯一性、流、Runge–Kutta/仿射算术包围与可达性 | 已验证 ODE 数值是重要先例；结果属于 Isabelle/HOL 语义，不自动成为 Lean 证书 |
| N02 — [A Verified ODE Solver and the Lorenz Attractor](https://doi.org/10.1007/s10817-017-9448-y)，Immler，2018（P） | 用验证数值研究 Lorenz 系统 | 说明混沌也可证明合适性质；不意味着长时间逐点误差总能很紧 |
| N03 — [Wave Equation Numerical Resolution: a Comprehensive Mechanized Proof of a C Program](https://arxiv.org/abs/1112.1795)；[期刊 DOI](https://doi.org/10.1007/s10817-012-9255-4)，2011–2013（P） | 数学 PDE、数值格式、舍入和程序之间的机械化证明链 | 是“方程到实现”最值得研究的纵向案例之一；不能扩张为现有 FEM/CFD 全部已认证 |
| N04 — [Certifying floating-point implementations using Gappa](https://arxiv.org/abs/0801.0523)，2008；[Gappa](https://gappa.gitlabpages.inria.fr/)（P/R） | 浮点/定点算术性质与可检查证明 | 适合表达式求值认证；具体函数、舍入与后端证明库需锁定 |
| N05 — [Flocq](https://flocq.gitlabpages.inria.fr/)（R） | Rocq 浮点形式化库 | 独立内核证明域；不要混称 Lean 原生认证 |
| N06 — [VCFloat](https://github.com/VeriNum/vcfloat)（R） | C 浮点/表达式的 Rocq 分析，依赖 Flocq、Interval 等 | 源码 README 区分旧 Clight 与新版使用方式；每种路径需单独集成验证 |
| N07 — [Rigorous Estimation of Floating-Point Round-off Errors with Symbolic Taylor Expansions](https://doi.org/10.1007/978-3-319-19249-9_33)，2015；[FPTaylor](https://github.com/soarlab/FPTaylor)（P/R/L） | 符号 Taylor 舍入界；仓库含 HOL Light 形式检查目录 | 默认运行输出与完成形式重放分别记录；平台/函数支持有差异 |
| N08 — [Daisy – Framework for Analysis and Optimization of Numerical Programs](https://doi.org/10.1007/978-3-319-89960-2_15)，2018；[代码](https://github.com/malyzajko/daisy)（P/R） | 舍入分析、相对误差、混合精度、概率分析等 | 多分析模式不能共用一个证据标签；概率假设与确定性保证分开 |
| N09 — [IntervalArithmetic.jl](https://github.com/JuliaIntervals/IntervalArithmetic.jl)；[IntervalRootFinding.jl](https://github.com/JuliaIntervals/IntervalRootFinding.jl)（R） | 有向舍入区间与根求解 | 库提供严格数值语义，但应用是否覆盖模型/算法截断误差需独立证明 |
| N10 — [TaylorModels.jl](https://github.com/JuliaIntervals/TaylorModels.jl)、[ReachabilityAnalysis.jl](https://github.com/JuliaReach/ReachabilityAnalysis.jl)（R） | 函数包围、可达集与动力系统分析 | 验证 ODE/事件/参数范围的候选；不同算法与配置保证不同 |
| N11 — [Arb / FLINT](https://flintlib.org/doc/arb.html)；[FLINT 代码](https://github.com/flintlib/flint)（R） | 球算术、任意精度实/复数包围 | 避免只依赖旧 Arb 站点；优先评估当前 FLINT 集成的接口 |
| N12 — [δ-Complete Decision Procedures for Satisfiability over the Reals](https://arxiv.org/abs/1204.3513)，2012；[dReal](https://github.com/dreal/dreal4)（P/R） | 有界实数非线性公式、δ 完备判定 | `unsat` 与 `δ-sat` 的含义不同；`δ-sat` 不是原公式精确可满足，严格层还需指定检查路径 |
| N13 — [Satisfiability modulo ODEs](https://doi.org/10.1109/FMCAD.2013.6679398)，Gao–Kong–Clarke，2013（P） | 将 ODE 与 SMT/可达性连接 | 候选反例与可达性搜索插件参考；不以搜索失败充当证明 |
| N14 — [KeYmaera X](https://keymaerax.org/)（R） | 微分动态逻辑，连续/离散控制与混合系统证明 | 可以作为独立证明插件；控制模型正确性与实际设备/环境仍分开 |
| N15 — [Shock with Confidence: Formal Proofs of Correctness for Hyperbolic Partial Differential Equation Solvers](https://arxiv.org/abs/2503.13877)，Gorard–Hakim，2025（P/H/R） | 论文提出 Racket 验证/代码生成链，讨论稳定性、守恒与浮点；链接到 [gkylcas](https://github.com/gkeyllorg/gkylcas) 和 [Gkeyll](https://github.com/gkeyllorg/gkeyll) | 本次看到的当前 gkylcas README 主要为计算代数和内核生成，尚未独立定位并重放论文描述的全部验证管线；按研究线索保留，暂不列入 MVP 可信依赖 |
| N16 — [cvc5](https://cvc5.github.io/)、[egg / e-graphs](https://egraphs-good.github.io/)、[egglog](https://egglog-python.readthedocs.io/latest/)（R） | 逻辑搜索、代数重写和优化候选 | 重写条件、实数/浮点差异与支路需检查；若不产出可重放证明就保留外部信任 |
| N17 — [Frama-C](https://www.frama-c.com/) / [ACSL](https://frama-c.com/html/acsl.html)（R） | C 程序规格和静态/演绎分析 | 未来关注实现级契约的工具；C 程序正确不自动证明建模适用性 |
| N18 — [FPBench / FPCore](https://fptalks.org/spec/fpcore-2.0.html)（R） | 浮点表达式和基准的交换格式 | Numerical IR 可用其子集接口；不替代物理量、边界和函数空间信息 |
| N19 — [Proof-carrying code](https://doi.org/10.1145/263699.263712)，Necula，1997（P） | 将候选程序和可独立检查的证明一起交付 | “生成端可复杂，验收端受控”的直接架构先例；物理模型前提与经验支持仍需本项目另行处理 |

## 7. PDE、Scientific ML、EFT、湍流与断裂

| ID / 来源 | 与项目的关系 | 应形成的义务 |
|---|---|---|
| D01 — [Certified machine learning: A posteriori error estimation for physics-informed neural networks](https://arxiv.org/abs/2203.17055)，Hillebrecht–Unger，2022（P） | 特定 ODE PINN 的严格误差分析 | 残差、初值与动力学稳定性/常数，不只报告 loss |
| D02 — [Certified machine learning: Rigorous a posteriori error bounds for PDE defined PINNs](https://arxiv.org/abs/2210.03426)，2022（P） | PDE PINN 的可计算后验界 | PDE 结构、边界、正则性、残差全域控制及数值积分 |
| D03 — [Solving PDEs by Variational Physics-Informed Neural Networks: an a posteriori error analysis](https://arxiv.org/abs/2205.00786)，2022（P） | VPINN 后验误差分析 | 弱形式、试验空间、离散测试和误差项对应 |
| D04 — [A posteriori certification of PDE approximations with particular application to neural networks](https://arxiv.org/abs/2502.20336)，Ernst–Rekatsinas–Urban，2025，检索到 v6 更新于 2026-08（P） | 复杂几何、残差扩展/Riesz 表示、椭圆/抛物模型 | 先以可解/适定变分问题确定范数和稳定常数，再验收任何候选解 |
| D05 — [neuraloperator](https://github.com/neuraloperator/neuraloperator)、[DeepMD-kit](https://github.com/deepmodeling/deepmd-kit)（R） | 代理解、神经算子和学习势的真实代码生态 | 权重/训练数据版本、适用域、分布变化、误差/物理约束分别检查 |
| D06 — [Quantifying truncation errors in effective field theory](https://arxiv.org/abs/1506.01343)，Furnstahl–Klco–Phillips–Wesolowski，2015；[DOI](https://doi.org/10.1103/PhysRevC.92.024005)（P） | 用先验与阶次信息给截断误差概率解释 | 明确系数先验、自然性假设、展开参数和可信区间语义；不是自动严格余项上界 |
| D07 — [A recipe for EFT uncertainty quantification in nuclear physics](https://doi.org/10.1088/0954-3899/42/3/034028)，2015；[Bayesian truncation errors in chiral EFT](https://doi.org/10.1103/PhysRevC.96.024003)，2017（P） | EFT 误差预算和贝叶斯截断 | 概率上下文与相关性不能在组合中丢失 |
| D08 — [FeynRules](https://feynrules.irmp.ucl.ac.be/)、[SMEFTsim](https://smeftsim.github.io/)、[xAct](https://www.xact.es/)（R） | 拉格朗日量/模型输出、EFT 实现、张量代数 | 候选模型与推导适配器；工具执行成功不等于 matching 或截断误差已验证 |
| D09 — [The background method: theory and computations](https://doi.org/10.1098/rsta.2021.0038)，Fantuzzi–Arslan–Wynn，2022（P） | 湍流等系统宏观量的解析/计算上界 | admissibility、边界项、谱约束、长期平均前提与优化证书 |
| D10 — [SumOfSquares.jl](https://github.com/jump-dev/SumOfSquares.jl)、[SOSTOOLS](https://github.com/oxfordcontrol/SOSTOOLS)、[SCS](https://www.cvxgrp.org/scs/)（R） | 多项式非负与 SDP 候选求解 | 有限精度 PSD 检查、系数重构、域约束；无限维截断尾部要另证 |
| D11 — [Revisiting brittle fracture as an energy minimization problem](https://doi.org/10.1016/S0022-5096(98)00034-9)，Francfort–Marigo，1998（P） | 变分断裂的经典基础 | 解概念、载荷历史、不可逆、全局/局部稳定及失效条件 |
| D12 — [Numerical experiments in revisited brittle fracture](https://doi.org/10.1016/S0022-5096(99)00028-9)，Bourdin–Francfort–Marigo，2000；[The Variational Approach to Fracture](https://doi.org/10.1007/s10659-007-9107-3)，2008（P） | 断裂变分近似与数值模型 | 相场长度、网格、正则化和路径依赖；不能只检查求解残差 |
| D13 — [Verification and Validation in Scientific Computing](https://doi.org/10.1017/CBO9780511760396)，Oberkampf–Roy，2010（P） | code/solution verification、validation、UQ 的系统框架 | 数学/程序/数值验证与现实有效性分层，是证据设计基础 |
| D14 — [Bayesian Calibration of Computer Models](https://doi.org/10.1111/1467-9868.00294)，Kennedy–O'Hagan，2001（P） | 参数校准与模型差异 | 识别性、模型差异和数据分割；拟合参数并不消除模型缺陷 |
| D15 — [Dakota](https://dakota.sandia.gov/)、[OpenTURNS](https://openturns.github.io/www/)（R） | 不确定性传播、敏感度与统计计算 | 复用 UQ 执行能力；经验/概率/确定性误差各自保存语义 |

## 8. 物理语义、自然语言和模型交换

| ID / 来源 | 已有能力 | 采用/避让建议 |
|---|---|---|
| S01 — [EMMO](https://github.com/emmo-repo/EMMO)；[官方本体 IRI](https://w3id.org/emmo)（R/L） | Elementary Multiperspective Material Ontology；物理、认识与测量/材料语义；分层模块 | 用可选映射 Package 对接。其上层存在实质本体承诺，不宜直接强制所有领域采用 |
| S02 — [Elementary Multiperspective Material Ontology: Leveraging Perspectives via a Showcase of EMMO-Based Domain and Application Ontologies](https://doi.org/10.5220/0012910200003838)，Del Nostro 等，2024（P） | EMMO 的多视角与领域应用 | 本体和 Horizon 有联系，但本体分类本身不带近似证书 |
| S03 — [QUDT](https://qudt.org/)、[Pint](https://github.com/hgrecco/pint)（R） | 量种、单位、量纲词表与单位运算 | 优先映射 ID/交换单位；不将单位转换库冒充物理推导证明器 |
| S04 — [OWL 2](https://www.w3.org/TR/owl2-overview/)、[SHACL](https://www.w3.org/TR/shacl/)（R） | 本体推理、开放世界语义与图约束 | 不能把没有陈述当否定；schema 校验与实际动力学语义分层 |
| S05 — [MIRA](https://github.com/gyorilab/mira)（R/C/L） | 概念关联元模型模板、上下文/单位、模型变体、知识图谱与多格式生成 | 是 Scenario/Model IR 的直接工程参考；现有模板侧重具体过程/动力系统，不能假定已经有全部物理实体语言 |
| S06 — [ASKEM Model Representations](https://github.com/DARPA-ASKEM/Model-Representations)（R/C） | 基础 schema、Petri 网等模型表示与语义扩展 | 借鉴 header/semantics/framework 组织；该仓库于 2025-04-07 归档，不作为持续维护核心依赖 |
| S07 — [SKEMA](https://github.com/ml4ai/skema)；[DARPA 镜像](https://github.com/DARPA-ASKEM/skema)（R） | 科学文本/方程/源码抽取与对齐、GroMEt、模型组装 | 解析器是候选产生端；DARPA 镜像已于 2025-01-08 归档，应检查 ml4ai 主线 |
| S08 — [AutoMATES](https://github.com/ml4ai/automates)（R） | 从文本、方程和软件组装模型 | 自然语言到 IR 的相邻研究线；不自动给应用场景/近似有效性证明 |
| S09 — [CellML](https://www.cellml.org/)；[论文](https://doi.org/10.1016/j.pbiomolbio.2004.01.004)，2004（P/R） | 数学模型组件、变量、单位和连接 | 说明物理/生物模型交换已有成熟先例，应研究导入路径 |
| S10 — [SBML](https://sbml.org/)、[SED-ML](https://sed-ml.org/)（R） | 生化模型语义、模拟实验规格 | Model / Numerical / experiment 的分层值得借鉴；不以 XML/JSON 格式统一代替语义对应 |
| S11 — [The World Avatar](https://github.com/cambridge-cares/TheWorldAvatar)（R） | 知识图谱数字孪生、跨领域语义和计算代理 | 更接近知识与执行集成，作为本体/数据连接参考；非通用误差证书系统 |
| S12 — [SysML v2](https://sysml.org/sysml-v2/)、[SACM](https://www.omg.org/spec/SACM/)（R） | 系统视图、需求/结构建模，以及 assurance case 元模型 | 参考“主张—论证—证据”组织；有论证图并不等于内核检查的数学证明 |

**已查看的实际 schema / 源码入口：**

- MIRA 的 [templates.py](https://github.com/gyorilab/mira/blob/main/mira/metamodel/templates.py) 和 [template_model.py](https://github.com/gyorilab/mira/blob/main/mira/metamodel/template_model.py)：Concept 的 identifiers/context/units、TemplateModel 的参数、初值、观测与来源结构。
- ASKEM 的 [base_schema.json](https://github.com/DARPA-ASKEM/Model-Representations/blob/main/base_schema.json) 和 [Petri net schema](https://github.com/DARPA-ASKEM/Model-Representations/blob/main/petrinet/petrinet_schema.json)：可扩展框架 schema 的工程先例。
- DiagrammaticEquations 的 [模块入口](https://github.com/AlgebraicJulia/DiagrammaticEquations.jl/blob/main/src/DiagrammaticEquations.jl)：组合、类型检查、重写与序列化接口。
- UFL 的 [expr.py](https://github.com/FEniCS/ufl/blob/main/ufl/core/expr.py)：不可变可哈希表达式、shape 与索引约束。
- PhysProver 的 [LeanChecker.py](https://github.com/hanningzhang/PhysProver/blob/main/EvaluationKit/LeanChecker.py)：候选证明调用与评估的接口参考，不直接复用为本系统的可信验收核心。

## 9. 计算、溯源与可共享工件

| ID / 来源 | 与设计的对应 | 边界 |
|---|---|---|
| P01 — [AiiDA: Automated Interactive Infrastructure and Database for Computational Science](https://arxiv.org/abs/1504.01163)，2015；[AiiDA 1.0](https://arxiv.org/abs/2003.12476)，2020；[代码](https://github.com/aiidateam/aiida-core)（P/R/L） | 计算/数据溯源 DAG、工作流与执行插件 | 高度优先复用；运行溯源不等于输入模型适用、离散误差或输出命题正确 |
| P02 — [NOMAD](https://nomad-lab.eu/)、[Metainfo](https://docs.nomad-lab.eu/reference/metainfo.html)（R） | 计算材料数据、结构化 schema 与跨代码数据语义 | 材料 Package 的数据入口；需要明确泛函、赝势、观测和后处理定义 |
| P03 — [W3C PROV](https://www.w3.org/TR/prov-overview/)（R） | Entity / Activity / Agent 与来源关系 | 作为互操作导出；扩展 supports/refutes/assumes 等命题关系 |
| P04 — [RO-Crate 1.2](https://www.researchobject.org/ro-crate/specification/1.2/)（R） | 打包研究数据、软件、上下文与元数据 | 便于导出可分享结果；不是运行时数学认证器 |
| P05 — [Common Workflow Language](https://cwltool.readthedocs.io/en/latest/)（R） | 可移植流程与工具执行规格 | 作为外部流程接口；第一版不重新实现调度系统 |
| P06 — [FEniCSx](https://docs.fenicsproject.org/dolfinx/main/python/) / [UFL](https://docs.fenicsproject.org/ufl/main/)；[UFL 论文](https://doi.org/10.1145/2566630)，2014（P/R/C） | 弱形式、表达式、FEM 编译与执行 | PDE MVP 的首选适配候选；需要独立校验方程/BC 对应及解重构 |
| P07 — [MFEM](https://mfem.org/)、[Firedrake](https://www.firedrakeproject.org/)、[dolfin-adjoint](http://www.dolfin-adjoint.org/en/latest/)（R） | FEM、PDE 与伴随/自动微分 | 后续可替换后端；自动微分正确性不自动等于目标量误差已认证 |
| P08 — [OpenFOAM Foundation](https://openfoam.org/)、[OpenCFD 文档](https://www.openfoam.com/documentation/)（R） | CFD 计算与离散化代码 | 明确分支、版本、字典、场/网格和边界；不能只记录 `OpenFOAM` 名称 |
| P09 — [OpenMX](https://www.openmx-square.org/)、[VASP 授权入口](https://vasp.at/sign_in/registration_form/)、[aiida-vasp](https://github.com/aiida-vasp/aiida-vasp)（R） | 材料计算及现成工作流接入 | 第一阶段不做；VASP 二进制/授权由用户提供，OpenMX 不假定有已核实的 AiiDA 插件 |
| P10 — [SymPy](https://github.com/sympy/sympy)、[OpenMDAO](https://openmdao.org/newdocs/versions/latest/)、[PETSc](https://petsc.org/release/)（R） | 符号生成、多学科分析与大规模求解 | 作为明确功能的插件；数值容差与物理精度分开 |
| P11 — [Drake](https://drake.mit.edu/)、[SpECTRE](https://spectre-code.org/)（R） | 机器人模型/优化验证、天体物理多尺度多物理计算 | 说明后端范围可扩展，但不承诺第一版适配 |
| P12 — [HDF5](https://www.hdfgroup.org/solutions/hdf5/)（R） | 大型数组与工件存储 | 数组字节、单位、几何、索引约定和生成上下文一起绑定 |

## 10. 项目能力对照

“部分”表示在本项目某个领域或某一层有能力，并不表示能够覆盖 PhysHorizon 的通用需求。

| 系统 | 场景/语义 | 方程与组合 | 跨模型近似 | 严格数学/数值证据 | 计算溯源 | 主要可复用部分 |
|---|---|---|---|---|---|---|
| Physlib / Mathlib | 模型内定义 | 有，偏形式化表示 | 可形式化，但非自动框架 | 内核检查定理 | 构建依赖 | 定义、定理与证明 |
| FormalScience | 人工/LLM 语义审核与漂移分析 | 教材推导→Lean | 未见通用近似契约演算 | Lean 有效性与语义评分分列 | 更新版证明片段审计 | 候选形式化、数据与对齐评估 |
| SciLean | 计算规格 | 有 | 部分计算变换 | 按具体实现核对 | 非核心 | AD、规格到算法 |
| Catlab / Decapodes | 类型化方程 | 核心能力 | 需额外契约 | Catlab 不产形式证明 | 非核心 | 组合模型、DEC |
| Modelica / ModelingToolkit | 组件与方程语义 | 核心能力 | 部分变换 | 不默认认证所有转换 | 部分 | 组件、结构分析、执行 |
| MIRA / ASKEM / SKEMA | 本体、模板、抽取 | 部分领域强 | 变体/结构关系 | 非通用形式证书 | 来源/元数据 | 候选 IR 与交换 |
| Hets / MMT | 理论/逻辑语义 | 理论模块与翻译 | 逻辑层映射 | 原生/外部证明管理 | 证明依赖 | 异构语义桥接 |
| Isabelle ODE | ODE 数学模型 | 该领域 | 数值包围 | 核心能力 | 证明/计算工件 | 严格 ODE 案例 |
| Gappa / FPTaylor / VCFloat | 算术规格 | 算术表达式 | 舍入/算术误差 | 指定路径下严格证据 | 有限 | 数值表达式认证 |
| pyMOR / 后验 PDE 工具 | 参数化模型 | 有 | 核心能力之一 | 条件与实现相关 | 部分 | 稳定性与目标误差 |
| AiiDA / NOMAD | 计算/材料语义 | 外部模型 | 非核心 | 不默认提供模型证明 | 核心能力 | 运行、数据与 schema |
| PROV / RO-Crate / SACM | 来源/证据结构 | 非计算核心 | 需扩展 | 不自证内容真实性 | 核心结构 | 工件、论证与导出 |
| PhysHorizon 0.5.0 | 未知/来源 IR；通用语义尚缺 | 固定 Package 与受限方言 | 标量/重力/概率证书 | 实际 Lean 与精确包围；通用残差链尚缺 | 固定版本命题/证据 DAG | 已有窄闭环，目标连接上述能力 |

## 11. 优先集成清单

| 优先级 | 决策 | 依据 |
|---|---|---|
| 必做 | Lean + Mathlib 的小型契约库；自己的受限交换 AST | 核心价值是可重放的命题与组合；先控制桥接复杂度 |
| 必做 | Unknown / 条件 / 来源 / Claim / Obligation / Evidence 分离 | 防止 LLM 和适配器静默引入假设 |
| 必做 | 自由落体两个 Model Views 与独立事件契约 | 可手工审阅、有多视图、有近似、有事件，不需大型求解器 |
| 第二步 | 一个区间/数值认证后端和一个普通求解后端 | 候选求解与严格验收可分离 |
| 第二步 | FEniCSx + 一维椭圆 PDE + 神经候选 | 检验同一连续契约能否独立于后端 |
| 试验 | Physlib Units 桥接、Decapodes 导入、MIRA 概念映射 | 先做兼容性 spike，再锁版本；不能只凭 README 决定生产依赖 |
| 按需求 | AiiDA、NOMAD、PROV/RO-Crate 导出 | 保留复用路径；首期本地工件和 SQLite 已足够 |
| 延后 | 通用范畴框架、完整 RG/GR→Newton、通用 CFD/DFT 认证 | 语义、数值与物理误差缺口太大，先用窄闭环检验接口 |

## 12. 需要明确保留的研究空缺

本次未发现一个已核实能够同时提供开放世界 Scenario、多 Horizon、跨理论观测对齐、误差证书组合、外部求解器语义验收和经验适用性证据的通用系统；这只是本次检索观察，不是优先权或新颖性证明。

仍需专题深化：GR 与牛顿极限的可观测时间/坐标对齐、RG/matching 的形式化证据、历史依赖模型、概率契约的依赖逻辑、模型误差与测量不确定性的可识别性、断裂失稳/解分支的证书、无限维 SOS 的可靠后处理、神经算子在参数域上的全局认证。对于这些问题，架构必须能表示“未建立”，不要求第一版已经自动解决。

## 13. 来源质量与失效链接记录

- `flowstar.org` 在检索时返回与原学术项目无关的博彩内容；不采用这个地址作为官方来源。搜索到一个知名工具名称不代表当前域名仍可信。
- 若干 guessed 仓库和 AFP 分拆条目返回 404，已改用核实过的项目根/条目；保留失败日志以免下次重复猜测。
- `arxiv:1206.4785` 实际为正交多项式论文，与本任务中的 dReal 无关，已排除；dReal 使用核实后的 `1204.3513` 和官方仓库。
- OntoCAPE、部分 Coquelicot 页面、某些求解器网站获取失败或转到登录页；不将 HTTP 200 登录页视为文档已查。它们是补查线索，不支撑本文能力判断。
- 旧站点显示的版本号、论坛发布日期和 README 示例版本都不等于本项目建议版本。真正实现时需固定 commit、构建、检查许可证并跑适配器符合性用例。

本次产物是架构和可追溯研究起点；其数值样例与来源抓取已经本地检查，外部定理、软件和研究结果尚未在本机独立复现。
