# 有限粒子到质心／矩的视域联络

两个 Horizon 描述同一系统：微观保留每个粒子的位置和速度；宏观保留质心位置与速度。插件检查同一实体、状态、场和域，然后由 Lean 审核实际投影、闭合误差和动能分解。

```python
from physhorizon.coarse_graining import build_projection
from physhorizon.engine import evaluate

bundle = build_projection(
    masses=["1", "3"], positions=["-1", "1"], velocities=["2", "-2"],
    field=["1", "2", "3"],  # 加速度 a(x)=1+2x+3x²，SI
)
assessment = evaluate(bundle)
```

这里 M=4 kg、X=1/2 m、V=−1 m/s，位置方差为 3/4 m²，速度方差为 3 m²/s²。因此：

\[
\langle a(x)\rangle-a(X)=3\operatorname{Var}_m(x)=\frac94\ \mathrm{m/s^2},
\qquad T_{\rm micro}=8\ \mathrm J=2\ \mathrm J+6\ \mathrm J.
\]

两个误差契约分别报告加速度差 9/4 m/s² 和被质心表示丢弃的动能 6 J。默认只报告保证；这些具体数值由本例输入推出，通用定理不预设参数或容差。显式传入 `limits={"acceleration":"2","kinetic_energy":"5"}` 时验收 fail，联络证明仍 pass。

```sh
python3 examples/coarse_graining/build_bundle.py
PYTHONPATH=src python3 -m physhorizon run examples/coarse_graining/quadratic.bundle.json --output /tmp/physhorizon-moments.json
PYTHONPATH=src python3 -m physhorizon replay examples/coarse_graining/quadratic.bundle.json /tmp/physhorizon-moments.json
PYTHONPATH=src python3 -m physhorizon run examples/textbook_mechanics/coarse_graining.theorems.bundle.json --output /tmp/physhorizon-moment-laws.json
python3 tools/experiment_coarse_graining.py
```

另有 [仿射外场](affine.bundle.json)和[共位置／共速度的冷粒子](cold.bundle.json)两个精确极限。仿射场的加速度约化无误差，但一般仍丢失内部动能；冷粒子例的两项误差均为零。

JSON 方言认证一个指定微观状态的观测约化，不把这个状态冒充全时间解。通用 [CoarseGraining.lean](../../lean/PhysHorizon/CoarseGraining.lean) 的 `center_dynamics` 从逐粒子第二定律和成对反内力推导实际质心方程；`center_flow_bound` 在共同状态管、Lipschitz、初态和全时段方差条件下给出轨迹界。`coupled_center_exact` 对每条合法弹簧耦合两粒子运动证明精确质心振子律。

反例同样经过 Lean：场 a(x)=x²−1 中的 x=±1 两粒子静止解，其质心也静止；朴素点模型在 X=0 却预测 Ẍ=−1。保留质心不足以精确闭合非线性场，加入位置方差即可表达此例的实际闭合项。确定性及概率预测带的不相容定理另在同一全称目录中，不会因候选证明失败就声称物理命题被证伪。

实际接口见 [spec 4.21](../../spec.md)，实验工件及真实内核证书见 [报告](../../docs/experiments/coarse_graining.md)。
