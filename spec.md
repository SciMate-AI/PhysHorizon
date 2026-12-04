# PhysHorizon 接口规格

版本：0.24 / 2026-12-04。本文记录实际接口；架构与后续计划见 [architecture.md](architecture.md)。当前公开版本为 `physhorizon==0.24.0`，源码标签为 `v0.24.0`。运行要求 Python ≥3.9，无第三方 Python 运行依赖；形式化后端使用锁定的 Lean 4.36.0/Mathlib。交换 envelope 及原方言保持 0.1；70 个扩展力学目录现有 679 项，另有五类精确教材模型和有限粒子—矩联络方言。全系统805个全称模板，其中力学741项；20插件／20 Lean checker、98声明模块、1280项可发现资源。本批电动力学新增5个目录／28个完整命题，见第4.26节；此前力学与分析扩展见第4.24–4.25节，公共模型与组合入口见第4.22–4.23节。旧例子的容差仅属于其请求，不属于系统或物理定理。

## 1. 范围与维护约定

当前开发优先级以 [architecture第18.3节](architecture.md#183-核心职责领域扩展与停止条件) 为准：
核心团队优先通用语义、各理论基础时空／对象／模型／定律、Horizon联络与证据组合，以及可扩展接口。
教材择取可复用基础，专项深定理为可选理论包；一般KAM、任意初态完整刚体／圆锥全局重构和
一般带边界弱弹性当前不排期，也不作为核心完成条件。下文未支持接口与未证数学边界是能力说明，
不是自动承诺的待办清单。模型定义不要求所有初态的闭式求解；具体请求使用的保证仍须满足其完整证明义务。
上述范围调整未改变当时接口；本轮电动力学新增接口见第4.26节。

当前实现：不可变 IR、固定版本依赖 DAG、SI 七维标量类型；多类型关系场景的语法/指称/类型判定与保语义实体解释；模型实现/行为、构造和精确/非精确关系元定理；统一证书演算与可靠性、标量多项式运行时、有限步动力学及概率传播；实仿射空间坐标图与有限维张量；参考解/残差 Poisson、P1 网格和真实训练 ReLU 的全域认证；一般强制弱形式定理；Newton、参考系／刚体与质心联络、自然 L/H、多维含时 Lagrangian／有限与无穷小 Noether、真实非线性坐标与动能度量、非完整速度约束／d’Alembert、一般作用量驻值充分及必要方向、非线性完整约束、耦合振子及正定质量／任意对称刚度的完整谱模态、SO(3) 主轴／Euler 刚体动力学、正则动力学对应、Kepler／HJ／Poisson Jacobi、连续介质及非线性证书；无容差保证、显式验收和重放。方言及实际边界见第 4 节。

后续接口：自然语言候选 IR 输入适配、量词/高阶张量/一般光滑流形/一般 ODE 方言、连续概率输入、高维网格/具体 Sobolev 弱解/CFD/DFT、多层或其它激活网络、持久化索引。自然语言适配器只提交保留来源/未知值的候选形式化对象，由同一确定性检查入口验收；本项目当前不开发 Agent、规划器或自主工具循环。Lean 中模型状态/观测与度量空间参数化，不表示 JSON 已支持全部这些对象。力学覆盖对象、定律和推导主线；一般KAM、带边界的Sobolev弹性边值理论及每条教材命题的完整收录未完成；Korn现有全空间光滑与梯度L²闭包定理，具体范围见 [力学范围](docs/textbooks/textbook-mechanics.md)。教材仅作参考，书名、页码、目录或整书 OCR 均不是形式化验收条件。

领域对象现已提供独立 `Frame/PointParticle/RigidBody/Entity/System/Interaction` 及惯性／非惯性／自由粒子性质、同一 Scenario 实体到刚体／质点的实际构造与质心联络。通用关系解释仍保持 sort，跨表示使用专用构造证明；旧 Newton 适配器不自动迁移。JSON 当前限三维有限正质量、恒加速度候选与静态／轴向旋转实例；通用对象／定理参数化范围更广。准确字段、未知清单行为及可选教材参考记录见第 4.17–4.18 节。

每轮工作结束，根据实际变更同步本文件和架构进度：接口签名、字段、判定语义、实现状态和验证结果。没有接口变化时可只记录进度。破坏性交换格式变更增加 `schema_version` 或方言版本；实现修复增加包版本，检查器源码 digest 也会触发重放失效。此阶段属于预稳定接口。

## 2. 交换格式与内容绑定

结构 schema：[bundle.schema.json](schemas/bundle.schema.json)。Python 严格解析器同时检查 schema 对应的结构规则、重复 JSON 键、数值表示、哈希和语义；不依赖第三方 JSON Schema 解释器。

```text
Bundle {
  schema_version: "0.1",
  artifacts: Artifact[],
  request_ref: ArtifactRef
}

Artifact {
  schema_version: "0.1",
  id: nonempty string,
  kind: nonempty string,
  dialect: nonempty string,
  input_refs: ArtifactRef[],
  payload: object,
  digest: "sha256:" + lowercase_hex_64,
  metadata?: object
}

ArtifactRef { id: string, digest: string }
```

规范 JSON：UTF-8、键排序、紧凑分隔符，禁止 float、NaN/Infinity 和重复键；物理数值用精确字符串，如 `"9.80665"`、`"1/3"`。整数用于版本之外的计数等结构值。该 profile 使用 Python JSON 编码规则，不宣称兼容 JCS。`1.0` 即使数学上为整数也被运行时拒绝。

artifact digest 由 `schema_version/id/kind/dialect/input_refs/payload` 计算，`input_refs` 按 ID/digest 排序；`metadata` 不参与。改变参数、方程、定律、来源语义或请求会生成新 digest。测量日期等影响命题的内容必须放入 payload，不能藏在审计 metadata。数组顺序属于内容，除已规定排序的集合字段之外不自动归一化。

payload 内 `*_ref`、`*_refs` 为保留字段，值分别为本地 artifact ID、ID 数组，必须在 envelope 的 `input_refs` 中固定 digest。实体、断言等局部 ID 不属于 artifact 引用，由领域验证器检查。外部 URL 使用 `uri/url`，包内算子名使用 `*_id`，不误当本地引用。

Bundle 禁止重复 artifact ID、悬空引用、版本错配、自循环及依赖环；模型关系可通过独立 link 对象连接视图，不会把模型网络强制变成树。`request_ref` 必须指向 `evaluation_request`。与当前请求无关的 artifact 仍须满足 envelope 结构，但只对请求依赖闭包执行领域检查。

```python
Artifact.create(artifact_id, kind, dialect, payload, input_refs=(), metadata=None)
Artifact.from_dict(value) -> Artifact
artifact.ref -> ArtifactRef
artifact.payload -> dict             # 返回独立副本
artifact.to_dict() -> dict

Bundle(artifacts: tuple, request_ref: ArtifactRef)
Bundle.load(path) -> Bundle
Bundle.from_dict(value) -> Bundle
bundle.resolve(ref) -> Artifact
bundle.get(artifact_id, kind=None) -> Artifact
bundle.closure(artifact_id) -> tuple[str, ...]  # 确定性拓扑顺序
bundle.semantic_digest -> str
```

## 3. 数量与最小表达式

`QuantityValue.from_dict(value)` 接收以下 tagged union，禁止静默补值：

```json
{"kind": "Unknown"}
```

```json
{"kind": "Exact", "value": "9.80665", "unit": "m/s^2", "epistemic_role": "model_specification"}
```

```json
{"kind": "Interval", "lower": "99", "upper": "101", "unit": "m", "semantics": "validated_enclosure", "epistemic_role": "measured"}
```

Interval 还支持 `reported_range`，两种语义不互换；统计分布、置信/后验区间、符号量是后续方言。`require_exact(name, expected_unit)` 返回 `Fraction`；Unknown 或当前仅支持精确参数的计算遇到区间时返回 `missing_parameter`，不以区间中点求解。

`unit_dimension(unit)` 返回七元 Fraction tuple，顺序为长度、时间、质量、电流、温度、物质的量、发光强度。支持 `m,s,kg,A,K,mol,cd`，派生单位 `N,J,W,Pa,Hz,C,V,T`、`1` 及 `* / ^整数` 表达式（指数绝对值≤64，运算从左到右），如 `kg*m^2/s^2`、`J/kg`。`dimension_unit(dimension)` 输出等价的基本单位乘积。暂不做隐式尺度/仿射单位换算；契约仍须明确同一单位。该 Python tuple 从三元变为七元，旧 JSON 工件的单位字符串无需迁移。标量变量声明字段为 `unit/quantity_kind/frame/value_space`，本方言 `value_space=linear`。

ODE AST 为 `{"var": "z"}`、`{"rational": "2"}` 或 `{"op": "...", "args": [...]}`。类型检查器支持 `add/mul/div/pow/neg/d_dt/eq`，检查变量绑定、量纲、参考系和加法量种。幂指数限精确有理数；当前自由落体模板只使用平方。一般乘法的量种规则与一般流形不由本标量检查器覆盖；坐标点/张量使用第 4.11 节独立方言。

Theory Package 里的界表达式还声明 `sub/sqrt`；本期由自由落体插件的已固定算法求值，不提供任意 AST 求值器。插件会核对 Package、方程、IC、参数绑定和事件定义，不能改变表达式后沿用旧算法。

## 4. 可执行物理方言与联络链

### 4.1 自由落体

完整工件：[bundle.json](examples/free_fall/bundle.json)，可由 [build_bundle.py](examples/free_fall/build_bundle.py) 重建。归档设计草案 `design_fixture.json` 保留用于来源与对照，运行时读取带内容哈希的 bundle。

| kind | payload 的核心字段 |
|---|---|
| `source` | 原文、来源类型或建模选择说明 |
| `scenario` | `source_refs, entities, assertions, parameter_slots` |
| `model_context` | `scenario_ref, source_refs, assumptions, parameters, frame, coordinate` |
| `theory_package` | `package_id, version, compatible_ir_versions, law_templates, theorem_templates, bound_expressions, assumptions, semantics_id` |
| `domain` | `context_ref, altitude, time_window, parameter_predicates` |
| `horizon` | `context_ref, domain_ref, package_ref, law_id, retained_state` |
| `model_view` | `scenario_ref, context_ref, package_ref, horizon_ref, law_id, interpretation, variables, mathematical_problem` |
| `claim` | `theorem_id, checker_id, statement_id, package_ref, context_ref, domain_ref, source_view_ref, target_view_ref, premise_refs, binding` |
| `horizon_link` | `plugin_id, package_ref, context_ref, domain_ref, source_view_ref, target_view_ref, claim_refs, observable_alignment` |
| `acceptance_spec` | 见下一节 |
| `evaluation_request` | `plugin_id, context_ref, source_view_ref, target_view_ref, link_ref, acceptance_ref, observables` |

该方言定义真空、固定球对称源、径向测试粒子、静止释放；`H/R/g0` 为正，`mu=g0*R²` 由模型参数绑定显式声明。`z` 是球面以上向外的高度，参考系为 `radial_inertial`。未知原始场景参数保留；这些条件属于独立建模上下文。

源视图采用平方反比重力，目标视图采用常重力。interpretation 显式将场景实体映射为 `particle_entity_id/source_entity_id`，两个实体必须存在且不同，两视图映射必须一致。请求可选 `acceleration`（`0≤z≤H` 全区域内重力场差）、`position`（同一 `T0` 时刻径向位置差）和 `impact_time`（首次球面交点时间差）的非空无重复子集。改变 IC、域、参考系、定律或观测对齐需要新的受支持方言/插件，现有插件会拒绝。

旧自由落体方言现仅接受已安装的 `subject_to_earth_gravity(subject,source_entity)` 和 `described_as_point_particle(subject)`，未注册谓词抛 `undeclared_predicate`，参数字段错配抛 `predicate_arity`。原重力检查器仍使用固定 RHS/轨迹桥接；新的多类型场景与通用模型语义、保语义构造见第 4.8 节，不将原 bundle 自动升级为新方言。`check=pass` 始终只表示结构/方言通过，实际定理由 Lean 检查。

Theory Package 声明四项定理/义务。联络插件按观测结构生成本次计划 `obligation_plan`：加速度只需场界定理，位置还需共同域与位置比较，落地时间进一步需要事件比较。模型网络完整保留，未请求的义务不阻止已选问题验收。

实际实现见 [比较定理库](lean/PhysHorizon/FreeFall.lean) 与 [轨迹/首次落地定理库](lean/PhysHorizon/Trajectory.lean)：

| 声明/义务 | 已实现语义与执行状态 |
|---|---|
| `AccelerationBound / acceleration_bound` | 对任意正 H/R/g、所有 `0≤z≤H`，证明 `0≤g−g(z)≤Δg`；已内核检查并可实例化 |
| `PositionComparison / position_comparison` | 对满足 `RadialSolutionOn` 的轨迹，证明所有合法终点的 `0≤z(T)−(H−gT²/2)≤ΔgT²/2`；条件定理已内核检查 |
| `EventComparison / event_comparison` | 对满足 `RadialSolutionOn` 且 `z(T)=0` 的交点，证明 `0≤T−T0≤T0H/R`；条件定理已内核检查 |
| `CommonPreimpactDomain / common_preimpact_domain` | 任意正 H/R/g 下，径向轨迹与正首次落地时间存在、落地前为正/在域内、交点速度为负、`T0≤T`；解在重叠域内唯一、落地时间唯一；常重力轨迹与首次落地亦存在且解唯一 |
| `CertifiedPositionBound / certified_position_bound` | 同时包含共同域证书和实际存在的径向轨迹，证明在 `T0` 的位置差非负且不超过 `Δg(2H/g)/2`，与数值插件求值表达式相同 |
| `CertifiedFirstCrossingBound / certified_first_crossing_bound` | 同时包含共同域证书和实际首次落地见证，包含落地前正高度、负交点速度以及 `0≤T−T0≤T0H/R` |

[加速度场界请求](examples/free_fall/acceleration.bundle.json) 和 [原位置/落地时间请求](examples/free_fall/bundle.json) 现均可按完整 profile 返回 overall pass。运行时分别对四项 claim 实例化 `AccelerationBound / CommonPreimpactDomain / CertifiedPositionBound / CertifiedFirstCrossingBound`；后两项的正式证书包含存在性，不能仅用条件比较定理替代。

构造使用有界、全局 Lipschitz 的辅助场和 Mathlib Picard–Lindelöf 定理。在所需有限时段证明速度截断不生效，再以中值/介值定理证明单调下降和地表交点；限制到首交点前后得到原始反平方方程的 `RadialSolutionOn`。场截断在该域内等于原场，辅助系统不改变输入模型。结论对任意正参数成立，不额外要求 `H/R` 很小；能否满足误差容差仍由数值验收独立判定。

### 4.2 常重力参数联络

方言 `physhorizon.uniform_gravity/0.1`，插件 `newtonian.uniform.parameter_change`，定理检查器 `lean4.uniform_parameter_change`。实现见 [uniform_gravity.py](src/physhorizon/uniform_gravity.py) 和 [Composition.lean](lean/PhysHorizon/Composition.lean)。它通过 `reference_request_ref` 固定一项自由落体请求，从其常重力目标视图继承场景、上下文、实体解释、参考系、初始数据、变量和事件语义；只显式改变重力参数。

| kind | payload 的字段 |
|---|---|
| 参数 `model_view` | `base_view_ref, scenario_ref, context_ref, law_id, variables, mathematical_problem, gravity` |
| `claim` | `reference_request_ref, context_ref, domain_ref, source_view_ref, target_view_ref, theorem_id, checker_id, statement_id, package_ref, premise_refs` |
| `horizon_link` | `reference_request_ref, context_ref, domain_ref, source_view_ref, target_view_ref, plugin_id, package_ref, claim_ref, observable_alignment` |
| `evaluation_request` | `reference_request_ref, context_ref, domain_ref, source_view_ref, target_view_ref, plugin_id, link_ref, acceptance_ref, observables` |

`base_view_ref` 必须指向参考请求的常重力目标；参数视图的定律/方程/IC/事件声明须与基准模板一致，重力通过 `gravity: QuantityValue` 绑定。源视图可以是基准常重力视图，也可以是同一基准下的参数视图；源和目标须为不同工件，参数相同允许。`package_payload()` 返回该插件接受的精确 Theory Package；声明参数顺序、参考时刻和两项误差表达式。Claim 固定 `theorem_id=uniform_parameter_comparison`、`premise_refs=[]`，语义输入中含有参考请求不意味着自动依赖其全部定理。

令参考重力为 `g`、源为 `a`、目标为 `b`；当前要求 `H>0`、`0<b≤a≤g`，并使用相同上下文和固定版本域：

```text
T0 = sqrt(2H/g)
position:    |z_a(T0) - z_b(T0)| = (a-b)H/g
impact_time: |T_a - T_b| = sqrt(2H/b) - sqrt(2H/a)
```

`observables` 是 `position/impact_time` 的非空无重复子集。位置始终在共同参考时刻 `T0` 比较，不能将每一步各自的落地时刻当作同一个位置观测。Lean 同时证明两常重力轨迹、首次落地和参考时刻覆盖。位置界用 Fraction 精确计算；时间差由平方根包围得到保守有理上界，`a=b` 时增量严格为零。Unknown/当前无法精确实例化的区间参数保留为 pending；不会取中点或补零。

### 4.3 有序多步联络

方言 `physhorizon.link_chain/0.1`，插件 `horizon.scalar_triangle_chain`，组合检查器 `lean4.scalar_chain`。实现见 [composition.py](src/physhorizon/composition.py) 与 [lean_composition.py](src/physhorizon/lean_composition.py)。输入仅声明固定版本的步骤请求；每次执行重新调用已注册插件，不接收输入 JSON 自带的通过证书。

```text
horizon_link_chain.payload {
  plugin_id: "horizon.scalar_triangle_chain",
  context_ref, domain_ref, source_view_ref, target_view_ref,
  step_request_refs: [ordered leaf evaluation_request IDs, ...],
  rule: "scalar_triangle",
  checker_id: "lean4.scalar_chain"
}

evaluation_request.payload {
  plugin_id: "horizon.scalar_triangle_chain",
  context_ref, domain_ref, source_view_ref, target_view_ref,
  chain_ref, acceptance_ref, observables
}
```

链至少两步，步骤 ID 不重复；嵌套链暂须展开为叶请求。全部步骤使用相同固定版本 context/domain、相同观测集合及对应单位。前一步 target 必须等于后一步 source 的工件和 digest，首尾也须与链请求一致。最终契约再检查 metric、guarantee_kind、comparison_semantics 和不重复的误差贡献 ID。结构检查 `check` 会调用已注册步骤插件的领域验证。

契约代数支持任意有限兼容标量路径；当前实际 Lean 组合后端支持“反平方重力→常重力→一个或多个有序常重力参数变化”，观测为位置/首次落地时间，所有参数步骤共享第一步的精确参考请求。其它路线须有对应组合后端，当前返回 unsupported。Lean 逐步建立具体轨迹/事件的 `BoundedPath`，用 `BoundedPath.bound` 检查最终有理数总界；命题包含实际端点见证、径向存在唯一性和有效域，未将各边不等式当作未证明假设。

步骤自己的容差与总请求容差独立：某步预算 inconclusive 不会抹掉它已证明的界，仍可用于总预算。最终正式组合要求每步结构、定律、推导、联络及数值包围均 pass；缺参数、缺 checker 或不支持的步骤保留对应状态及其它已完成步骤。缺组合 checker 时叶证明和条件数值预算仍可 pass，`horizon_link/error_budget` 保留 pending。

样例 [chain.bundle.json](examples/free_fall/chain.bundle.json) 有 26 个工件，由 [build_chain.py](examples/free_fall/build_chain.py) 生成：反平方重力→`g=9.80665`→`g=9.8066 m/s²`。在 `H=100 m, R=6371000 m` 下，总位置界约 `3.649009 mm`、落地时间界约 `82.396470 μs`，满足 `10 mm/100 μs` 容差；完整 profile 全项及整体 pass。构建函数 `build_chain(gravities=("9.80663", "9.8066"))` 可产生三步请求。

### 4.4 通用多项式、域限制与敏感度

方言 `physhorizon.scalar_polynomial/0.1`；插件 `scalar.polynomial_pipeline`，检查器 `lean4.scalar_polynomial`。样例 [bundle.json](examples/scalar_pipeline/bundle.json) 无容差，比较两速度多项式，经 `q(v)=v²/2` 得到 `J/kg` 误差保证。

| kind | payload 字段 |
|---|---|
| `scenario` | `source_refs, description, parameter_slots`；原始未知保持原样 |
| `model_context` | `scenario_ref, source_refs, assumptions, coordinate, input_unit, output_unit` |
| `model_view` | `context_ref, law_id="polynomial_map", coefficients, coefficient_units` |
| `domain` | `context_ref, coordinate, unit, interval={lower,upper}` |
| `observable` | `context_ref, input_unit, output_unit, coefficients, coefficient_units` |
| `horizon_link` | `plugin_id, context_ref, source_view_ref, target_view_ref, package_ref, proof_domain_ref, domain_ref, observable_ref, claim_ref` |

请求沿用第 4.1 节的 request 字段，`observables=["value"]`；Claim 绑定 link 除 plugin_id/claim_ref 外的全部语义，另含 `theorem_id=polynomial_pipeline, checker_id, statement_id, premise_refs=[]`。`package_payload()` 固定实现规则与版本。

系数按常数项在前，以精确字符串表示；模型次数≤8，观测次数≤2。每个系数声明单位：第 i 项量纲须为输出量纲减 i 倍输入量纲。证明域和请求域均为非空闭区间，允许单点；请求域须包含在证明域中，coordinate/context/unit 完全匹配。

插件精确计算差多项式的 Horner 包围及两模型共同值域 `[-M,M]`。对 `q=c+a*x+b*x²` 使用 `L=|a|+2|b|M`，得到 `|q(f)-q(g)|≤Lε`。Lean 检查每次区间乘法的四个端点、恒等式、子域包含、值域覆盖、二次 Lipschitz 定理与最终界；不接受输入自报 L 或界。当前界在证明域计算，域限制保留原界，不承诺自动变紧。

### 4.5 一维 Poisson 候选解认证

方言 `physhorizon.poisson1d/0.1`；插件 `pde.poisson1d.polynomial_candidate`，检查器 `lean4.poisson1d`。问题为无量纲 `-u''=f`，闭区间 `[0,1]`，指定 Dirichlet 两端值。forcing 次数≤6、候选次数≤8，精确有理多项式。

| kind | payload 字段 |
|---|---|
| 问题 `model_view` | `context_ref, law_id="negative_second_derivative", forcing, domain={lower:"0",upper:"1"}, boundary={kind:"dirichlet",left,right}` |
| 候选 `model_view` | `context_ref, problem_ref, representation="power_polynomial", coefficients, producer` |
| `horizon_link` | `plugin_id, context_ref, source_view_ref, target_view_ref, package_ref, domain_ref, claim_ref` |

context 固定 `coordinate=x, unit_system=dimensionless, assumptions=[classical_scalar_poisson,closed_unit_interval]`，并绑定 scenario/source。域为相同上下文的闭单位区间。Claim 绑定 link 的语义与 `theorem_id=poisson_candidate`。请求选 `value/gradient` 的非空子集，两者单位为 `1`。

`fem_bubble(forcing)` 用一个二次 H1_0 bubble 和精确刚度/载荷积分生成候选；`bernstein_candidate(control_values)` 从控制点转换为幂基多项式。producer 仅是来源记录，成功标志不作证据。检查器核对精确问题引用与候选两端值；不满足边界抛 `boundary_mismatch`。Lean 检查多项式参考解满足方程与边界，并用已证明的强解唯一性连接到问题；检查候选一/二阶导数、残差和全区间值/梯度误差界。输出增加 `solver_evidence`，保存候选引用、producer、精确解/残差系数、残差界及 boundary_checked。

这是可替换候选后端的受限验收闭环，不是通用 FEM 网格、Sobolev 弱解或神经网络认证；Bernstein 例子未声称训练过神经网络。样例：[FEM](examples/poisson1d/fem.bundle.json)、[Bernstein](examples/poisson1d/surrogate.bundle.json)。

本方言的误差界来自精确多项式参考解与候选的直接比较；残差作为独立已检查量输出。无参考解的残差→稳定性→误差路线由第 4.10 节独立方言实现，旧方言的语义不随之改变。

### 4.6 同一有限概率空间的误差组合

方言 `physhorizon.finite_probability/0.1`；插件 `probability.finite_error_path`，检查器 `lean4.finite_probability`。样例 [bundle.json](examples/probability/bundle.json) 使用相关尾部事件，不要求独立。

`probability_space.payload={context_ref, probabilities:{outcome:exact_string}, semantics:"exact_model_probabilities"}`，允许 1–64 个结果，概率非负且精确和为 1。视图为 `{context_ref, space_ref, unit, values:{outcome:exact_string}}`；全部共享精确空间与结果对应，不能拼接不同边际分布。link 增加 `space_ref, view_refs, edges`；2–15 条有序边，每边为 `{upper_bound, failure_limit, contribution_id}`，误差非负、failure_limit∈[0,1]、贡献不重复。Claim 绑定整条路径与包；请求 `observables=["failure_probability"]`，该验收量单位为 `1`。

输出 `probabilistic_contracts` 独立于确定性 `contracts`，声明原单位误差总界、failure_probability_bound、actual_failure_probability、space/source/target/context 引用、贡献与证据。组合误差为各边界之和，失败概率界 `min(1,Σδ)`；本次重新枚举叶失败事件和端点失败事件，Lean 对每个精确概率和、叶上界及最终声明核验。通用连续概率空间的 union-bound 定理另外收入库；当前请求检查有限枚举实例，无连续分布解析器。分布是显式模型输入，不自动当作数据推断的置信度。

link 可选 `postprocess={slope,offset,input_unit,output_unit}`，表示两端应用同一仿射观测 q(x)=slope*x+offset。输入单位须匹配路径，slope 的单位由 output/input 确定，offset 为输出单位；误差界为 abs(slope)Σe，失败概率按新端点事件重新枚举。Lean 另外通过 probabilistic_transport 证明坏事件外的传播，不要求独立。样例：[transport.bundle.json](examples/probability/transport.bundle.json)。

已知完整有限分布时 `actual_failure_probability` 是模型精确值；调用方概率容差可据此 pass/fail。若叶失败上界低报，Lean 拒绝候选证明，推导为 inconclusive，不发布通过保证。

### 4.7 无参数通用定理请求

方言 `physhorizon.theorem_query/0.1`；插件 `library.universal_theorems`，检查器 `lean4.library_theorems`。样例 [bundle.json](examples/library/bundle.json) 不含物理参数赋值和数值容差，直接检查六项全称命题：三角不等式、有限路径、二次敏感度、径向轨迹存在性、Poisson 唯一性、概率 union bound。

request 为 `{plugin_id, context_ref, package_ref, claim_refs, acceptance_ref, observables:[]}`。context 固定 `{mode:"universal_theorems", assumptions:"quantified_in_theorem_types"}`。包绑定 TheorySignature 和各项 statement_id；Claim 为 `{context_ref, package_ref, theorem_id, checker_id, statement_id, premise_refs:[]}`，profile 为 `formal_theorems`。模板由安装的适配器提供，JSON 不能上传 Lean 源码；每项核对完整量词/前提/结论类型及实际内核证明。该入口保留原 25 模板；后续教材章节通过第 4.13 节的独立安装目录扩充。

### 4.8 类型化场景与模型构造

方言 `physhorizon.modeling/0.1`；插件 `model.typed_constructor`；检查器 `lean4.typed_model`；命题 `typed_scenario_compilation_and_model_realization.v1`。入口：[typed_model/bundle.json](examples/typed_model/bundle.json)。

| kind | 必需 payload 字段 |
|---|---|
| `theory_package` | `package_id=core.typed_model, version, signature={sorts,predicates}, semantics, statement_id`；由 `modeling.package_payload` 构建 |
| `scenario` | `package_ref, source_refs, entities:[{id,sort,label?}], assertions, parameter_slots` |
| `model_context` | `scenario_ref, package_ref, source_refs, entities, interpretation:{source_entity:target_entity}, facts, assumptions` |
| `domain` | `context_ref, coordinate, unit, interval:{lower,upper}` |
| `horizon` | `context_ref, domain_ref, constraints:[{term,lower,upper,unit}]` |
| `model_view` | `context_ref, horizon_ref, coordinate:{name,unit}, state:{name,unit,coefficients,coefficient_units}, laws:[{lhs,rhs}], observable:term` |
| `horizon_link` | `plugin_id, context_ref, scenario_ref, model_ref, package_ref, claim_ref` |

assertions/assumptions 的每项为 `{id,formula,source_refs,epistemic_role}`；角色为 user_asserted/measured/estimated/inferred/proposed/model_specification。facts 为 `{predicate,arguments,value:bool,source_refs}`。实体解释必须全覆盖、保持 sort，可以多对一；重复事实和正负冲突拒绝，不闭世界补假。Scenario 原参数值和来源保留，模型值由独立 Context/Model 明示。

```json
{"op":"atom","predicate":"in_frame","arguments":["body","lab"]}
```

其它 formula 为 `{op:"equal",args:[entity,entity]}`、`{op:"not",args:[formula]}`、`{op:"and"|"or",args:[formula,formula]}`、`{op:"true",args:[]}`。谓词声明参数 sort 列表，≤128 个谓词、参数≤16；实体 1–128；递归深度≤32；断言/假设各≤128。缺事实时以 Strong Kleene 三值保守求值；需要的场景或假设 unresolved 则 pending，显式 refuted 则 fail，已通过的结构维度保留。

term 为 `{var:name}`、`{value:exact_string,unit}` 或 `{op:add|sub|mul|neg,args:[term,...]}`。环境包含坐标、状态及特殊 `state_derivative`，后者绑定状态多项式的实际一阶导数。state 次数≤8，term 编译次数≤24；每项系数单位为状态量纲减 i 倍坐标量纲；1–32 条等式，0–32 个视域区间约束。

Lean 检查原/目标公式的 `HasType`，实体编译 `compile_typed/compile_semantics`，逐个原始 term 的 `infer_sound` 和解释恒等式、状态导数、全部定律、闭域和视域约束。模型 realization 要求场景、假设、域、定律同时成立；对**所有满足显式事实的关系世界**证明域内实现，并证明存在一个满足这些事实的世界和实现见证。未指定关系在全称命题中不被补成假；构造的有限世界仅作非空见证。

输出 `model_semantics={scenario_ref,model_ref,compiled_formula,context_truth,unknown_parameter_slots,semantics_status}`；只有实际 Lean 通过才为 certified。`law_instantiation/derivation` 随实际检查返回，不以义务计划代替定律证明。请求仍用公共 envelope，`source_view_ref=scenario`、`target_view_ref=model`、`observables=[]`、profile=formal_theorems；Claim 复制 link 语义字段并绑定 checker/statement；接受 `plugin_requirements`。

Lean 通用 `Model S O` 对 State/Observable 参数化，定义 realizes/behavior、builder_correct、Refinement（实现/观测保持）与 Approximation（非唯一关系、源实现总覆盖、观测界）及组合。JSON 构造器当前为上述关系语法+标量多项式；任意新理论应提供自己的构造器/解释证明。

### 4.9 统一近似证书程序

方言 `physhorizon.certificate_program/0.1`；插件 `certificate.affine_program`；检查器 `lean4.certificate_program`；命题 `certificate_program_denotation_bound.v1`。输入不含可信 verdict 或自报总界。样例：[组合](examples/certificate_program/bundle.json)、[分域覆盖](examples/certificate_program/cover.bundle.json)、[动力学](examples/certificate_program/dynamics.bundle.json)。

Context 为 `{coordinate,input_unit,assumptions:[explicit_total_polynomial_maps]}`；domain 同上。view 为 `{context_ref,coefficients,unit,coefficient_units}`，明确总多项式映射及逐系数量纲。link 字段 `plugin_id, context_ref, source_view_ref, target_view_ref, package_ref, domain_ref, nodes, root_id, claim_ref`；claim 复制语义字段，绑定 theorem_id=certificate_program。请求 `observables=[value]`，通用 acceptance 可生成保证或接受调用方阈值。

每个 node 公共字段 `{id,rule,source_view_ref,target_view_ref,domain_ref}`，1–64 个拓扑有序节点，所有节点必须支持 root。

| rule | 额外字段 | 实际检查 |
|---|---|---|
| leaf | `request_ref, contribution_id` | 执行受支持 scalar_polynomial 叶请求；核对坐标/域/单位，以及 q∘f/q∘g 与声明映射恒等 |
| triangle | `left_id,right_id` | 精确中间工件/域/单位相同，贡献不重复；总界 ε+δ |
| restrict | `parent_id` | 同端点和坐标的闭子域；复用原界 |
| transport | `parent_id,map_coefficients,input_unit,output_unit,coefficient_units` | 核对实际复合多项式；共同值域、导数界和 Lipschitz；总界 Lε |
| cover | `cell_ids` | 同端点局部闭域覆盖请求域，无空隙；取局部界 max，共享贡献不重复相加 |
| evolve | `parent_id,steps` | 1–64 个 `{gain,source_offset,target_offset,unit,contribution_id}`；重建两侧仿射递推，误差 e↦abs(gain)e+abs(source_offset−target_offset)；本地贡献独立 |

映射/观测次数≤8。组合结果必须在当前视图次数限制内；编译多项式运算不改变原始精确数值。transport 的导数以区间 Horner 包围验证，值域使用两映射的共同 `[-M,M]`，不接收外部自报 L。evolve 的 gain 无量纲、offset 取状态单位，支持负/零增益并逐步核对实际端点。

Lean 的 `Derivation X D f g ε` 规则包含 leaf/triangle/restrict/weaken/transport/cover，`Derivation.sound` 按归纳证明可靠；transport 泛化为 Lε+δ，可改变伪度量观测空间。运行时每个节点生成 Derivation，evolve 以 transport 迭代展开；最终审计同时包含 derivation、本域点态界、`mapModel` 行为近似保证。叶证明重新执行并独立重建，旧 verdict 不作为前提。当前已安装叶语义投影是 scalar_polynomial，其它方言必须增加投影，不能只凭相同字段拼接。

输出 `certificate_program:[{id,rule,error,unit,transformer}]`、最终 ErrorContract 和证据闭包。`ErrorTransformer(gain,offset,input_unit,output_unit)` 的 gain/offset 非负 Fraction；apply/then 精确求值并检查相邻单位；gain_unit=output/input 量纲。Lean 证明单调、恒等、结合与复合解释；通用离散 recurrence、向量 Grönwall、可微标量观测及概率 Lε+δ 定理已可用全称请求验收。

默认立方样例：两段 1/100 的点态误差，限制/覆盖后经过 x³，总界 `7803/125000`；三步仿射演化界 `17/500`。这些是请求输入导出的保证，没有预置容差。

### 4.10 无参考解的 Poisson 残差认证

方言 `physhorizon.poisson_residual/0.1`；插件 `pde.poisson1d.residual_certificate`；检查器 `lean4.poisson_residual`；命题 `poisson_reference_free_residual_stability.v1`。复用 4.5 的连续问题/候选/域/边界结构，包 `pde.poisson1d.residual` 增加 `certification=residual_stability_without_reference` 和 `stability_constants={value:"1",gradient:"1"}`。Claim theorem_id=poisson_residual。参见 [残差样例](examples/poisson1d/residual.bundle.json)。

计算只重建候选 v、导数、残差 r=f+v'' 并给出闭域包围 R。Lean 证明：连续 f 的 Dirichlet 强解存在；对**每个**满足方程和边界的 u，都有 `|u−v|≤R`、`|u'−v'|≤R`。证明通过 Rolle 和导数界得到单位区间上保守稳定性常数 1；不计算/输入多项式参考解，也不以解的系数作误差前提。常数是数学定理的一部分，与应用容差无关。

输出 `solver_evidence` 含 `residual_coefficients/residual_bound/stability_constants/reference_solution_used:false/boundary_checked`，不含 exact_solution_coefficients。请求可单独选 value/gradient。R 太大时保证仍 pass，严格预算一般 inconclusive；只有上界不能证明实际误差超限。

`physhorizon.residual.convert_bundle(bundle,to_residual=True)` 在共享 Poisson 对象结构下重新绑定方言、插件、包和 Claim（反向为旧参考解方言），返回新的 Bundle；不计算解，也不携带原证据通过状态。原 bundle 保留。`ResidualPoissonLink.validate` 对原命题绑定及目标方言结构重新检查。

可选外部候选工具 [sympy_galerkin.py](tools/candidates/sympy_galerkin.py) 由隔离 Python/SymPy 1.14.0 对基函数 x^i*x*(1−x) 构造刚度/载荷并解线性系统，stdout 输出精确候选 JSON。它不被运行时导入；认证器只读候选系数，重查连续问题。实验保存 producer/版本/脚本 digest/输入及所有引用；digest 只用于绑定。该入口是实际外部符号/Galerkin 候选试点；多单元网格和训练网络分别由第 4.12／4.14 节提供，通用高维 FEM／CFD／DFT 仍待扩展。

当前定理包 `core.certified_theorems@0.2.0` 安装 25 个模板：默认六项保持原入口，另 19 项语义/演算/残差元定理可显式选择，见 [semantics.bundle.json](examples/library/semantics.bundle.json)。`build_library(names=None)` 默认 DEFAULT_THEOREMS；显式 names 可从 THEOREMS 选择。

### 4.11 仿射坐标图与有限维张量

方言 `physhorizon.affine_tensor/0.1`，插件 `geometry.affine_tensor`，检查器 `lean4.affine_tensor`，命题 `affine_atlas_tensor_semantics.v1`。真实证明模块 [Geometry.lean](lean/PhysHorizon/Geometry.lean)，运行时 [geometry.py](src/physhorizon/geometry.py)，样例 [bundle.json](examples/geometry/bundle.json)。这是实仿射空间 ℝⁿ 上的全局光滑坐标图子集，n=1…4，张量秩≤2；不自动扩展为曲率/联络/一般局部光滑流形。

```text
ModelContext {scenario_ref, space:"real_affine_space", dimension:1..4, coordinate_unit:SIUnit}
CoordinateAtlas {context_ref, domain:"all_real_space",
  charts:[{id, matrix:n×n ExactString, inverse:n×n ExactString, offset:n ExactString}],
  transitions:[{source_id,target_id,matrix:n×n ExactString,offset:n ExactString}]}
TensorTransport {context_ref,atlas_ref,source_id,target_id,
  tensors:[{id, slots:[]|[up/down]|[up/down,up/down],unit:SIUnit,
            source_chart,target_chart,source:Components,target:Components}]}
EvaluationRequest {plugin_id,context_ref,atlas_ref,transport_ref,package_ref,
                   claim_ref,acceptance_ref,observables:[]}
```

Scenario 仍单独保存来源和未知参数，Context 显式选择仿射空间；坐标图数为 2…4，所有有向图变换（包括恒等）都须提供。`matrix/inverse` 的两个乘积等于单位矩阵才有效。coord(x)=Ax+b；transition(a,b)=b.coord∘a.uncoord。Lean 对每个输入重新证明双向逆、两个映射的 C∞ 光滑性及实际 Jacobian；全部 transition 与输入矩阵/偏移的语义相同，并满足所有三图 cocycle。所选张量转换矩阵 J 还被证明等于 transition 的 Jacobian，不能使用未绑定坐标图的独立矩阵。

若 K=J⁻¹：向量 v'=Jv；协向量 a'=Kᵀa；(0,2) 张量 g'=KᵀgK；(2,0) 张量 T'=JTJᵀ；(1,1) 两种顺序分别为 JTK、KᵀTJᵀ。精确分量重算与 Lean 等式均检查；维数、slots、图名、SI 七维指数进入审核命题。通用定理证明对任意分量的 a(v)、g(v,w)、混合张量 trace 与作用变换保持；`contractType` 只接受一上一下的二阶指标，并证明收缩为相同单位的标量。当前没有隐式升降指标、度规推断、单位缩放或高阶表达式编译。

`geometry_semantics` 保存维数、图/转换/张量数量、请求规则及精简 `certificate_result={execution_state,verdict,evidence_refs}`。该对象不把无后端状态写成已认证。验收 profile 必须是 `formal_theorems`，不需要容差。

### 4.12 多单元网格候选与连续误差认证

方言 `physhorizon.interval_mesh/0.1`，插件 `pde.poisson1d.mesh_certificate`，检查器 `lean4.poisson_mesh`，命题 `poisson_mesh_reconstruction_transfer.v1`。证明模块 [Mesh.lean](lean/PhysHorizon/Mesh.lean)，运行时 [mesh.py](src/physhorizon/mesh.py)。[均匀网格](examples/mesh/bundle.json)、[非均匀网格](examples/mesh/nonuniform.bundle.json)及[外部 SymPy 候选](examples/mesh/sympy.bundle.json)共用验收入口。

```text
Mesh {topology:"interval_chain", coordinate_unit:"1", nodes:ExactString[3..17],
      cells:[[0,1],…,[N-1,N]], boundary_tags:{left:[0],right:[N]}}
Discretization {problem_ref,mesh_ref,basis:"continuous_P1",
  assembly:"exact_polynomial_integrals",boundary_enforcement:"strong_dirichlet",
  cell_selector:"left_at_interior_vertices"}
SolverRun {problem_ref,mesh_ref,discretization_ref,producer,
           arithmetic:"exact_rational",execution_state:"completed"}
Candidate ModelView {context_ref,problem_ref,mesh_ref,discretization_ref,run_ref,
  representation:"P1_nodal",values:ExactString[N+1],
  smooth_reconstruction:PowerPolynomialCoefficients[1..17],producer:{adapter_id,version,…}}
```

连续问题仍为无量纲 -u''=f、[0,1] Dirichlet，载荷次数≤6，端点值由调用方提供。网格含 2…16 个严格正长度单元，覆盖整个域；节点数量、排序、拓扑、边界标签和候选值长度均检查。重构 w 是单独的全局多项式，次数≤16，必须满足相同端点；它不必在所有节点插值候选 p，差异通过证书计入。P1 在节点连续，梯度在内部节点明确使用左单元斜率，端点使用相邻单元；不宣称 P1 在折点有经典导数。

认证器重建每个单元 pᵢ、斜率、刚度矩阵 K、精确载荷 F、内部节点缺陷 Ky−F。Lean 检查载荷/刚度的实际积分、装配值、每个缺陷等式、P1 两端值/导数、有限网格 coverage 和每单元全域差界。**离散缺陷为零不代替连续误差证书**；非零缺陷也不阻止发布已证明的实际候选误差界，`discrete_equations_satisfied` 单独保存。

连续证书先计算光滑重构的 R=包围|f+w''|，再求 V=maxᵢ包围|w−pᵢ|、G=maxᵢ包围|w'−pᵢ'|。单元包围使用精确平移坐标和 Horner 算法。`reconstruction_transfer` 结合第 4.10 节稳定性，对**每个**连续强解、域内**每个**点证明 |u−p|≤R+V、|u'−p'|≤R+G，并证明解存在。整个验收不调用参考解构造器或候选求解器。

`solver_evidence` 绑定 mesh/discretization/run/candidate refs、producer、K/F、algebraic_defect、是否满足离散方程、R/V/G、边界与梯度语义、精简 certificate_result；ErrorContract/evidence closure 与原有接口相同。未设限值则 acceptance=null；指定严格限值但只有宽松上界时 inconclusive。

```python
mesh_payload(nodes:ExactString[]) -> dict
parse_mesh(payload) -> tuple[Fraction,...]
assemble(nodes,forcing) -> (stiffness,load)
solve_p1(nodes,forcing,left=Fraction(0),right=Fraction(0)) -> tuple[Fraction,...]
interpolate_polynomial(nodes,values) -> tuple[Fraction,...]
candidate_payload(mesh,forcing=("0","6"),boundary=("0","0")) -> dict
```

后两个默认问题参数只属于可选样例候选生成器，不参与运行时缺省建模或容差；验收入口读取请求中显式完整的 forcing/boundary。`assemble/solve_p1` 是附带的受限候选工具，核心认证不要求它们生成候选。可选 [sympy_mesh.py](tools/candidates/sympy_mesh.py) 从 stdin 接收 `{nodes,forcing,boundary}`，由隔离 SymPy 实际积分、解多单元系统和节点插值，输出同一候选格式，附输入/版本/脚本摘要。它不由核心动态执行。当前支持的是共享网格协议的首个一维认证后端；高维 FEM、一般 Sobolev 弱解与 CFD/DFT 仍需相应证明插件。

### 4.13 安装理论目录：一般弱形式与首批教材命题

方言 `physhorizon.theory_catalog/0.1`，插件 `library.installed_theory`，检查器 `lean4.installed_theory`。实现见 [theory_catalog.py](src/physhorizon/theory_catalog.py)。独立于原 `core.certified_theorems` 的 25 模板，旧包及请求内容不变。

```python
package_payload(catalog_id) -> dict
build_catalog(catalog_id, names=None) -> Bundle
```

Context 固定 `{mode:"universal_theorems",assumptions:"quantified_in_theorem_types"}`；Package 为 `catalog_id,signature,signature_digest,compatible_ir_versions,templates`。Claim 为 `context_ref,package_ref,theorem_id,checker_id,statement_id,premise_refs:[]`，statement_id=`<theorem_id>.universal.v1`。请求为 `plugin_id,context_ref,package_ref,claim_refs,acceptance_ref,observables:[]`，可选 plugin_requirements；验收只用 formal_theorems。Lean 源码仅来自安装适配器，输入不能提交待执行代码。

| catalog_id | 模板 | 完整语义 |
|---|---|---|
| `analysis.coercive_weak` | existence、uniqueness、residual_error、observable_error、reconstruction_error | 任意完备实 Hilbert 空间、连续双线性型/载荷、定量强制性 |
| `mechanics.newton_particle` | momentum、kinetic_power、energy_conservation、inertial_motion、galilean_invariance、constant_force、initial_state、two_body_momentum | 固定质量、可微质点运动、显式第二/第三定律及势能条件 |
| `mechanics.central_force` | torque_balance、central_zero_torque、angular_conservation、two_body_conservation | 任意有限维反对称角动量、第二定律、沿轨迹中心力／双体第三定律 |
| `mechanics.harmonic_oscillator` | harmonic_law、harmonic_initial、spring_potential_derivative、harmonic_energy、harmonic_uniqueness | 实数 sin/cos、Hooke 定律、两项初态；唯一性要求 m>0,k>0 |
| `mechanics.analytical_1d` | lagrangian_partials、hamiltonian_partials、newton_euler_lagrange、newton_hamilton、legendre_energy、potential_chain_rule、conservative_energy | 一自由度 Cartesian 自然系统、可微空间势、Hamilton 关系要求 m≠0 |
| `mechanics.frames` | 10：local_inertia_position、frame_inverse／metric／cocycle、inertial_sufficiency、noninertial_witness、second_law_transport、angular_velocity_skew、galilei_inverse／time_metric | 任意有限维、两级导数的实际欧氏观察系；局部定律及惯性性质／反例 |
| `mechanics.bodies` | 13：scenario_projection、no_interaction_zero、rigid_distance、center_affine／second_law、internal_force_cancel、rigid_point_projection、centered_rigid_motion、inertia_symmetry／action、rotational_energy／nonnegative／angular_momentum | 实际实体／系统／相互作用／刚体／质点构造，有限正质量与精确质心／惯量关系 |
| `mechanics.analytical_nd` | 12：L/H 四项偏导、Newton 与两组方程等价、Legendre、potential_chain、conservative_energy、ideal_reaction、dalembert、cyclic_momentum | 任意有限 Cartesian 维数、固定质量／自然空间势；线性完整约束与循环坐标 |
| `mechanics.variational_quadratic` | 3：action_expansion、action_derivative、hamilton_stationary | 真实作用量积分和扰动参数导数；一维二次势解在固定端点变分下驻值的充分方向 |

[WeakComputation.lean](lean/PhysHorizon/WeakComputation.lean) 定义 `Problem V`：`form:V→L[ℝ]V→L[ℝ]ℝ`、`load:V→L[ℝ]ℝ`、`alpha`、`positive:0<alpha`、`coercive:∀v,alpha*‖v‖*‖v‖≤form v v`。`Solves p u := ∀w,form u w=load w`，`residual p v := load−form v`。Lax–Milgram 与 Riesz 给出存在性；内核证明唯一性、`‖u−v‖≤‖residual v‖/alpha` 和 `|J u−J v|≤‖J‖rho/alpha`。任意候选类型 S 的 admissible reconstruct 与单独 observable defect delta 给出 `|J u−observe s|≤‖J‖rho/alpha+delta`。

这些通用命题在 [weak.bundle.json](examples/computation/weak.bundle.json) 中实际检查；实例化具体弱 PDE 仍须证明其函数空间、双线性型、强制性和残差对偶范数。当前不是任意高维 Sobolev/FEniCS 后端。Newton 定义/定律条件与命题映射见 [首章节](docs/textbooks/newton-particle.md)和[八项通用请求](examples/newton/theorems.bundle.json)。输出 theory_catalog 保留 catalog_id 及逐 Claim 结果。新增 16 项教材命题的定义／完整条件见 [续章](docs/textbooks/mechanics.md)；原核心25、弱形式5、力学715与行为集合语义6，目前共751个全称模板。扩展力学目录653项的完整类型／证明见 [mechanics_extended_catalog.py](src/physhorizon/mechanics_extended_catalog.py)，范围见第 4.19 节。未增改的目录签名保持；扩展目录新增模板会改变相应签名。

`inertial_motion` 的现有精确类型要求正固定质量、`Motion n`、`SecondLaw` 和全时间的合力为零，结论为每个 `[0,T]` 上速度等于初速度。这里 force 是净外力；各外力不必分别为零。它作为所选 Newton 模型的条件推论认证，不包含惯性参考系存在性或完整参考系分类。旧实例的惯性系仍由独立 Context 选择并按其适配器解释。第 4.17 节新增实际 Frame 与性质证明；`mechanics.frames.local_inertia_position` 另提供只在任意 `[a,b]` 满足定律／零合力即可推出速度恒定和位置仿射的类型。旧模板的全时间前提不变；受力切换的分段事件拼接仍未提供。

### 4.14 实际训练的 ReLU 候选与计算运行证据

方言 `physhorizon.relu_candidate/0.1`，插件 `computation.relu_poisson`，检查器 `lean4.relu_poisson`，命题 `stored_relu_continuous_error.v1`。实现 [learned.py](src/physhorizon/learned.py)/[Relu.lean](lean/PhysHorizon/Relu.lean)，样例 [bundle.json](examples/computation/bundle.json)。复用 4.12 的连续问题、Context、Mesh、P1 离散化和光滑重构；实际候选是存储权重定义的网络，内部投影只用于复用认证代码，不替换对实际网络的证明。

```text
NetworkWeights {architecture:"relu_single_hidden_fixed_knots",bias,slope,
  neurons:[{weight:ExactString,knot:ExactString}],unit:"1"}
ProducerSource {language:"python",text,content_digest}
ComputationInput {problem_ref,mesh_ref,discretization_ref,training_spec}
ComputationOutput {input_ref,weights_ref,representation:"stored_relu",
  smooth_reconstruction,producer,raw_stdout}
RunLog {input_ref,output_ref,producer_ref,exit_code:0,stdout_digest,stderr:"",training_log}
SolverRun {problem_ref,mesh_ref,discretization_ref,producer,
  arithmetic:"binary64_training_exact_stored_decimal",execution_state:"completed",
  input_ref,output_ref,producer_ref,log_ref}
Candidate {context_ref,problem_ref,mesh_ref,discretization_ref,run_ref,
  representation:"stored_relu",weights_ref,smooth_reconstruction,producer}
```

网络的精确实数语义为 `bias+slope*x+Σ weight*max(0,x−knot)`，gain=1。每个内部网格节点恰好对应一个有序 knot，2–16 个单元，其他限制同 4.12。权重以精确字符串解释；没有把训练 binary64 的执行误差当作权重之外的隐含真值。Lean 对每个单元证明实际网络等于已认证的 affine piece，对单元内部证明实际网络导数等于 slope，再转移到实际网络的全区间值误差；折点梯度明确沿用选中单元斜率，不声称在折点经典可微。

training_spec 为 `{objective:"dirichlet_ritz_energy",optimizer:"full_batch_gradient_descent",steps:1..100000,learning_rate:positive_exact_string,quadrature_points:2..4096,initial_weights:"zero",rounding_digits:1..12}`。独立 [train_relu.py](tools/candidates/train_relu.py) 实际执行弱 Ritz 能量全批梯度下降；对权重取十进制后代数满足边界，从实际网络节点构造光滑多项式。它只由实验/用户显式运行，认证器不执行 bundle 的源码、不调用训练器或参考求解器。训练损失/梯度是 `untrusted_training_diagnostic`，不作数学前提。

原 stdout 严格解析后须逐项等于 input digest、权重、重构和 producer；input 必须选择正在认证的 problem/mesh/discretization；生成器文本 SHA256 须匹配 producer，日志绑定完整 stdout 字节、输入、输出和生成器。全部本地引用固定 digest；改变任一项会重新绑定下游并使旧评估失效。`computation_evidence` 额外保存这五类精确工件引用、weight_semantics、training_log 和 `provenance_status=bound_record_not_execution_attestation`。这是可追溯的运行记录，不是不可伪造的执行证明；成功退出及哈希不替代实际 Lean 证明。

请求/Claim/接受策略结构同 4.12，替换 plugin/checker/statement/theorem_id=`relu_poisson`。value/gradient 单位均为 1；原 solver_evidence、契约、证据 DAG 和显式阈值接口复用。训练四单元样例全域值界 `5/32`，八单元实验为 `11/256`，一轮训练得到更宽的实际保证；界来自数学证书。尚未覆盖多层网络、其它激活函数、硬件推理浮点误差和一般神经算子。

### 4.15 教材牛顿质点模型实例

方言 `physhorizon.newton_particle/0.1`，插件 `mechanics.newton_constant_force`，检查器 `lean4.newton_particle`，命题 `newton_constant_force_model.v1`。实现 [newton.py](src/physhorizon/newton.py)，证明 [Newton.lean](lean/PhysHorizon/Newton.lean)，[实例](examples/newton/bundle.json)与[章节准入记录](docs/textbooks/newton-particle.md)。

```python
build_newton(mass="2", position=("0","1","-1"), velocity=("1","0","2"),
  force=("4","0","-2"), duration="3", boost=("1/2","-1","0")) -> Bundle
```

此函数默认值只用于样例生成器；验证器不补充缺失参数。Context 必须显式提供 `scenario_ref,source_refs,dimension:1..4,frame:"inertial_cartesian",unit_system:"SI",assumptions:[point_particle,fixed_positive_mass,constant_net_force],mass:ExactQuantity[kg],initial_position:ExactQuantity[m][],initial_velocity:ExactQuantity[m/s][],net_force:ExactQuantity[N][]`。质量严格正，每个向量长度等于 dimension。Scenario 的来源/Unknown 独立保留。

Domain 为 `{context_ref,time:{lower:"0",upper:nonnegative_exact_string,unit:"s"}}`；Horizon 为 `context_ref,domain_ref,package_ref,law_id:"second_law",retained_state:[position,velocity,acceleration],modeling_scope:"fixed_mass_point_particle_inertial_frame"`。Model 为 `context_ref,horizon_ref,package_ref,representation:"constant_force_motion",position_coefficients:[constant,linear,quadratic][],galilean_origin:ExactQuantity[m][],galilean_boost:ExactQuantity[m/s][]`。包绑定 Newton 全称目录和固定 SI 实例语义。

Claim 为 `context_ref,model_ref,package_ref,domain_ref,theorem_id:"constant_force_instance",checker_id,statement_id,premise_refs:[]`；请求为 `plugin_id,context_ref,model_ref,package_ref,claim_ref,acceptance_ref,observables:[]`，可选 plugin_requirements；验收为 formal_theorems。

检查每个实际位置系数 `q₀+v₀t+F/(2m)t²`、两级导数和初态、`F=ma`、动量/功率推导、势能 `−F·q` 的总能量守恒及 Galilei 变换后的第二定律。SI 力/动量/动能/功/运动学的 HasType 也进入 Lean 的 Expected 命题。law_instantiation 与 derivation 只有真实内核证明通过才 pass；缺 checker 保留 model_consistency。输出 textbook_model 绑定模型/Horizon/Domain，定律是显式模型谓词；经验校准未被此请求要求。一般时变力继续扩充；实际刚体和线性约束由第 4.17 节及独立目录提供，未放宽旧方言。

### 4.16 教材谐振子与精确分析力学视图

方言 `physhorizon.harmonic_motion/0.1`，插件 `mechanics.harmonic_motion`，检查器 `lean4.harmonic_motion`，命题 `harmonic_initial_value_conservation_views.v1`。实现 [oscillator.py](src/physhorizon/oscillator.py)/[Mechanics.lean](lean/PhysHorizon/Mechanics.lean)，[一维实例](examples/mechanics/oscillator.bundle.json)、[非零二维角动量](examples/mechanics/planar.bundle.json)、[有理参数](examples/mechanics/fractional.bundle.json)。

```python
build_oscillator(mass="2", stiffness="8", frequency="2",
  position=("1",), velocity=("0",), duration="3") -> Bundle
```

默认值只属于样例构建器；验证器不补缺失值。Context 必须显式指定 `scenario_ref,source_refs,dimension:1..4,frame:"inertial_cartesian",unit_system:"SI",assumptions:[point_particle,fixed_positive_mass,isotropic_positive_hooke_stiffness,fixed_force_center],mass:ExactQuantity[kg],stiffness:ExactQuantity[N/m],frequency:ExactQuantity[s^-1],initial_position:ExactQuantity[m][],initial_velocity:ExactQuantity[m/s][]`。`frequency` 明确为角频率 ω；Hz 不自动换成 ω。m/k/ω 严格正，精确满足 `k=m*ω²`。Scenario Unknown 与 Context 的有来源模型赋值分离。

Domain 为 `context_ref,time:{lower:"0",upper:nonnegative_exact_string,unit:"s"}`。Horizon 为 `context_ref,domain_ref,package_ref,law_id:"isotropic_hooke_force",retained_state:[position,velocity,acceleration],modeling_scope:"fixed_origin_isotropic_spring"`。

Model 为 `context_ref,horizon_ref,package_ref,representation:"harmonic_trigonometric",position_coefficients:[A_i,B_i][],coefficient_unit:"m",phase:"omega_times_SI_time",time_origin:"0",frequency_ref:<context ID>,views`。n=1 的 views 固定为 `[newton,lagrange,hamilton]`，n>1 为 `[newton]`；逐项要求 `A_i=q0_i,B_i=v0_i/ω`。实际函数是 Lean 实数 `A_i*cos(ω*t)+B_i*sin(ω*t)`，不生成浮点三角函数采样。

Package 固定上述三个教材目录的签名及 Hooke／SI／轨迹语义。Claim 为 `context_ref,model_ref,package_ref,domain_ref,theorem_id:"harmonic_instance",checker_id,statement_id,premise_refs:[]`；Request 为 `plugin_id,context_ref,model_ref,package_ref,claim_ref,acceptance_ref,observables:[]`，可选 plugin_requirements。Acceptance 使用 formal_theorems，无数值容差。

实际 Expected 包含正参数与频率关系、构造解的定律与两初态、输入系数的函数恒等、同初态任意 Hooke 解在 `[0,T]` 上唯一、总能量等于输入导出的精确有理数、力矩导数关系／中心力零力矩、所有反对称角动量分量的精确守恒常数。SI 的力／角动量／弹簧能量／频率关系与无量纲相位 HasType 同时审核。n=1 还审核 `U=k*x²/2` 的真实导数、L/H 偏导、EulerLagrange/HamiltonEquations 及 Legendre 关系。L/H 全称定理限于 `L=mv²/2−U(x),H=p²/(2m)+U(x)`；一般广义坐标不由此实例方言支持；多维自然系统、线性约束与二次变分另见第 4.13／4.17 节。

输出 `textbook_model` 为 `package_id,model_ref,horizon_ref,domain_ref,views,solution_semantics:"exact_real_trigonometric_functions",initial_energy:{value:exact_string,unit:"J"},angular_components:exact_string[][],angular_unit:"kg*m^2/s",certificate_result:{execution_state,verdict}`。角动量为零起始指标的 `L_ij=q_i*p_j−q_j*p_i`，三维对应叉积。报告数值的认证状态由 certificate_result 明确给出；缺 checker 不把它们作为已经认证的结论。law_instantiation／derivation 需实际 Lean 通过，model_consistency 单独保存。contracts/enclosures 为空，guarantee 与 acceptance 仍独立。

### 4.17 力学领域对象、参考系与刚体质心联络

方言 `physhorizon.mechanical_objects/0.1`，插件 `mechanics.objects`，检查器 `lean4.mechanical_objects`，命题 `identity_frames_rigidity_center_dynamics.v1`。实现见 [bodies.py](src/physhorizon/bodies.py)、[Frames.lean](lean/PhysHorizon/Frames.lean)、[Bodies.lean](lean/PhysHorizon/Bodies.lean)；[章节与来源范围](docs/textbooks/objects-mechanics.md)。通用 Lean 对象按任意有限维／材料索引参数化；本 JSON 构造限三维、1–16 个有限正质量材料点。

```python
from physhorizon.bodies import build_bodies
build_bodies(masses=("1", "1"), points=(("-1", "0", "0"), ("1", "0", "0")),
  position=("0", "0", "0"), velocity=("1", "0", "0"),
  forces=(), interaction_status="complete", observer_origin=("0", "0", "0"),
  observer_velocity=("0", "0", "0"), observer_acceleration=("0", "0", "0"),
  observer_rotation=None, observer_spin="0", body_spin="0", duration="5") -> Bundle
```

以上默认值只属于样例构建器。验证器要求所有字段显式存在，不补物理参数。forces 的每项为 `(source_entity_id, three_SI_force_components)`；`body:A` 源属于系统内部，其余源必须在 Scenario 中声明。构建器按实际质量将材料点精确重定心，并生成总质量／惯量；提交的 bundle 必须通过独立核对。

| kind | 实际 payload 字段／语义 |
|---|---|
| `scenario` | `source_refs,entities:[{id,sort:"physical_body",label}],assertions:[],parameter_slots`。身份是原物体，不能改写成 point_particle／rigid_body；Unknown 保持 |
| `model_context` | `scenario_ref,source_refs,spacetime:"galilean_R_time_R3_space",base_inertial_structure:"chosen_Newtonian_inertial_reference",entity_id,position:Exact[m][3],velocity:Exact[m/s][3],candidate_acceleration:Exact[m/s^2][3],modeling_decisions` |
| `physical_system` | `context_ref,scenario_ref,member_ids:[chosen_entity_id]`；本构造限所选单物体系统边界 |
| `reference_frame` | `context_ref,origin:Exact[m][3],velocity:Exact[m/s][3],acceleration:Exact[m/s^2][3],orientation:exact_string[3][3],angular_rate:Exact[s^-1]` |
| `interaction_inventory` | `context_ref,system_ref,frame_ref,knowledge:"complete"|"unknown",interactions:[{id,source_id,target_id,force:Exact[N][3]}]` |
| `domain` | `context_ref,time:{lower:"0",upper:nonnegative_exact_string,unit:"s"}` |
| `horizon` | `context_ref,domain_ref,package_ref,retained:[center_position,center_velocity,rigid_pose,finite_material_configuration],laws:[center_second_law],spin_semantics:"prescribed_kinematics"` |
| `rigid_body` | `context_ref,scenario_ref,horizon_ref,frame_ref,entity_id,material_points:[{id,mass:Exact[kg],reference:Exact[m][3]}],pose:{center_motion:"specified_constant_acceleration",angular_rate:Exact[s^-1]},total_mass:Exact[kg],reference_center:Exact[m][3],inertia:{unit:"kg*m^2",components:exact_string[3][3]}` |
| `point_particle` | 同一 `context_ref,scenario_ref,horizon_ref,frame_ref,entity_id`，以及 `mass:Exact[kg],position:Exact[m][3],velocity:Exact[m/s][3],net_force` |
| `representation_link` | `context_ref,source_ref:<rigid>,target_ref:<particle>,entity_id,constructor:"finite_mass_center",observable:"center_position_velocity",relation:"exact"` |

modeling_decisions 固定为 `[rigid_body_idealization,finite_mass_distribution,center_translation_dynamics,prescribed_axial_spin]`。Package 为安装的 `package_payload()`；参数化语义为两级可微欧氏观察系、有限正质量、SO(3) 姿态、质心平动和精确质心观测联络。

两个 reference_frame 工件分别作为基准和观察系。基准固定单位姿态、零原点运动；观察系为恒加速度原点配固定 SO(3) 矩阵，或单位初始姿态配绕 z 轴的真实 sin/cos 旋转。静态矩阵双向正交及 det=1 均实际检查；非零 spin 与非单位静态矩阵组合暂不支持。body_spin 为给定轴向运动学，未声称满足任意转动力矩。

材料参考位置必须单射、质量严格正、质心恰为零，惯量每一分量等于有限质量公式。刚体姿态到基准坐标的结果经过绑定 frame 的逆变换，质点运动由材料点的加权运动实际构造；投影证明保留实体／frame／总质量及质心位置、速度。`all_observables` 投影被拒绝。有限材料模型不隐含连续体离散化保证。

完整清单时 `point_particle.net_force=Exact[N][3]`，必须等于系统外部相互作用之和，并与 `total_mass*candidate_acceleration` 一致；证明实际第二定律、观察系中的运输方程及适用时的局部惯性运动。外部作用可以平衡，此时 zero_net_external_force=true、free_particle=false。无外部作用才支持本包的自由粒子性质。

未知清单时 `net_force={kind:"Unknown"}`；候选加速度仅用于明确指定运动学，不推出合力或物理定律。Lean Expected 不包含第二定律／零外力／自由粒子的命题；几何、惯量、参考系和投影仍可实际通过。`law_instantiation=pending`，其余已通过维度独立保留。给 Unknown 清单填入零合力被拒绝。

Claim 固定 `context_ref,package_ref,domain_ref,system_ref,base_ref,observer_ref,inventory_ref,horizon_ref,rigid_ref,particle_ref,projection_ref,theorem_id:"mechanical_objects",checker_id,statement_id,premise_refs:[]`。Request 为同组 refs 加 `plugin_id,claim_ref,acceptance_ref,observables:[]`。所有工件引用固定 digest。Acceptance 使用 `formal_theorems`，contracts/enclosures 为空，无数值容差。

输出 `mechanical_objects` 包含 `entity_id,rigid_ref,particle_ref,projection_ref,material_count,total_mass,inertia,observer_property,observer_property_result,observer_property_basis,interaction_knowledge,free_particle,zero_net_external_force,law_result,construction_result,spin_dynamics,projection_observable`。惯性分类候选必须与 `observer_property_result` 一起读取；实际通过基于所有自由测试运动或非惯性反例。free／zero 在未知清单时为 null；完整清单中的候选布尔量由 law_result 标明认证状态。缺检查器保留结构通过、数学证明 pending。

### 4.18 可选教材参考存档

教材用于选取标准物理内容、核对推导与约定。理论包、Claim、证明检查器不要求填写书名、页码或章节清单；默认 unittest、实验和 `check_design.py` 也不读取本地 PDF 或教材台账。不开发整书 OCR 流程。

既有 [来源记录](docs/textbooks/local-mechanics.sources.json)、[书签](docs/textbooks/mechanics.toc.json)、[覆盖](docs/textbooks/mechanics.coverage.json)、[清单](docs/textbooks/mechanics.inventory.json)与[证据存档](docs/textbooks/mechanics.evidence.json)保留为可选历史资料。`check_textbooks.py`、`certify_textbook_sections.py` 和 `build_mechanics_coverage.py` 是显式调用的参考审计工具，不是物理库准入门槛。旧证据绑定生成时的源码和环境；扩展理论后可能 stale，需要调用者单独重认证，不能按存档内的 pass 认定当前结果。

`Scenario.source_refs` 仍保留场景原始陈述、模型条件或参数输入的来源，这是场景／建模依赖；它不要求引用教材。当前实验报告不再包含强制的 `textbook_sources/textbook_coverage` 字段，模型和定理的证书、实际 Lean 检查与重放仍完整保存。

### 4.19 扩展力学全称目录

沿用第 4.13 节的 `physhorizon.theory_catalog/0.1`，[mechanics_extended_catalog.py](src/physhorizon/mechanics_extended_catalog.py) 合并 [mechanics_advanced_catalog.py](src/physhorizon/mechanics_advanced_catalog.py) 、[mechanics_dynamics_catalog.py](src/physhorizon/mechanics_dynamics_catalog.py) 、[mechanics_completion_catalog.py](src/physhorizon/mechanics_completion_catalog.py)、[mechanics_composition_catalog.py](src/physhorizon/mechanics_composition_catalog.py) 和 [mechanics_transport_catalog.py](src/physhorizon/mechanics_transport_catalog.py)，共 68 个安装目录；每个模板写出完整量词、定律／正则性／域条件和固定证明入口。输入不提供 Lean 源码。原十二目录：`mechanics.lagrangian`（10）、`mechanics.coupled_oscillations`（36）、`mechanics.rigid_dynamics`（13）、`mechanics.canonical`（29）、`mechanics.continuum`（22）、`mechanics.variational_general`（5）、`mechanics.kepler`（12）、`mechanics.hamilton_jacobi`（3）、`mechanics.nonlinear`（9）、`mechanics.textbook_instances`（15）、`mechanics.coordinates`（29）、`mechanics.nonholonomic`（25），合计 208；其后九目录100项、八个动力学目录72项、十六目录116项、8项组合联络和本轮22目录149项，扩展总计653。

实际对象包括 `Lagrangian.Jet/Holonomic`、`RigidDynamics.Spin`、`Canonical.Observable/SecondOrder/Curve`、`Continuum.ScalarField/SmoothVelocity`、`HamiltonJacobi.Principal` 和真实作用量／支配对象。所有命名导数均有 HasDerivAt／HasFDerivAt 见证；SecondOrder 的 Hessian 对称条件显式进入对象，Jacobi 本身不是输入假设。正交主轴从实对称谱定理构造；质量白化将任意正定 M,K 化为单位质量系统，构造任意初态运动并以正定差能量证明唯一性。Noether 的无穷小恒等式由有限变换的密度准不变性推导，也保留原直接无穷小入口。变分以真实积分求导／分部积分证明充分方向，以连续函数基本引理和全部紧支撑坐标变分驻值证明开区间必要方向，支配及正则性条件完整保留。新增非线性 Jacobian 保辛和梯度 kick／逆、极坐标及 Binet／偏心率能量分类、圆轨道返回／周期律、物质导数极限／稳恒例子以及 Bernoulli／Torricelli／Venturi；均为类型中明列的范围。Hamilton 散度为零不冒充体积流的 Liouville 定理。准确源码、数学约定及未完成范围见 [教材记录](docs/textbooks/textbook-mechanics.md)。

`mechanics.coupled_oscillations` 本次增加 12 项：`quadratic_fderivative/quadratic_euler_lagrange/simultaneous_diagonalization/diagonal_lagrangian/transformed_law/decoupled_law/diagonal_motion_law/diagonal_motion_initial/diagonal_general_solution/general_modal_solution/amplitude_phase/motion_unique_global`。`Oscillations.quadraticJet M K hM hK` 是真实 `L=vᵀMv/2−qᵀKq/2` 的 `Lagrangian.Jet`，`diagonalMotion omega A B` 包含逐坐标不同频率的两级真实导数。一般 M,K 正定时构造 S,T,λ 的双向逆及两项同时合同，证明精确 L 值、动力学变换、所有全局解的振幅相位形式；任意对称刚度的零模与不稳定模现由下面的独立模板覆盖。该接口复用 theory_catalog，未新增 JSON 模型种类；耦合目录的 Package 增加模板会改变签名和 bundle digest，原证据须重新验收。

新增 11 项：`symmetric_simultaneous_diagonalization/semidefinite_diagonalization/spectral_coordinate_initial/spectral_coordinate_law/spectral_motion_initial/spectral_motion_law/diagonal_motion_unique/spectral_motion_complete/symmetric_normal_motion/symmetric_modal_solution/symmetric_motion_unique`。只要求质量矩阵 `M.PosDef`、刚度 `K.transpose=K`；构造 S,T,λ 的同时合同与双向逆。`spectralCoordinate λ x v` 按 λ>0／λ=0／λ<0 分别构造 `x cos(√λ t)+(v/√λ) sin(√λ t)`、`x+vt`、`x cosh(√(-λ)t)+(v/√(-λ)) sinh(√(-λ)t)`，包含两级真实导数；`spectralMotion` 逐坐标组合。证明任意初态、矩阵运动律、全实时间唯一性及每条解的完整表示；唯一性使用真实线性相空间向量场的 Lipschitz 性，不依赖能量正定。`K.PosSemidef` 进一步推出全部 λ≥0。JSON 精确模型种类仍为五种；本扩展通过全称目录验收，不添加默认物理数值或容差。

`mechanics.coordinates` 的 [Coordinates.lean](lean/PhysHorizon/Coordinates.lean) 提供有限维、定常非线性 `Map n r`：`value/jacobian/hessian` 加真实一、二阶 Fréchet 导数和 Hessian 对称见证；`state/motion/pullback` 实际构造状态、两级导数运动及 `Lagrangian.Jet`。加速度为 `J a+H[v,v]`，动量为 `Jᵀp`；精确能量与 EL 的正向推导适用于一般 Map，反向需要 `Jᵀ.mulVec` 单射及实际动量导数。`naturalJet m U g gradient` 对任意有真实梯度的势构造自然 L，并推出 EL↔Newton；`kineticMetric=m•(JᵀJ)`，m>0 且 J 单射时正定。`shear a` 是 `(x,y)↦(x,y+a x²)` 的真实全局非线性例子，证明双向逆、秩、Hessian 加速度、交叉动能度量和自由粒子的非线性广义坐标方程。含时非线性变换见本节新增 `mechanics.time_coordinates`；实际流形图册／局部运动见 `mechanics.manifold_dynamics`；一般JSON坐标求解器方言仍待扩展。

`mechanics.nonholonomic` 的 [Nonholonomic.lean](lean/PhysHorizon/Nonholonomic.lean) 提供 `Constraint n r` 的 `coefficients/offset`，分别定义 `Admissible`（Av=b）、`Virtual`（Aδ=0）、`reaction`（Aᵀλ）和 `DalembertOn`（约束及实际动量导数律）。`SmoothConstraint` 加入系数／偏置的真实时空导数，推出沿实际运动的 `A a=b_t+b_q v−(A_t+A_q v)v`。乘子构造显式接收 Gram 逆矩阵及质量，检验左右逆所需条件后证明加速度相容与乘子唯一；它不是任意约束 ODE 存在定理。一般能量导数为 `−L_t+λ·b`，仅在自主／齐次条件下推出守恒。完整约束给出相应速度约束；接触约束 `ż−yẋ=0` 的生成场实际 Lie 括号不属于允许分布，且有真实 `q=(t,t,t²/2)` 解、反力和守恒量；移动约束 `v=t` 的自由粒子满足 `dE/dt=m t`，并证明 m≠0 时 t=1 不可能为零功率。无 vakonomic 等价或 Frobenius 完整分类声明。

`Lagrangian.FiniteVariation q` 保存变换的 `time/position/clockRate/positionRate`、生成元 `tau/eta` 及其时间导数；所有导数有实际见证，零参数时为原轨迹。`transformed` 的速度是 `positionRate/clockRate`，在零参数处由恒等性证明 `clockRate=1`。`finite_density_derivative` 实际推导速度修正 `deta−v dtau` 和时钟 Jacobian；`finite_to_infinitesimal` 从有限 `L dt` 准不变性及 gauge 参数导数推出无穷小恒等式，`finite_noether_conservation` 再结合 EL 和真实边界项导数推出电荷守恒。一般 family 不预设群律，也不声称在时钟奇异的参数处存在合法坐标图。

`Coordinates.translationVariation/linearVariation/boostVariation` 是实际有限变换对象。平移势不变推出动量分量守恒，正交旋转且势不变推出 `p·Aq` 守恒；`axial_rotation_group` 证明实际 `spinBasis 1` 群律，轴向电荷对应角动量。时间平移的有限不变性推出能量守恒。自由粒子 boost 使用非零 `boostGauge`，`boostBoundary` 的真实时间导数恰为此 gauge 密度，最终电荷为 `p·(tu)−(mq)·u`。有限不变性、正交性和 EL 均为量化前提，不将其默认为真。

`Canonical.positionObservable/momentumObservable` 构造真实坐标／动量观测并证明基本 Poisson 关系。`canonical_derivative_bijective` 从实际 Jacobian 保辛和非退化性证明其可逆；它不宣称任意局部正则映射全局单射。`canonical_hamiltonian_vector/transport/iff` 在 `K∘f=H` 下证明 Hamilton 向量场及真实 `mapCurve` 的方程对应，`canonical_poisson_covariance` 同时要求两组观测值对应。`kickHamiltonian H S=H∘inverseGeneratingKick S` 带实际联合导数，`dq=H_q−Hess(S)H_p`、`dp=H_p`；梯度 kick 及逆的保辛、Hamilton 双向等价和 Poisson 对应均进入目录。新增含时 kick、局部逆及保辛映射的实际体积保持见 `mechanics.phase_geometry`；一般type-II隐式母函数的局部逆及正则微分现由 `mechanics.implicit_generating` 覆盖；HamiltonFlow 从实际导数及方程推导保辛性，C¹向量场的局部解／唯一性见 `mechanics.hamilton_existence`，对初态的光滑依赖仍需另外证明。

`RigidDynamics.oriented_principal_axes/positive_oriented_principal_axes` 从实对称谱基构造 SO(3) 主轴；正定时所有主惯量为正。`cross_cofactor` 明确叉积变换的 determinant 因子，`rotation_cross` 在 det=1 下消去此因子。`rotateSpin` 保存实际角速度导数，`euler_rotation_equivalence/principal_euler_equivalence` 将惯量、角速度和力矩一起变换并证明 Euler 方程双向对应。仅正交的反射不享有相同叉积关系，已有反例。三维旋转不改变原 JSON 刚体方言的范围；五种精确 JSON 模型保持。

| 新安装目录 | 模板数 | 实际对象与保证 |
|---|---:|---|
| `mechanics.kepler_time` | 26 | `Ellipse(a,e,n)` 要求 a,n>0、0≤e<1；实际反演 `E−e sin E=nt`，构造两级导数轨迹、平方反比律、周期返回／三次方律、面积导数／积分及逆方程残差界 |
| `mechanics.time_coordinates` | 8 | `TimeMap n r` 为含时 C² 映射；速度／含混合 Hessian 的加速度、实际 L 拉回、动量／能量和 EL 双向运输；反向显式要求空间 Jacobian 的秩条件 |
| `mechanics.constrained_flow` | 9 | 扩展状态 `(t,q,v)` 的实际约束加速度场；Gram 逆及 C¹ 条件下的局部解、约束保持，状态管 Lipschitz 唯一性；接触约束实例实际证明逆和正则性并构造局部解 |
| `mechanics.impacts` | 12 | `Jump/ImpulseLaw/TautCableLaw/Restitution/Edge`，冲量积分、拉直绳互补、任意正双体质量及恢复系数的解／唯一／动量／能量损失、有限内部冲量网络、碰后 Motion |
| `mechanics.open_systems` | 3 | `VariableMass` 保存实际质量导数、带符号流量和转移速度；动量平衡↔火箭方程、正质量域内实际对数积分 |
| `mechanics.rigid_stability` | 10 | 主轴转动、守恒 defect 正二次型；最小／最大惯量轴的横向非线性稳定界；中间轴实际线性化和指数增长模态 |
| `mechanics.phase_geometry` | 10 | C¹ 保辛映射局部逆；非线性 kick／逆保持实际 Lebesgue 测度；含时 kick 和修正 Hamiltonian 的真实曲线运输；一般保辛导数的绝对 determinant=1 及域内单射映射的体积保持 |
| `mechanics.action_angle` | 5 | 谐振子正作用量局部 chart、真实导数／保辛性、H=ωJ、Hamilton 轨迹以及真实积分 `∮p dq=2πJ` |
| `mechanics.coarse_graining` | 17 | 任意有限正质量的均值／方差、非线性场闭合误差、动能分解；从微观律推导质心律与条件轨迹误差、耦合两粒子精确约化、非闭合反例、确定性／概率预测不相容 |
| `mechanics.hamilton_flow` | 12 | `Jet` 保存时空及混合实际导数；从 Hamilton 方程推导变分方程和辛配对守恒；初始恒等条件下推出保辛流，域可测且单射时推出体积保持；自由粒子实际全局流和群律 |
| `mechanics.euler_angles` | 8 | 固定 ZXZ 姿态、SO(3)、实际姿态导数、体角速度、动能范数和速度 Jacobian；det=−sin θ，奇点显式保留 |
| `mechanics.heavy_top` | 7 | 固定点对称重陀螺的真实 L=T−V 及导数、体坐标动能／几何势能、EL 等价、循环动量／能量守恒、规则域的章动有效势和匀速进动充要条件 |
| `mechanics.continuum_integral` | 7 | 真实密度积分在支配条件下求导；连续性导出固定一维控制区间边界质量通量；封闭边界质量守恒；具真实一二阶时空导数的驻波及色散／固定端点／初态 |
| `mechanics.moment_dynamics` | 15 | 两个频率 w±d 的真实粒子解及质心投影；隐藏相对位移、方差的全时段界、保留隐藏变量的精确闭合；实际宏观轨迹的位置／速度误差、零频差极限和未解析参数反例 |
| `mechanics.perturbation` | 8 | 小角度摆力残差与条件轨迹界；真实联合导数的平均化修正函数、二阶残差及 Grönwall 误差；正弦驱动的实际解与全时间比较界 |
| `mechanics.resonance` | 7 | 强迫振子的共振世俗解、非共振零初态解、实际方程／初态与给定条件下唯一性；非零共振位移 |
| `mechanics.bifurcation` | 8 | 实际叉形向量场 μx−x³，全部平衡支与分支导数、参数域、势函数和沿解的 Lyapunov 导数 |

通用参数均在命题内量化，没有默认物理容差。椭圆最小正周期现由 `mechanics.orbit_period` 覆盖，抛物线／双曲线时间解分别有独立目录；任意Cartesian初态的完备重构尚未完成。中间轴的完整非线性失稳见 `mechanics.rigid_nonlinear_escape`；作用角 chart 使用局部实角 lift。HamiltonFlow 从实际 ODE 和导数见证推导保辛性，没有将保辛性写入流对象前提；C¹场的局部存在／唯一性另有实际构造，全局延拓和对初态的光滑依赖仍是独立义务。Euler角采用ZXZ局部约定，重陀螺新增正则支求积与局部逆，但未覆盖全部转向点拼接。控制体新增多维盒面通量和移动一维区间，驻波是具体边界解；非线性稳定性新增叉形衰减及Hopf实际周期轨道／径向吸引，未宣称一般极限环分类。新内容通过全称目录接入，未扩展 JSON 模型种类或通用求解器接口。

`MomentDynamics` 构造同一微观模型的两个等质量粒子 `x±=A cos((w±d)t)`，用已有 `MassDistribution.motion` 投影得 `X=A cos(wt)cos(dt)`，隐藏变量 `Y=−A sin(wt)sin(dt)`。真实动力学为 `Ẍ=−(w²+d²)X−2wdY`、`Ÿ=−(w²+d²)Y−2wdX`；方差等于 Y² 且≤A²，无须先假设一个方差上界。对宏观运动 `x₀=A cos(wt)`，证明 `|X−x₀|≤|A|(dt)²/2` 和全时间速度界；指定 T≥0 时得到所有 0≤t≤T 的统一位置界 `|A|d²T²/2`。这是实际轨迹间的联络，不是指定状态矩的替身。未解析频差 d 的两个模型在相同保留初态下可有不同加速度；这与同一固定微观定律下的隐藏状态反例分别记录。

`CoarseGraining.center_dynamics` 从每个粒子的 `SecondLaw` 和成对反对称内力推出 `Ẍ−(a+bX+cX²)=c Var(x)`。`center_flow_bound` 再用实际宏观解、共同状态管、Lipschitz 证书、全时段方差上界及初态差推出 `gronwallBound δ K (|c|B) (t−t₀)` 的相空间误差；方差上界／管条件仍是显式待实例化前提。`coupled_center_exact` 对每条合法耦合振子解精确推出质心振子律。`equilibrium_cloud_laws` 构造 x=±1 在加速度场 x²−1 下的真实静止解，并反驳总质量 2 的朴素质心律 `2Ẍ=2(X²−1)`。

`incompatible_predictions` 证明两预测间距大于误差和时，不存在同时落入两预测带的同一观测。`incompatible_coverage` 在同一概率空间上进一步证明，此时两个覆盖声明的失败概率之和至少为 1，无独立性假设。覆盖条件和失败概率上界须另有证据；这个通用定理不自行认证实验数据或统计方法。

本轮新增目录均复用同一 `build_catalog(catalog_id, names=None)` 接口；完整预期命题冻结在源码中，以固定 Lean 声明为候选证明，逐项检查完整类型／内核／传递公理。`ResourceIndex.prepare`、`describe_theorems` 和单步前提匹配沿用既有接口。新增目录改变安装资源索引和运行时摘要；旧证书需重新执行，不能改写摘要。计数只衡量安装命题规模。

| 本轮安装目录 | 模板 | 实际命题与条件 |
|---|---:|---|
| `mechanics.constraint_domain` | 4 | 完整行秩推出Gram正定并构造实际双边逆；质量非零时约束加速度相容；实际轨迹所经开区间内满秩即可保持约束 |
| `mechanics.control_volumes` | 5 | 实际时空场的空间微分、多维盒面散度积分／局部连续性平衡；给出具有真实混合导数的空间原函数时，移动一维端点的质量导数及Reynolds相对通量 |
| `mechanics.differential_forms` | 5 | 实际交替连续多线性形式、d²=0、C²拉回自然性；真实曲线的恰当形式积分，开凸域闭一形式的势函数存在 |
| `mechanics.elastic_boundary` | 6 | 完备实Hilbert容许空间上的强制弱问题存在唯一解；强制常数／残差对偶界推出误差；固定端杆真实两级导数、应力平衡；对全实轴满足两级微分律的候选证明固定端强解唯一性 |
| `mechanics.implicit_generating` | 6 | 一般type-II母函数的真实source／target微分；混合Hessian非退化及C¹条件推出局部逆和诱导微分保辛，未将保辛性作为前提 |
| `mechanics.hamilton_existence` | 4 | 实际Hamilton场C¹时的局部解、局部唯一／唯一解芽和共同邻域解族；不含对初态的光滑依赖 |
| `mechanics.manifold_dynamics` | 5 | Mathlib图册／带角模型／切空间上的实际向量场；无边界流形的局部运动存在／唯一及区间唯一性，零场定常解；未保证全局完备性 |
| `mechanics.memory_link` | 9 | 从真实耦合Motion消元得到历史卷积；应用于两粒子质心投影，给定状态包络推出记忆界；三阶中心矩恒等式／三次力闭合及同均值方差不同偏度反例 |
| `mechanics.rigid_nonlinear_escape` | 10 | 为任意严格递增正主惯量构造完整Euler方程的非线性解；初扰动可任意小，未来离开固定邻域。轴向角速度采用单位归一化 |
| `mechanics.nonlinear_stability` | 8 | 实际解的指数能量界、负参数叉形系统非线性渐近衰减；Hopf标准形半径方程、真实周期轨道／周期和环带内径向吸引 |
| `mechanics.orbit_period` | 4 | 椭圆偏近点角严格单调、排除较早位置返回，得到最小正轨道周期 |
| `mechanics.parabolic_kepler` | 12 | Barker三次时钟的实际逆、两级时间导数；q,n>0时全实时间无碰撞平方反比运动，比能量为零，μ=2q³n² |
| `mechanics.spectral_floquet` | 10 | 谱能量界、Rayleigh局部极值为模态；实际可逆基解矩阵的monodromy／解运输；给定实B并检查exp(TB)=F(T)后推出Floquet分解及周期因子，另有标量完整实例 |
| `mechanics.strain_compatibility` | 3 | 位移对象具有实际三阶导数和偏导对称见证；推导应变两级导数及Saint-Venant必要相容条件，不宣称任意域全局充分性 |
| `mechanics.top_quadrature` | 10 | 重陀螺循环量与能量→高度三次式／许可域／转向点；循环角速度重构，P(u)>0的正则支求积、实际时钟及局部逆 |
| `mechanics.hyperbolic_kepler` | 15 | a,n>0、e>1时严格反演e sinh u−u=nt；实际两级轨迹全时间无碰撞、μ=a³n²的Kepler定律和比能量a²n²/2 |

新增Lean对象的参数使用实数、有限维空间或抽象Hilbert空间；物理单位与坐标归一化由应用上下文解释，不宣称每个通用Lean定理都经过JSON单位检查。原JSON模型仍为五种；目录请求认证的是完整通用命题，不是任意新参数的数值求解器。具体强杆解、非线性失稳、轨道、盒面通量、隐式母函数、真实位移和记忆投影等在独立实例中进一步实例化。准确实现及剩余内容见[力学范围](docs/textbooks/textbook-mechanics.md)。

### 4.20 精确教材模型

方言 `physhorizon.textbook_models/0.1`，插件 `mechanics.textbook_models`，检查器 `lean4.textbook_models`，statement 为 `exact_textbook_law_and_observables.v1`。实现见 [textbook_models.py](src/physhorizon/textbook_models.py)。

```python
build_textbook_model(model_id: str, parameters: dict, duration="3") -> Bundle
package_payload(model_id: str) -> dict
TextbookModelsLink(implementation_digest).validate(bundle) -> dict
```

参数无默认值，必须恰为所选模型的字段集，物理值为 Exact／SI／model_specification；未提供或值为 Unknown／Interval 时不取中点或补零，当前实例化器要求精确输入。builder 的 duration 只是示例默认区间，交换工件总有显式 `[0,T]`、`T≥0` 秒，不是精度容差。

| model_id | parameters：字段及单位 | 关系条件 |
|---|---|---|
| `coupled_pair` | `mass:kg,stiffness/coupling:N/m,omega_symmetric/omega_antisymmetric:s^-1,cos_symmetric/sin_symmetric/cos_antisymmetric/sin_antisymmetric:m` | m,k,ω₁,ω₂>0,c≥0,mω₁²=k,mω₂²=k+2c |
| `symmetric_top` | `equatorial_inertia/axial_inertia:kg*m^2,precession_rate/transverse_spin/axial_spin:s^-1` | a,c>0,c≤2a,aν=(c−a)ω₃；ν 为体角速度分量频率 |
| `circular_kepler` | `radius:m,angular_frequency:s^-1,gravitational_parameter:m^3/s^2` | R,μ>0,μ=R³ω²；允许反向公转 |
| `free_hamilton_jacobi` | `mass:kg,momentum:kg*m/s,initial_position:m` | m>0，安装的自由 H／主函数与仿射特征线 |
| `noether_oscillator` | `mass:kg,stiffness:N/m,angular_frequency:s^-1,cos_amplitude/sin_amplitude:m` | m,k,ω>0,k=mω²，时间生成元1、空间生成元0、gauge0 |

工件图：source→scenario→model_context；package；domain(context)；horizon(context,domain,package)；model(context,horizon,package)；claim(context,domain,model,package)；acceptance(context)；request。Scenario 为同一 `system:physical_system`、source_refs 和独立 parameter_slots；builder 保留全 Unknown。Context 字段 `scenario_ref,source_refs,model_id,unit_system:"SI",reference_structure:"inertial_euclidean_time",parameters`。Horizon 字段 `context_ref,domain_ref,package_ref,model_id,laws,scope:"exact_specified_model"`；laws 与安装 Package 精确相等。

Model 字段 `context_ref,horizon_ref,package_ref,representation,parameters_ref,time_origin:"0"`。Claim 固定 `theorem_id:"exact_model_instance",checker_id,statement_id,premise_refs:[]` 及 context/model/domain/package refs；request 为 `plugin_id,context_ref,model_ref,package_ref,claim_ref,acceptance_ref,observables:[]`。Acceptance 为 `formal_theorems,error_limits:{}`，全部引用固定 digest。定律、解析表示、时间原点、单位、参考结构或来源变更须重建相应工件。

输出 `textbook_model` 包含 `model_id,model_ref,horizon_ref,domain_ref,solution_semantics:"exact_real_functions_with_derivative_witnesses",conserved_observables,certificate_result:{execution_state,verdict}`。每个 observable 为 `{value:exact_string,unit}`；其数值与实际方程、参数／域条件和 SI 类型在同一 Expected 内审核。缺 checker 时结构检查 pass、law_instantiation／derivation pending、certificate_result.verdict=null，计算常数不自动获得已证状态；改来源后旧记录 stale。五类模型的精确输出和可重建样例见 [教材记录](docs/textbooks/textbook-mechanics.md)及 [build_bundle.py](examples/textbook_mechanics/build_bundle.py)。

### 4.21 有限粒子—矩的跨视域联络

方言 `physhorizon.finite_moment_projection/0.1`，插件 `mechanics.finite_moment_projection`，checker `lean4.finite_moment_projection`，statement `mass_moments_and_quadratic_closure.v1`。实现 [coarse_graining.py](src/physhorizon/coarse_graining.py)，证明 [CoarseGraining.lean](lean/PhysHorizon/CoarseGraining.lean)，[可运行说明](examples/coarse_graining/README.md)。

```python
build_projection(masses, positions, velocities, field, limits=None) -> Bundle
package_payload() -> dict
FiniteMomentLink(implementation_digest).validate(bundle) -> dict
LeanFiniteMomentChecker(backend=None)
```

全部数组为精确字符串列表；粒子数 1…16，每项质量>0，位置／速度同长。`field=[a,b,c]` 表示加速度 `a+bx+cx²`，系数单位依次 `m/s^2,s^-2,m^-1*s^-2`。质量／位置／速度单位为 kg／m／m/s。系统不选物理参数或验收阈值。1…16是当前具体JSON编码器的接口上限，不是通用有限粒子Lean定理的上限；4／8／16粒子的非线性外场具体实例已逐一通过真实Lean验收与重放。

| kind | payload 字段及固定语义 |
|---|---|
| `scenario` | `source_refs,entities:[{id:"system",sort:"physical_system"}],parameter_slots`；masses/positions/velocities/external_field 的原值由 builder 保留为 Unknown |
| `model_context` | `scenario_ref,source_refs,entity_id:"system",frame:"inertial_cartesian_1d",unit_system:"SI",assumptions:[positive_fixed_masses,inertial_cartesian_1d,quadratic_external_acceleration]` |
| `physical_state` | `context_ref,masses:ExactQuantity[],positions:ExactQuantity[],velocities:ExactQuantity[]` |
| `physical_field` | `context_ref,coefficients:ExactQuantity[3]` |
| `domain` | `context_ref,state_ref,semantics:"specified_microstate"` |
| `horizon` | `context_ref,package_ref,domain_ref,retained_state`；微观为 all_particle_positions/all_particle_velocities，宏观为 center_position/center_velocity |
| `model_view` | `context_ref,horizon_ref,state_ref,field_ref,entity_id,representation`；源 finite_particles，目标 mass_center_point |
| `horizon_link` | context/source_view/target_view/package/domain refs、`plugin_id,claim_ref,observable_alignment:"same_entity_state_mass_weighted"` |
| `claim` | 同一组 refs、`theorem_id:"moment_projection",checker_id,statement_id,premise_refs:[]` |
| `evaluation_request` | `plugin_id,context_ref,source_view_ref,target_view_ref,link_ref,acceptance_ref,observables:[acceleration,kinetic_energy]` |

两视图必须指向相同实体、精确状态／场／域／Package。字段错配、单位错误、非正质量或把指定状态域换成全时段都会被拒绝。所有引用均固定工件 digest。当前方言认证指定微观状态的观测约化；时间演化由 4.19 的完整动力学定理单独验收。

输出 `moment_projection` 包含 `semantics:"specified_microstate",certificate_result,moments,retained_observables,conditional_dynamics`。moments 为精确字符串：total_mass、center_position/velocity、position/velocity_variance、micro/macro_acceleration、signed closure、micro/bulk/internal_energy。实际 Lean 命题同时核对这些数值、`closure=c Var(x)`、动能分解和加速度绝对误差，不以 Python 计算或哈希替代证明。

生成两个 `ErrorContract`：加速度绝对误差（m/s²）和质心表示丢失的内部动能（J）。`limits=None` 仅报告保证；传入 limits 必须显式包含 acceleration 与 kinetic_energy，严格预算 fail 保留已证明的联络 pass。缺 Lean 时独立 model_consistency／精确 numeric_enclosure 可 pass，law_instantiation／derivation／horizon_link pending。证书及重放沿用公共接口。

### 4.22 公共力学模型、理论配置与独立候选

实现：[profiles.py](src/physhorizon/profiles.py)、[mechanical_models.py](src/physhorizon/mechanical_models.py)、[MechanicalModels.lean](lean/PhysHorizon/MechanicalModels.lean)。新方言 `physhorizon.mechanical_model/0.1`，插件 `mechanics.core_models`、检查器 `lean4.mechanical_model`。旧构造器和方言继续可用，常力／弹簧适配器的输入语义未变；两者已复用公共配置展开及实际 `Model.realizes` 检查。

```python
from physhorizon import TheoryProfile, newtonian, MechanicalScene, MechanicalModel

newtonian(**overrides) -> TheoryProfile
TheoryProfile.from_dict(value) -> TheoryProfile
profile.to_dict() -> dict
profile.choices -> dict
profile.digest -> str
profile.derive(**overrides) -> TheoryProfile

MechanicalScene.create(text, entity_ids=("body",), parameters=None) -> MechanicalScene
MechanicalScene.from_dict(value) -> MechanicalScene
scene.to_dict() -> dict
scene.artifacts -> tuple[Artifact, Artifact]  # 原 source 与 scenario

profile.particle(scene, entity_id, *, mass=None, position=None, velocity=None, law=None) -> MechanicalModel
profile.particles(scene, particles) -> MechanicalModel
MechanicalModel.from_dict(value) -> MechanicalModel
model.to_dict() -> dict
model.digest -> str
model.artifacts -> tuple[Artifact, ...]       # 定义，不含候选或验收请求
model.missing_parameters -> tuple[str, ...]
model.request(*, duration, candidate=None) -> Bundle
```

`TheoryProfile` 固定 `profile_id=mechanics.newtonian`、`version=0.1.0`，保存 `defaults/overrides/choices/adoption`。默认展开为 `spacetime=galilean, dimension=3, frame=inertial_cartesian, reference_frame_id=laboratory, unit_system=SI`；dimension 可覆盖为 1..4，参考标识可自定。其余时空／参考／单位组合尚无此 JSON 编译器，明确拒绝；参考标识是所选惯性结构的名称，不据标签将任意观察者判为惯性。物理质量、力、速度、初态和验收容差没有默认数值。

Scene 保存原始文字，不解析文字中的事实。实体为 distinct `physical_body`；默认质量、位置、速度、力槽是 Unknown。`parameters` 为 `entity_id.mass/position/velocity/force/stiffness` 等有来源的数量槽映射：值为现有 `Exact/Interval/Unknown` tagged quantity，向量用数组；本方言不接收非空关系断言，通用关系语义继续使用第 4.8 节接口。定义时按所选维数／单位检查被绑定槽；已知槽可直接采用，显式建模值与之矛盾时报 `scenario_conflict`。区间不取中点，精确值须落在所记录区间内；原 Scenario 及来源工件保留原字节和摘要。

每个粒子定义保存 `entity_id,mass,position,velocity,law,binding_origins`。质量可给精确字符串／Fraction／tagged quantity，位置和速度可给同维精确分量数组，也可保留 Unknown。模型数量另支持 `{"kind":"Symbolic","name":"m","unit":"kg"}`，只保存符号定义，不增加一般符号量运行时。law 为 `{"kind":"Unknown"}`、`{"kind":"constant","force":[...]}` 或 `{"kind":"hooke","stiffness":"3"}`；Hooke 模型要求正质量／正刚度。`binding_origins` 区分 scenario、model_specification、unresolved。模型初态取所选坐标时间 0，定律域为全实时间；请求 `[0,T]` 是本次观测窗口。高级 Lean 构造器另支持任意时域和场景谓词。

定义的六个工件是 `source/scenario/profile/context/horizon/model`。未给定质量、初态或定律时仍可序列化、引用这些定义；`missing_parameters` 列出 `0.mass/0.position/0.velocity/0.law` 等未能精确实例化的路径。定义自身不产生已证结果，调用 `request` 缺参数时报 `missing_parameter`。

`request` 增加 `domain/candidate/claim/acceptance/request`，共 11 个工件。candidate 单独引用 model；model 不回指 candidate。省略 candidate 时用已有解析构造生成候选，仍必须实际验证；给定 candidate 时只检查形状和构造范围，不预先认定其满足定律／初态。单体常力候选为 `bodies:[{kind:"constant_acceleration",position:[...],velocity:[...],acceleration:[...]}]`；弹簧候选为 `bodies:[{kind:"harmonic",position:[...],velocity:[...],frequency_squared:"3/2"}]`，均为精确字符串分量。后者由 Lean 的实际 `sqrt` 语义处理任意正有理 `k/m`，不要求用户预给频率或把无理数近似为小数。

单体完整预期命题包含：候选实现原模型、合法解非空、所有合法解在请求窗口的位置／速度唯一、同一 Context 下 Newton／Lagrange／Hamilton 模型实现双向对应、能量守恒、候选对应既有 `Bodies.PointParticle` 对象，以及所选 Cartesian 基准的实际惯性性质。证明复用原 `constantForce/harmonic`、初态、唯一性、自然 L／H 及公共构造，不从候选反写初态或定律。

`particles` 允许 1..16 个不同来源实体，Lean 使用已有正质量 `MassDistribution`。JSON 请求目前仅编译各粒子的恒定外力；实际检查各运动和微观初态、质心初态、原模型实现／非空、目标质心模型实现、观测行为包含与所有合法微观运动的质心定律。其他力族可保存为有限系统定义，缺少已安装闭合时 request 报 `unsupported_closure`，不假定质心自治。

公共 Lean 构造器按类型参数化：`Context.withLaws/pullback/restrict`；`Particle` 是质量、域、力函数组成的**问题规格**，`Particle.model` 以所有 `Motion` 为候选状态，`Particle.asObject` 复用既有物理对象；`naturalParticle`、`lagrangeModel`、`hamiltonModel` 及四个双向 `Refinement` 构造共享场景、初态和观测。Hamilton 表示使用真实联合导数的 `Canonical.Observable` 与实际动量曲线。`ParticleSystem` 接受依赖全部微观运动的一般力；`centerRefinement` 要求实际合力闭合证明，`certify` 另要求合法状态非空。一般力、势能、场景、观测与时域可直接在 Lean 中实例化，不要求新增 JSON 方言或目录条目。`Motion/Vec` 已下沉到独立 [Kinematics.lean](lean/PhysHorizon/Kinematics.lean)，保留原 `Newton` 命名空间和导入兼容。

验收 profile 固定为无阈值的 `formal_theorems`。结构／配置通过与证明结果分开；错候选保留结构 pass，Lean 拒绝证明。证据绑定所有工件、编译源码、检查器和环境；修改配置重绑下游，使旧证据 stale。资源入口 `mechanics.core_models/adapter` 可由 `prepare` 接收 `definition,duration` 和可选 `candidate`；只构造 Bundle。`mechanics.newtonian/profile` 为配置发现条目，不是证明。

完整样例与定义：[构建器](examples/mechanical_models/build_bundle.py)、[常力](examples/mechanical_models/uniform.bundle.json)、[弹簧](examples/mechanical_models/spring.bundle.json)、[有限粒子](examples/mechanical_models/particles.bundle.json)、[未知定义](examples/mechanical_models/unknown.definition.json)。实际证据见[公共模型实验](docs/experiments/core_models.md)。

### 4.23 可组合物体、约束和观察系

实现：[MechanicalComposition.lean](lean/PhysHorizon/MechanicalComposition.lean)、[构件](src/physhorizon/mechanics_components.py)、[模型与编译](src/physhorizon/composed_mechanics.py)。新增方言 `physhorizon.mechanical_composition/0.1`，沿用 `mechanics.core_models` 与 `lean4.mechanical_model`；原方言与样例字节保持。根包导出：

```python
Observer.cartesian(*, dimension=3, origin, velocity, acceleration, basis=None) -> Observer
Observer.axial(*, origin, velocity, acceleration, angular_rate) -> Observer
AffineConstraint.create(coefficients, velocity, *, position=None) -> AffineConstraint
Observer.from_dict(value) -> Observer
AffineConstraint.from_dict(value) -> AffineConstraint
component.to_dict() -> dict
component.digest -> str
component.missing_parameters -> tuple[str, ...]

profile.rigid_body(scene, entity_id, *, masses=None, points=None,
    position=None, velocity=None, angular_velocity=None, force=None, torque=None) -> RigidModel
model.constrained(constraint) -> ComposedModel
model.observed_by(observer) -> ComposedModel
RigidModel.from_dict(value) -> RigidModel
ComposedModel.from_dict(value) -> ComposedModel
model.to_dict() -> dict
model.digest -> str
model.artifacts -> tuple[Artifact, ...]
model.missing_parameters -> tuple[str, ...]
model.request(*, duration, candidate=None) -> Bundle
```

上述定义不可变，保留同一 `MechanicalScene` 的原 source/scenario 工件；基准仍由理论配置指定。
observer 是相对于该基准的独立坐标选择，不把 `profile.frame` 改成非惯性标签。
`cartesian` 明确给出原点初始位置／速度／恒加速度，basis 为1..4维精确常正交矩阵，省略只选择单位基。
`axial` 为三维绕z轴恒角速度的可微旋转；角速度单位 `s^-1`。
原点物理量不默认零，允许 Unknown、Interval、Symbolic；缺少精确值时保留定义，具体请求报missing。
惯性或非惯性由实际 `Frame` 运动性质证明。

仿射约束为 `A v=b`，可另给 `A q=c+t b`。`coefficients` 是无量纲常矩阵，1≤行数≤维数≤4且行独立；
`velocity` 是m/s分量，`position` 是m分量。`position=None` 明确表示仅速度约束；显式Unknown则表示位置条件待定。
给定位置条件时模型保留初态限制并证明全请求窗口的位置条件；不只保留求导后的速度方程。
独立反力乘子属于 `ConstrainedMotion=Motion×(time→multipliers)` 的未知状态。
Python当前将其与**常外力质点**组合，候选逆和乘子由精确有理算法提出，再由Lean检查Gram双边逆、
约束与反力平衡，并对所有合法状态推出乘子及区间轨迹唯一性。
检查Newton–d’Alembert对应、反力功率和能量平衡；移动约束不被误标为能量守恒。

两种调用顺序给出同一规范定义：`particle.constrained(C).observed_by(f)` 与
`particle.observed_by(f).constrained(C)`。约束最初写在基准系中，随后与力、反力一起变换；
Lean证明任意合法运动的双向实现和共享基准观测下的行为相等。
已有构件再次添加时报 `duplicate_constraint/duplicate_observer`，不默默覆盖。
有限粒子系的组合尚走原质心接口；弹簧＋约束的具体候选编译报 `unsupported_constraint_force`。
通用Lean构造器可独立支持任意力、一般光滑速度约束和参考系。

刚体规格 `Rigid` 复用已有正质量 `MassDistribution` 和 `Bodies.RigidBody`。
Python要求三维、1..16个正材料质量、互异且质量中心为零的参考坐标；不会偷偷重定质心。
`position/velocity/angular_velocity` 是零时刻质心位置、速度和体坐标角速度，force 为基准系恒外力，
torque 为恒体坐标力矩；材料、初态和定律可以未决，定义中没有解的姿态。
`RigidMotion=Frame3×Spin`，合法状态要求SO(3)、姿态导数与角速度兼容、质心Newton及体坐标Euler方程。
实际 `Rigid.balance_iff` 建立与基准系角动量导数的等价，`centerRefinement` 要求合力闭合。
刚体→质心→观察系通过原 `Refinement.comp` 组合，联络观测限于质心位置／速度。
一般刚体运动可直接在Lean中定义；Python只提出恒质心加速度及稳态轴向旋转候选，并检查其力矩与初角速度。
不承诺任意刚体ODE求解或完整姿态唯一性。刚体接触／滚动需要姿态空间约束；直接套质点约束报
`unsupported_rigid_constraint`。

新定义有6个基本工件，每个构件另加 `constraint/observer`；请求再加5个工件，因此共11..13个。
context 记录精确组合定义并引用独立source/scenario；model不依赖candidate。
claim 固定 `statement_id=composed_mechanics_realization_refinements.v1`，绑定context/model/candidate/domain/profile，
acceptance仍是无阈值的formal_theorems。独立结构检查与Lean结果分开；错误候选是completed／lean_rejected_candidate，
不把错误模型的空状态集当作成功证明。修改任一构件改变下游绑定，旧证据stale。

候选为单粒子的 `bodies:[...]` 或刚体 `body:{kind:"axial_rigid",position:[...],velocity:[...],acceleration:[...],angular_rate:"..."}`。
约束候选另含 `multipliers:[...]` 和 `gram_inverse:[[...]]`；观察系候选另含
`observer_acceleration_at_zero:[...]`，必须与真实变换导数一致。仅检形状和精确数格式不视作物理验证。
`mechanics.core_models/adapter` 的prepare入口接受原MechanicalModel及新RigidModel／ComposedModel定义，不运行Agent或外部求解器。

`mechanics.composition` 暴露8项**完整量化命题**：observe/lift互逆、力律联络、约束联络、反力联络、
受约束定律联络、仿射乘子唯一性、位置约束积分及刚体角动量平衡等价。
其余Refinement构造器可直接由Lean import复用；不把非命题构造器充作目录定理。
样例见[构建器](examples/composable_mechanics/build_bundle.py)，实际证明、重放及10项拒绝见
[实验](docs/experiments/composed_mechanics.md)。

### 4.24 力学全局运动、事件、几何与连续体输运

开发版0.23.0新增 [mechanics_transport_catalog.py](src/physhorizon/mechanics_transport_catalog.py)
中的22个目录、149个完整命题。复用 `physhorizon.theory_catalog/0.1`、
`library.installed_theory` 和 `lean4.installed_theory`，不增加 JSON 执行源码入口或默认容差。

| 目录（均以 `mechanics.` 为前缀） | 模板数 | 实际对象和结论 |
|---|---:|---|
| `linear_dynamics` | 9 | 实Banach空间上连续线性算子的指数流、全时间存在唯一、群律／逆、初态导数与稳定界、局部解延拓 |
| `linear_hamilton` | 6 | 由真实算子指数构造HamiltonFlow.Jet及混合导数，检查实际场等于线性算子后推导保辛、体积保持及所有解表示 |
| `global_dynamics` | 3 | 真实无边界流形上C¹场的区间拼接；统一正局部寿命前提下全局存在唯一及局部运动延拓 |
| `rolling_disk` | 6 | 位置相关滚动约束、全域秩；非零偏航的圆周运动与零偏航直线运动、d’Alembert和理想反力零功率 |
| `rigid_quadrature` | 7 | 一般非对称自由Euler运动的两守恒量、四次约化方程、符号分支重构、许可域／转向及正则椭圆积分时钟 |
| `kepler_initial` | 6 | 任意非碰撞Cartesian初态的局部存在／唯一、初态不变量与圆锥分类、轨道平面 |
| `radial_collision` | 6 | `r=a(T−t)^(2/3)` 在t<T的真实两级导数、平方反比律、向内运动和有限碰撞极限；不在奇点声称运动光滑 |
| `scattering` | 3 | 真实碰撞参数（impact parameter）导数与立体角Jacobian推出Rutherford公式；偏心率／半散射角关系作为显式前提，前向奇点排除 |
| `collision_history` | 10 | 复用Impacts双体律，定义有全区间排序检查的弹道飞行／接触／事件；有限历史的动量与耗能组合、首次接触及碰后分离 |
| `hj_complete` | 7 | 主函数参数族、参数导数与混合微分；HJ PDE推出参数化方程、β守恒；β常量及混合微分单射推出速度与Hamilton提升，构造自由粒子完全积分实例 |
| `integrable_dynamics` | 5 | 任意有限维H(J)及实际梯度，构造全局运动／群律、作用量守恒和所有解表示；角坐标为实数lift |
| `invariant_torus` | 10 | 参数化映射的真实导数／不变轨道、残差到实际轨迹界、有限Fourier同调方程及小除数界／共振障碍；周期／嵌入另需证明 |
| `contact_geometry` | 7 | 标准T*Q×ℝ的真实一形式微分、接触平面Levi非退化、Reeb存在唯一和正则kick的严格接触提升 |
| `nonlinear_orbits` | 14 | Duffing真实同宿轨道／零能量、位置与速度在正负无穷趋零；logistic倍角迭代及零点附近任意小初扰动分离 |
| `compatible_strain` | 5 | 与旧位移导出的同一应变接口；开凸域Saint-Venant相容条件实际构造旋转势、位移及指定对称梯度，必要方向也复用旧结构 |
| `fluid_transport` | 8 | 可压缩动量守恒形式、真实二阶速度的动能输运／黏性耗散、二维矩形Stokes及材料水平集条件 |
| `viscous_channel` | 3 | 一般Couette–Poiseuille速度／压强及真实NS，两个无滑移墙面、精确积分流量 |
| `material_transport` | 9 | 三维Deformation的真实时空／混合导数、det求导及连续性；参考域质量、积分换元、物理移动域质量守恒和Reynolds积分求导 |
| `dilation_transport` | 7 | 非零膨胀体、指数密度、实际正Jacobian、单射与连续性，证明物理像域上的质量积分不变 |
| `rotating_fluid` | 5 | 旋转液体真实NS、抛物自由表面的运动学／动力学条件、涡量2ω与高度公式 |
| `conjugate_dynamics` | 6 | 复用正则kick／逆和H(J)构造非线性全局运动、初态／群／逆、双向解对应和观测的Poisson演化运输 |
| `cauchy_transport` | 7 | 一般可微Cauchy应力、本构未定的动量／内能对象，真实应力功率分解和可压缩总能量守恒形式，压力应力到Euler律的等价 |

通用调用签名保持：

```python
build_catalog(catalog_id, names=None) -> Bundle
index = installed_index()
index.prepare("mechanics.viscous_channel/flux", {}) -> Bundle
describe_theorems(index, resource_ids, backend=None) -> dict
evaluate(bundle, registry=None) -> dict
replay(bundle, assessment, registry=None) -> dict
```

具体可运行实例见 [mechanics_library.py](examples/tutorials/mechanics_library.py) 和配对的
[英文](site_docs/tutorials/mechanics-library.md)／[中文教程](site_docs/tutorials/mechanics-library.zh.md)。
目录请求证明完整参数化命题；具体实例由本地Lean代码代入并消解前提。
`ResourceIndex.prepare` 不求解未知条件，`match_theorem` 保留未消解义务。
缺后端时 `theory_catalog.claims` 保留pending结果，`theorem_certificates=[]`，不生成未检查证书。

单位与坐标的解释属于应用上下文；通用Lean目录不暗含每个实数参数都经过JSON单位检查。
本轮不扩展 `MechanicalModel.request` 的有限候选编译范围，滚动／连续碰撞／连续体实例
通过上述目录和本地Lean组合使用。KAM迭代存在、完整Cartesian圆锥重构、全部陀螺转向拼接、
一般流形Stokes及有界域Sobolev弱弹性并未由这些较窄定理代替；全空间Korn补证见第4.25节。

### 4.25 真实散射渐近与Korn分析

开发版0.23.0继续增加两个目录、26个完整命题，冻结于
[mechanics_analysis_catalog.py](src/physhorizon/mechanics_analysis_catalog.py)。
调用仍使用第4.24节的build_catalog／installed_index／describe_theorems／evaluate／replay，
没有新JSON方言、求解器、默认误差或Agent。所有量词与必要前提由独立完整类型检查。

- `mechanics.hyperbolic_scattering`（13项）复用HyperbolicKepler.Data的a>0、e>1、n>0，
  对同一真实Kepler运动证明t→±∞的速度极限、极限速率an和角动量。散射角定义为
  两个极限速度的归一化内积之arccos；证明θ=2arcsin(1/e)、sin(θ/2)=1/e及正余弦。
  碰撞参数由|h|/v∞恢复为a√(e²−1)，进一步证明b=a cot(θ/2)、μ/v∞²=a和Rutherford截面。
  半角关系和极限本身都不是输入前提。当前使用已构造的吸引型平面双曲线分支；
  任意Cartesian初态到该标准支的全局坐标重构、排斥势轨道和量子截面不是本命题。
- `mechanics.korn`（13项）使用任意有限维Rⁿ上的Schwartz位移分量及真实方向导数，
  以二阶导数交换和两次分部积分证明交叉积分恒等式，推导
  2∫|sym∇u|²=∫|∇u|²+∫|div u|²及∫|∇u|²≤2∫|sym∇u|²。
  gradientL2把真实光滑梯度映射到有限L²矩阵；AdmissibleGradient是其像的拓扑闭包，
  没有把Korn估计写进定义。连续性将恒等式及不等式延拓至此闭包。
  μ>0、λ≥0下进一步导出Lamé能量≥μ∫|∇u|²，光滑与闭包版本分别公开。
  这是全空间齐次梯度完成空间的结论，不等同于任意有界域的迹／Poincaré／弱位移边值存在。

源码：[HyperbolicScattering.lean](lean/PhysHorizon/HyperbolicScattering.lean)和
[Korn.lean](lean/PhysHorizon/Korn.lean)。两个可重建请求位于examples/textbook_mechanics/。
回归额外检查a=2、e=5/4、n=3时的入射速度(24/5,18/5,0)、出射速度(−24/5,18/5,0)、
半角正弦4/5、碰撞参数3/2，以及三维Korn／Lamé和L²闭包。
错误速度方向、错误半角、负Lamé系数冒充正系数、任意L²矩阵冒充位移梯度及删除必要前提均独立提交检查。
错误证明被拒绝的状态为completed／inconclusive，不解释为反命题已证。

### 4.26 电动力学基础与可组合联络（开发版0.24.0）

新增 `Electromagnetism.lean` 与 `ElectromagneticExamples.lean`，沿用
`physhorizon.theory_catalog/0.1`、`library.installed_theory` 与
`lean4.installed_theory`，不增加JSON可执行源码、Agent或新求解器。
五个 `electromagnetism.*` 目录合计28个独立完整命题；全库805模板／741力学、
98声明模块、1280项可发现资源。0.24.0已发布到PyPI，源码标签v0.24.0。

| Lean对象／入口 | 实际语义 |
|---|---|
| `Event` | 复用 `Continuum.SpaceTime 3 = ℝ × Vec 3`，固定右手笛卡尔图中的时间／空间坐标 |
| `Scalar`, `Vector` | `value : Event → ℝ`及实际`ContDiff ℝ ∞`证明；向量为三个标量场 |
| `directional/dt/dx/grad/div/curl` | 从实际Fréchet导数构造并闭合于光滑场；混合偏导交换、旋度散度和梯度旋度已证 |
| `Field/Source/Excitation` | E、B／电荷密度rho、电流J／D、H独立对象；没有把未知场／源补成零 |
| `Medium` | 正的常数epsilon、mu，显式本构D=epsilon E、H=B/mu；一般本构可直接给Excitation |
| `MaxwellOn F G S D` | div D=rho、div B=0、curl E=-dt B、curl H=J+dt D四个定义域上的定律谓词 |
| `model` | Scenario、assumptions、horizon、source、medium、domain与observe构造已有`Model Field O`，不包含候选解 |
| `Potential.field/gauge` | E=-grad phi-dt A、B=curl A；phi'=phi-dt chi、A'=A+grad chi，实际E/B不变 |
| `SteadyOn/StaticOn` | 显式定常条件与静态四方程；没有从模型名称自动删除位移电流 |
| `steadyModel/staticModel` | 保留base的场景、假设、Horizon、原定律、观测，再合取定常及相应电磁定律 |
| `steadyToStatic/staticToSteady` | 两个实际`Modeling.Refinement`，复用原有联络组合与行为包含定理 |
| `inductionView/inductionApproximation` | 同一Potential状态、同一分量和事件，Horizon显式含`abs(dt A_i) ≤ eps`；返回已有`Modeling.Approximation` |
| `laplacian/PoissonOn` | 静电Gauss与`-epsilon*laplacian(phi)=rho`的实际等价；不替代既有1D Poisson数值方言 |
| `lorentz/lorentzLaw/lorentzParticle` | q(E+v×B)及质点定律；复用公共`MechanicalModels.Particle 3`；ChargedParticle装饰已有PointParticle |
| `Interface.BoundaryOn` | 显式单位法向和两侧迹上的D/B法向、E/H切向跳跃；面电荷／面电流独立 |

`maxwell_charge_conservation` 在**开域**的Maxwell前提下证明`dt rho+div J=0`，
没有把守恒结论当作输入。`poynting_balance` 对常数各向同性介质证明
`dt u+div(E×H)+J·E=0`。`lorentz_power/charged_kinetic_power`复用Newton能量导数，
证明磁力不做功及带电质点的电场功率。静态与动态模型联络保留原定律。

感应近似是**固定势／规范表示下的观测近似**：电场分量误差精确为`abs(dt A_i)`，
电场力误差精确为`abs(q)*abs(dt A_i)`；eps为调用者的符号界，没有预设容差。
近似目标没有自动满足完整静态Maxwell的保证；势拆分误差不宣称规范不变。
磁场力改变时须另给相应误差联络。

五个目录为 `electromagnetism.maxwell/potentials/horizon_links/charged_particle/examples`；
沿用`build_catalog`、`installed_index().prepare`、实际类型导出、验收及新后端重放。
具体例子含任意幅值／波数且满足epsilon*mu*c²=1的非零平面波、匀强场、
带面电荷平面、匀强电场中的Newton轨迹、纯磁场能量守恒和非零感应误差。
独立期望命题、证明候选和缺前提／错误候选检查见
[电动力学测试](tests/test_electromagnetism.py)及[可运行教程](examples/tutorials/electromagnetism.py)。

本批边界：光滑场、固定坐标和显式SI解释；Lean实数本身不携带量纲，JSON目录只验
全称命题，不接受任意场网格输入。界面两侧迹显式给出，未证明分布Maxwell到跳跃定律
或一般迹存在；没有一般边值解／数值Maxwell后端、任意介质能量定理、自洽奇异点电荷、
辐射反作用、相对论协变、一般流形或规范束。上述为按需求扩展边界，不列为必须穷尽的模板。

## 5. 验收与状态

```text
AcceptanceSpec.payload {
  context_ref,
  evidence_profile,
  required_dimensions: string[],
  error_limits: { <requested_observable>: ExactQuantity[matching_unit], ... },
  interval_rule: "contained_disjoint_overlap",
  aggregation_rule: "all_required_pass"
}

CheckResult {
  execution_state: pending | completed | unsupported | stale,
  verdict: pass | fail | inconclusive | null,
  details: object,
  evidence_refs: string[]
}
```

`completed` 必须有 verdict，其余状态 verdict 为 null。错误输入抛 `ValidationError`，不伪造为物理命题的 `fail`。当前输入输出均没有永久的全局未验证状态。

| evidence_profile | 必需维度；可以额外添加，不能删去 |
|---|---|
| `scoped_formal_and_numeric` | `model_consistency, law_instantiation, derivation, horizon_link, numeric_enclosure, error_budget` |
| `numeric_contract_only` | `numeric_enclosure, error_budget_given_dependency_claims` |
| `formal_guarantees` | `model_consistency, law_instantiation, derivation, horizon_link, numeric_enclosure`；error_limits={} |
| `numeric_guarantees` | `numeric_enclosure`；error_limits={} |
| `formal_theorems` | `model_consistency, law_instantiation, derivation`；无数值观测、error_limits={} |

`formal_guarantees/numeric_guarantees/formal_theorems` 不允许 required_dimensions 包含预算维度；没有容差时不生成预算判定，也不使用默认容差。定量误差保证来自模型与定理，不随验收门槛改变。旧预算 profile 仍要求每个请求观测有显式阈值。

```python
policy(context_id, units: dict[str, str], limits=None, formal=True) -> dict
with_acceptance(bundle, payload) -> Bundle
```

`policy` 默认 limits=None，为 formal_guarantees（formal=False 时 numeric_guarantees）；传入完整精确字符串字典才选择预算 profile。它不猜测任何阈值。整个评估新增 `evaluation_mode="guarantees"|"acceptance"|"unsupported"`、`guarantee:CheckResult|null`、`acceptance:CheckResult|null`。guarantee 聚合 required_dimensions 中非预算项；acceptance 仅聚合预算项，无预算为 null。overall 仍表示整个请求是否完成，保证生成请求的 pass 不表示满足未提出的精度要求。

`model_consistency` 记录方言的结构／类型／语义绑定检查，`law_instantiation` 与 `derivation` 的方法由相应插件明列；实际定律证明不得由 Python 字段检查替代。Newton、精确教材模型和有限粒子矩等方言的这两项均依赖实际 Lean 检查结果，缺后端时 pending。`error_budget_given_dependency_claims` 验收条件表达式；`error_budget` 还要求所请求观测的依赖定理通过。完整 profile 的加速度与原轨迹请求均已通过。预留维度 `statistical_coverage/empirical_fit` 被请求时，没有检查器则返回 unsupported。

预算 profile 的 error_limits 键须恰好等于所请求观测，单位由方言定义：自由落体为 `acceleration:m/s^2, position:m, impact_time:s`，多项式为 observable 的输出单位，Poisson 与 failure_probability 为 `1`，有限粒子矩投影为 `acceleration:m/s^2,kinetic_energy:J`。加速度样例的调用方选择 `0.0004 m/s²` 容差，已证上界约 `0.000307845523 m/s²`；该阈值不进入物理定理。

对闭区间 B 与允许区间 A：包含→pass，不相交→fail，其余→inconclusive。端点相等算包含或交叠。只有上界大于容差、而没有已认证的超限下界时，不能返回 fail。

聚合只读取 required_dimensions：任一确定 fail 则整体 fail；否则未完成状态按 `stale > unsupported > pending` 保留；全部完成后全部 pass 则 pass，剩余情形为 inconclusive。整体 `details.accepted=true` 仅在 pass 时成立。某维度待执行不会清掉其它维度的结果。

## 6. 插件与证书

### 6.1 注册与派发

```python
Registry.register_link(plugin)
Registry.register_checker(checker)
Registry.negotiate(plugin_id) -> HorizonLinkPlugin | None
Registry.capabilities() -> list[dict]
Registry.requirements(requirements) -> CheckResult

HorizonLinkPlugin.capability: Capability
HorizonLinkPlugin.validate(bundle) -> dialect_specific_context
HorizonLinkPlugin.instantiate_and_check(bundle, checkers, precision=60) -> dict

TheoremChecker.capability: Capability
TheoremChecker.check(claim, bundle, premise_results) -> CheckResult

ScalarChainLink.validate_steps(bundle, registry) -> None
LeanScalarChainChecker.check_composition(bundle, objects, contracts,
                                        precision=60) -> CheckResult
```

`Capability` 字段：`plugin_id, version, implementation_digest, dialects, produces, trust_dependencies`。注册仅由调用者在 Python 中显式执行；bundle 中的插件 ID 不会触发动态导入或下载代码。同一注册表的 link/checker ID 不可重复。

定理派发仅沿 Claim 的显式 `premise_refs` 构造推理 DAG，每项前提须是该 Claim 的直接固定版本输入。普通 `input_refs` 负责语义绑定和失效，不会自动将其闭包中的全部 Claim 当作前提。按推理拓扑执行：前提尚未通过则保留 pending；缺 checker 则 pending；checker 未声明对应方言和 `formal_proof` 能力则 unsupported。前提的失败不等于结论被反驳。

`default_registry(lean=True)` 注册第 4 节十九个插件及十九个实际 Lean 检查器，共享同一 LeanBackend。除 `lean4.scalar_chain` 声明 formal_composition 并由链插件调用外，其余按 Claim 的 formal_proof 能力派发。`default_registry(lean=False)` 保留十九个插件，供纯工程/条件数值检查。测试替身不随生产注册表装载。

联络编排为进程内插件，Lean 为本地子进程。适配器把已验证的方程 RHS、`mu` 绑定和 `Δg` AST 编译为 [深嵌入构造器](lean/PhysHorizon/Syntax.lean)，并由 [桥接定理](lean/PhysHorizon/Bridge.lean) 核对其解释。精确有理参数被编码为实数除法字面量，由 Lean 验证正性。当前不是通用 ODE IR 编译器：导数/IC/事件语义由固定方言模板与对应 Lean 定义桥接，Python 解码器和模板核对仍在可信边界内。

定理检查记录绑定：精确 claim ref、直接输入 refs、前提证据 refs、checker capability、结果及 `certificate_digest`。整个 Assessment 绑定请求闭包、核心源码 digest、Python 版本、插件 capabilities、计算精度和 `assessment_digest`。哈希是内容绑定，不是数学证明，也不是作者签名。输入 JSON 自称某项通过不会被当作证据使用。

### 6.2 证据 DAG 与组合证书

链评估的证据节点分三层：原有定理证书 → 每步每观测的 `checked_error_contract` → `scalar_triangle_composition` 根。多项式、Poisson 与概率方言也复用该证据格式，分别以本次实际检查结果建立根；通用定理请求直接以定理证书为根。

```text
CompositionCertificate {
  schema_version: "0.1",
  kind: "checked_error_contract" | "scalar_triangle_composition" |
        "polynomial_pipeline" | "poisson_candidate" |
        "finite_probability_composition",
  subject: dialect-specific object with pinned refs and exact contracts,
  input_refs: ArtifactRef[],
  premise_evidence_refs: certificate digest strings[],
  checker: Capability | null,
  result: CheckResult,
  certificate_digest
}
```

叶契约节点绑定精确步骤请求、其输入闭包、误差契约、实际叶证据和插件版本；根绑定精确链、输入组合契约、所有叶节点和实际组合检查结果。最终发布的 ErrorContract 额外引用根。根的 subject 保存添加根引用前的输入契约，避免哈希自循环。

```python
validate_evidence_closure(certificates, roots) -> {
    "root_refs": sorted_unique_digest_strings,
    "certificate_refs": sorted_transitive_closure_digest_strings
}
```

该函数来自 `physhorizon.composition`，检查内容摘要、依赖完整性/环、结果结构，并按 digest 去重共享证据；它不检查数学证明真伪，不能用它接纳外部自称通过的 JSON。正式组合依据本次步骤执行和真实 Lean 审计。共享定理可多次引用；同一个误差贡献不能重复求和。默认两步、两观测样例的闭包含 5 个定理证书、4 个叶契约节点和 1 个组合根，共 10 个节点。

### 6.3 包签名、能力需求与显式迁移

```python
TheorySignature(package_id, version, concepts, laws, theorems, observables)
TheorySignature.from_dict(payload) -> TheorySignature
signature.to_dict() -> dict
signature.signature_digest -> str
signature.compare(successor) -> dict

requirements_result(requirements, capabilities) -> CheckResult
revise_bundle(bundle, edits: dict[str, dict]) -> tuple[Bundle, dict]
```

`physhorizon.packages.TheorySignature` 的四个条目集合在 JSON 中为无重复非空名称列表。`compare` 输出 `compatible_extension/removed/before/after/method`，只检查相同 package_id 下名称是否被移除；不验证名称背后的数学语义、函数类型或语义等价。真实定理类型由检查器绑定，不能将签名兼容当作定理证明。

每种请求都可声明 `plugin_requirements`，列表项为 `{plugin_id, dialect, produces, version?, implementation_digest?}`。注册表检查方言和所需能力，版本与摘要如有提供须完全一致；不满足返回 unsupported 的能力协商结果，不自动安装或执行代码。链也检查每个叶请求的需求。

`physhorizon.migration.revise_bundle` 接受现有 artifact ID 到**完整替换 payload** 的映射，按 DAG 重建受影响的下游引用，返回新 Bundle 与带 migration_digest 的记录；记录保存前后 bundle digest、各项 before/after ref 和 direct_edit。原 bundle 和 metadata 保留。此接口不自动推断理论语义迁移，也不改变原 input_refs 的拓扑；新增对象/依赖须显式构造新 Bundle。`with_acceptance` 是对请求所引用验收工件的便捷修订。旧 Assessment 不会随新工件迁移为通过证据，必须重新执行。

### 6.4 本地自写题目与交卷证明

教材目录不是编写新物理证明的前置条件。已经形式化的基本定律、状态空间和数学工具可以在本地 Lean 文件中组合，题目专用引理由交卷者自行证明；现有 `Registry/TheoremChecker/LeanBackend/evaluate/replay` 承接验收与证据。默认注册表不自动执行 bundle 中的代码。

已实现示例见 [四球碰撞](examples/contest_collision/README.md)。文件分层：[Scenario.lean](examples/contest_collision/Scenario.lean) 定义来源实体、正符号参数、构形与碰前速度；[Model.lean](examples/contest_collision/Model.lean) 定义未知碰后变量、显式冲量／柔绳／恢复关系、无外力运动、观测，以及可替换的 `Dynamics`；[Problem.lean](examples/contest_collision/Problem.lean) 定义独立验收命题；[Submission.lean](examples/contest_collision/Submission.lean) 才提出候选状态与答案并完成证明。Scenario 不预填碰后速度或求解结果；`m/l/v0` 全称且严格为正，原数值槽保持 Unknown。选择教材冲量模型是显式建模条件，不声称由题干字面唯一推出。

`ObservationSpec D answerTime` 要求所选动力学 D 的合法状态／轨迹集合非空，以及**所有**合法状态／轨迹满足所求观测性质；不要求整个状态唯一。旧的较强 `SubmissionSpec` 保持兼容，要求完整碰撞状态唯一；`observation_of_submission` 实际证明旧规格蕴含教材模型下的新观测规格。此样例没有自动发现定律或遍历候选模型。

本地接口由 [local_plugin.py](examples/contest_collision/local_plugin.py) 提供：

```python
statement_ledger() -> StatementLedger
build_bundle(answer=None) -> Bundle
make_registry(lean=True, backend=None) -> Registry
ContestSubmissionLink.validate(bundle) -> dict
LeanContestSubmissionChecker.check(claim, bundle, premise_results) -> CheckResult
```

示例方言 `example.contest_collision/0.2`，只在显式本地注册表安装 `example.contest_collision`／`example.lean4.contest_collision`。answer 为 `{"form":"coefficient_sqrt3_l_over_v0","coefficient":"1/4","unit":"s"}`；系数接受精确有理字符串，编入“提交表达式等于已证明答案”的命题，而非答案表比较。错误系数结构合法但证明失败，等价的 `2/8` 可通过；其他函数形式需扩展本地适配器。

12 个工件保存 source、scenario、context、domain、horizon、provenance、formal_problem、submission、两项 claim、acceptance 和 request。formal_problem 固定 Scenario／Model／Problem 三份源码、所选动力学和通用观测目标；proof_submission 固定 Submission 和答案。local_file 只允许适配器预先指定的文件。两项 Claim 为 `impact_determined_and_conservative` 与 `answer_meets_independent_problem_spec`，后者通过 premise_refs 依赖前者，且其实际 Expected 同时要求旧强规格、新的一般观测规格及报告表达式等价。输出另有 modeling_support，列出来源事实、模型条件、未决输入和证据句柄；其中 `evidence_checked=false` 不代替实际 Lean 证书。

运行 `python3 examples/contest_collision/run.py verify|replay|experiments`。replay 启动新后端重跑 Lean；experiments 另证错误时间与直接交换速度不满足原题，拒绝语义替换、sorry／自设公理／证明其他命题。候选证明失败为 completed/inconclusive；实际反证单独记录。编译顺序为 Scenario → Model → Problem → Submission。

这是本机开发者维护的 Lean 源码接口；原始 Lean 字符串不加入公共 Bundle 输入。尚未实现任意题目 JSON 编译器、不可信交卷隔离或自动求解。

### 6.5 显式可复用资源与实际定理应用

实现见 [discovery.py](src/physhorizon/discovery.py)、[Discovery.lean](lean/PhysHorizon/Discovery.lean) 及[用法](examples/reuse/README.md)。这是普通库／CLI 接口，不含 agent、自动定律选择或工具循环。

```python
ResourceDescriptor.from_dict(data) -> ResourceDescriptor
ResourceIndex.register(descriptor, template=None)
ResourceIndex.register_builder(resource_id, builder)
ResourceIndex.get(resource_id) -> ResourceDescriptor
ResourceIndex.search(query="", kind=None, tags=(), limit=20) -> list
ResourceIndex.snapshot() -> dict
ResourceIndex.prepare(resource_id, arguments) -> Bundle
installed_index() -> ResourceIndex
describe_theorems(index, resource_ids, backend=None) -> dict
match_theorem(index, resource_id, goal, context_source="", backend=None) -> dict
replay_application(index, resource_id, goal, recorded, context_source="", backend=None) -> dict
find_contract_paths(contracts, source, target, max_hops=4, limit=20) -> dict
```

Descriptor 必填 `resource_id,kind,package:{id,digest},title,summary,tags,input_contract,output_contract,entrypoint:{mode,name}`，可选 implementation_digest。kind 为 concept／law／theorem／model_builder／horizon_link／computation；entrypoint.mode 为 semantic_declaration／lean_template／python。描述对象不可变，显式注册拒绝重复键；模板须与 statement／proof 摘要匹配。字符串入口只用于描述，不能触发任意 import 或下载。

当前索引1190项：751定理、290概念／配置声明、125定律声明、10模型构造描述、5联络、9计算。概念／定律／配置不因被索引而新增证明。搜索按词元和标签确定性过滤／排序；命中均标 `applicability=evidence="not_checked"`。prepare 只用显式注册的 builder 构造请求，不执行、不自动选择理论或容差。当前支持全部751个单定理请求、五类精确教材模型、有限矩投影及显式选定配置的公共力学模型请求；其他资源可能没有 builder，此时返回 `resource_no_builder`。

describe_theorems 通过实际 Lean elaboration 导出完整类型、binder 名称／显式性／是否命题／类型、结论和传递公理，并执行内核检查。binder 名可能由 Lean 生成，不能将匿名名称当稳定语义标识。结果绑定资源／包、源码及 Lean 环境。

match_theorem 是**受信开发者 Lean 源码 API**。goal 为全称命题，context_source 为显式本地声明；执行一次 Lean apply／统一，仅用当前局部假设消解前提，返回 `quantified_context,remaining_obligations,matched,complete,kernel_checked`。缺前提保留义务且不发完成证书；完整时再用已有类型／内核／公理审计产生 certificate。它不搜索多步证明，也不把模型假设当实验事实。失败不等于反证；缺 Lean 为 pending。replay_application 绑定资源、目标、上下文和环境并实际重新执行，不能只检查哈希。

find_contract_paths 对调用者提供的精确 ErrorContract 图做有限枚举：最多 256 边、1–12 跳、100 个结果、4096 次展开。只允许 compose_chain 接受的上下文／域／观测／单位／中间工件匹配且不重复贡献的链。候选路径为 pending、evidence_checked=false；必须再运行步骤插件和组合检查器才能成为证书。找不到路径不是不存在联络的定理。

### 6.6 来源角色、未知定律与观测可确定性

实现见 [provenance.py](src/physhorizon/provenance.py)、[Behavior.lean](lean/PhysHorizon/Behavior.lean)。账本结构：

```text
{schema_version:"0.1",context_id,sources:[source_id],statements:[
  {id,role,statement,dependencies:[id],source_ids:[source_id],evidence_ids:[id],phase?}
]}
```

角色为 given／observed／model_assumption／unknown／candidate／derived。StatementLedger.from_dict 校验并规范化；to_dict、digest、support(id)、require_supported_inputs(id) 提供序列化、绑定和依赖闭包。given／observed 必须有来源且传递依赖只能是 given／observed；model_assumption 不得传递依赖 unknown／candidate／derived；unknown／candidate 是声明，无依赖／证据；derived 必须有证据句柄。拒绝缺引用、环和重复 ID。require_supported_inputs 还拒绝将 unknown／candidate 当成已确立前提。数值未知的参数可以保持全称符号变量，结论对所有允许值证明时无需赋值；未知声明不等于可假定为真的物理命题。

support 返回 `dependencies_by_role,conditional_on,unresolved,evidence_ids,ledger_digest,evidence_checked=false`。这是**已声明依赖的角色检查**，不解析 statement 文本、不检测未申报语义依赖，也不验证句柄是否有真证明；证明仍由实际 Claim／checker 验收。未来观测或边界条件可以是合法输入，须有来源；phase 标签没有因果证明效力。

Lean 的 `CertifiedObservation admissible observe claim` 同时要求合法状态集合非空、所有合法状态的观测满足 claim；Identifies 表示所有观测等于同一答案。六项通用模板收入 `semantics.admissible_observations`：完整状态唯一足够、多个候选定律的共同观测、答案唯一、可区分观测阻止唯一确定、隐藏状态无需唯一、认证区间。候选定律关系作为参数，不预设必须是哪条物理定律；结论须对所有允许定律／合法状态证明。空集合不能靠真空真理冒充成功。实际实验同时证明两种定律可共享同一观测，以及预测不同时无法唯一确定答案。区间端点和概率／容差须由具体命题提供，系统无默认数值。

## 7. 区间与误差组合 API

```python
Interval(lower: Fraction, upper: Fraction)
Interval.point(value: Fraction) -> Interval
interval.assess(allowed: Interval) -> str
interval.scale_nonnegative(factor: Fraction) -> Interval
interval.to_dict(unit="1", digits=60) -> dict
sqrt_interval(value: Fraction, digits=60) -> Interval

ErrorContract(source, target, context, domain, observable, unit, metric,
              upper_bound, premise_refs=(), evidence_refs=(),
              guarantee_kind="deterministic_bound", contribution_ids=(),
              comparison_semantics="pointwise_total_observable_maps")
ErrorContract.from_dict(value) -> ErrorContract
contract.to_dict() -> dict
compose_triangle(first, second) -> ErrorContract
compose_chain(contracts) -> ErrorContract
```

sqrt 使用整数平方不等式认证；十进制端点向外取整，并保留 `exact_rational_endpoints`。容差比较只读取 Fraction。运行精度允许 20–500 位；底层 sqrt 允许 1–500 位。

契约要求精确模型/上下文/域引用、共同观测、单位、`absolute_difference` 度量和非负有理数界。当前 comparison_semantics 固定为 `pointwise_total_observable_maps`，保证同一域点选取同一个中间观测见证；一般存在量词关系需要额外覆盖/相容证书，暂不支持。三角组合要求中间模型及 digest 相同，context/domain/observable/unit/metric/guarantee_kind 逐一匹配；贡献 ID 齐全且不重叠。前提和证据引用沿链保留。组合后的保证仍以这些前提成立为条件，代数操作不会自动证明未解决的前提。

`from_dict` 严格要求 `to_dict` 的完整字段集、列表形式的 premise/evidence/contribution 引用和精确有理数字符串，复用构造器的语义检查。`compose_chain` 接收非空 ErrorContract 序列，依序调用三角组合；单契约亦须有 contribution_ids。上界用 Fraction 精确相加，前提和证据按集合保留；重新分组不改变兼容路径的契约结果。该代数 API 不调用证明器；实际认证由链插件负责。

```python
ClosedIntervalDomain(ref, context, coordinate, unit, interval: Interval)
ClosedIntervalDomain.from_artifact(bundle, artifact) -> ClosedIntervalDomain
domain.contains(child) -> bool
restrict_contract(contract, parent, child, inclusion_claim,
                  evidence_refs=()) -> ErrorContract

SensitivityContract(source, target, mapped_source, mapped_target,
                    context, domain, coverage,
                    input_observable, output_observable,
                    input_unit, output_unit, lipschitz_constant: Fraction,
                    premise_refs=(), evidence_refs=())
sensitivity.constant_unit -> str
push_forward(contract, sensitivity) -> ErrorContract
```

`physhorizon.domains` 的闭区间域要求相同 context/coordinate/unit，禁止将已证明域扩大；域限制保留原界与贡献 ID，并加入固定版本 inclusion_claim 和证据引用。空区间拒绝，单点允许。

`SensitivityContract` 在同一域上把 source/target 的误差传到 mapped_source/mapped_target 的新观测；L 是非负 Fraction，constant_unit 为输出/输入量纲。`push_forward` 核对精确输入模型、上下文、域、观测及单位，输出 `L*upper_bound`，保留贡献 ID，累积 coverage/前提/证据。映射覆盖和 Lipschitz 条件须由实际检查器证明；代数 API 不接纳引用本身作为证明。第 4.4 节已对闭区间多项式与仿射/二次观测解除这些义务；任意集合域、向量与一般非线性映射仍需扩展。

有限概率路径使用第 4.6 节独立的 probabilistic_contracts，不把概率界伪装成确定性 ErrorContract，也不支持把不同概率空间的边直接拼接。

新增 Python API（`Formula/Vocabulary/ErrorTransformer` 也从包根导出）：

```python
Vocabulary.from_dict(payload) -> Vocabulary
vocabulary.to_dict() -> dict
Formula.from_dict(payload) -> Formula
formula.check_type(vocabulary, entities) -> Formula
formula.rename(mapping) -> Formula
formula.evaluate(facts) -> bool | None
compile_term(term, environment) -> tuple[tuple[Fraction, ...], tuple]
ErrorTransformer(gain, offset, input_unit, output_unit)
transformer.apply(error: Fraction) -> Fraction
transformer.then(other) -> ErrorTransformer
transformer.gain_unit -> str
transformer.to_dict() -> dict
```

TypedModelLink/CertificateProgramLink/ResidualPoissonLink 遵守公共 validate/instantiate_and_check 协议；新的检查器遵守公共 check 协议。`Formula` 的正式输入从 from_dict/check_type 进入；直接构造未检查的 Python dataclass 不会自动取得证明。

## 8. 执行与 CLI

```python
from physhorizon import Bundle, evaluate, replay

bundle = Bundle.load("examples/free_fall/bundle.json")
assessment = evaluate(bundle, registry=None, precision=60)
replay_result = replay(bundle, assessment, registry=None)
```

`evaluate` 返回 JSON 可序列化 dict：`schema_version, request_ref, input_refs, runtime, options, scope_ref, evidence_profile, evaluation_mode, dimensions, enclosures, values, contracts, theorem_certificates, obligation_plan, guarantee, acceptance, overall, conditional_numeric_verdict, assessment_digest`。values 是区间中点的十进制显示值，判定只使用 enclosures 内的精确端点。无预算时 acceptance 与 conditional_numeric_verdict 为 null。不改变输入；Lean 使用临时 wrapper 文件，完成后清理。相同语义输入、运行时和策略返回相同输出；未引用的工件不影响本次评估。

多步链额外返回以下字段；单步结果不强制包含：

| 字段 | 实际内容 |
|---|---|
| `steps` | 有序步骤的 `request_ref, dimensions, contracts, theorem_certificate_refs`，维度保持各步自己的结果 |
| `composition_paths` | 按请求观测名索引，保存有序叶契约 `steps` 和对应的 `leaf_evidence_refs` |
| `composition_certificates` | 本次生成的叶契约与组合根节点，不重复装载 theorem_certificates |
| `evidence_closure` | 根 digest 和可达证书 digest 的排序去重列表 |

`composition_certificates/evidence_closure` 也用于多项式、Poisson 和有限概率；通用定理请求含 evidence_closure。Poisson/网格/网络额外返回 `solver_evidence`（第 4 节），网络另有 `computation_evidence`，安装目录与教材实例分别有 `theory_catalog/textbook_model`，机械对象有 `mechanical_objects`，概率方言返回 `probabilistic_contracts`（第 4.6 节）；未声明这些能力的方言不强制包含相应字段。

链的 `obligation_plan` 还包含固定版本 `step_request_refs`；`enclosures` 使用 `position_composed_error_bound/impact_time_composed_error_bound`，`contracts` 是附带组合根引用的最终契约。条件数值总预算独立计算；正式 `error_budget` 还要求组合证据 pass。

`FreeFallLink.obligations(bundle)` 返回 `{request_ref, observables, claim_refs}`，后两项为观测列表和本次所需固定版本 ClaimRef 列表。unsupported 请求没有方言计划；正常计划进入 Assessment。

```sh
PYTHONPATH=src python3 -m physhorizon plugins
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

新增显式资源与角色命令：

```sh
PYTHONPATH=src python3 -m physhorizon resources "quadratic closure" --kind theorem
PYTHONPATH=src python3 -m physhorizon describe mechanics.coarse_graining/center_flow_bound
PYTHONPATH=src python3 -m physhorizon prepare core.certified_theorems/scalar_triangle examples/reuse/theorem-arguments.json --output /tmp/triangle.bundle.json
PYTHONPATH=src python3 -m physhorizon match-theorem core.certified_theorems/scalar_triangle examples/reuse/complete.goal.lean
PYTHONPATH=src python3 -m physhorizon match-theorem core.certified_theorems/scalar_triangle examples/reuse/missing-premise.goal.lean
PYTHONPATH=src python3 -m physhorizon ledger examples/reuse/statement-ledger.json answer
```

`describe` 支持多个资源 ID；`match-theorem --context-file` 只用于本机开发者代码。资源命中不表示适用或通过，必须读取实际匹配／证明结果。

安装后亦可调用 `physhorizon`。`inspect` 展示引用与依赖；`check` 仅验收结构及领域接口，不声称完成定理证明；`run` 执行插件并输出完整 Assessment；`explain` 是已有评估的文本视图，多步链显示逐步结果与证据闭包节点数；`replay` 验证评估摘要并重新执行，输入或运行时变化返回 stale，摘要篡改/同输入重放不一致抛错。`replay=pass` 表示复现一致，原评估的整体判定仍保留。

`run --guarantees` 将数值请求改为无容差 formal_guarantees；`--limit OBSERVABLE=EXACT` 可重复，须覆盖全部请求观测，单位取自已验证方言。这两个选项互斥，均不改原文件。`--bundle-output PATH` 保存本次有效 Bundle；覆盖过策略时以该文件重放。通用定理请求本就没有参数或数值容差，`--guarantees` 保留 formal_theorems，`--limit` 拒绝。

进程成功执行返回 0，包括 pending、inconclusive 或 fail 等领域结果；参数/文件/结构错误返回 2，并在 stderr 写 JSON。自动验收程序应读取 `overall.verdict` 或 `details.accepted`，不能只看退出码。

常用错误码：`duplicate_key, inexact_number, invalid_fields, unsupported_schema, digest_mismatch, unpinned_reference, missing_reference, stale_reference, dependency_cycle, unit_mismatch, dimension_mismatch, frame_mismatch, law_mismatch, domain_mismatch, claim_dependency_mismatch, evidence_profile_mismatch, contract_mismatch, intermediate_mismatch, duplicate_contribution, conflicting_assertions, assessment_tampered, replay_mismatch`。多步新增 `invalid_chain, chain_mismatch, nested_chain_unsupported, observable_mismatch, parameter_domain_not_covered, invalid_plugin_result, invalid_evidence, evidence_tampered, missing_evidence, evidence_cycle`。统一错误格式为 `{"error":{"code":"...","path":"$","message":"..."}}`。

## 9. Lean 安装、检查与证书

```sh
python3 tools/setup_lean.py
python3 tools/setup_lean.py --build-only
PYTHONPATH=src python3 -m physhorizon run examples/free_fall/acceleration.bundle.json --output /tmp/physhorizon-lean.json
PYTHONPATH=src python3 -m physhorizon replay examples/free_fall/acceleration.bundle.json /tmp/physhorizon-lean.json
PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v
python3 tools/check_lean.py
```

安装仅由显式 setup 命令触发；使用 Elan 安装锁定 toolchain、获取 [lake-manifest](lean/lake-manifest.json) 固定的依赖及所需 Mathlib 缓存，然后编译库。安装器不修改 shell profile 或现有默认 toolchain。`--build-only` 要求依赖已存在。评估阶段不安装、不更新、不隐式构建。

`tools/check_lean.py` 对项目的 94 个声明模块逐一运行 Lean 自带的 `leanchecker`，重查各模块声明；它是同一 Lean 内核的重放检查，不是外部验证器。当前 macOS 上 4.36.0 的整个前缀并行检查 `leanchecker PhysHorizon` 在导入阶段发生 SIGSEGV，脚本使用各模块独立进程规避该问题。根模块仅有 imports，由 Lake 构建验收。本轮实际运行状态见architecture末尾。

```python
LeanBackend(project=None, lake=None, timeout=120)
backend.status() -> dict
LeanFreeFallChecker(backend=None)
LeanUniformChecker(backend=None)
LeanScalarChainChecker(backend=None)
LeanScalarPolynomialChecker(backend=None)
LeanPoissonChecker(backend=None)
LeanFiniteProbabilityChecker(backend=None)
LeanLibraryChecker(backend=None)
LeanTypedModelChecker(backend=None)
LeanCertificateProgramChecker(backend=None)
LeanResidualPoissonChecker(backend=None)
LeanAffineTensorChecker(backend=None)
LeanPoissonMeshChecker(backend=None)
LeanReluChecker(backend=None)
LeanInstalledTheoryChecker(backend=None)
LeanNewtonChecker(backend=None)
LeanHarmonicChecker(backend=None)
LeanMechanicalObjectsChecker(backend=None)
LeanFiniteMomentChecker(backend=None)
LeanMechanicalModelChecker(backend=None)
default_registry(lean=True) -> Registry
```

backend.status 返回 available/reason，以及就绪时的 Lean 版本、toolchain、Mathlib revision、environment_digest。默认查找仓库 `lean/`、PATH 或 `~/.elan/bin/lake`；独立安装 Python 包后须显式提供实际 Lean project。检查器构造时核对工具版本、依赖 HEAD、跟踪源码修改、编译产物是否匹配当前源码；缺失/不新鲜时相关证明项 pending，不清掉数值项。

[Audit.lean](lean/PhysHorizon/Audit.lean) 对每次实例化执行：要求目标为 theorem → 用内核 definitional equality 核对精确 Expected 命题 → `Kernel.check` 重新检查证明项 → `Lean.collectAxioms` 收集传递公理。允许集合固定为 `propext/Classical.choice/Quot.sound`，其它公理（含 sorryAx/编译器信任公理）拒绝。自由落体与参数检查的 Expected 同时包含 AST 语义对应和物理命题；组合检查的 Expected 为带实际见证的端点命题，IR 对应由已通过的叶步骤检查和固定路线验证绑定。成功产出 `physhorizon.lean.audit/0.1`，字段为 `theorem, expected_declaration, statement, axioms, binding_digest, kernel_checked`。

CheckResult.details 保存 `audit, wrapper_source, wrapper_source_digest, environment_digest, toolchain, mathlib_revision`。certificate_digest 继续由外层证据接口绑定 claim/inputs/premise_evidence/checker/result。environment_digest 包括 Lean 可执行文件、项目 Lean 源码/锁文件和本项目编译产物；Mathlib/工具链导入库按锁版本及本机安装可信组件处理，不宣称对整个第三方二进制缓存重新做了独立验证。安装版本/项目证明改变会使重放 stale。

缺工具链/参数/前提或超时返回 pending；候选证明被 Lean 拒绝返回 completed/inconclusive，诊断路径规范为 Request.lean。自由落体四项义务均有实际后端，其余方言的检查范围见第 4 节；候选证明失败不是物理命题的反证。私有适配层 `check_source` 供固定 wrapper 和受控测试使用，不接受 bundle 传入 Lean 源码。

## 10. 每轮记录

- 2026-12-01：建立本规格与可执行 Python 内核，发布 envelope schema；17 个工件的自由落体 bundle 接入真实插件与评估链。原数值脚本改为复用公共 API。
- 新建 [AGENTS.md](AGENTS.md)，将每轮同步 architecture/spec 的要求保存在仓库。
- 验证：28 项 unittest 全部通过，含精确包围/向外舍入、区间三态判定、契约组合结合律、重复计数拒绝、未知值保留、定律/实体/域错配、依赖版本/环/悬空引用、确定性执行与重放、CLI 退出码及结构化错误；文档与可执行样例一致性检查通过。
- 本轮后续目标当时为 Lean 桥接，进展见下一条。

2026-12-01 / v0.2：安装 Lean/Mathlib 4.36.0 并锁定依赖，实现 AST 语义桥接、真实定理实例化、内核检查和传递公理审计。新增按观测生成的义务计划及 acceleration 请求，完整 profile 可整体 pass；轨迹请求仍保留共同域/存在性义务。启用必需 Lean 后端的 36 项 unittest 全部通过，无跳过；文档/样例检查、安装/构建、Lean 库重检查和加速度请求的 CLI 重放均通过。教材理论扩展继续保留在接口成熟后的计划中。

2026-12-01 / v0.3：补全径向和常重力轨迹存在性、解与首次落地唯一性、区域/时间覆盖及负交点速度；位置/事件 checker 改为验收包含实际见证的命题。原请求整体 pass，bundle 与容差保持不变。38 项 unittest 全部通过、无跳过，构建、文档/样例检查、逐模块 Lean 重查与原请求 CLI 重放通过。批量 checker 的本机崩溃及逐模块处理方式见第 9 节。

2026-12-01 / v0.4：新增常重力参数联络、多步有序请求、证据 DAG 与真实 Lean 组合检查；证明任意有限标量路径的三角总界，并实例化反平方→常重力→有序参数变化的两步/三步链。总预算独立于各步容差，保留各步已通过结果；推理依赖只沿显式 premise_refs。26 工件样例全项及整体 pass，位置/时间总界为约 3.649009 mm/82.396470 μs。必需真实 Lean 后端的 52 项 unittest 全部通过、无跳过，覆盖组合不变量、输入/证据篡改、缺工具、未知值、三步与零增量、低报总界拒绝和重放；Lake 构建、六模块 Lean 重查、文档/样例检查与多步 CLI 重放通过。一般域包含、Lipschitz/概率组合及 PDE 留待后续；教材理论批量形式化仍暂不开展。

2026-12-02 / v0.5：Python 包 0.5.0。新增无容差保证与无参数全称定理请求，guarantee/acceptance 分开；容差由调用方完整显式提供，原三个 bundle 语义及摘要不变。补齐七基本量 SI、版本化名称签名、能力精确协商、不可变修订与下游重新绑定；实现闭区间域限制、带单位的二次 Lipschitz 传播、Poisson 强解存在唯一性与候选误差认证、同一有限概率空间的相关事件组合。74 项必需实际 Lean 的 unittest 全部通过、无跳过；Lake 构建和九模块重查通过。完成 [22 项真实 Lean 实验及 4 项破坏输入检查](docs/experiments/foundations.md)，涵盖无容差定理/保证、域与量纲、参数扫描、两种 Poisson 候选、相关概率、独立验收和重放。[教材收录准入清单](docs/library-admission.md) 记录已具备接口及当前方言边界；未开始批量教材形式化。

本轮收尾：文档检查核对九个存储 bundle 与构建器一致、无容差请求不生成预算、缺后端保留已完成项、证据闭包和实验源码绑定；通用定理及显式策略覆盖后保存有效 Bundle 的 CLI 重放通过。

2026-12-02 / 实现审计：复查四项创新点及 FormalScience 论文/更新仓库，见 [审计报告](docs/research/innovation-audit.md)。无运行时接口变更；补充 Scenario 谓词与 Poisson 残差认证的实际语义边界。重新执行 74 项必需真实 Lean 测试及九模块重查均通过；五项结构探针记录了未注册谓词可通过结构检查及四种模型错配被拒绝。该探针不等于场景保语义证明。

2026-12-02 / v0.6：Python 0.6.0，新增 4.8–4.10 三种方言及有限概率 postprocess、19 项全称元定理模板。实现参数化模型的实现/行为语义和可靠关系，类型化关系场景/量纲项的形式语义与保语义实体编译；统一 Derivation 及 soundness、混合证书 DAG、分域/非线性/有限步动力学/概率传播；无参考解 Poisson 连续解存在与残差稳定性，实际外部 SymPy Galerkin 候选认证。旧自由落体方言拒绝未注册谓词，Unknown/来源与独立 Context 保留，定律实例化需实际证明通过。

本轮验证：101 项必需真实 Lean 的 unittest 全部通过，无跳过；Lake 构建、13 模块分别重查通过。原 22 项基础实验/4 项拒绝用例与新增 19 项语义和外部计算实验/3 项拒绝用例均已实际执行；关键请求重放通过。文档检查覆盖 20 个可重建 bundle（包括从固定外部候选 JSON 重建），核对实验源码/候选生成器版本绑定。可选 SymPy 只在隔离候选环境运行，不增加 Python 核心运行依赖。教材批量形式化仍暂不实施。

2026-12-02 / v0.7：Python 0.7.0，新增第 4.11 节 affine_tensor、第 4.12 节 interval_mesh，两插件/两 Lean checker 注册到公共入口。真实证明张量分量/单位/坐标绑定、光滑仿射图的逆/Jacobian/cocycle 与收缩不变量；多单元非均匀 P1 网格、精确积分/装配/实际缺陷、重构残差＋单元差→连续全域误差。外部 SymPy 独立网格候选共用验收。CLI 的 --limit/--guarantees 同时支持 mesh 与原 residual 方言，仍无默认容差。自然语言明确为未来候选 IR 输入适配，不开发 Agent。

实际验证：117 项必需真实 Lean 的 unittest 全部通过，无跳过；原 22/4、19/3 矩阵均按最终运行时重新执行。新增 [10 项张量/网格真实 Lean 实验及 9 项拒绝用例](docs/experiments/geometry_mesh.md)，每个保证均通过且完成重放，严格调用方限值保持 inconclusive。包含两单元非零残差、三/四/六单元界变化、非均匀与非零端点、非零离散缺陷以及独立 SymPy 候选；验收及重放期间禁止调用 solve_exact/solve_p1 仍通过。Lake 构建与 15 声明模块分别重查完成；24 个存储 bundle 与构建器/文档/三份实验源码绑定核对通过。


2026-12-02 / v0.8：Python 0.8.0，新增 4.13–4.15：两个独立安装理论目录（5 项一般强制弱形式、8 项牛顿命题）、实际训练 ReLU 的存储函数/单元导数/连续全域认证、完整输入/输出/权重/源码/日志绑定和首个 SI 牛顿教材实例。原 25 模板与已有 bundle 语义保持。公共入口为 15 插件/15 实际 Lean checker。新增实际训练与教材实验见 [报告](docs/experiments/computation.md)；总体验证记录见架构本轮进度。教材工作从计划进入首章节实施，后续逐章准入；当前没有开发 Agent。

实际验证：135 项必需真实 Lean 测试全部通过、无跳过；18 个声明模块分别重查通过；63 项四组实际实验均符合预期、28 项错配/虚假证明拒绝，原三份报告按当前运行时实际重跑。28 个可重建 bundle、文档/工件/证据/报告源码绑定通过；实际网络、严格阈值、弱形式目录与 Newton 实例的 CLI 重放通过。


2026-12-02 / v0.9：Python 0.9.0，第 4.13 节增加中心力 4／谐振子 5／一维自然分析力学 7 项独立安装模板，第 4.16 节增加精确谐振子 SI 实例、初态唯一性／守恒和 Newton／Lagrange／Hamilton 同模型视图。54 项全称模板；16 插件／16 实际 Lean checker。输入明确 m/k/角频率／初态／时间域，实际实数三角函数语义及有理守恒常数由 Lean 审核，没有新增默认容差。章节、来源状态及所需主教材见 [续章](docs/textbooks/mechanics.md)与 [PDF 清单](docs/textbooks/materials.md)。最终验证见架构本轮进度。


本轮实际验证：148 项必需真实 Lean 的 unittest 全部通过、无跳过；Lake 构建、19 模块重查通过。五组实验共 74 项、46 项语义错配／错误证明拒绝，全部实际执行并绑定最终运行时。34 个可重建 bundle 和文档检查通过；谐振子与一维分析力学目录的 CLI 重放通过。

2026-12-02 / 领域对象与扫描教材复核：无接口或运行时变更，补充第 1 节的实际能力边界；Frame／自由粒子／刚体与跨表示构造作为下一批语义工作，完整要求和顺序记于架构第 3.3、18.1 节。扫描教材流程记于材料说明；尚无本轮 PDF 导入或 OCR 实现，不能把文字识别／内容摘要当成形式化证明。


2026-12-02 / v0.10：Python 0.10.0。补齐架构 3.3 的实际对象与 Scenario 身份／跨表示桥接，第 4.17 节新增力学对象方言，包含参考系两级导数、惯性全称性质／非惯性见证、刚体构形／正质量／惯量、精确质心投影和动系定律。未知相互作用保留 net_force=Unknown、law_instantiation=pending，独立几何证明可 pass。第 4.13 节增加 38 个模板（合计 92），第 4.18 节记录梁／阿诺尔德主教材及朗道检查的本地版本、38 个已核对扫描页与 7 组映射。公共注册表 17 插件／17 Lean checker、22 声明模块、44 个可重建 bundle。旧模板／包签名及自由落体样例语义保持。最终测试和实验结果见 architecture 本轮进度。

本轮最终验证：源码稳定后 164 项必需真实 Lean 的完整 unittest 全部通过、无跳过（398.792 秒）。Lake 构建、22 声明模块重查通过。六组按最终运行时真实重跑的实验合计 90 项／70 项拒绝，三本来源文件／命题类型／定义源码核对及 44 个可重建 bundle 检查通过。旋转系、未知清单和作用量目录的 CLI 重放通过。

2026-12-02 / v0.11：Python 0.11.0。第 4.19 节增加十个独立力学目录、79 个全称模板，全系统共 171、力学 141；第 4.20 节新增五类精确教材模型，实际微分方程、守恒量数值／SI／参数域在同一命题审核。第 4.18 节增加 386 条完整书签索引／覆盖校验，88 原页、21 范围映射、15 定义源码绑定；完整义务仍 open。18 插件／checker、32 声明模块，新增 15 个可重建 bundle 后合计 59。无默认容差、未知值／来源与独立 Context、执行／判定分离保持。最终验证结果见 architecture 的 v0.13 记录。

2026-12-02 / v0.12：Python 0.12.0；扩展目录109项，力学171／全系统201。新增质量白化与解唯一性、驻值必要方向、非线性正则变换、Binet和偏心率分类、Bernoulli及流量应用。覆盖账本schema0.2接入独立整节清单与实际证书重放，首节梁12.1.3关闭；整套教材仍未完成。最终检查与剩余内容见 architecture 本轮进度。


2026-12-02 / v0.13：Python/Lake 0.13.0，沿用 theory_catalog 接口增加 12 项简正坐标定理及真实 quadraticJet/diagonalMotion；同时合同、L/EL、动力学可逆解耦、任意初态和所有全局解振幅相位表示成为实际能力。扩展121／力学183／全系统213；梁5.3.2新增8内容项／14义务，合计2节／24义务实际重放。旧耦合目录签名及其证据随新增模板更新，五种 JSON 模型和其它交换格式保持。最终验证见 architecture v0.15；整套教材仍在收录中。

2026-12-02 / v0.14：Python/Lake 0.14.0；第 4.19 节增加 11 项混合谱模态定理，任意对称刚度的构造／初态／唯一性与完整解表示实际接入，扩展132／力学194／全系统224。第 4.18 节按用户要求将教材出处、页码、目录和来源审计降为可选存档，默认测试、实验和文档校验移除其依赖；Scenario 输入来源与证据精确绑定保持。最终验证见 architecture v0.16。

2026-12-02 / v0.15：Python/Lake 0.15.0；第 4.19 节新增 Coordinates／Nonholonomic 两个目录，共 44 项，扩展176／力学238／全系统268。非线性 Map 的真实导数与 L/EL/动量／能量拉回、动能度量、仿射速度约束及反力、d’Alembert 与能量平衡实际接入。全称目录保持原接口，新增两个目录 bundle；其范围与本轮合并验证见 architecture v0.17–v0.18。

2026-12-02 / v0.16：Python/Lake 0.16.0；第 4.19 节新增有限准不变性到 Noether／平移／旋转／boost、非线性正则变换的 Hamilton／Poisson 对应、实际构造新 Hamiltonian 及导数，以及 SO(3) 主轴／Euler 对应共 32 项。扩展208／力学270／全系统300；原 envelope 和五种精确 JSON 模型不变，相应安装目录的包签名及旧证据随内容更新。实际检查与未完成范围见 architecture v0.18。

本轮收尾：稳定源码下 186 项必需真实 Lean 的完整 unittest 全部通过、无跳过（1541.597 秒）。Lake 构建、34 模块逐一重查、七组共 116 项实际实验／144 项拒绝与额外 9 项 Lean 实例、61 个可重建 bundle／文档检查和三组独立 CLI 重放均符合预期；三项禁止读取教材参考文件的验收／重放也通过。各份实验绑定相同最终运行时与 Lean 环境，准确范围见架构进度 v0.18。教材出处不进入必需接口，Scenario 输入来源和实际证明工件绑定保留。

2026-12-02 / 自写交卷证明：新增第 6.4 节本地示例接口，四球竞赛题从基本定律和自写引理完成碰撞与全局最近时刻证明，不增加内置理论目录或核心运行时接口。独立 Problem／Submission、带符号参数的 11 工件 bundle、两项实际 Lean 证书、明确注册的示例插件与新后端重放均已接通；候选答案另证与提交声明一致，无预设容差。完整回归 194 项全部通过、无跳过（1287.494 秒），含新增 8 项；两项实际主证书、独立反证、3 项语义与 3 项错误证明拒绝均完成存档，62 个可重建 bundle 和文档／证据绑定检查通过。准确范围和实验入口见 architecture 本轮收尾。

2026-12-02 / v0.17：Python/Lake0.17.0；第4.19节新增九目录100项完整命题，扩展308／力学370／全系统400。第4.21节增加有限正质量粒子→质心／矩的实际联络方言、19号插件／checker及两个带SI单位误差契约，CLI支持显式acceleration／kinetic_energy阈值。指定微观状态与全时间动力学范围独立；实际微观律→闭合残差→条件轨迹界、精确弹簧质心约化与全时间非闭合反例进入通用目录。确定性／概率预测不相容定理保留共同观测／概率语义与前提。原交换envelope、五类精确运动模型及无默认容差规则保持；新增目录包签名、运行时和Lean环境使旧证据stale，须实际重跑而非改摘要。最终验证与剩余内容见architecture v0.19。

本轮最终验证：203项必需真实Lean的完整unittest全部通过、无跳过（1760.525秒）；Lake构建6328 jobs与43声明模块逐一内核重查通过。八组实际实验合计134项／157项拒绝符合预期，另18项完整命题的具体Lean实例通过；四球交卷证书／反证／六项拒绝／新后端重放在最终环境重新认证。微宏专项含显式预算CLI独立重放，4／8／16粒子实际投影与重放通过。74个可重建bundle、426个本地链接及文档／源码／证据绑定检查通过。所有结果绑定同一最终运行时及Lean环境；准确能力边界与尚未完成的理论见architecture v0.19。

2026-12-03 / v0.18：Python/Lake0.18.0；新增资源发现／实际类型导出与单步应用、建模角色账本、合法行为／观测六项通用定理；625资源、406模板、45声明模块。四球来源、模型、目标与交卷分离，本地方言0.2，保留旧强规格并证明其蕴含一般观测规格。全部406类型已在最终Lean环境实际导出并检查；历史实验与四球已实际重跑，文档／样例和证据绑定检查通过。完整回归收尾数字见architecture v0.20。未开发agent、自然语言自动建模或自动选律。

本轮最终验证：PHYSHORIZON_REQUIRE_LEAN=1 的完整unittest为221项全部通过、无跳过（1818.362秒）；Lake构建6332 jobs，45声明模块逐一内核重查通过。406模板实际导出完整类型／前提／结论，六项Behavior证书及四项候选定律／观测实例通过；三类来源污染拒绝。八组历史实验134项／157项拒绝及18项额外Lean实例全部在新环境重跑；四球证书／反证／六项拒绝／新后端重放重新归档。文档／源码／证据绑定检查通过，75个可重建bundle、448个本地链接有效。CLI复用全流程实际通过；资源命中和角色账本仍不冒充数学证明。

## 11. Distribution, installation, and community extension interfaces (0.19)

The public package and documentation use English. The intended repository is scimate-ai/PhysHorizon, package name physhorizon, and GitHub Pages site scimate-ai.github.io/PhysHorizon. These are publication targets; no external publication is implied by the local implementation. Python/Lake package version is 0.19.0. Existing JSON envelopes and dialect versions are unchanged.

### 11.1 Installation and readiness

The wheel contains original Lean sources, five project/lock files, and JSON schemas under physhorizon/_assets. It excludes Mathlib checkouts, compiled modules, private textbooks, and local experiment/build caches. The source distribution includes the same build inputs. Apache-2.0 applies to original contributions; dependencies retain their licenses.

Public CLI additions:

- doctor: JSON package/Python versions, source_project, selected project, actual Lean status, explicit setup command, implicit_downloads=false. Does not create the cache or download/build anything.
- setup-lean [--build-only] [--project PATH]: explicitly materialize the exact source-only project if needed, provision the locked toolchain and dependency revisions, obtain cache, build, and check readiness. Existing mismatched sources/dependencies are rejected, not overwritten. build-only performs no intentional fetching and fails when prerequisites are absent.

Python implementation in [installation.py](src/physhorizon/installation.py): source_project(), source_fingerprint(project), default_project(), materialize_project(source,destination), setup_lean(project=None,build_only=False), doctor(). LeanBackend(project=None) uses default_project(): PHYSHORIZON_LEAN_PROJECT override first, source checkout second, otherwise a content-versioned writable user cache. PHYSHORIZON_CACHE_DIR overrides the cache root. Evaluation still never builds/downloads. Trusted local setup uses subprocess/network operations only when explicitly invoked. Initial full setup targets Linux/macOS; Windows Python core is separate from the documented WSL formal-backend path.

### 11.2 Independent community packages

[Community impulse example](examples/community_package/README.md) defines a fixed quantified proposition/proof, content-bound resource descriptor, explicit Bundle builder, adapter, and actual Lean checker outside the built-in catalogue. register(index=None,registry=None,backend=None,lean=True) returns index,registry; build(arguments=None) creates the fixed universal request. Callers explicitly invoke evaluate/replay with that registry. The impulse law and mass positivity remain theorem premises; no physical values/tolerance are chosen. No automatic plugin import/download, remote execution, agent, or automatic physical-law choice is added. Independent external Lean module resolution beyond the existing environment is not claimed.

### 11.3 Release and documentation checks

English website sources: site_docs/, configuration mkdocs.yml. CONTRIBUTING.md, GOVERNANCE.md, CODE_OF_CONDUCT.md, NOTICE, LICENSE, CITATION.cff, issue forms, and pull-request template define a small-contribution workflow. Four GitHub workflows cover Python/package/docs CI, required actual Lean checks, Pages deployment, and explicit validate/TestPyPI/PyPI targets. Publishing requires the matching version tag and configured publisher environment; the default release target only validates artifacts. Python CI and the release gate also run tools/check_design.py to reject stale bound archives and inconsistent example bundles. Account setup and uploads are external actions, not an implemented local identity service.

tools/check_release.py builds wheel/sdist, compares packaged Python/Lean/schema bytes to current sources, inspects license/version/private-asset exclusions, and runs twine check. tools/smoke_wheel.py WHEEL [--require-lean] creates a clean venv, installs without the checkout on sys.path, exercises source materialization and request preparation, preserves pending checks, and verifies/replays a real theorem when the configured backend is available. tools/check_tutorials.py [--require-lean] executes four English tutorial Python blocks in temporary working directories. Historical engineering specifications remain in their original language; public README/site/community guidance is English.

### 11.4 Completed local validation (2026-12-03)

The stable v0.19.0 runtime passed 229 required-Lean unittest cases with no skips
(1977.224 seconds). All 45 declaration modules were separately rechecked; four
English tutorial blocks passed outside the checkout with actual proof/replay
assertions and also without a ready backend. The ordinary backend-free suite
ran 136 tests successfully with 14 expected skips.

Wheel/sdist build, twine/content/license inspection, independent sdist rebuild,
clean-environment wheel install, explicit network/cache setup, wheel-owned
writable project build, actual theorem/replay, and an independently installed
community distribution all passed. Existing pinned toolchain/dependency
checkouts were reused for setup; a fresh-machine installation and remote CI
have not been executed. The English site has 15 pages and passes strict build.

Eight historical experiment matrices were actually refreshed (134 experiments,
157 rejection checks, 18 additional Lean instances); 406 theorem types were
re-exported. Contest proof/refutation/rejection/replay archives were regenerated.
The design check passed for 75 rebuildable bundles and 429 local links. Logs
are local under .physhorizon/open-source. No public repository creation, push,
Pages deployment or package-index upload occurred.

### 11.5 Public source publication

The public source repository is https://github.com/SciMate-AI/PhysHorizon,
with main as its default branch. The initial source commit is
33896a259fbadf23e9d8bc7e6e996d1bbc1b4051. Runtime, formal semantics and JSON
interfaces remain unchanged. Python CI uses Ubuntu 22.04 for the 3.9/3.12/3.13
matrix because Ubuntu 26.04 lacks the required Python 3.9 setup artifact;
fail-fast is disabled so each version retains its own result. GitHub Pages
is configured to use the documentation workflow. Package-index upload remains
pending and is independent of source publication.

Remote validation of source commit cab6f6a266ca2712612c95b848cabe88cd231bf6
passed the Python 3.9/3.12/3.13 matrix and documentation job. The English Pages
deployment completed, and https://scimate-ai.github.io/PhysHorizon/ was verified
over unauthenticated HTTPS with status 200. These remote software/package
checks did not provision Lean and do not replace the actual-backend local
formal validation in section 11.4.

### 11.6 First PyPI release preparation

Version 0.19.0 is selected for the first public PyPI upload. The existing
macOS keyring holds the upload-service credential; no credential is stored
in the repository or package. Twine's first accepted upload creates the
physhorizon project. Public install instructions and release metadata are
prepared for the release. No runtime, Lean, JSON, or plugin interface changes
are introduced; the release must preserve the previously checked runtime
and formal-environment bindings. Upload and public-index installation results
are recorded only after actual completion.

PyPI accepted both 0.19.0 files and created the public physhorizon project.
The uploaded wheel SHA-256 is
bc09a899b642fb003d894b42dbdcc6dfc3ac33ad173e0582954de1810ef79da8;
the source archive SHA-256 is
32645c1b3906537dfd98407fac62f415586f87129827a7bbeefe1e5736936acd.
Both remote digests match the inspected artifacts. Source commit
bc450ffd4ad4354aeecd58c41be726866e9a440f is the release-tag target.
A clean-environment public-index installation passed, including actual
theorem verification and replay using the explicitly configured existing
pinned backend. Runtime and formal-environment bindings are unchanged.
The public manifest is site_docs/assets/releases/0.19.0.json; it includes
no credential or local machine path. PyPI supports the documented pip install
command now; no test-index or unconfigured Trusted Publisher is implied.

### 11.7 Bilingual documentation

Repository labels use the canonical SciMate-AI/PhysHorizon casing. The English
README links to README.zh-CN.md and both READMEs link to the hosted English and
Simplified Chinese tutorials. CONTRIBUTING.md has a paired Chinese version;
community documentation and discussion may use either language.

The MkDocs site keeps existing English routes and adds /zh/ for Simplified
Chinese. Each of the 19 English pages has a complete name.zh.md counterpart.
mkdocs-static-i18n generates page-specific language links, translated navigation,
localized UI language and alternate-language metadata. Shared release assets
remain language independent. Chinese search uses jieba segmentation; i18n and
jieba are optional documentation-build dependencies only.

tools/check_translations.py requires complete page pairing, equal fenced code,
the canonical repository label, reciprocal page language links, local output
links, bilingual search content and paired repository READMEs/contribution
guides. tools/check_tutorials.py executes all twelve English/Chinese tutorial
blocks and retains actual-backend assertions with --require-lean. CI, Pages
and release validation run the bilingual structure check after strict build.
No Python runtime, Lean, JSON or plugin interface changes are introduced.
The published 0.19.0 files and release tag are unchanged.

### 11.8 Contributor Skill, worked examples, and Chinese project brief

`skills/physhorizon-development/SKILL.md` is a portable development Skill for
external coding assistants. Its workflow reference and optional Codex UI metadata
ship in the same folder. The public usage guide explains direct instruction-file
use and copying into a local skill directory. It grants no publication permission
and adds no agent runtime, law selector, or planning loop to the library.

The English/Chinese tutorials now include `tutorials/micro-macro`,
`tutorials/free-fall`, and `tutorials/reading-the-code`, plus the contributor Skill
guide. Their executable Python blocks match the source examples in
`examples/tutorials/` after snippet markers are removed. The free-fall tutorial
uses the versioned guarantee-only bundle from the checkout; the particle example
works with the installed package. Tests materialize the former's input file in
a temporary working directory and check actual guarantee/replay and strict-budget
behavior with `--require-lean`. The code design page quotes the actual
`Motion`/`SecondLaw` declarations, checked against the formal source.

Math formulas use `pymdownx.arithmatex` and a pinned MathJax 3.2.2 renderer.
The nine-page Chinese brief is `site_docs/assets/PhysHorizon-zh.pdf`; editable
Tectonic sources and build instructions are in `docs/brief/zh/`.

```sh
python3 tools/run_showcases.py --require-lean
python3 tools/run_showcases.py --require-lean --closure-counterexample
python3 docs/brief/zh/build.py --require-lean
python3 docs/brief/zh/build.py --reuse-results
```

The first command executes both examples and actual replay, cross-checks exact
particle arithmetic, and writes local teaching results and bound assessments.
The optional `--closure-counterexample` adds the brief's two same-center states
in a quadratic field and five existing full propositions from
`mechanics.coarse_graining`: `quadratic_closure`, `center_dynamics`,
`center_flow_bound`, `nonlinear_closure_not_identifiable`, and
`equilibrium_cloud_laws`. Both specified-state certificates and the theorem
request are checked and replayed; mass-weighted arithmetic is recomputed
independently. The all-time stationary witness is separate from snapshot
projection, which does not certify trajectories. This documentation helper is
`docs/brief/zh/counterexample.py`; the flag is opt-in for the standalone showcase
runner and enabled by the fresh PDF build. The default runner still checks the
two original public tutorial examples.

The fresh PDF build repeats that work, generates tables and marker-based code
snippets, independently checks free-fall expressions using exact fractions and
high-precision square roots, then checks page count, font embedding, text bounds,
and TeX overflow. The generator rejects fabricated results, incorrect center
acceleration, and edited printed table cells. The second edition is a nine-page
Chinese essay on reality/model distinctions, observable-based Horizons,
scientific judgment in the AI era, and open scientific knowledge. Editorial
intent and actual feedback are recorded in `docs/brief/zh/reader.yml`.
The last command only typesets archived teaching data; it is explicitly not a new
formal verification. The public teaching summary and PDF do not replace exact
certificate checking. These are development/documentation interfaces; Python,
Lean, exchange dialects, and the published PyPI artifacts are unchanged.


## 12. Mechanics dynamics extension (0.20, unreleased)

The development package is 0.20.0; the public PyPI package remains 0.19.0.
Eight catalogs add 72 full quantified propositions through the existing
`build_catalog`, `installed_index`, `describe_theorems`, and `match_theorem`
interfaces. Section 4.19 records their structures, premises and limits. Total:
478 templates, 442 mechanics templates, 53 Lean declaration modules, 735 resources.
The exchange envelope and existing dialects are unchanged. No new arbitrary ODE,
heavy-top JSON solver, continuous-mass mesh dialect or agent is introduced.

The new catalogs passed expected-type, actual kernel, transitive-axiom and
replay checks. All 478 full types were exported and checked, and all 53 modules
passed independent leanchecker replay. The eight experiment matrices were
actually rerun under the current runtime: 142 experiments, 171 rejection checks,
and 33 extra concrete Lean kernel instances. Contest certificates, refutation,
rejection cases and fresh replay were also regenerated. Fourteen actual-backend
tutorial blocks, the strict bilingual build (20 pairs / 40 pages), and design
checks passed. Local wheel/sdist source-content checks passed; an isolated wheel
import outside the checkout checked and replayed new dynamic-link propositions
using an explicitly selected existing pinned Lean project. This is not a cold
toolchain installation or a new public release.

The final stable-runtime command
`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`
passed all 229 tests with no skips in 1962.954 seconds. The regression includes
the new catalog and concrete dynamics subtests. Design checks passed for 83
rebuildable bundles and 496 local links. Changed runtime and Lean sources
invalidate older assessments; archives were re-executed rather than relabelled.


### 2026-12-04 development: mechanics gap expansion

Sixteen additional catalogs freeze 116 complete expected propositions, bringing
the checkout to 594 theorem templates (558 mechanics), 69 Lean declaration
modules and 927 discoverable resources. The new Lean objects, premises and
catalog identifiers are specified in section 4.19. The envelope, existing JSON
dialects, 19 plugins/checkers and caller-selected tolerance semantics are unchanged.
All 16 catalogs passed actual type/kernel/transitive-axiom checks and a fresh
backend's proof re-execution and replay; all 69 modules passed independent
leanchecker replay. All 594 complete types, premises, conclusions and axioms
were actually exported and checked. Eight experiment matrices were regenerated
under the current runtime: 158 experiments, 178 rejection checks and 51 extra
concrete Lean instances. The contest certificates, independent refutation,
six rejection cases and fresh replay were also regenerated. Design checks
passed for 99 rebuildable bundles and 501 local links. Fourteen bilingual
tutorial blocks, strict builds and language-switch checks passed; an isolated
wheel installation proved and replayed the particle-memory theorem using an
explicitly selected existing pinned Lean project. The final command
`PHYSHORIZON_REQUIRE_LEAN=1 python3 -m unittest discover -s tests -v`
passed all 229 tests with no skips in 2569.612 seconds. The new catalogs and
concrete positive/negative probes are included as subtests; the top-level test
method count is unchanged. The public PyPI 0.19.0 artifacts have not been changed.

2026-12-04 / v0.21.0：新增第4.22节公共力学模型方言与配置接口；六工件定义独立于候选，具体请求共11工件。单体常力／Hooke模型与恒外力有限粒子系共用检查入口，实际证明模型实现、合法解非空、表示对应或质心闭合；Unknown／简单符号量只保留定义，不伪造完成证据。20插件／checker、71声明模块、929可发现资源，原594目录模板和旧bundle语义保持。首批17项真实Lean测试及3项模型／4项错误候选实验通过；完整回归与最终集成验证另记，不沿用旧轮结果。

本轮最终验证：要求真实Lean的完整unittest共246项全部通过、无跳过，2373.584秒；Lake构建6468 jobs及71模块逐一leanchecker通过。八组历史矩阵158项实验／178项拒绝／51项具体实例、594项实际类型导出、四球证书／反证与新后端重放均按最终运行时重新执行。设计检查通过102个可重建bundle与526个本地链接；16段双语教程实际后端与缺后端运行、21对／42页严格构建及翻译检查通过。0.21.0本地wheel／sdist检查及隔离wheel的弹簧／粒子系实际证明和新后端重放通过。公开PyPI仍为0.19.0；未新增Agent或全库适配器迁移。最终摘要与日志见architecture本轮记录。

2026-12-04 / v0.22.0：第4.23节增加不可变的Observer、AffineConstraint、RigidModel与ComposedModel，以及独立组合方言；复用mechanics.core_models适配器和lean4.mechanical_model检查器。定义不依赖候选，约束乘子／刚体姿态属于待求状态；检查合法解非空、约束反力与位置保持、能量平衡、坐标运输及刚体—质心—观察系联络。mechanics.composition目录公开8个完整量化命题，全系统602模板／72声明模块／944资源；一般构造器范围与有限Python候选编译范围分别记录，不增加默认容差或Agent运行时。

本阶段已完成Lake构建6470 jobs及72模块独立leanchecker重查；12项新增真实后端测试、6项组合实例与重放、10项完成后的Lean候选拒绝均通过。另以全称命题检查任意上下文中的观察系行为等价、受约束观察系行为等价，以及带合力闭合前提的刚体—质心—观察系组合，三项均通过实际内核。18段双语教程实际后端运行、22对／44页严格构建与语言切换，以及0.22.0隔离wheel中的弹簧／粒子系／观察系组合证明与新后端重放均完成。完整回归与历史归档正在执行，最终结果完成后追加；不将前一阶段结果计作本轮重跑。

本阶段最终验证：要求真实Lean的完整unittest **258项全部通过、无跳过，2500.696秒**。八组历史矩阵159项实验／178项拒绝／51项具体Lean实例、602项完整类型导出及内核检查、四球证书与新后端重放全部按最终实现重执行；公共模型3项／4项拒绝、本轮组合6项／10项拒绝亦归档。新增联络经原match_theorem及replay_application接口实际应用和新后端重放通过。设计检查通过109个可重建bundle、546个本地链接及精确工件／源码／证书绑定；最终双语构建、翻译、Python3.9语法与git diff --check均通过。运行时摘要及日志见architecture本轮收尾记录。此开发版尚未推送或发布。


2026-12-04 / v0.23.0：第4.24节增加22个目录／149个完整命题，保持原theory_catalog及20个插件／checker。现有751个全称模板（力学715）、94声明模块、1190资源；通用对象可由Lean组合，有限Python候选语言没有扩张。新目录完整类型／内核及新后端重放已实际通过；具体轨迹／场／边界／事件与必要前提删除均实际检查。完整回归及归档收尾结果见architecture本轮记录，不复用前轮pass。

教材实际矩阵已重新生成82项实验、72项具体Lean实例和114项拒绝检查；使用本轮运行时与形式化环境，未修改旧证书摘要冒充重跑。接口与交换方言在该收尾阶段没有变化。

最终验收完成：要求真实Lean的完整回归 **262项全部通过，无跳过，3577.089秒**；Lake构建6516 jobs、94模块独立leanchecker及751项完整类型／传递公理导出检查通过。八组历史矩阵181项实验／194项拒绝／72项额外具体实例、四球主证书／独立反证／六项拒绝与新后端重放均按当前实现重执行并归档。设计检查通过131个可重建bundle和566个本地链接；20段双语教程实际运行／重放、23对／46页严格构建及本地wheel／sdist验收通过。完整范围、环境摘要和日志见architecture本轮收尾记录。


2026-12-04 / 分析证明补充：第4.25节增加HyperbolicScattering与Korn两模块、26个完整命题，
合计777模板／力学741／96模块／1228资源。Lake构建7862 jobs通过；实际内核、公理、全库重放与回归
正在按当前源码执行，完成后记录最终结果。Korn不等式已从真实导数与积分推导，并延拓至实际光滑梯度的L²闭包；
一般非线性KAM、任意初态全局刚体／圆锥坐标重构和一般带边界弹性仍有独立未完成命题。

分析补证阶段验收：4项实际专项测试通过（271.038秒），777项完整类型与公理导出通过，
96模块独立leanchecker通过。两个新增资源均经原match_theorem应用及新后端replay_application重放；
新增目录缺后端测试独立核对结构pass、推导pending及空证书数组。20段配对教程实际运行与缺后端运行、
23对／46页严格构建、96模块安装包源码及隔离wheel证明／重放均通过。最终回归与教材归档结果后记。
教材矩阵已重新执行84项实验、76项具体Lean命题与118项拒绝检查；八组历史矩阵合计183项实验／198项拒绝。
设计检查已通过133个可重建bundle、570个本地链接及当前运行时／环境／源码／证书绑定。无额外接口变更。
最终要求真实Lean的完整发现集合266项全部通过、无跳过：79项标准discovery完成记录与187项分模块并行续跑
逐项核对完整方法集合一致；5个进程全部成功，续跑1039.200秒，不称为单次串行总耗时。
新增目录缺后端检查另按最终测试源码复跑通过。此前运行中状态到此关闭，验证及剩余数学义务见architecture本轮记录。
已验证源码提交711f2c6060f82a4d1cad36c116376179e86b0bce已推送main，Python多版本／文档CI及双语Pages部署成功；
普通CI不替代本地真实Lean验收。公开PyPI工件仍为0.19.0。

2026-12-04 / 范围调整：核心职责与停止条件改按architecture第18.3节执行；上述三类专项深定理
保留为未实现的可选理论包，当前不排期，不作为通用框架完成条件。没有接口／运行时／证书变更。
本轮设计与归档绑定、23对／46页严格双语构建／切换，以及20段缺后端教程检查通过；
未重跑实际Lean全库，既有数学保证及各请求证明义务保持。

2026-12-04 / 电动力学基础验收：第4.26节新增5目录／28个完整命题、2个Lean模块，
开发版0.24.0；现有805模板／741力学／98模块／1280资源，交换envelope和目录方言保持0.1。
28项命题的独立期望类型、内核／传递公理及新后端重放通过；11项具体探针含8项证明与3项错误提交拒绝，
另有6项必要前提删除检查。完整discovery集合272项全部通过、无跳过，以63项标准运行完成记录与209项
分片／检查点续跑逐项核对，无遗漏或重复；98模块独立leanchecker、805项实际类型导出通过。
历史八组矩阵183项实验／198项拒绝／76项额外具体命题及公共模型、组合与四球证据已在当前环境重执行。
设计检查通过138个可重建bundle／585个本地链接及当前证据绑定；22段中英文教程分别在真实Lean和
刻意缺后端时从仓库外执行通过，24对／48页严格双语站点、wheel／sdist源码核对与隔离wheel证明重放通过。
实际范围与完整进度见architecture的本轮记录；未提交、推送或公开发布，PyPI仍为0.19.0。

2026-12-04 / 发布准备：用户授权推送并发布已验收的0.24.0，本轮无接口变更。
中英文教程门槛和发布说明同步到0.24.0；最终公开状态与工件核对见architecture发布记录。

2026-12-04 / 0.24.0已发布：源码25bfaf26941a3e2232bfe3997be08d0a4d9a92d3及v0.24.0标签已推送，
PyPI两工件摘要和大小与已检查候选一致。公开索引全新安装后，电荷连续性、感应近似和非零平面波
均实际证明与重放通过；发现1280资源和98模块。多版本CI及双语部署成功，无新增接口。
发布清单为site_docs/assets/releases/0.24.0.json，最终状态见architecture发布记录。
