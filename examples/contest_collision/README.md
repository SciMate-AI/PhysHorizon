# 四球碰撞：形式化题目与自己的交卷代码

这道题可以从冲量形式的 Newton 定律、弹性恢复关系、理想柔绳约束和无外力运动自行推导。教材定理库用于复用；先收录整套教材不是写题解的条件。本例没有往已安装理论目录添加任何竞赛题定理。

文件分工：

| 文件 | 内容 |
|---|---|
| [problem.txt](problem.txt) | 用户题图的人工核对转录，无教材出处要求 |
| [Scenario.lean](Scenario.lean) | 来源实体、正符号参数、构形及碰前状态 |
| [Model.lean](Model.lean) | 显式冲量／柔绳／恢复模型、未知碰后变量、动力学关系及观测 |
| [Problem.lean](Problem.lean) | 可替换模型下的观测目标及兼容的较强交卷规格 |
| [Submission.lean](Submission.lean) | 自己提交的答案与完整证明，可自由写中间定义和引理 |
| [answer.json](answer.json) | 对外报告的精确答案表达式，另证其等于 Lean 中已证明的答案 |
| [bundle.json](bundle.json) | Scenario／Context／Horizon／题目／交卷／Claim DAG 的内容绑定 |
| [local_plugin.py](local_plugin.py) | 显式注册的本地适配器，调用现有 Registry、LeanBackend 与证据接口 |
| [Counterexamples.lean](Counterexamples.lean) | 错误时间及忽略绳子冲量的实际反证 |

在仓库根目录运行：

```bash
python3 examples/contest_collision/build_bundle.py
python3 examples/contest_collision/run.py verify
python3 examples/contest_collision/run.py replay
python3 examples/contest_collision/run.py experiments
```

输出默认保存在 `.physhorizon/contest-collision/`，包括 `assessment.json`、`wrong-answer.assessment.json` 和 `experiments.json`。`replay` 用新进程执行真实 Lean；`experiments` 还检查错误答案、语义替换、公理和未完成证明。固定存档见 [实验记录](../../docs/experiments/contest_collision.md)。

## 题目输入如何形式化

原场景保留四个刚性小球、两根柔绳、等质量、初态、几何和提问；未给数值的 `m/l/v0` 保持 Unknown。独立 Context 将这三个量声明为带 SI 单位的全称正实参数，不填例子数值。Horizon 采用题目的平面平动／极短正碰理想化：碰撞阶段记录速度跳变，随后断线且无断线冲量，碰后阶段为光滑的无外力运动。

坐标为 `A=(-l,0), B=(0,0), C=(l/2,√3l/2)`；D 在碰撞模型中的位置取原点。实体由 `Ball` 枚举，构形与速度分别是 `Ball → Plane`，碰撞结果为 `ImpactState`，碰后运动复用系统现有 `Newton.Motion 2`，ABC 质心复用 `Bodies.MassDistribution`。

`ImpactLaws` 的字段是实际向量冲量方程、非负接触／张力冲量、两根绳子的非伸长不等式及互补条件，以及恢复系数为 1 的法向速度关系。绳子可以松弛；证明从这些条件推出两根绳子的冲量均为正，再确定速度。没有先把柔绳变成刚杆。`FreeFlight` 给出初始位置、碰后速度及 `m*a=0`，其导数由 `Motion` 结构携带。

来源场景不包含 `ImpactLaws` 或已解碰后速度；冲量、柔绳和无外力关系是明确选定的建模条件。`Dynamics` 允许替换碰撞／后续运动关系，`Admissible` 定义当前模型允许的状态和轨迹。

一般的 `ObservationSpec D answerTime` 要求合法解非空，且对所有合法状态和轨迹证明观测性质，不要求整个碰后状态唯一。保留的较强 `SubmissionSpec answerTime` 要求：几何成立、碰撞与碰后轨迹确实存在、碰撞结果唯一，而且对**任意**满足定律的碰撞状态和后续运动，提交时间为正、在 `t≥0` 上取得全局最小距离且只有该时刻取到。验收命题不含时间答案或最短距离的数值公式。`observation_of_submission` 实际证明强规格蕴含教材动力学下的一般观测规格。

