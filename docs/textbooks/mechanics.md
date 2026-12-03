# 教材续章：中心力、谐振子与一维分析力学

继 [牛顿质点首章](newton-particle.md)，本轮增加 16 项全称定理和一个精确谐振子实例方言。源码为 [Mechanics.lean](../../lean/PhysHorizon/Mechanics.lean)、[theory_catalog.py](../../src/physhorizon/theory_catalog.py) 和 [oscillator.py](../../src/physhorizon/oscillator.py)。概念沿用实时间、固定质量、惯性 Cartesian 分量与带真实导数条件的 `Motion n`。

## 定义、定律与实际证明

| 包 | 已收录定义和定律条件 | 实际证明的命题 |
|---|---|---|
| `mechanics.central_force@0.1.0` | `angularᵢⱼ=qᵢpⱼ−qⱼpᵢ`、`torqueᵢⱼ=qᵢFⱼ−qⱼFᵢ`；`Central` 明确要求沿轨迹 `F=c(t)q` | 角动量导数等于力矩、中心力零力矩、角动量在 `[0,T]` 守恒、第三定律下双体总动量在 `[0,T]` 守恒，4 项 |
| `mechanics.harmonic_oscillator@0.1.0` | 实数 sin/cos 轨迹；`Hooke m k q` 是第二定律与 `Fᵢ=−kqᵢ`；弹簧势 `k∑qᵢ²/2` | 解析构造满足定律、位置／速度两初态、势能导数、总能量守恒、同初态下解唯一，5 项 |
| `mechanics.analytical_1d@0.1.0` | `L(x,v)=mv²/2−U(x)`、`H(x,p)=p²/(2m)+U(x)`；时间无显含、Cartesian 一自由度自然系统 | L/H 实际偏导；Newton↔Euler–Lagrange、Newton↔Hamilton；Legendre 能量恒等；空间势沿运动的链式法则和保守能量，7 项 |

全称定理不预设参数值或容差。中心力命题中的第二定律、中心力关系，双体命题中的第三定律，分析力学命题中的非零质量和势能可微条件，均留在完整命题中。没有添加物理公理。

角动量以任意有限维反对称二阶分量表示；三维的 `(L₂₃,L₃₁,L₁₂)` 对应通常叉积，二维可保留非零 `L₁₂`。这里中心力条件是沿所研究运动的关系，不声称 JSON 已提供任意中心场或 Kepler 轨道求解器。

谐振子构造同时证明两级导数；唯一性从两解差的正定能量 `m(v−v')²+k(x−x')²` 恒为零推出，要求 `m>0,k>0` 和两项相同初态。解析构造给出实际解，唯一性没有被当成未经验证的前提。

一维分析力学先计算上述 L/H 的真实偏导，再证明相应运动方程与 Newton 定律的双向对应。这里没有宣称已证明一般作用量的驻值原理、任意广义坐标、约束变分或 Noether 定理；本轮独立目录已交付多维自然系统、线性约束和二次势驻值充分定理，见后文；一般形式继续扩展。

## 同一模型的可执行视图

`physhorizon.harmonic_motion/0.1` 实例支持 `n=1…4`，输入明确指定正质量、正刚度、正角频率，要求精确满足 `k=mω²`。`frequency` 的含义是**角频率 ω**，单位为 `s^-1`，不将 `Hz` 自动解释为 ω。给定 `q₀,v₀` 后，提交的系数必须逐项等于 `A=q₀,B=v₀/ω`。

模型记录精确函数 `A cos(ωt)+B sin(ωt)`，不以有限采样或浮点 sin/cos 值替代。Context 保存单位、参考系、固定中心／各向同性 Hooke 条件与来源；Scenario 的 Unknown 保持独立。Horizon 绑定显式 `[0,T] s` 域和保留状态。一维模型包含 `newton/lagrange/hamilton` 视图，多维当前提供 Newton 视图。

Lean 审核命题逐项绑定实际系数、定律、两项初态、任意相同初态解的唯一性、精确能量常数、零力矩及每个角动量分量；SI 的力、角动量、能量和 `mω²` 类型也进入 Expected。一维另审核真实势函数及其导数、两组偏导、方程等价与 Legendre 关系。

| 样例 | 精确输入 | 已认证结果 |
|---|---|---|
| [一维](../../examples/mechanics/oscillator.bundle.json) | `m=2 kg,k=8 N/m,ω=2 s^-1,q₀=1 m,v₀=0` | `q=cos(2t)`，`E=4 J`，Newton/Lagrange/Hamilton 同模型 |
| [二维](../../examples/mechanics/planar.bundle.json) | 同参数，`q₀=(1,0),v₀=(0,2)` | `q=(cos(2t),sin(2t))`，`E=8 J,L₁₂=4 kg*m²/s` |
| [有理参数](../../examples/mechanics/fractional.bundle.json) | `m=3/2,k=2/3,ω=2/3,q₀=−1/3,v₀=5/7` | `q=−cos(2t/3)/3+15sin(2t/3)/14`，两初态、守恒和唯一性 |

上表下标使用教材的一起始习惯；IR／Lean 使用从零开始的指标。报告 `textbook_model` 保留视图、域引用、能量和反对称角动量矩阵，`certificate_result` 说明它们是否已经完成实际证明；缺检查器时保留结构通过，证明仍 pending。验收采用 `formal_theorems`，无数值误差预算。

```sh
python3 examples/mechanics/build_bundle.py
PYTHONPATH=src python3 -m physhorizon run examples/mechanics/harmonic.theorems.bundle.json --output /tmp/physhorizon-harmonic-theorems.json
PYTHONPATH=src python3 -m physhorizon run examples/mechanics/oscillator.bundle.json --output /tmp/physhorizon-oscillator.json
PYTHONPATH=src python3 -m physhorizon replay examples/mechanics/oscillator.bundle.json /tmp/physhorizon-oscillator.json
python3 tools/experiment_mechanics.py
```

三组全称请求为 [中心力](../../examples/mechanics/central.theorems.bundle.json)、[谐振子](../../examples/mechanics/harmonic.theorems.bundle.json)、[一维分析力学](../../examples/mechanics/analytical.theorems.bundle.json)。测试覆盖精确有理相位旋转下的能量／角动量不变量、1–4 维、非零初速度、有理参数、零态与单点时间域；错误初态、相位、单位、频率关系、少定律前提以及低报守恒常数的候选证明会被相应检查拒绝。[实验报告](../experiments/mechanics.md) 记录实际执行与重放。

## 教材来源与后续

本轮按标准命题原创实现。OpenStax *University Physics Volume 1* 的 [11.3 角动量守恒](https://openstax.org/books/university-physics-volume-1/pages/11-3-conservation-of-angular-momentum) 和 [15.1 简谐运动](https://openstax.org/books/university-physics-volume-1/pages/15-1-simple-harmonic-motion) 用于主题对应，获取状态和内容摘要见 [来源记录](mechanics.sources.json)。目前没有导入其文字或图片；若后续引用教材资产，按教材许可保留署名。Tong 分析力学 PDF 未成功获取，当前不存在该讲义的逐页映射。

本轮已收到并核对梁昆淼／阿诺尔德主教材与朗道补充教材，新增 [领域对象与主教材章节](objects-mechanics.md)：Frame、质点／刚体、质心投影、惯量、多维自然 L/H、线性约束与二次作用量的真实变分。确切版本与已读页码独立记录，不追认旧代码为逐页收录。一般广义坐标、完整变分与 Noether、小振动及刚体动力学仍在后续；原目录签名保持。
