# 组合物体、约束和观察系

使用 **PhysHorizon 0.24.0 或更高版本**及已构建的锁定Lean项目。
PyPI与源码环境准备见[安装指南](../getting-started/installation.md)。

**核心定义尽量少一点，模型和定理通过组合不断生长。** 力律、约束和观察系是独立的建模选择，
可以共享模型接口和既有证明。请求检查时才创建独立的候选解。

## 从旋转坐标观察一个移动约束

取质量2 kg的质点，初始位置(1,1,1) m、速度(2,2,2) m/s，外力(4,4,4) N。
施加理想约束

\[
x+y=2+4t,\qquad v_x+v_y=4.
\]

在绕z轴以2 rad/s旋转的坐标中观察它：

```python
from physhorizon import MechanicalScene, newtonian, AffineConstraint, Observer, evaluate, replay

scene = MechanicalScene.create("A body under an explicit force and an ideal moving constraint.")
particle = newtonian().particle(
    scene, "body", mass="2", position=["1", "1", "1"], velocity=["2", "2", "2"],
    law={"kind": "constant", "force": ["4", "4", "4"]},
)
constraint = AffineConstraint.create([["1", "1", "0"]], ["4"], position=["2"])
observer = Observer.axial(
    origin=["0", "0", "0"], velocity=["0", "0", "0"],
    acceleration=["0", "0", "0"], angular_rate="2",
)
model = particle.constrained(constraint).observed_by(observer)
assert model.digest == particle.observed_by(observer).constrained(constraint).digest
assert not any(a.kind == "candidate_solution" for a in model.artifacts)
bundle = model.request(duration="3")
assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
print(assessment["mechanical_model"]["views"])
print(assessment["overall"])
print(replayed)
```

可运行源码是 `examples/tutorials/composable_mechanics.py`。
Lean就绪时评估与重放均返回 `pass`；缺少后端时，结构检查保留结果，证明检查仍为pending。

基准系中的答案是

\[
x=1+2t,\quad y=1+2t,\quad z=1+2t+t^2.
\]

乘子为−4 N，反力为(−4,−4,0) N，加速度为(0,0,2) m/s²。这些值先作为候选工件提出，
再根据独立的外力、约束和初态证明。旋转系零时刻的加速度则为(4,−12,2) m/s²；
若直接填写(0,0,2)，遗漏旋转项，实际证明就会失败。

## 验证了什么

| 检查 | 作用 |
| --- | --- |
| 精确Gram逆 | 确认约束行独立，乘子计算成立 |
| 合法状态存在 | 防止不相容约束给出空泛结论 |
| 所有合法轨迹在[0,3]一致 | 认证答案，不只检验一条样例轨迹 |
| 保留位置条件 | 对约束求导不能丢掉积分常数 |
| Newton–d’Alembert对应 | 复用已有分析力学表示 |
| 反力功率与能量平衡 | 移动约束可以输入或带走能量 |
| 力、约束、反力的参考系变换 | 新坐标中仍描述同一动力学 |
| 观测行为相等 | 对全部合法运动建立共享基准观测的联络 |

本例反力功率为−16 W。因此，质点动能与外力势能之和可以变化；认证的是实际能量平衡。
静止齐次约束是另一个特殊情形。

`constrained()` 与 `observed_by()` 的调用顺序不影响结果，因为约束明确写在所选**基准系**中，
编译器负责变换到观察系。再次添加观察系或约束需要明确的新规格，重复调用不会悄悄覆盖构件。

## 刚体沿同一条组合路径接入

`profile.rigid_body(...)` 指定有限正质量材料点、关于质心的互异参考坐标、质心和角速度的初态、
基准系外力及体坐标力矩。定义中没有求解后的姿态。
`rigid.observed_by(observer)` 使用两条实际联络：

```text
Rigid Euler model -> center-of-mass particle model -> observer-coordinate model
```

第一条要求合力闭合，第二条携带全部惯性项。组合保留质心位置和速度。
候选还必须满足姿态导数与角速度兼容、实际惯量和欧拉方程，并证明等价的基准系角动量平衡。

`examples/composable_mechanics/` 中的完整样例具有非对角惯量和非零力矩。
将力矩替换为零会被拒绝。结果与十个错误提案保存在
[实验档案](https://github.com/SciMate-AI/PhysHorizon/blob/main/docs/experiments/composed_mechanics.md)中。

## 扩展范围

一般光滑约束、依赖整条轨迹的力、完整约束的位置条件，以及可微观察系，可以直接使用
`MechanicalComposition.lean` 的通用构造器。Python当前编译常力下的常系数满行秩仿射约束、
笛卡尔或轴向旋转观察系，以及稳态轴向转动的刚体候选。
其他刚体运动仍可在Lean中形式化，有限候选族不代表任意刚体ODE求解器。

刚体接触和滚动约束作用于姿态与转动。Python明确拒绝把质点约束直接套给刚体；
贡献者需要提供相应姿态空间定律及联络证明。

联络命题已通过普通的[发现与定理接口](reuse.md)列入 `mechanics.composition`。
搜索结果描述前提，真正的定理应用需要消解这些前提。
