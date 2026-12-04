# 电磁场与视域联络

使用 **PhysHorizon 0.24.0 或更高版本**及已构建的锁定Lean项目。
PyPI与源码环境准备见[安装指南](../getting-started/installation.md)。

## 可复用的场与定律

`Scalar` 是固定笛卡尔坐标图上的无穷次可微实场，包含一个时间和三个空间坐标。
`Vector` 组合三个标量场；`Field` 保存E、B，`Source` 保存电荷密度和电流，
`Excitation` 保存D、H。`Medium` 显式选择正的常数epsilon与mu，给出
D=epsilon E、H=B/mu。其他本构关系可直接使用 `Excitation` 和 `MaxwellOn`。

Maxwell方程是定律谓词，不预设候选解。已有 `Model` 分开保存场景、假设、Horizon、
定律和观测；`lorentzParticle` 复用力学质点构造器。真实导数用于证明开域上的
电荷连续性、Poynting局域能量平衡、势的齐次方程和规范不变性。非零平面波
是实际解，其epsilon*mu*c^2=1关系要经过检查。

## 两种不同的视域联络

`steadyToStatic` 与 `staticToSteady` 在显式定常条件下保留场景、状态和观测，
证明两种定律表述等价。`inductionApproximation` 在**固定势表示**中比较保留与
舍去-partial_t A的电场观测，分量误差由 |partial_t A_i| 控制，接入已有通用
近似组合。拆分本身依赖规范，完整E、B则已证明规范不变。近似场并不自动
满足完整静态Maxwell方程。

取A_x=t/7、phi=0，完整电场为-1/7，舍去感应得到零。分量误差精确为1/7 V/m；
再乘3 C电荷，电场力误差精确为3/7 N。这是输入推导出的结果，不是系统默认
容差。这里只比较电场力；磁场力若改变，需要自己的误差界。

## 执行检查

代码导出电荷连续性定理的真实完整类型，验证三条全称联络定理，
再检查具体感应和力误差。可运行源码为
[electromagnetism.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/electromagnetism.py)。

```python
from physhorizon import evaluate, replay, installed_index
from physhorizon.canonical import digest
from physhorizon.discovery import describe_theorems
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog

index = installed_index()
key = "electromagnetism.maxwell/charge_conservation"
description = describe_theorems(index, [key])
bundle = build_catalog("electromagnetism.horizon_links", [
    "static_equivalence", "induction_approximation", "induction_bound",
])
assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
print(description["reason"], assessment["guarantee"], replayed["verdict"])

statement = """let P := PhysHorizon.ElectromagneticExamples.rampPotential (1/7)
  |(P.field.electric 0).value (0,0)-
    ((PhysHorizon.Electromagnetism.electrostaticField P.scalar).electric 0).value (0,0)|=1/7 ∧
  |(3:ℝ)*(P.field.electric 0).value (0,0)-
    3*((PhysHorizon.Electromagnetism.electrostaticField P.scalar).electric 0).value (0,0)|=3/7"""
proof = """by
  dsimp [Expected]
  constructor
  · simpa using (PhysHorizon.ElectromagneticExamples.ramp_induction (1/7) (0,0)).2.2
  · rw [PhysHorizon.Electromagnetism.electric_force_error]
    norm_num [PhysHorizon.ElectromagneticExamples.rampPotential,
      PhysHorizon.Electromagnetism.dt, PhysHorizon.Electromagnetism.partial_scale,
      PhysHorizon.ElectromagneticExamples.directional_clock]"""
binding = digest({"statement": statement, "proof": proof})
source = audit(HEADER, statement, proof, binding)
concrete = LeanBackend().check_source(source, binding)
concrete_replay = LeanBackend().check_source(source, binding)
print(concrete.to_dict())
print(concrete_replay.verdict)
```

Lean就绪时两类检查及新后端重放均通过；没有提供验收阈值。缺后端时，
独立检查保留结果，证明保持pending。`check_source` 是本地开发接口，
JSON工件不能执行Lean源码。

## 从基础继续扩展

静止界面跳跃定律接收显式两侧迹、单位法向、面电荷和面电流；带电平面例子
检查方向及介质因子。迹的存在性和分布方程推导仍是独立扩展。一般带边界PDE
求解、辐射反作用及相对论协变表述不属于本批基础；没有增加Agent运行时。
