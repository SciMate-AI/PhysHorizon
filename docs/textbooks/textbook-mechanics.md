# 力学理论库：实际覆盖与后续工作

参考教材为梁昆淼《力学 下册 理论力学》第4版、阿诺尔德《经典力学的数学方法》第4版，朗道《力学》第5版用于核对和补充。现有理论库共 370 个力学全称模板，21 个扩展目录共 308 项。它们都通过同一 `theory_catalog` 入口检查完整命题、实际证明及公理依赖；全系统共 400 个全称模板。

验收按物理定义、定律、完整前提、实际 Lean 证明及可重放证书进行。书名、页码和目录索引均为可选参考，不进行整书 OCR；历史书页和逐节证据不属于默认检查，旧证据也不会自动变为当前源码的证明。整套力学尚未全部完成，下面按物理内容列出范围。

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

源码是 [Coordinates](../../lean/PhysHorizon/Coordinates.lean)、[Nonholonomic](../../lean/PhysHorizon/Nonholonomic.lean)、[Lagrangian](../../lean/PhysHorizon/Lagrangian.lean)、[Variational](../../lean/PhysHorizon/Variational.lean)、[Oscillations](../../lean/PhysHorizon/Oscillations.lean)、[RigidDynamics](../../lean/PhysHorizon/RigidDynamics.lean)、[Canonical](../../lean/PhysHorizon/Canonical.lean)、[Orbits](../../lean/PhysHorizon/Orbits.lean)、[HamiltonJacobi](../../lean/PhysHorizon/HamiltonJacobi.lean)、[Continuum](../../lean/PhysHorizon/Continuum.lean)、[Nonlinear](../../lean/PhysHorizon/Nonlinear.lean)、[MechanicsInstances](../../lean/PhysHorizon/MechanicsInstances.lean)。新增模块为 [KeplerTime](../../lean/PhysHorizon/KeplerTime.lean)、[TimeCoordinates](../../lean/PhysHorizon/TimeCoordinates.lean)、[ConstrainedFlow](../../lean/PhysHorizon/ConstrainedFlow.lean)、[Impacts](../../lean/PhysHorizon/Impacts.lean)、[OpenSystems](../../lean/PhysHorizon/OpenSystems.lean)、[RigidStability](../../lean/PhysHorizon/RigidStability.lean)、[PhaseGeometry](../../lean/PhysHorizon/PhaseGeometry.lean)、[ActionAngle](../../lean/PhysHorizon/ActionAngle.lean) 和 [CoarseGraining](../../lean/PhysHorizon/CoarseGraining.lean)。完整量词／前提和固定证明入口见 [mechanics_extended_catalog.py](../../src/physhorizon/mechanics_extended_catalog.py) 及 [mechanics_advanced_catalog.py](../../src/physhorizon/mechanics_advanced_catalog.py)。

`SecondOrder` 的 Hessian 分量有真实导数见证，qq/pp 对称、qp 混合偏导对应进入对象条件；没有把 Jacobi 恒等式本身作为前提。谱基由 Mathlib 的实对称谱定理构造，再证明初态恢复及动力学。一般正定质量矩阵白化由谱基和正特征值平方根实际构造；一般谱基属于 O(n)；三维刚体已构造 det=1 的 SO(3) 主轴，并证明它将实际 Euler 方程及力矩双向转换到对角主轴律。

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
- **一般小振动**：构造可逆 W,V 使 `WᵀMW=1`，再构造 S,T 使 `ST=TS=1`、`SᵀMS=1`、`SᵀKS=diag(λ)`。真实二次 `quadraticJet` 的联合导数推出 EL↔矩阵运动律，代入 `q=Sξ` 将 L 化为独立振子之和；可逆变换的运动律等价给出解耦。构造不同频率的二阶 Motion，恢复任意位置／速度初态，并以差能量证明全局唯一性，因而所有解均有 `Cᵢ cos(√λᵢ t+φᵢ)` 表示，含零振幅。随后扩展到任意对称 K：正模使用三角函数、零模保留 `x+vt`、负模使用双曲函数；构造任意初态并由相空间线性场的 Lipschitz 性证明全局唯一性和全部解表示。半正定 K 的所有模态非负也已证明；Taylor 截断与 Floquet 另行处理。
- **轨道**：PolarPath 的两级真实导数构造 Cartesian Motion；将 Kepler 方程换为径向／切向方程，再用 `r=1/u(θ)` 与角动量关系推导 Binet。新增 `KeplerTime.Ellipse` 实际反演 `E−e sin E=nt`，构造椭圆两级 Motion 和平方反比律；证明正周期返回、第三定律和真实面积积分。候选 E 的残差给出 `|E候选−E(t)|≤|E候选−e sin E候选−nt|/(1−e)`。尚未覆盖所有初态的轨道完备性或最小周期。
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

## 仍需完成的物理内容

按下面的物理依赖继续补全定义、定律、推导和代表性实例；不以逐页转录或逐书目录关闭为前置任务。

| 范围 | 明确剩余内容 |
|---|---|
| 广义坐标与变分 | 一般流形图册；约束 ODE 的局部 Gram 逆／域条件更一般化及全局延拓；更多完整／非完整例题、变分正则性类别与一般群作用／局部对称性 |
| 小振动与刚体 | 谱极值原理／Floquet；Euler 角、非对称刚体完整解、重陀螺；中间轴的非线性不稳定。已收录最小／最大轴横向稳定界与中间轴线性增长 |
| 中心力与轨道 | 所有初态的轨道完备分类、最小周期／一般散射截面、多体连续碰撞事件和更一般变质量控制体。椭圆实际时间解、双体冲量和理想火箭积分已收录 |
| Hamilton 与几何 | 一般隐式母函数可逆性、HJ 完全积分可逆性、从一般 Hamilton ODE 推导全流保辛和测度保持；一般作用角、微分形式／Stokes／接触几何。局部正则逆、含时 kick、保辛映射体积与谐振子作用角已收录 |
| 非线性与附录 | 平均化、微扰级数、共振、极限环、KAM、分岔和混沌；阿诺尔德 16 个附录的完整命题与证明 |
| 连续介质 | 连续质量和控制体积分、应变相容性、弹性平衡和波动／边界解、控制体到截面流量的全局桥接、涡旋、自由表面和可压缩／黏性边界流 |
| 跨理论／尺度 | 微观到宏观的时间一致闭合证书实例、更高矩／记忆与涨落、连续质量／动理学极限；相对论低速／弱场、EFT/RG；实验测量模型与统计覆盖证书 |

新增证明和实例详见[实际实验](../experiments/textbooks.md)，运行时和文档进度分别记录于 [spec.md](../../spec.md) 与 [architecture.md](../../architecture.md)。
