# 完整示例：两种重力模型

把平方反比引力替换成匀强重力，预测究竟会改变多少？PhysHorizon 将两个模型及其联络一起形式化，
还包括被比较轨迹的存在性与首次到达表面的事件。

## 区分场景与所选模型

原始场景描述一个物体在地球附近下落，原始数值槽位继续保留未知。
本例的独立建模上下文显式选择真空、固定球对称引力源、静止释放的径向测试粒子，
并指定以下精确模型参数：

| 参数 | 数值 | 单位 |
| --- | --- | --- |
| 释放高度 \(H\) | `100` | m |
| 引力源半径 \(R\) | `6371000` | m |
| 表面加速度 \(g_0\) | `9.80665` | m/s² |

这些数是显式模型设定，并非系统推断出的测量事实。
两个 Horizon 都保留高度和速度，但采用不同场定律：

\[
\ddot z_{\rm inv}=-g_0\frac{R^2}{(R+z_{\rm inv})^2},\qquad
\ddot z_{\rm uni}=-g_0,\qquad z(0)=H,\quad \dot z(0)=0.
\]

## 运行仓库中的样例

按[安装指南](../getting-started/installation.md)克隆仓库、安装软件包，并从仓库根目录运行。
输入文件是仓库中受版本管理的样例，完整代码另见
[examples/tutorials/free_fall.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/tutorials/free_fall.py)。

```python
from physhorizon import Bundle, evaluate, replay

bundle = Bundle.load("examples/free_fall/guarantees.bundle.json")
assessment = evaluate(bundle)
print(assessment["enclosures"])
print(assessment["guarantee"])
print(assessment["acceptance"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])
```

实际后端就绪时，`guarantee` 和重放均通过；`acceptance` 为 `None`，
因为该请求只要求保证，没有预设容差。每个包围区间同时提供精确有理数端点和显示单位。
用于显示的小数或区间中点不参与验收决策。

## 究竟证明了什么

设 \(T_0=\sqrt{2H/g_0}\)，
\(\Delta g=g_0[1-(R/(R+H))^2]\)，联络提供：

| 验证义务 | 保证的具体含义 |
| --- | --- |
| 共同落地前适用域 | 轨迹及首次到达事件确实存在；相关状态保持在声明的域内 |
| 场比较 | 在 \(0\le z\le H\) 上，\(0\le g_0-g(z)\le\Delta g\) |
| 位置比较 | \(0\le z_{\rm inv}(T_0)-z_{\rm uni}(T_0)\le\Delta g H/g_0\) |
| 事件比较 | 对首次到达表面，\(0\le T_{\rm inv}-T_0\le T_0H/R\) |

位置比较使用两模型共同的时刻 \(T_0\)。如果分别在各自落地时刻比较位置，
就已经换了观测问题。形式化证书包含实际存在性，不能只给出一个可能空无解集上的条件不等式。

## 各部分代码在哪里

- [bundle 构建器](https://github.com/SciMate-AI/PhysHorizon/blob/main/examples/free_fall/build_bundle.py)
  分别创建 Scenario、上下文、Horizon、视图、命题、联络和请求。
- [free_fall.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/free_fall.py)
  检查受支持的物理语义，并计算保守包围区间。
- [FreeFall.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/FreeFall.lean)
  与 [Trajectory.lean](https://github.com/SciMate-AI/PhysHorizon/blob/main/lean/PhysHorizon/Trajectory.lean)
  包含场、解、适用域、位置和事件定理。
- [lean_backend.py](https://github.com/SciMate-AI/PhysHorizon/blob/main/src/physhorizon/lean_backend.py)
  检查准确的预期命题、内核证明和传递公理。

这个插件处理已经明确声明的径向模型；系统尚未实现自然语言自动解题。
继续阅读[代码设计与含义](reading-the-code.md)，了解这些对象如何区分假设和答案。
