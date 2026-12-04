# 用公共力学核心建立模型

使用 **PhysHorizon 0.24.0 或更高版本**及已构建的锁定Lean项目。
PyPI与源码环境准备见[安装指南](../getting-started/installation.md)。

模型可以在求出答案之前定义：它描述哪些运动是允许的。使用者选择理论、建模对象，
填入题目条件；公共配置负责展开常用约定，已有定律和证明负责复用。
之后提出的轨迹保存在另一个对象中。

## 一个二维弹簧系统

设质量为 2 kg、刚度为 3 N/m，初始位置为 (1, −1) m，初速度为 (0, 2) m/s。
选择牛顿力学配置，再建立质点弹簧模型：

```python
from physhorizon import MechanicalScene, newtonian, evaluate, replay
from physhorizon.lean_backend import LeanBackend

scene = MechanicalScene.create("A body represented by an isotropic spring model.")
profile = newtonian(dimension=2)
model = profile.particle(
    scene, "body", mass="2", position=["1", "-1"], velocity=["0", "2"],
    law={"kind": "hooke", "stiffness": "3"},
)
assert not any(a.kind == "candidate_solution" for a in model.artifacts)
bundle = model.request(duration="3")
assert bundle.get("scenario").ref == scene.artifacts[1].ref
assert bundle.get("candidate").payload["bodies"][0]["frequency_squared"] == "3/2"

assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
if LeanBackend().status()["available"]:
    assert assessment["guarantee"]["verdict"] == "pass"
    assert assessment["acceptance"] is None
    assert replayed["verdict"] == "pass"
    statement = assessment["theorem_certificates"][0]["result"]["details"]["audit"]["statement"]
    assert "lagrangeModel" in statement and "hamiltonModel" in statement
    print("Checked: existence, all lawful trajectories, energy, and three representations.")
else:
    print("Model constructed; formal evidence remains pending until Lean is available.")

unknown = profile.particle(scene, "body")
assert "0.law" in unknown.missing_parameters
assert not any(a.kind == "candidate_solution" for a in unknown.artifacts)
```

对应源码是 `examples/tutorials/mechanical_models.py`。

候选轨迹使用精确的 \(\omega=\sqrt{3/2}\)：

\[
x(t)=\cos(\omega t),\qquad
y(t)=-\cos(\omega t)+\frac{2}{\omega}\sin(\omega t).
\]

Lean 检查真实平方根和导数。完整预期命题还证明合法解存在、所有合法轨迹在 [0,3]
内给出相同的位置和速度、能量守恒，以及同一上下文下 Newton、Lagrange、Hamilton
三个模型的对应。生成器给出的轨迹仍需接受这些检查；改变初态或频率，证明会失败。

## 每个代码对象的含义

| 对象 | 含义 |
| --- | --- |
| `scene` | 原始文字、实体身份和有来源的数量槽；保留文字，不解析文字 |
| `profile` | 采用有版本的伽利略时空、惯性笛卡尔坐标和 SI 单位，并明确覆盖为二维 |
| `model` | 正质量、Hooke 力及初态条件，以全部合法运动表达模型 |
| `bundle.get("candidate")` | 显式调用 `request()` 后才创建的解析轨迹候选 |
| `assessment` | 对配置、模型和证明实际检查的结果，绑定本次精确输入 |

选择牛顿力学后，无需重新填写其时空定义。质量、初速度、具体力律和验收容差仍由问题决定。
信息不足的 `model` 可以先保存为定义，`missing_parameters` 给出本次具体编译还缺什么。
有来源的数量槽可以提供已知值；显式建模值与之矛盾时会被拒绝，原 Scenario 保持原样。

## 复用发生在哪里

`Kinematics.lean` 提供已有 `Motion` 类型，与具体受力问题分开。
`MechanicalModels.lean` 提供少数构造：上下文与定律组合、质点问题、有限粒子系、
自然 Lagrangian 与 Hamiltonian 表示，以及质心投影。

弹簧模型提供自己的势能和梯度，再由通用表示定理保留上下文和观测，
由已有谐运动与唯一性定理得到解。常力问题使用相同模型接口，只替换势能。
两类问题共用一个适配器和检查器。

高级使用者可以直接在 Lean 中给这些构造器提供一般力谓词、可微势能、适用域和观测，
不必为每个新定理添加 JSON 模板。具体 Python 编译器目前支持 1–4 维常力和正刚度各向同性 Hooke 力。

## 粒子系与质心

`profile.particles(scene, particles)` 复用已有正质量分布对象。
有限系统编译器当前接受恒定外力，检查各候选运动及初态，再证明投影运动实现质心模型。

通用 Lean 构造 `centerRefinement` 要求证明微观合力确实具有所声明的宏观形式。
投影本身不会补出这份证明；新的闭合定理或 Horizon 联络应在这里接入。
[动态联络教程](dynamic-horizon.md) 展示了包含隐藏状态和记忆的情形。

配置记录版本、默认项、覆盖项和实际展开选择。更改参考配置会改变模型输入图，
使旧证据失效；重放会检查当前输入和证明工具。

实现细节见[代码设计与含义](reading-the-code.md)和[Python 接口](../reference/interfaces.md)。

[组合力学教程](composable-mechanics.md)进一步将受力模型与约束、观察系组合，
并通过质心联络连接刚体模型。