## 交卷代码推导什么

记 `s=√3, v=v0`。求得碰后速度：

| 球 | x 速度 | y 速度 |
|---|---|---|
| A | `sv/12` | `0` |
| B | `sv/12` | `-3v/4` |
| C | `-sv/6` | `-v/2` |
| D | `0` | `v/4` |

同时得到接触冲量 `5mv/4`、AB 张力冲量 `smv/12`、BC 张力冲量 `smv/3`，并验证整体动量和动能守恒。

由无外力运动与实际质心定义，得到

\[
R_G(t)=\left(-\frac l6,\frac{\sqrt3l}{6}-\frac{5v_0t}{12}\right),\qquad
r_D(t)-R_G(t)=\left(\frac l6,\frac{2v_0t}{3}-\frac{\sqrt3l}{6}\right).
\]

交卷代码中的核心定义和最终声明为：

```lean
def answerTime (p : Parameters) : ℝ :=
  rootThree * p.length / (4 * p.speed)

theorem correct : SubmissionSpec answerTime := by
  intro p
  refine ⟨geometry p, ?_, ?_⟩
  · exact ⟨collision p, collision_laws p,
      ⟨motion p (collision p), free_flight _ _⟩,
      fun r hr => collision_unique p r hr⟩
  · intro s q hs hq
    have he := collision_unique p s hs
    subst s
    exact ⟨answer_positive p, unique_minimum p q hq⟩
```

配方恒等式为

\[
d(t)^2=\left(\frac l6\right)^2+
\left(\frac{2v_0}{3}\right)^2
\left(t-\frac{\sqrt3l}{4v_0}\right)^2.
\]

因此对所有正参数，答案为 `t=√3l/(4v0)`，附带求出最短距离 `l/6`。`correct` 证明的是全局唯一最小值，并且包含解的存在性；仅证明某个驻点或从矛盾条件推出结论无法交卷。

## 验证接口和边界

本地适配器产生两项真实 Lean 证书：碰撞定律／唯一性／守恒，以及旧强规格、新的一般观测规格和提交答案一致性。后者的 Claim 显式依赖前者；现有 engine 生成证据 DAG、执行状态、多维判定和可重放的 Assessment。`answer.json` 的系数是待证明输入：`1/4` 和等价的 `2/8` 都能通过，`1/2` 的对应证明失败。输入检查不查答案表，也不预设物理容差。

候选证明失败返回 `completed/inconclusive`。另一个实际 Lean 反证证明 `1/2` 的候选比正确时刻严格更远，因而其最优性命题为假；不能仅由编译失败得出这个结论。`True.intro` 不能代替题目规格，`sorry` 和自设公理由传递公理审计拒绝。改为 ABCD 质心、碰前断线或不同源码会与原题绑定不符。

目前通过显式 Python 注册运行本例；默认 CLI／默认注册表仍只接受已经实现的方言。题目与学生 Lean 文件是本机开发者代码，JSON 仅固定允许文件的内容，不从 JSON 执行任意源码。这轮交付的是本题可检查的自写题解及本地适配示例；通用的任意题目 JSON 编译器和不可信交卷隔离服务尚未实现。

本地方言现为`example.contest_collision/0.2`，共12工件，新增provenance账本。编译顺序为Scenario → Model → Problem → Submission，四份源码及角色账本进入绑定。`statement_ledger()`／输出`modeling_support`列出给定事实、未知参数、模型假设、候选状态和推导结果；答案依赖的模型条件为newton／impact_model／post_model。账本只检查显式依赖，实际证明由两项Lean证书完成，不自动验证文字含义或证据句柄。
