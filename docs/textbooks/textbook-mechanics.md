# 力学理论库：实际覆盖与可选扩展

参考教材为梁昆淼《力学 下册 理论力学》第4版、阿诺尔德《经典力学的数学方法》第4版，朗道《力学》第5版用于核对和补充。现有理论库共 741 个力学全称模板，70 个扩展目录共 679 项。它们都通过同一 `theory_catalog` 入口检查完整命题、实际证明及公理依赖；全系统共805个全称模板。

当前目标是提供可复用的对象、模型、定律和Horizon联络基础，详见[当前架构优先级](../../architecture.md#183-核心职责领域扩展与停止条件)。
本页是能力与范围记录，不是必须全部关闭的教材待办。一般KAM、完整任意初态全局重构和一般带边界弱弹性
保留为可选领域扩展，核心团队当前不继续推进；需要具体保证时仍按完整类型补齐相应义务。

验收按物理定义、定律、完整前提、实际 Lean 证明及可重放证书进行。书名、页码和目录索引均为可选参考，不进行整书 OCR；历史书页和逐节证据不属于默认检查，旧证据也不会自动变为当前源码的证明。当前已覆盖牛顿／分析力学、刚体、轨道、小振动、几何、连续介质与跨视域推导主线；各项以完整命题验收，下面说明实际构造和条件。

默认检查不依赖教材存档。已做过禁止读取 `books` 和五份参考台账的实验：通用混合模态、刚体对象和精确 HJ 模型仍完成实际 Lean 验收与重放，未尝试读取这些参考文件。物理证书继续绑定实际工件、定理类型与检查器环境。

## 实际概念与推导

此前的[领域对象和首批教材](objects-mechanics.md)保留独立的 `Entity/Scene/System/Frame/PointParticle/RigidBody/Interaction`、惯性与非惯性性质、质心表示联络、惯量、自然 L/H 与线性约束。本批在这些对象及 Mathlib 实分析之上扩展：

| 安装目录 | 本批模板数 | 已证明的实际范围 |
|---|---:|---|
| `mechanics.coordinates` | 29 | 有限维非线性定常坐标的真实 Jacobian／Hessian；速度和加速度、实际拉回 L 的联合微分、动量余切变换、能量与 EL 对应；任意可微势的自然 L／Newton 等价、拉回动能度量与正定性，非线性全局 shear 实例；有限平移／旋转／boost 的 Noether 推导 |
| `mechanics.nonholonomic` | 25 | 线性仿射速度约束／虚位移／反力独立对象；真实微分导出加速度相容条件，d’Alembert／Newton 等价，乘子构造和唯一性；一般约束功率与能量平衡；接触约束的真实 Lie 括号／非对合及具体解，移动约束非零功率 |
| `mechanics.lagrangian` | 10 | 真实 `L(t,q,v)` 联合 Fréchet 导数；含时能量平衡、自主系统守恒；有限 `L dt` 准不变性→含时移和 gauge 的无穷小 Noether→电荷守恒，时间平移能量守恒；非线性时变完整约束的真实 Jacobian、约束链式法则和零虚功 |
| `mechanics.coupled_oscillations` | 36 | `Mq̈+Kq=0`、真实 sin/cos 模态和叠加；能量守恒、广义特征向量正交／正性；实对称矩阵的完整正交主轴、正定特征值；任意正定 M,K 的质量白化、任意初态完整运动构造、真实二次 L/EL、同时合同／可逆动力学解耦及所有解的振幅相位表示；任意对称刚度的零模／双曲不稳定模、任意初态和全局唯一性、混合谱完整表示、半正定非负模态 |
| `mechanics.rigid_dynamics` | 13 | 体角速度实际导数；Euler 体方程与运动参考系下基准角动量平衡等价；主轴分量、力矩功率及自由刚体能量／角动量范数守恒；实际构造 SO(3) 主轴、正定主惯量、叉积 determinant 因子、旋转后的完整 Euler 方程对应 |
| `mechanics.canonical` | 29 | 真实可微 Observable、基本坐标／动量括号、Poisson 乘积法则、反对称和沿 Hamilton 曲线的演化；C2 对象实际括号导数和 Jacobi；Hamilton 向量场散度为零；标准辛形式、非退化、线性辛映射与对称 shear 的逆及复合；非线性 Jacobian 保辛→Hamilton 方程与 Poisson 对应；实际构造梯度 kick 后的新 H 及联合导数 |
| `mechanics.continuum` | 22 | 时空场真实导数、物质链式法则；质量通量和连续性两种形式等价、正密度条件下不可压缩等价；线性应变／旋转分解、各向同性弹性应力和能量非负；实际二阶空间导数的不可压缩 NS 及零黏性约化；实际加速度／当地偏导差商极限、稳恒自主流线；Bernoulli 沿流守恒与显式流量条件下的 Torricelli／Venturi |
| `mechanics.variational_general` | 5 | 一般含时作用量的真实积分、显式支配条件下积分求导、分部积分；EL→固定端点驻值；连续函数变分基本引理，以及真实紧支撑作用量驻值→开区间 EL 的必要方向 |
| `mechanics.kepler` | 12 | 无碰撞平方反比运动；真实半径、角动量、Runge–Lenz 向量和比能量；守恒、圆锥关系及 `|A|²=μ²+2E|h|²`；极坐标实际动力学等价、Binet、圆锥逆半径及偏心率／能量符号分类 |
| `mechanics.hamilton_jacobi` | 3 | 主函数真实一二阶导数、微分 HJ PDE；满足 `q̇=H_p` 的特征图提升满足 Hamilton 两个方程，动量方程由 PDE 推导 |
| `mechanics.nonlinear` | 9 | Duffing 势的真实导数、阻尼能量；局部 Lipschitz、立方项截断残差、状态管内残差→Grönwall；logistic 的区间不变、不动点和真实导数 |
| `mechanics.textbook_instances` | 15 | 两耦合模态及动力学、自由对称陀螺、圆形 Kepler 轨道、自然谐振 L/EL/Noether、自由 HJ 函数；非零连续剪切流的实际场、NS 方程、梯度与应变／旋转；圆轨道返回／正周期三次方律、三次母函数的非线性 kick、稳恒旋转流的非零加速度见证 |
| `mechanics.kepler_time` | 26 | 0≤e<1 椭圆的真实 Kepler 方程逆／唯一性、两级 Motion、平方反比律、轨道返回、第三定律、真实面积导数／积分及偏近点角残差误差界 |
| `mechanics.time_coordinates` | 8 | 实际含时非线性 Map、速度和含混合 Hessian 的加速度、L／动量／能量拉回、EL 双向运输及非线性实例 |
| `mechanics.constrained_flow` | 9 | 扩展状态上的约束 ODE，时钟与约束保持；Gram 逆／C¹ 条件下局部存在、Lipschitz 管内唯一；真实非完整接触约束的逆／C¹ 及局部解 |
| `mechanics.impacts` | 12 | 独立速度 Jump／冲量／拉直绳／恢复系数／网络对象；实际冲量积分、互补、双体解唯一及动量／耗能、内部冲量抵消和碰后真实 Motion |
| `mechanics.open_systems` | 3 | 带真实质量导数的开系统；动量平衡↔火箭方程；正质量域内的真实 Tsiolkovsky 对数积分 |
| `mechanics.rigid_stability` | 10 | 主轴定常转动、能量／角动量 defect；最小／最大惯量轴的横向非线性稳定界，中间轴实际线性化与指数增长模态 |
| `mechanics.phase_geometry` | 10 | 保辛 Jacobian 导出 C¹ 局部逆；非线性 kick／逆实际测度保持；含时 kick、修正 H 和真实曲线；绝对 determinant=1、单射保辛映射保持可测域体积 |
| `mechanics.action_angle` | 5 | 谐振子正作用量局部 chart、实际导数／保辛、H=ωJ、真实 Hamilton 轨迹与作用积分 |
| `mechanics.coarse_graining` | 17 | 有限质量加权矩／方差、非线性场闭合／动能分解、微观律→质心律→条件轨迹误差、两粒子精确联络、真实非闭合反例、确定性／概率预测不相容 |
| `mechanics.hamilton_flow` | 12 | 真正时空及混合导数的流对象；Hamilton 方程→变分方程→辛配对守恒→保辛及体积保持；自由粒子实际全局流、群律和体积 |
| `mechanics.euler_angles` | 8 | ZXZ 的实际 SO(3) 姿态、姿态微分→体角速度；速度 Jacobian 与 det=−sin θ，极点奇异 |
| `mechanics.heavy_top` | 7 | 固定点对称重陀螺的真实 L=T−V，体坐标动能／几何高度；EL、两个循环动量及能量守恒、章动有效势、匀速进动充要条件 |
| `mechanics.continuum_integral` | 7 | 真实质量积分求导、连续性→一维控制区间边界通量、封闭边界守恒；实际驻波的时空导数、色散、固定端点及初态 |
| `mechanics.moment_dynamics` | 15 | 微观双振子实际解→质心／内部变量的精确闭合，方差全时间界；位置／速度近似、有限时段统一界、精确极限和未解析频差的反例 |
| `mechanics.perturbation` | 8 | 摆的小角度力残差和轨迹 Grönwall 界；平均化的真实修正导数、二阶残差、条件轨迹界，实际正弦驱动解 |
| `mechanics.resonance` | 7 | 强迫振子的共振世俗运动、非共振解、零初态、条件唯一性及非零响应 |
| `mechanics.bifurcation` | 8 | μx−x³ 的平衡支完整分类及实际分支导数；势函数、沿实际解的 Lyapunov 导数与外部指向条件 |
| `mechanics.constraint_domain` | 4 | 满行秩→Gram正定与双边逆、约束加速度；仅要求实际轨迹所经域满秩的约束保持 |
| `mechanics.control_volumes` | 5 | 真实空间微分、多维盒面散度／连续性积分；实际空间原函数下移动端点质量及Reynolds相对通量 |
| `mechanics.differential_forms` | 5 | 实际交替连续多线性形式、d²=0、拉回自然性、恰当形式路径积分；开凸域闭一形式有势 |
| `mechanics.elastic_boundary` | 6 | 强制Hilbert弱问题存在唯一及残差误差界；真实固定端杆位移／应力导数；全实轴两级微分律候选的固定端强解唯一性 |
| `mechanics.implicit_generating` | 6 | 一般type-II母函数source／target真实导数；混合Hessian非退化→局部逆／诱导微分保辛 |
| `mechanics.hamilton_existence` | 4 | C¹实际Hamilton场→局部解、局部唯一／唯一解芽及共同邻域解族，不含光滑初态依赖 |
| `mechanics.manifold_dynamics` | 5 | 实际图册／切空间的向量场；无边界流形的局部运动存在／唯一／区间唯一，定常解 |
| `mechanics.memory_link` | 9 | 真实耦合Motion消去隐藏自由度→历史卷积，实际粒子投影与记忆界；三阶矩闭合及反例 |
| `mechanics.rigid_nonlinear_escape` | 10 | 任意严格递增正主惯量的完整Euler非线性解；任意小初扰动在未来离开固定邻域 |
| `mechanics.nonlinear_stability` | 8 | 实际解的能量指数界、叉形非线性渐近衰减；Hopf真实周期轨道、周期／半径与径向吸引 |
| `mechanics.orbit_period` | 4 | 椭圆偏近点角单调、排除更早位置返回，最小正轨道周期 |
| `mechanics.parabolic_kepler` | 12 | Barker时钟的真实逆及两级时间导数；全实时间无碰撞Kepler运动、零比能量 |
| `mechanics.spectral_floquet` | 10 | 谱能量／Rayleigh极值模态；实际基解矩阵monodromy与解运输，检查exp(TB)=F(T)后的Floquet分解／周期因子，标量完整实例 |
| `mechanics.strain_compatibility` | 3 | 真实三阶位移导数→应变两级导数／Saint-Venant必要相容，不含一般全局充分性 |
| `mechanics.top_quadrature` | 10 | 实际重陀螺守恒量→高度三次式、许可域／转向点、循环速度重构；正则支求积／时钟／局部逆 |
| `mechanics.hyperbolic_kepler` | 15 | e>1的双曲时钟逆、真实两级运动；全实时间无碰撞平方反比律和正比能量 |



源码是 [Coordinates](../../lean/PhysHorizon/Coordinates.lean)、[Nonholonomic](../../lean/PhysHorizon/Nonholonomic.lean)、[Lagrangian](../../lean/PhysHorizon/Lagrangian.lean)、[Variational](../../lean/PhysHorizon/Variational.lean)、[Oscillations](../../lean/PhysHorizon/Oscillations.lean)、[RigidDynamics](../../lean/PhysHorizon/RigidDynamics.lean)、[Canonical](../../lean/PhysHorizon/Canonical.lean)、[Orbits](../../lean/PhysHorizon/Orbits.lean)、[HamiltonJacobi](../../lean/PhysHorizon/HamiltonJacobi.lean)、[Continuum](../../lean/PhysHorizon/Continuum.lean)、[Nonlinear](../../lean/PhysHorizon/Nonlinear.lean)、[MechanicsInstances](../../lean/PhysHorizon/MechanicsInstances.lean)。新增模块为 [KeplerTime](../../lean/PhysHorizon/KeplerTime.lean)、[TimeCoordinates](../../lean/PhysHorizon/TimeCoordinates.lean)、[ConstrainedFlow](../../lean/PhysHorizon/ConstrainedFlow.lean)、[Impacts](../../lean/PhysHorizon/Impacts.lean)、[OpenSystems](../../lean/PhysHorizon/OpenSystems.lean)、[RigidStability](../../lean/PhysHorizon/RigidStability.lean)、[PhaseGeometry](../../lean/PhysHorizon/PhaseGeometry.lean)、[ActionAngle](../../lean/PhysHorizon/ActionAngle.lean) 和 [CoarseGraining](../../lean/PhysHorizon/CoarseGraining.lean)。完整量词／前提和固定证明入口见 [mechanics_extended_catalog.py](../../src/physhorizon/mechanics_extended_catalog.py) 及 [mechanics_advanced_catalog.py](../../src/physhorizon/mechanics_advanced_catalog.py)。

`SecondOrder` 的 Hessian 分量有真实导数见证，qq/pp 对称、qp 混合偏导对应进入对象条件；没有把 Jacobi 恒等式本身作为前提。谱基由 Mathlib 的实对称谱定理构造，再证明初态恢复及动力学。一般正定质量矩阵白化由谱基和正特征值平方根实际构造；一般谱基属于 O(n)；三维刚体已构造 det=1 的 SO(3) 主轴，并证明它将实际 Euler 方程及力矩双向转换到对角主轴律。

上一阶段动态命题保存在 [mechanics_dynamics_catalog.py](../../src/physhorizon/mechanics_dynamics_catalog.py)。实际证明分别位于 [HamiltonFlow](../../lean/PhysHorizon/HamiltonFlow.lean)、[EulerAngles](../../lean/PhysHorizon/EulerAngles.lean)、[HeavyTop](../../lean/PhysHorizon/HeavyTop.lean)、[ContinuumIntegral](../../lean/PhysHorizon/ContinuumIntegral.lean)、[MomentDynamics](../../lean/PhysHorizon/MomentDynamics.lean)、[Perturbation](../../lean/PhysHorizon/Perturbation.lean)、[Resonance](../../lean/PhysHorizon/Resonance.lean) 与 [Bifurcation](../../lean/PhysHorizon/Bifurcation.lean)。[独立实例和拒绝检查](../../tools/mechanics_dynamics_probes.py)包含错误符号、必要前提、奇异参数、实际边界及非空运动见证。

## 可执行精确模型

[textbook_models.py](../../src/physhorizon/textbook_models.py) 增加 `physhorizon.textbook_models/0.1` 方言。`build_textbook_model(model_id, parameters, duration="3")` 必须显式给出模型所需全部物理参数，值为精确字符串。默认 `duration` 仅为样例构造时间区间；域在 bundle 中显式存储并接受实际检查。原 Scenario 参数保持 Unknown，独立 Context 给出模型参数，Horizon 绑定定律和解析表示。

| 模型与样例 | 显式条件及实际输出 |
|---|---|
| [耦合振子](../../examples/textbook_mechanics/coupled_pair.bundle.json) | `m,k,ω₁,ω₂>0,c≥0,mω₁²=k,mω₂²=k+2c`；真实两模态轨迹满足矩阵运动方程，精确总能量 |
| [自由对称陀螺](../../examples/textbook_mechanics/symmetric_top.bundle.json) | `I=diag(a,a,c),a,c>0,c≤2a,aν=(c−a)ω₃`；真实体角速度满足 Euler，精确动能与角动量平方。ν 是体坐标角速度分量的频率，不是未经证明的空间 Euler 角进动率 |
| [圆形 Kepler 轨道](../../examples/textbook_mechanics/circular_kepler.bundle.json) | `R,μ>0,μ=R³ω²`；真实轨迹、半径与平方反比定律、单位质量角动量及零 Runge–Lenz 向量；ω 可负 |
| [自由 HJ 特征线](../../examples/textbook_mechanics/free_hamilton_jacobi.bundle.json) | `m>0,H=p²/(2m),S=Pq−P²t/(2m)`；实际 PDE、仿射特征线、Hamilton 方程、动量和 Hamiltonian |
| [Noether 谐振子](../../examples/textbook_mechanics/noether_oscillator.bundle.json) | `m,k,ω>0,k=mω²`；实际 L/EL、时间平移的无穷小对称、能量及 Noether 电荷 `−E` |

审核命题同时包含参数条件、非空域、实际微分方程、守恒量的精确数值及安装的 SI 表达式类型。`textbook_model.conserved_observables` 必须与 `certificate_result` 一起读取；缺 Lean 时数值仍可计算，但不标为已证。没有默认精度或物理容差。

连续剪切流为真实 `v=(γy,0)`、常密度／压力、零外力的全空间局部场；实际证明连续性、不可压缩、二阶导数和 NS。它没有声称满足指定墙面或管道边界。该全称实例通过 [textbook_instances 目录](../../examples/textbook_mechanics/textbook_instances.theorems.bundle.json)检查，尚无独立的连续介质 JSON 求解器方言。

```sh
python3 examples/textbook_mechanics/build_bundle.py
PYTHONPATH=src python3 -m physhorizon run examples/textbook_mechanics/coupled_pair.bundle.json --output /tmp/physhorizon-pair.json
PYTHONPATH=src python3 -m physhorizon replay examples/textbook_mechanics/coupled_pair.bundle.json /tmp/physhorizon-pair.json
python3 tools/experiment_textbooks.py
```

## 数学约定

- Noether 电荷取 `pη−Eτ−B`；边界项用 `dB/dt`，时间和空间生成元均有真实导数。
- Poisson 括号取 `F_qG_p−F_pG_q`，演化为 `{F,H}`，相空间排列为 `(q,p)`。
- Duffing 势选二次／四次项，阻尼作为显式扩展；状态管 Grönwall 是独立近似保证。
- 当前弹性能非负采用 `λ,μ≥0` 的充分条件；不可压缩 NS 中 `∇div v=0`。

## 本轮实际推导链

- **作用量必要方向**：对每个光滑紧支撑坐标变化计算真实作用量导数，用分部积分得到测试函数与 `L_q−dp/dt` 的积分；连续性和变分基本引理给出每个坐标的 EL，结论域为开区间。充分方向保留固定端点与支配条件。
- **一般小振动**：构造可逆 W,V 使 `WᵀMW=1`，再构造 S,T 使 `ST=TS=1`、`SᵀMS=1`、`SᵀKS=diag(λ)`。真实二次 `quadraticJet` 的联合导数推出 EL↔矩阵运动律，代入 `q=Sξ` 将 L 化为独立振子之和；可逆变换的运动律等价给出解耦。构造不同频率的二阶 Motion，恢复任意位置／速度初态，并以差能量证明全局唯一性，因而所有解均有 `Cᵢ cos(√λᵢ t+φᵢ)` 表示，含零振幅。随后扩展到任意对称 K：正模使用三角函数、零模保留 `x+vt`、负模使用双曲函数；构造任意初态并由相空间线性场的 Lipschitz 性证明全局唯一性和全部解表示。半正定 K 的所有模态非负也已证明；Taylor截断另行处理；谱极值和带明确矩阵指数条件的Floquet另有 `mechanics.spectral_floquet` 目录。
- **轨道**：PolarPath 的两级真实导数构造 Cartesian Motion；将 Kepler 方程换为径向／切向方程，再用 `r=1/u(θ)` 与角动量关系推导 Binet。新增 `KeplerTime.Ellipse` 实际反演 `E−e sin E=nt`，构造椭圆两级 Motion 和平方反比律；证明正周期返回、第三定律和真实面积积分。候选 E 的残差给出 `|E候选−E(t)|≤|E候选−e sin E候选−nt|/(1−e)`。`OrbitPeriod`已排除较早返回并证明最小正周期；`ParabolicKepler`和`HyperbolicKepler`另构造零／正比能量的全时间无碰撞运动。任意Cartesian初态的完备轨道重构仍是独立工作。
- **正则变换与流体**：实际微分证明 `(q,p+∇S(q))` 保持标准辛形式；Bernoulli 从实际 Euler 动量方程沿路径求导，Torricelli 与 Venturi 则从显式截面能量／流量条件消元。

这些全称定理无需物理容差；参数、域和正则性是命题的一部分。精确运动 JSON 实例仍为上述五种模型；另有独立有限粒子—矩投影方言，通用场和非线性母函数通过全称目录审核。

## 三种模态在同一系统中的实例

令单位质量、刚度 `diag(4,0,−9)`、初始位置 `(1,2,0)`、初始速度 `(0,5,3)`，构造的真实运动为

\[
q(t)=(\cos(2t),\ 2+5t,\ \sinh(3t)).
\]

同一个 `spectralMotion` 对象保存位置、速度、加速度和两级导数证明，满足 `q̈+Kq=0`，并恢复这组初态。零模完整保留速度 5；负模满足 `q̈₃=9q₃`。这些参数属于这个实例；通用定理对任意实特征值和初态量化，没有系统默认值或容差。[实际 Lean 回归](../../tests/test_textbooks.py)同时检查正确命题，并拒绝零模速度被改成 0 或负模加速度被改成 `−9q₃` 的候选证明。

## 有限对称性、正则变换和刚体主轴的实际闭环

`FiniteVariation` 区分变换参数与轨迹时间，保存二者的实际导数。先对变换后的 `L dt` 求参数导数，得到 `δη̇−vδτ̇` 和时钟 Jacobian；再对有限准不变恒等式求导，推导无穷小 Noether 条件；最后在 EL 下证明电荷守恒。平移、时间平移和 SO(2) 轴向旋转给出三种守恒量。一般变换族足以支持这一局部推导，实际轴向旋转另有完整群律证明。

自由粒子的 Galilei boost `q↦q+εtu, v↦v+εu` 改变 L：

\[
L' - L=εm v\cdot u+\frac m2 ε^2|u|^2
=\frac{d}{dt}\left(εm q\cdot u+\frac m2 ε^2t|u|^2\right).
\]

代码实际构造并求导该边界项，得 Noether 电荷 `p·(tu)−mq·u`。实例 m=2、q=3+4t、u=5 时电荷恒为 −30，而 ε=1 时 L 的差为 65；强行使用严格不变的候选被拒绝。

正则映射 `f` 的 Jacobian 从保辛性证明可逆；在 `K∘f=H` 下实际链式法则导出 Hamilton 向量场对应，并将每条实际 `Curve` 的方程双向转换。非线性实例 `Q=q,P=p+3q²` 将 `H=p²/2` 变为 `K=(P−3Q²)²/2`，从 `q=1+2t,p=2` 构造 `Q=1+2t,P=2+3(1+2t)²`，证明新方程、K=2 和基本 Poisson 括号。漏掉 `K_Q=−6Q(P−3Q²)` 的 Hessian 项，或沿用旧 H，均有实际反例。

刚体的实对称惯量先由谱定理构造正交 P，再用 `diag(det P,1,1)` 修正为 det=1 的 Q，保留全部特征值。叉积变换中的 determinant 因子单独证明，因此能把角速度／力矩／惯量一并转换为等价的主轴 Euler 方程。反射矩阵虽正交但 det=−1，其叉积方向不保持；这一错误候选由具体向量反例检查。

实例和反例在 [mechanics_probes.py](../../tools/mechanics_probes.py)，由 [回归](../../tests/test_coordinates_constraints.py) 和 [实际实验](../../tools/experiment_textbooks.py)以完整命题进行 Lean 内核与公理审计。通用命题没有预设物理数值或容差，以上常数只属于具体实例。

## 新增跨视域联络与闭合反例

`CoarseGraining` 直接复用已有 `MassDistribution/Motion/SecondLaw` 对象。对任意正质量粒子及成对反内力，先求和抵消内力，再推导二次外加速度场下 `Ẍ−(a+bX+cX²)=c Varₘ(x)`。线性场精确闭合；二次场的误差显式依赖丢失的微观方差。动能同时分解为质心动能加内部速度方差项。

`center_flow_bound` 把这个实际动力学残差接入 Grönwall：给出初态差、共同状态管、Lipschitz 证书及全时段方差上界后，得到真实微观投影与真实宏观解的相空间误差。不是把单状态矩计算当作时间演化证明，也没有把方差界本身当作已自动解决。

精确联络 `coupled_center_exact` 对每条满足弹簧耦合方程的两粒子解成立，耦合项在质心方程中消去。非闭合反例则构造场 `a(x)=x²−1` 中 x=±1 的真实静止粒子解：X=0、Ẍ=0，而朴素点模型预测 Ẍ=−1；方差闭合项恰补上这一差异。同一质心不唯一决定微观加速度也有独立证明。

实际 [指定状态投影插件](../../examples/coarse_graining/README.md)审核具体矩、闭合数值和动能；[实验](../experiments/coarse_graining.md)保存阈值分离、精确极限、负二次系数以及语义／数值伪造拒绝。确定性／概率预测带不相容是另外两个通用定理；尚无热统／动理学到流体或 RG 的联络实例。

## 从真实微观运动取得时间一致误差界

`MomentDynamics.particles A w d` 构造两条满足 Hooke 定律的等质量轨迹：

\[
x_\pm(t)=A\cos((w\pm d)t),\qquad
X(t)=\tfrac12(x_++x_-)=A\cos(wt)\cos(dt),\quad
Y(t)=\tfrac12(x_+-x_-)=-A\sin(wt)\sin(dt).
\]

`center` 是已有 `MassDistribution.motion` 的真实投影；`separation` 是带两级导数证明的运动对象。保留 X,Y 时精确闭合为

\[
\ddot X=-(w^2+d^2)X-2wdY,\qquad
\ddot Y=-(w^2+d^2)Y-2wdX.
\]

把它约为宏观振子 \(x_0=A\cos(wt)\) 时，Lean 从实际公式证明

\[
\mathrm{Var}(x)=Y^2\le A^2,\qquad
|X-x_0|\le\tfrac12|A|(dt)^2,
\]

\[
|\dot X-\dot x_0|\le |A|\left(\tfrac12|w|(dt)^2+|d|^2|t|\right).
\]

这里的方差界本身已经证明。对任意 T≥0，所有 0≤t≤T 的位置误差统一≤\(|A|d^2T^2/2\)；d=0 时精确一致。实例 A=3、w=2、d=1/10、T=4 的界为 6/25，这是问题参数的结果，没有系统默认容差。未解析频差 d 的两个模型可以共享保留的位置／速度初态而有不同加速度；这个反例改变的是未解析模型参数，与上节同一场中不同微观状态的反例区分。

## Hamilton 流、刚体和连续介质的新增闭环

`HamiltonFlow.Jet` 保存真实时间、空间、混合导数，`Solves` 另行陈述 Hamilton 方程。将方程对初态微分得到变分方程，Hessian 对称给出无穷小保辛，再证明辛配对时间导数为零。初始映射为恒等才推出整个流的保辛性；可测域和单射条件下复用已有变量代换定理得到体积保持。`freeFlow` 构造了实际全局例子；`HamiltonExistence`已在C¹实际向量场条件下构造局部解／唯一性及共同邻域解族；全局完备性和光滑初态依赖仍是独立证明。

Euler 角固定为 \(R_z(\psi)R_x(\theta)R_z(\phi)\)。姿态导数实际推出 \(\dot R x=R(\omega\times x)\)，Jacobian determinant 为 −sin θ，极点不作为合法局部参数逆使用。重陀螺从体惯量动能与质心高度构造 L，推出循环动量、能量与章动有效势；水平进动 a=2、c=1、d=6、ν=2、σ=3 是一个实际 EL 解，改变重力符号则不满足。

连续性从局部方程真正积分到控制区间 \(d\int_a^b\rho dx/dt=j(a)-j(b)\)，交换导数与积分所需的支配／可积条件进入命题。实例 ρ=5−t+x、v=1，在 0≤t≤1、0≤x≤3 密度为正，质量导数为 −3，故不能无视边界而声称守恒。驻波 \(3\sin x\cos(2t)\) 满足密度2、刚度8的波动方程和端点0、π的固定边界；错误色散与错误端点有实际反例。

## 消去自由度后的精确记忆联络

本轮116项的完整类型保存在 [mechanics_completion_catalog.py](../../src/physhorizon/mechanics_completion_catalog.py)，与前面目录使用同一发现、请求、类型／内核／公理检查及重放接口。[独立具体实例](../../tools/mechanics_completion_probes.py)另外检查真实非线性位移、盒面通量、隐式母函数、轨道、边界解和反例。

对上面的实际粒子模型，令 Ω=√(w²+d²)>0、c=2wd，`MemoryLink`从隐藏变量的实际微分方程和积分基本定理推导

\[
Y(t)=Y(0)\cos(Ωt)+\frac{\dot Y(0)}{Ω}\sin(Ωt)
-c\int_0^t\frac{\sin(Ω(t-s))}{Ω}X(s)\,ds.
\]

代入保留变量的方程，得到

\[
\ddot X(t)=-Ω^2X(t)-cY_{\rm free}(t)
+c^2\int_0^t\frac{\sin(Ω(t-s))}{Ω}X(s)\,ds.
\]

这条联络保留同一对象的投影；宏观律带有初始隐藏态和历史依赖，不能悄悄替换为只依赖当前X的定律。如果调用者给出0≤s≤T内的状态包络|X(s)|≤B，则记忆积分的绝对值≤BT/|Ω|，无需预设容差。此界是保证，是否达到所需精度由请求另行判断。

三次力场的精确闭合也已扩展。令均值为X、方差为V、三阶中心矩为M₃，则

\[
\langle a+bx+cx^2+ex^3\rangle-(a+bX+cX^2+eX^3)
=(c+3eX)V+eM_3.
\]

三个相同质量粒子的位置(1,1,−2)和(−1,−1,2)均值均为0、方差均为2，但平均x³分别为−2和2。该具体反例及通用恒等式均由Lean检查；它说明只有均值和方差不足以关闭三次力。

## 全局运动、事件、几何与连续体输运

本轮新增22个Lean模块／149个完整命题，通过原有资源、目录请求、内核检查与重放接口使用。
新命题不复制一套场景或定律：线性Hamilton流复用HamiltonFlow；滚动复用非完整约束和d’Alembert；
碰撞历史复用Impacts；完全积分复用Principal；材料输运复用Continuum；应变充分性复用闭形式势函数。

| 目录（省略 `mechanics.`） | 模板 | 交付范围 |
|---|---:|---|
| `linear_dynamics` | 9 | 连续线性算子的真实指数流、任意初态全局存在唯一、初态Fréchet导数／稳定界、群律／逆及局部解延拓 |
| `linear_hamilton` | 6 | 从指数实际构造流和空间／混合导数，检查线性Hamilton场后推导保辛、Liouville体积保持、所有解表示 |
| `global_dynamics` | 3 | 实际无边界流形上的运动拼接，C¹与统一局部寿命条件下全局存在唯一和局部解延拓 |
| `rolling_disk` | 6 | 非完整滚动约束全域秩；非零偏航圆周运动和独立的零偏航直线运动、真实反力／d’Alembert／零功率 |
| `rigid_quadrature` | 7 | 非对称自由Euler运动的两守恒量、一般四次约化方程、分量平方／符号、许可域／转向、正则支椭圆积分时钟 |
| `kepler_initial` | 6 | 任意非碰撞Cartesian初态的局部解／唯一，不变量与能量／偏心率圆锥分类、轨道平面 |
| `radial_collision` | 6 | 实际有限时径向坍缩、真实两级导数及平方反比律；碰撞前正半径／向内速度，碰撞极限 |
| `scattering` | 3 | 真实碰撞参数（impact parameter）导数、截面Jacobian和Rutherford公式；给定偏心率／散射角关系时恢复碰撞参数 |
| `collision_history` | 10 | 全时间段排序检查、接触几何、有限事件历史；首次接触时间推导、动量守恒与耗能组合、碰后分离 |
| `hj_complete` | 7 | 完全积分族与真实参数导数；HJ推出β守恒，混合微分非退化及β常量导出速度和Hamilton运动；自由粒子完整实例 |
| `integrable_dynamics` | 5 | 有限维H(J)的真实梯度、全局运动／群律、作用量守恒及所有合法运动表示，角变量使用实数lift |
| `invariant_torus` | 10 | 角lift的可微参数化轨道、不变方程与残差轨迹界、有限Fourier同调方程／小除数界／共振障碍 |
| `contact_geometry` | 7 | 标准T*Q×ℝ一形式的实际微分与Levi非退化、Reeb存在唯一、非线性正则kick的严格接触提升 |
| `nonlinear_orbits` | 14 | Duffing同宿轨道及零能量，位置／速度在正负无穷回到平衡；logistic精确倍角迭代和任意小初扰动分离 |
| `compatible_strain` | 5 | 开凸域Saint-Venant充分性：实际构造缺失旋转势和位移，对称梯度等于输入应变；与旧必要方向使用同一应变 |
| `fluid_transport` | 8 | 可压缩动量守恒形式、真实二阶速度的黏性动能输运／耗散、二维矩形Stokes、材料水平集 |
| `viscous_channel` | 3 | 一般Couette–Poiseuille真实NS、双墙面无滑移与积分通量 |
| `material_transport` | 9 | 三维实际变形／Jacobian／混合导数、det求导、连续性、参考域和物理像域质量、Reynolds求导及积分换元 |
| `dilation_transport` | 7 | 非零膨胀体和指数密度，实际正Jacobian／单射／连续性，物理像域质量守恒 |
| `rotating_fluid` | 5 | 旋转液体真实NS、抛物自由表面的运动学／动力学条件、涡量与高度 |
| `conjugate_dynamics` | 6 | 非线性正则共轭实际构造全局运动、初态／群／逆、双向解对应和观测Poisson演化 |
| `cauchy_transport` | 7 | 一般可微应力、动量与内能对象；推导应力功率、可压缩总能量及压力应力的Euler对应，本构不必预先指定 |

完整类型和固定入口见 [mechanics_transport_catalog.py](../../src/physhorizon/mechanics_transport_catalog.py)，
实际声明由同名Lean模块提供，经 [PhysHorizon.lean](../../lean/PhysHorizon.lean) 导入。
[可运行教程](../../examples/tutorials/mechanics_library.py)检查黏性流的方程、双墙面与精确通量，
中英文页面逐字同步运行代码。

## 本轮补证：散射与Korn

新增两个目录共26个完整命题，定义与期望类型见
[分析目录](../../src/physhorizon/mechanics_analysis_catalog.py)。

- HyperbolicScattering从实际Kepler时间轨道推导入射／出射速度极限，再把夹角定义为散射观测。
  半角关系、角动量恢复碰撞参数、μ/v∞²尺度和Rutherford截面组成完整依赖链，半角不再只是假设。
- Korn从真实光滑位移方向导数、混合导数交换和全空间分部积分证明恒等式及不等式，
  并延拓到真实梯度在L²中的闭包，给出正Lamé系数的梯度能量下界。
  这一步没有假定Korn估计，不包含任意有界域的迹／Poincaré或完整弱位移边值存在。

## 几条实际计算链

- **连续碰撞**：三粒子质量均为1，初位置(0,2,5)、初速度(2,0,0)。先推导第一段飞行1时间单位后接触，
  弹性碰撞使速度变为(0,2,0)；再飞行3/2后第二次接触，速度变为(0,0,2)。每段完整排序、接触几何、
  总动量2和能量2均实际证明。直接让初态飞行2会隐藏先前碰撞，另有反例与拒绝检查。
- **HJ完全积分**：先检查S=aq−a²t/(2m)的PDE、参数导数和混合微分；由β=q−at/m为常量恢复速度，
  再复用特征提升推出Hamilton方程，不要求把已求速度写入原始题设。
- **黏性边界流**：μ=2、H=3、U₀=1、U₁=4、G=−2时，候选u(y)同时满足真实NS、两个墙面和积分通量39/4。
  改流量、压强符号或删必要参数条件会被拒绝。
- **移动材料体**：x=e^(rt)X、ρ=c e^(−3rt)，Jacobian实际为e^(rt)I，拉回密度乘det严格等于c；
  积分换元进一步证明原物理移动像域的质量，不止证明固定参考域上的代数表达式。
- **相容充分性**：输入非恒定应变及Saint-Venant条件，构造位移和真实导数，检查其对称梯度；
  位移存在本身没有作为前提输入。
- **非线性轨道**：Duffing候选a/cosh(wt)包含实际速度／加速度，证明方程、零能量和正负无穷的相空间极限，
  因而可以称为同宿轨道。logistic结果准确是零点附近任意小初扰动分离，未把它写成全部混沌性质。

## 覆盖结论和准确边界

目前有96个Lean声明模块、741个力学／777个全系统模板、1228项可发现资源。
力学库的基础定义、建模构造、定律、推导和证书接口已经覆盖上述各条主线；新增理论可以像数学定理一样
引用已有定义和证明继续生长。目录规模不是“每条教材定理均已完成”的证明。

| 范围 | 已有可组合基础与实际命题 | 尚未形式化的可选领域扩展（非核心完成条件） |
|---|---|---|
| 运动与约束 | C¹流形局部运动／唯一、统一寿命下全局延拓；完整线性流、约束秩与全局滚动 | 任意非线性流的最大定义域／一般光滑初态依赖，约束奇点分类 |
| 刚体与谱 | SO(3)／Euler／稳定性、重陀螺求积、一般自由刚体四次约化和椭圆时钟；条件Floquet | 任意初态刚体的全局椭圆函数及姿态重构、全部章动转向拼接；一般复Floquet／实对数分类 |
| 中心力与事件 | 三类全时间圆锥轨道、任意Cartesian局部初态／分类、径向碰撞、由真实双曲运动渐近推导Rutherford与有限碰撞历史 | 任意Cartesian初态到三类轨道的完整全局坐标重构、无限／同时碰撞分类 |
| Hamilton与几何 | 实际线性流与非线性正则共轭、完全积分特征恢复、H(J)全局运动、微分形式与标准接触结构 | 一般Liouville–Arnold环面存在及全局作用角、一般流形Stokes／非平凡拓扑 |
| 非线性／微扰 | 平均化残差界、共振、分岔／Hopf、同宿Duffing、logistic分离、有限Fourier／小除数及参数化轨道证书 | 一般非线性KAM迭代存在、一般极限环分类、完整混沌／遍历结论；物理环面另需周期／嵌入证明 |
| 连续介质 | 多维盒通量、三维材料体Reynolds／物理像域质量、Cauchy动量／总能量、经典应变相容充分性、全空间光滑／梯度L²闭包Korn和Lamé梯度下界、黏性墙面／旋转自由表面 | 一般有界域迹／Poincaré／Sobolev弱弹性边值理论，任意弱解／奇异域、一般自由边界演化 |
| 跨理论／尺度 | 实际微观—质心运动、矩误差／记忆与表示联络、确定性／同概率空间的不相容定理 | 连续动理学／统计涨落耗散极限，相对论低速／弱场、EFT/RG及测量统计覆盖 |

上表保留确切数学命题的边界；没有用条件恒等式或一个特例宣称整个分支完成。
右列不是当前开发清单：后续只按具体应用、通用语义或联络证明的实际依赖选取命题，
不要求先完成所有这些专项再开展其他理论的基础定义。
Python公共模型候选编译器仍采用 [spec4.22–4.23](../../spec.md) 所列范围，
新力学目录通过Lean与定理请求复用，不等于新增任意ODE／PDE的JSON自动求解器。
实际实验与最终验收见[实验记录](../experiments/textbooks.md)和 [architecture.md](../../architecture.md)。
公开PyPI仍为0.19.0；本轮是开发版0.23.0。教材仍仅作核对，不要求OCR或逐页出处。
