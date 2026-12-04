# 使用力学定理库

本例需要 **0.23.0 开发版源码**和已构建的锁定 Lean 项目。
公开 PyPI 包仍为0.19.0，环境准备见[源码安装指南](../getting-started/installation.md)。

力学库组合已有运动、场、导数、定律和模型对象。定理可以通过 Lean import 或确定性的
资源接口复用，其前提仍是命题的一部分。使用者也可以自行编写推导，不必等待教材例题入库。

## 带真实墙面条件的流体计算

考虑 y=0 和 y=H 两块平行板之间的稳态流动，两板速度分别为 U₀、U₁，
压强梯度为 G，动力黏度为 μ。选定不可压缩牛顿流体模型，候选速度场为

\[
v=(u(y),0),\qquad
u(y)=U_0+(U_1-U_0)y/H+G y(y-H)/(2\mu).
\]

这是待检查的解。`actual_navier_stokes` 检查它的真实一、二阶导数与 Navier–Stokes
方程相符；`no_slip_walls` 检查两块板的速度；`flux` 证明积分

\[
Q=H(U_0+U_1)/2-GH^3/(12\mu).
\]

这个输入采用一致的 SI 解释：ρ=5、μ=2、H=3、U₀=1、U₁=4、G=−2、p(0)=7。
单位展向长度的流量为 **39/4**。这些数值是显式模型参数，流量由它们推导，
没有将容差或待求答案写成初始状态。

## 运行检查

完整可运行源码是
[mechanics_library.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/mechanics_library.py)。

```python
from physhorizon import evaluate, replay, installed_index
from physhorizon.canonical import digest
from physhorizon.discovery import describe_theorems
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog

index = installed_index()
key = "mechanics.viscous_channel/actual_navier_stokes"
description = describe_theorems(index, [key])
bundle = build_catalog("mechanics.viscous_channel", [
    "actual_navier_stokes", "no_slip_walls", "flux",
])
assessment = evaluate(bundle)
replayed = replay(bundle, assessment)
print(description["reason"], assessment["guarantee"], replayed["verdict"])

statement = """PhysHorizon.Continuum.NavierStokes
  (PhysHorizon.FluidTransport.constantField 5)
  (PhysHorizon.ViscousChannel.flow 2 3 1 4 (-2))
  (PhysHorizon.ViscousChannel.pressure 7 (-2)) 2 (fun _ => 0) Set.univ ∧
  PhysHorizon.ViscousChannel.profile 2 3 1 4 (-2) 0 = 1 ∧
  PhysHorizon.ViscousChannel.profile 2 3 1 4 (-2) 3 = 4 ∧
  (∫ y in (0 : ℝ)..3, PhysHorizon.ViscousChannel.profile 2 3 1 4 (-2) y) = 39/4"""
proof = """by
  refine ⟨PhysHorizon.ViscousChannel.actual_navier_stokes 5 2 3 1 4 (-2) 7
    (by norm_num), ?_, ?_, ?_⟩
  · norm_num [PhysHorizon.ViscousChannel.profile]
  · norm_num [PhysHorizon.ViscousChannel.profile]
  · rw [PhysHorizon.ViscousChannel.flux 2 3 1 4 (-2) (by norm_num)]
    norm_num"""
binding = digest({"statement": statement, "proof": proof})
source = audit(HEADER, statement, proof, binding)
concrete = LeanBackend().check_source(source, binding)
concrete_replay = LeanBackend().check_source(source, binding)
print(concrete.to_dict())
print(concrete_replay.verdict)
```

第一组请求检查三个完整全称命题并重放证书。`describe_theorems` 导出实际类型，
包括各项定理所需的 μ≠0、H≠0。第二组代入具体参数，将方程、墙面条件与流量一起证明。
预期命题和候选证明分别书写，再用一个新后端重新检查相同源码。

Lean 就绪时，两组检查及重放均通过，`assessment["acceptance"]` 为 `None`。
缺少后端时，结构检查仍通过，证明保持 pending。`check_source` 属于受信的本地开发者接口，
bundle 不能提交可执行 Lean 源码。

## 沿着依赖看复用

`ViscousChannel` 构造已有 `Continuum.SmoothVelocity`，包含真实导数见证；
运动定律使用已有 `Continuum.NavierStokes`。`FluidTransport` 对同样的场推导
动量守恒形式与动能输运。`CauchyTransport` 允许一般应力和未指定的本构律，
由质量、动量和内能平衡导出总能量方程。

本轮开发库还提供下列复用链：

| 输入和模型 | 复用结构 | 检查结论 |
| --- | --- | --- |
| 一维有限次连续碰撞 | `Impacts` 双体律与 `CollisionHistory.Step` | 飞行几何、动量和能量损失沿事件历史组合 |
| 滚动圆盘 | `Motion`、`Nonholonomic.Constraint`、d’Alembert | 真实直线／圆周运动、理想反力与零反力功率 |
| HJ 完全积分 | `Principal`、参数导数与混合微分 | 常量条件决定速度，再提升为 Hamilton 运动 |
| 开凸域内的相容应变场 | 可微场与闭形式势函数 | 存在具有指定对称梯度的位移 |
| 三维移动材料体 | `Deformation`、连续性与积分换元 | 真实移动物理域上的质量守恒和 Reynolds 导数 |
| 非线性正则表示变换 | 正则运输与作用量能量模型 | 构造全局运动，证明群律与观测运输 |

每项都有明确的域和前提。例如，滚动圆盘为零偏航另构造直线运动，
不会将圆周运动公式中的偏航角速度直接设零后仍沿用除法。

## 从真实轨道得到散射

新增 `mechanics.hyperbolic_scattering` 目录从真实 Kepler 轨道证明入射、出射速度极限，
再用这两个向量定义观测散射角，推出 θ=2 arcsin(1/e)。半角关系是轨道证明的结果。
角动量除以极限速率给出碰撞参数，随后连接已有截面 Jacobian 和 Rutherford 公式。

a=2、e=5/4、n=3 时，证明得到的速度极限为 (24/5,18/5,0) 和 (−24/5,18/5,0)，
速率为6，碰撞参数为3/2，半角正弦为4/5，物理尺度 μ/v∞²=2。
这里是标准平面内的吸引型 Kepler 散射；任意 Cartesian 初态的全局表示重构仍是另一条义务。

## 证明一个分析前提

`mechanics.korn` 对 Rⁿ 上 Schwartz 位移分量使用真实 Fréchet 导数。
混合导数交换与两次分部积分给出 2∫|sym∇u|²=∫|∇u|²+∫|div u|²，
再由非负性得到 Korn 不等式及 μ>0、λ≥0 时的 Lamé 能量下界。

恒等式与不等式还延拓到真实光滑梯度的 L² 闭包。
`AdmissibleGradient` 指属于该闭包，其定义没有假定待证估计。
任意 L² 矩阵不自动成为位移梯度。有界域的弱位移边值问题仍需独立的边界迹、
Poincaré 估计、Hilbert 实现和载荷条件。

库中尚未包含一般非线性 KAM 存在定理、一般有界域弱弹性和参考教材的每一条命题。
不变环面模块检查参数化不变方程、有限 Fourier 修正、小除数及残差界；物理环面还需要周期性与
嵌入条件。这些结果保留各自准确的
名称与类型，不把它们称为完整 KAM 定理。
