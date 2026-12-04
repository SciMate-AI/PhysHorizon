# 两种实际运动之间的可验证视域联络

这个例子把两个微观振子联络到一个宏观振子，并证明整个时间区间内的误差界。
它超出了指定状态的矩投影：两种视域共享质心的位置、速度初态，之后的实际运动
及其差异由方程和证明决定。

本教程需要 **0.20.0 开发版源码**及其已构建的锁定 Lean 项目。
公开 PyPI 0.19.0 尚不包含这些目录。按照源码中的
[源码安装说明](../getting-started/installation.md)准备环境；评估不会隐式安装或构建后端。

## 明确两种模型

在一维惯性系中保留两个质量均为1的质点，Hooke 振动频率分别为 w+d、w−d，
初始位置均为 A，初速度为零。形式化库构造了两条实际轨迹及其导数证明：

\[
x_\pm(t)=A\cos((w\pm d)t).
\]

微观视域保留两个质点。用已有质量分布对象投影后得到质心 X 和内部相对位移 Y：

\[
X=A\cos(wt)\cos(dt),\qquad Y=-A\sin(wt)\sin(dt).
\]

宏观视域保留振子 \(x_0=A\cos(wt)\)。这些是显式模型定义。
未来轨迹与答案没有被写成原始 Scenario 中的测量事实；候选运动必须实际求导并通过定律检查。

## 检查通用结论并复用

可运行源码是
[examples/tutorials/dynamic_horizon.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/dynamic_horizon.py)。

```python
from physhorizon import evaluate, replay
from physhorizon.canonical import digest
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER, audit
from physhorizon.theory_catalog import build_catalog

bundle = build_catalog("mechanics.moment_dynamics", [
    "microscopic_laws", "initial_alignment", "extended_closure", "hidden_dynamics",
    "variance_uniform", "position_error", "horizon_interval", "velocity_error",
    "exact_limit",
])
assessment = evaluate(bundle)
print(assessment["guarantee"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])

statement = """∀ t ∈ Set.Icc (0 : ℝ) 4,
  |(PhysHorizon.MomentDynamics.center 3 2 (1/10)).position t 0 -
    (PhysHorizon.MomentDynamics.macroMotion 3 2).position t 0| ≤ 6/25"""
proof = """by
  intro t ht
  convert PhysHorizon.MomentDynamics.horizon_interval 3 2 (1/10) 4
    (by norm_num) t ht using 1 <;> norm_num"""
binding = digest({"statement": statement, "proof": proof})
source = audit(HEADER, statement, proof, binding)
concrete = LeanBackend().check_source(source, binding)
print(concrete.verdict)
concrete_replay = LeanBackend().check_source(source, binding)
print(concrete_replay.verdict)

memory_bundle = build_catalog("mechanics.memory_link", [
    "particle_projection_memory", "memory_bound", "cubic_closure",
    "equal_variance_different_skewness",
])
memory_assessment = evaluate(memory_bundle)
print(memory_assessment["guarantee"])
memory_replayed = replay(memory_bundle, memory_assessment)
print(memory_replayed["verdict"])
```

实际后端就绪时，两组保证与所有输出判定都为 `pass`。第一组目录请求检查九个完整全称命题，
记忆联络请求另检查四个。
本地开发者证明显式复用区间定理，代入 A=3、w=2、d=1/10、T=4，
由 `norm_num` 证明 T≥0 并将误差界化为6/25。搜索元数据不负责证明适用性或算术。

命题中的界为 \(3(1/10)^2 4^2/2=6/25\)，它是**这个输入推导出的误差界**。
使用者可以再用独立选择的要求判断是否合用。本次请求没有设置验收阈值，
`assessment["acceptance"]` 为 `None`。

## 实际证明了什么

对任意实数 A,w,d 以及 T≥0，定理证明

\[
|X(t)-x_0(t)|\le\tfrac12|A|d^2T^2\quad(0\le t\le T).
\]

库中还证明了速度误差，以及实际方差恒等式 \(\mathrm{Var}(x)=Y^2\le A^2\)。
这里的方差界来自微观轨迹的证明，不是未经验证的输入。d=0 时，位置联络在所有时间精确成立。

如果保留内部变量，还能得到精确闭合方程

\[
\ddot X=-(w^2+d^2)X-2wdY,\qquad
\ddot Y=-(w^2+d^2)Y-2wdX.
\]

因而可以检查这项建模选择：丢弃 Y 并使用已证误差契约，或者保留 Y 使用精确扩展模型。
频差是微观定律的显式参数，改变频差属于改变模型；它与同一固定定律下改变微观状态的反例有区别。

## 消去隐藏变量，保留它的影响

最后一组请求检查 `mechanics.memory_link`。令
\(\Omega=\sqrt{w^2+d^2}>0\)、\(c=2wd\)，从隐藏变量的实际运动方程和积分基本定理可得

\[
Y(t)=Y_{\mathrm{free}}(t)-c\int_0^t
\frac{\sin(\Omega(t-s))}{\Omega}X(s)\,ds,
\]

其中 \(Y_{\mathrm{free}}=Y(0)\cos(\Omega t)+\dot Y(0)\sin(\Omega t)/\Omega\)。
代回保留变量的方程，得到精确记忆律

\[
\ddot X=-\Omega^2X-cY_{\mathrm{free}}
+c^2\int_0^t\frac{\sin(\Omega(t-s))}{\Omega}X(s)\,ds.
\]

历史项由两条微观方程推导而来。如果在 \([0,T]\) 上另有 \(|X(s)|\le B\) 的证明，
`memory_bound` 给出记忆积分绝对值的上界 \(BT/|\Omega|\)。状态包络是明确前提，
所得上界也不是验收容差。

`cubic_closure` 还说明三次力的闭合需要三阶中心矩。三个等质量粒子位于
\((1,1,-2)\) 和 \((-1,-1,2)\) 时，两者均值为0、方差为2，平均位置三次方却分别为−2和2。
`equal_variance_different_skewness` 证明这个障碍；联络因此能指出闭合究竟缺少哪一部分信息。

## 证据与范围

`build_catalog` 选择已安装的命题与证明入口；`evaluate` 检查完整预期类型、Lean 内核证明
和传递公理依赖；`replay` 重新执行内容绑定的请求。具体预期命题独立于候选证明书写，
`audit` 将二者绑定摘要，`check_source` 检查完整类型、内核证明和公理，
新的后端再次实际执行。该入口是受信的本地开发者接口，不接受来自bundle JSON的源码。
后端未就绪时，证明检查保持pending。独立的单步前提匹配器会把T≥0等算术条件保留为义务，
本例通过明确的Lean代码证明它们。

实际源码为
[MomentDynamics.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/MomentDynamics.lean)
和 [MemoryLink.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/MemoryLink.lean)。
这是带一般参数的具体动态联络，通过已有全称定理接口使用；指定状态的 JSON 投影方言
仍保留其原有范围，没有扩展成任意微观动力学求解器。
