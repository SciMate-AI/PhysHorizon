# 教材首批：惯性系中的牛顿质点动力学

包：`mechanics.newton_particle@0.1.0`。状态：首章节已实现并接入实际 Lean 验收；本章不是整部经典力学教材的完成声明。实现见 [Newton.lean](../../lean/PhysHorizon/Newton.lean)、[实例适配器](../../src/physhorizon/newton.py)和[安装定理目录](../../src/physhorizon/theory_catalog.py)。

## 内容、语义与教材对应

采用实数时间、任意有限维 Cartesian 分量和固定质量。`Motion n` 同时携带位置、速度、加速度及两级真实导数条件；`SecondLaw` 是 `m aᵢ=Fᵢ` 的谓词。定律作为所选模型的显式条件进入数学推导，没有添加 Lean 物理公理。第三定律在双体动量命题中作为 `F₁+F₂=0` 的前提；总能量守恒要求势能沿运动的导数等于负功率。

| 类型 | 本章对象/命题 | 安装模板 | 内容对应 |
|---|---|---|---|
| 定义 | Motion、SecondLaw、momentum、kinetic、power、Galilei 变换 | 模板中的固定数学定义 | 运动学、定律、动量与能量 |
| 物理定律条件 | 第二定律；双体第三定律；保守功率条件 | 保留在完整量词/前提中 | Newton 三定律与保守力 |
| 数学推导 | 动量导数等于力 | `momentum` | 动量形式的第二定律 |
| 数学推导 | 动能导数等于力的功率 | `kinetic_power` | 功能关系的微分形式 |
| 数学推导 | 动能＋势能在 `[0,T]` 恒定 | `energy_conservation` | 机械能守恒 |
| 数学推导 | 正质量、零合力时速度恒定 | `inertial_motion` | 第一定律的模型内推论 |
| 视图关系 | 平移/匀速 boost 后第二定律等价 | `galilean_invariance` | Galilei 相对性 |
| 构造与定律实例 | 恒力轨迹满足第二定律 | `constant_force` | 恒加速度运动 |
| 构造与初态 | 恒力构造满足位置/速度初值 | `initial_state` | 初值问题 |
| 数学推导 | 第三定律下双体总动量导数为零 | `two_body_momentum` | 孤立双体动量守恒的局部形式 |

首批内容按标准教材主题独立实现，不复制某本教材原文或现成证明。概念映射参考 OpenStax *University Physics Volume 1*（2016，William Moebs、Samuel J. Ling、Jeff Sanny）：[5.2 第一定律](https://openstax.org/books/university-physics-volume-1/pages/5-2-newtons-first-law)、[5.3 第二定律](https://openstax.org/books/university-physics-volume-1/pages/5-3-newtons-second-law)、[5.5 第三定律](https://openstax.org/books/university-physics-volume-1/pages/5-5-newtons-third-law)、[7.2 动能](https://openstax.org/books/university-physics-volume-1/pages/7-2-kinetic-energy)、[8.3 能量守恒](https://openstax.org/books/university-physics-volume-1/pages/8-3-conservation-of-energy)、[9.2 冲量与碰撞](https://openstax.org/books/university-physics-volume-1/pages/9-2-impulse-and-collisions)、[9.3 线动量守恒](https://openstax.org/books/university-physics-volume-1/pages/9-3-conservation-of-linear-momentum)。

OpenStax 教材标示 CC BY 4.0；后续如引入其文字、图片或题面需保留对应署名。本章当前为原创代码及主题映射，没有导入教材资产。Mathlib 依赖固定 revision，使用其 Apache-2.0 代码；仓库目前没有统一 LICENSE，本章不擅自替项目声明新的开源许可证。这里没有声称逐页形式化或与书中全部语境逐句等价。

## 可执行实例

[通用定理请求](../../examples/newton/theorems.bundle.json) 不需要物理数值或容差；每个命题都执行完整 Expected 类型、内核和传递公理审核。通用 Lean 命题对任意有限维 `n` 成立，JSON 实例先支持 `n=1…4`。

[实例 bundle](../../examples/newton/bundle.json) 显式给出：惯性 SI 参考系、质点/固定正质量/恒合力、`m=2 kg`、`q₀=(0,1,-1) m`、`v₀=(1,0,2) m/s`、`F=(4,0,-2) N`、时间域 `[0,3] s`、Galilei boost。场景原先未知的质量/初态/外力继续保持 Unknown；参数赋值独立保存在 Context，并有显式建模来源。

构造的位置是 `(t+t², 1, -1+2t−t²/2)` 的 SI 数值分量。Lean 核对实际系数与导数、第二定律、两项初值、动量导数、功率、`U(t)=−F·q(t)` 下的总能量守恒和变换后的第二定律；SI 的力、动量、动能、功和运动学量纲同时进入审核命题。输出采用 `formal_theorems`，没有默认精度阈值。

```sh
python3 examples/newton/build_bundle.py
PYTHONPATH=src python3 -m physhorizon run examples/newton/theorems.bundle.json --output /tmp/physhorizon-newton-theorems.json
PYTHONPATH=src python3 -m physhorizon run examples/newton/bundle.json --output /tmp/physhorizon-newton.json
PYTHONPATH=src python3 -m physhorizon replay examples/newton/bundle.json /tmp/physhorizon-newton.json
```

[本轮实验](../experiments/computation.md) 覆盖 1–4 维与零合力；测试加入独立功能关系 oracle、错误质量/单位/参考系/初态/时间域、绕过 Python 后虚假轨迹的真实 Lean 拒绝以及变更后的旧证据失效。Galilei 变换是本章已有精确视图关系，当前没有额外近似误差，因而不人为附加数值容差。

## 后续章节进度

[续章](mechanics.md) 已实现中心力／角动量、双体总动量的区间守恒、谐振子的解析构造／初态／能量／唯一性，以及一维空间势的链式法则和 Newton／Lagrange／Hamilton 条件等价。新增 16 项全称命题和 SI 谐振子实例进入同一实际 Lean／证据／重放入口。

[对象与主教材收录](objects-mechanics.md) 现已补齐实际 Frame、惯性／非惯性性质、自由粒子、刚体构形／质心／惯量、局部零合力下位置仿射、多维自然 L/H、线性约束与二次变分。梁书 PDF 第25页（印刷12页 §1.2）及阿诺尔德 PDF 第19–20页（印刷4–5页 §2）已核对基本定律与时空语义；完整来源／角色／范围见 [本地记录](local-mechanics.sources.json)。一般广义坐标、完整变分、刚体动力学和耦合小振动继续扩充。

一般旋转观察系的矩阵定律运输和实际轴向旋转实例已交付；Lorentz/Minkowski、一般曲流形及量子算子域继续扩展。新增理论继续按 [收录准入](../library-admission.md) 实施。
