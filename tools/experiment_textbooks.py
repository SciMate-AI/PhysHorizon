#!/usr/bin/env python3
"""Run admitted textbook declarations, exact motions and invalid proof probes."""
from fractions import Fraction as F
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.canonical import digest
from physhorizon.engine import default_registry,evaluate,implementation_digest,replay
from physhorizon.errors import ValidationError
from physhorizon.lean_scalar import HEADER,audit
from physhorizon.mechanics_extended_catalog import CATALOGS
from physhorizon.migration import revise_bundle
from physhorizon.textbook_models import TextbookModelsLink,build_textbook_model,textbook_source
from physhorizon.theory_catalog import build_catalog
from mechanics_probes import probes

spec=importlib.util.spec_from_file_location("textbook_models_example",ROOT/"examples/textbook_mechanics/build_bundle.py")
examples=importlib.util.module_from_spec(spec);spec.loader.exec_module(examples)
PARAMETERS=examples.PARAMETERS


def main():
    registry=default_registry();backend=registry.checkers["lean4.textbook_models"].backend
    if not backend.status()["available"]:raise SystemExit(backend.status())
    rows=[];rejections=[];kernel_instances=[]
    def run(name,bundle):
        a=evaluate(bundle,registry);certs=a["theorem_certificates"]
        if (a["overall"]["verdict"]!="pass" or a["guarantee"]["verdict"]!="pass" or a["acceptance"] is not None
                or not certs or not all(c["result"]["details"].get("audit",{}).get("kernel_checked")for c in certs)
                or replay(bundle,a,registry)["verdict"]!="pass"):
            raise AssertionError((name,a))
        row=dict(name=name,request_ref=a["request_ref"],bundle_digest=bundle.semantic_digest,
            overall=a["overall"],guarantee=a["guarantee"],acceptance=a["acceptance"],kernel_checked=True,replay="pass",
            assessment_digest=a["assessment_digest"],theorem_certificate_digests=[c["certificate_digest"]for c in certs])
        if "textbook_model" in a:row["textbook_model"]=a["textbook_model"]
        rows.append(row);print(name+": pass",flush=True)
        return a
    for catalog in CATALOGS:run("universal_"+catalog,build_catalog(catalog))
    for key,p in PARAMETERS.items():run(key,build_textbook_model(key,p))
    edge_cases=[
        ("uncoupled_degenerate_modes","coupled_pair",dict(coupling="0",omega_antisymmetric="1")),
        ("coupled_zero_motion","coupled_pair",dict(cos_symmetric="0",sin_symmetric="0",cos_antisymmetric="0",sin_antisymmetric="0")),
        ("spherical_top","symmetric_top",dict(equatorial_inertia="3",axial_inertia="3",precession_rate="0")),
        ("reversed_top_spin","symmetric_top",dict(axial_spin="-1",precession_rate="-1/2")),
        ("reversed_kepler_orientation","circular_kepler",dict(angular_frequency="-1/2")),
        ("stationary_hj_characteristic","free_hamilton_jacobi",dict(momentum="0")),
        ("zero_noether_charge","noether_oscillator",dict(cos_amplitude="0",sin_amplitude="0")),
    ]
    for name,key,changes in edge_cases:
        run(name,build_textbook_model(key,dict(PARAMETERS[key],**changes),duration="0"))
    run("principal_inertia_triangle_endpoint",build_textbook_model("symmetric_top",
        dict(PARAMETERS["symmetric_top"],axial_inertia="4",precession_rate="1")))
    run("fractional_time_interval",build_textbook_model("coupled_pair",PARAMETERS["coupled_pair"],duration="7/11"))
    invalid=[
        ("wrong_symmetric_frequency","coupled_pair",dict(omega_symmetric="2")),
        ("wrong_antisymmetric_frequency","coupled_pair",dict(omega_antisymmetric="1")),
        ("negative_coupling","coupled_pair",dict(coupling="-1")),
        ("wrong_euler_sign","symmetric_top",dict(precession_rate="-1/2")),
        ("impossible_inertia_triangle","symmetric_top",dict(axial_inertia="5")),
        ("wrong_kepler_mu","circular_kepler",dict(gravitational_parameter="3")),
        ("zero_orbit_radius","circular_kepler",dict(radius="0")),
        ("zero_hj_mass","free_hamilton_jacobi",dict(mass="0")),
        ("wrong_hooke_frequency","noether_oscillator",dict(stiffness="9")),
    ]
    for name,key,changes in invalid:
        try:evaluate(build_textbook_model(key,dict(PARAMETERS[key],**changes)),registry)
        except ValidationError as e:rejections.append(dict(name=name,error_code=e.code))
        else:raise AssertionError("Invalid model accepted: "+name)
    b=build_textbook_model("coupled_pair",PARAMETERS["coupled_pair"])
    for name,key,fn in [
        ("unbound_source","context",lambda p:p.update(source_refs=[])),
        ("wrong_frame","context",lambda p:p.update(reference_structure="rotating")),
        ("wrong_parameter_unit","context",lambda p:p["parameters"]["mass"].update(unit="s")),
        ("changed_model_function","model",lambda p:p.update(representation="different")),
        ("omitted_horizon_law","horizon",lambda p:p["laws"].pop()),
        ("negative_time_domain","domain",lambda p:p["time"].update(upper="-1")),
    ]:
        p=b.get(key).payload;fn(p)
        try:evaluate(revise_bundle(b,{key:p})[0],registry)
        except ValidationError as e:rejections.append(dict(name=name,error_code=e.code))
        else:raise AssertionError("Invalid semantics accepted: "+name)
    def reject(name,source,binding):
        r=backend.check_source(source,binding)
        if r.execution_state!="completed"or r.verdict!="inconclusive"or r.details.get("reason")!="lean_rejected_candidate":
            raise AssertionError((name,r.to_dict()))
        rejections.append(dict(name=name,error_code="lean_rejected_candidate",execution_state=r.execution_state,verdict=r.verdict))
        print(name+": rejected",flush=True)
    for key,field,value in [("coupled_pair","omega_antisymmetric",F(1)),
        ("symmetric_top","precession_rate",F(-1,2)),("circular_kepler","gravitational_parameter",F(3)),
        ("noether_oscillator","stiffness",F(9))]:
        bb=build_textbook_model(key,PARAMETERS[key]);o=TextbookModelsLink("experiment").validate(bb)
        o["parameters"][field]=value
        reject("kernel_false_"+key,textbook_source(o,o["claim"].digest),o["claim"].digest)
    bb=build_textbook_model("free_hamilton_jacobi",PARAMETERS["free_hamilton_jacobi"])
    o=TextbookModelsLink("experiment").validate(bb);source=textbook_source(o,o["claim"].digest)
    false=source.replace("H.value ((PhysHorizon.HamiltonJacobi.lift S path).point t)=((4 : ℝ) / (27 : ℝ))",
                         "H.value ((PhysHorizon.HamiltonJacobi.lift S path).point t)=99")
    assert false!=source
    reject("kernel_false_hj_observable",false,o["claim"].digest)
    L="PhysHorizon.Lagrangian";V="PhysHorizon.Variational";J="PhysHorizon.HamiltonJacobi";C="PhysHorizon.Canonical"
    D="PhysHorizon.Continuum";K="PhysHorizon.Orbits"
    premises=[
        ("mechanics.canonical", "canonical_hamiltonian_vector", "(∀ z, K.value (f z)=H.value z) → "),
        ("mechanics.canonical", "canonical_hamiltonian_vector", f"{C}.IsCanonical f → "),
        ("mechanics.canonical", "canonical_poisson_covariance", "(∀ z, G.value (f z)=F.value z) → "),
        ("mechanics.lagrangian", "finite_to_infinitesimal", f"(∀ t ∈ D, ∀ e, L.value (F.transformed e t)*F.clockRate e t=L.value ({L}.state q t)+gauge e t) → "),
        ("mechanics.lagrangian", "finite_noether_conservation", f"{L}.EulerLagrangeOn L q (Set.Icc a b) → "),
        ("mechanics.coordinates", "translation_momentum_conservation", "(∀ (x : PhysHorizon.Newton.Vec n) (e : ℝ), U (x+e • direction)=U x) → "),
        ("mechanics.coordinates", "rotation_momentum_conservation", "(∀ e, (R e).transpose*R e=1) → "),
        ("mechanics.coordinates", "euler_lagrange_reflect", "(∀ t ∈ D, Function.Injective (f.jacobian (q.position t)).transpose.mulVec) → "),
        ("mechanics.coordinates", "kinetic_metric_positive", "0<m → "),
        ("mechanics.coordinates", "kinetic_metric_positive", "Function.Injective (f.jacobian x).mulVec → "),
        ("mechanics.coordinates", "shear_free_euler_lagrange", "m ≠ 0 → "),
        ("mechanics.nonholonomic", "reaction_power", "C.Admissible q D → "),
        ("mechanics.nonholonomic", "differentiated_constraint", "C.toConstraint.Admissible q Set.univ → "),
        ("mechanics.nonholonomic", "homogeneous_energy", "(∀ t ∈ Set.Icc a b, C.offset t (q.position t)=0) → "),
        ("mechanics.nonholonomic", "homogeneous_energy", f"(∀ t ∈ Set.Icc a b, L.dt ({L}.state q t)=0) → "),
        ("mechanics.nonholonomic", "acceleration_constraint", "(A*A.transpose)*Ginv=1 → "),
        ("mechanics.nonholonomic", "multiplier_unique", "Ginv*(A*A.transpose)=1 → "),
        ("mechanics.rigid_dynamics", "rotation_cross", "Q.det=1 → "),
        ("mechanics.rigid_dynamics", "euler_rotation_equivalence", "I*Q=Q*J → "),
        ("mechanics.rigid_dynamics", "positive_oriented_principal_axes", "I.PosDef → "),
        ("mechanics.lagrangian","noether_conservation",f"{L}.InfinitesimalSymmetryOn L q η dη τ dτ dB (Set.Icc a b) → "),
        ("mechanics.lagrangian","noether_conservation",f"{L}.EulerLagrangeOn L q (Set.Icc a b) → "),
        ("mechanics.variational_general","action_derivative",f"{V}.Domination L q η dη a b → "),
        ("mechanics.variational_general","first_variation_stationary","(η a=0 ∧ η b=0) → "),
        ("mechanics.hamilton_jacobi","characteristic_hamilton",f"{J}.HJ H S → "),
        ("mechanics.canonical","first_integral",f"{C}.HamiltonOn H c (Set.Icc a b) → "),
        ("mechanics.continuum","constant_density_incompressible","(∀ z ∈ S, 0<rho.value z) → "),
        ("mechanics.coupled_oscillations","complete_normal_motion","K.PosDef → "),
        ("mechanics.coupled_oscillations","principal_axes","K.transpose=K → "),
        ("mechanics.coupled_oscillations","general_normal_motion","M.PosDef → "),
        ("mechanics.coupled_oscillations","motion_unique","q.velocity a=r.velocity a → "),
        ("mechanics.coupled_oscillations","quadratic_fderivative","A.transpose=A → "),
        ("mechanics.coupled_oscillations","simultaneous_diagonalization","K.PosDef → "),
        ("mechanics.coupled_oscillations","transformed_law","S*T=1 → "),
        ("mechanics.coupled_oscillations","diagonal_lagrangian","S.transpose*K*S=Matrix.diagonal lambda → "),
        ("mechanics.coupled_oscillations","diagonal_general_solution","(∀ i, 0<k i) → "),
        ("mechanics.coupled_oscillations","general_modal_solution","M.PosDef → "),
        ("mechanics.coupled_oscillations", "symmetric_simultaneous_diagonalization", "K.transpose=K → "),
        ("mechanics.coupled_oscillations", "semidefinite_diagonalization", "K.PosSemidef → "),
        ("mechanics.coupled_oscillations", "symmetric_normal_motion", "M.PosDef → "),
        ("mechanics.coupled_oscillations", "diagonal_motion_unique", "q.velocity 0=r.velocity 0 → "),
        ("mechanics.coupled_oscillations", "spectral_motion_complete", "PhysHorizon.Oscillations.Law 1 (Matrix.diagonal lambda) q → "),
        ("mechanics.variational_general","stationary_euler_lagrange",f"{V}.CompactStationary L q a b → "),
        ("mechanics.kepler","binet_equation","h ≠ 0 → "),
        ("mechanics.kepler","binet_equation",f"{K}.KeplerOn mu P.motion Set.univ → "),
        ("mechanics.continuum","bernoulli_conservation",f"(∀ z ∈ S, force z= -r • potential.grad z) → "),
        ("mechanics.continuum","bernoulli_conservation","(∀ z ∈ S, p.dt z=0) → "),
        ("mechanics.continuum","torricelli","0≤b.speed → "),
        ("mechanics.continuum","venturi",f"{D}.SteadyFluxBalance a b → "),
        ("mechanics.continuum","steady_streamline","(∀ z i, (v i).dt z=0) → "),
        ("mechanics.rolling_disk", "global_dalembert", "omega ≠ 0 →"),
        ("mechanics.kepler_initial", "local_cartesian_solution", "0 < PhysHorizon.Frames.squared x →"),
        ("mechanics.scattering", "rutherford", "0 < Real.sin (theta / 2) →"),
        ("mechanics.viscous_channel", "actual_navier_stokes", "mu ≠ 0 →"),
        ("mechanics.viscous_channel", "no_slip_walls", "H ≠ 0 →"),
        ("mechanics.compatible_strain", "displacement_exists", "PhysHorizon.CompatibleStrain.Compatible E D →"),
        ("mechanics.hj_complete", "complete_integral_hamilton",
            "(∀ t ∈ D, Function.Injective fun v => (PhysHorizon.HJComplete.mixed S a (t, q.position t)).mulVec v) →"),
        ("mechanics.cauchy_transport", "total_energy",
            "PhysHorizon.CauchyTransport.InternalEnergy rho e v T heat supply D →"),
    ]
    for i,(catalog,name,premise) in enumerate(premises):
        statement,proof=CATALOGS[catalog][0][name];assert premise in statement
        binding=build_catalog(catalog,[name]).get("claim:"+name).digest
        reject("kernel_missing_premise_"+name+"_"+str(i),audit(HEADER+"open Matrix\n",statement.replace(premise,""),proof,binding),binding)
    for name,header,statement,proof,should_prove in probes():
        binding=digest({"experiment":name});source=audit(header,statement,proof,binding)
        if not should_prove:
            reject(name,source,binding)
            continue
        r=backend.check_source(source,binding)
        if r.verdict!="pass" or not r.details.get("audit",{}).get("kernel_checked"):
            raise AssertionError((name,r.to_dict()))
        kernel_instances.append(dict(name=name,binding_digest=binding,
            result=r.to_dict(),kernel_checked=True))
        print(name+": kernel pass",flush=True)
    a=evaluate(b,registry);p=b.get("source").payload;p["revision_note"]="来源修订"
    if replay(revise_bundle(b,{"source":p})[0],a,registry)["execution_state"]!="stale":
        raise AssertionError("Changed source reused old evidence")
    no_checker=evaluate(b,default_registry(lean=False))
    if (no_checker["dimensions"]["model_consistency"]["verdict"]!="pass"or
            no_checker["dimensions"]["derivation"]["execution_state"]!="pending"or
            no_checker["textbook_model"]["certificate_result"]["verdict"]is not None):
        raise AssertionError("Missing checker was treated as proof")
    body=dict(schema_version="0.1",runtime=dict(implementation_digest=implementation_digest(),capabilities=registry.capabilities()),
        lean=backend.status(),experiments=rows,rejections=rejections,kernel_instances=kernel_instances,
        missing_checker_dimensions=no_checker["dimensions"],stale_source_replay="stale",
        scope="Real-kernel checks of the installed mechanics propositions and exact models, including global linear flows, event histories, complete HJ integrals, compatible strains and material transport; exact hypotheses remain in each theorem type; bibliographic references are optional")
    report=dict(body,experiment_digest=digest(body))
    (ROOT/"docs/experiments/textbooks.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    md=["# 教材扩展实际实验","","由 `python3 tools/experiment_textbooks.py` 执行真实 Lean 检查及重放。",
        "","| 实验 | 判定 | 重放 |","|---|---|---|"]
    md.extend("| "+r["name"]+" | pass | pass |"for r in rows)
    md.extend(["",f"{len(rows)} 项实际实验，{len(rejections)} 项错误模型或错误证明被拒绝。",
        "",f"另有 {len(kernel_instances)} 项完整命题的实际 Lean 实例，覆盖非线性正则变换／Galilei boost／SO(3) 主轴、椭圆时间律、含时坐标、碰撞、真实作用积分和预测不相容，以及Hamilton流、Euler角／重陀螺、控制区间／驻波、动态闭合误差、平均化、共振和叉形分岔。新增一般流形局部运动、Hamilton非零初态解、隐式母函数、真实非线性中间轴失稳、椭圆最小周期、抛物线／双曲线全时间运动、Hopf周期轨道、移动边界质量、多维边界通量、真实位移应变相容、固定端杆强解、精确粒子记忆联络和三阶矩非闭合。",
        "","本批继续检查全局流形运动的非空实例、非线性正则共轭的全局运动、非恒定相容应变的位移构造、零偏航与非零偏航的滚动、三粒子两次连续碰撞及更早接触反例、HJ完全积分恢复自由运动、Couette–Poiseuille墙面／通量、旋转液体自由表面／涡量、膨胀三维材料体的物理域质量守恒、Rutherford截面、小除数／共振障碍、接触一形式，以及Duffing同宿轨道在正负无穷的位置和速度极限。",
        "","零耦合、球形惯量、反向自转／公转、零动量和零振幅均实际证明；单时刻域与分数时间域保留精确语义。",
        "","删除 Noether 对称／运动定律、积分支配／固定端点、真实驻值、HJ PDE、正密度／正定质量与刚度、同初速度、矩阵对称、Kepler／非零角动量、Bernoulli 保守力／稳恒压强、出流非负速度或 Venturi 流量条件均被 Lean 拒绝。删除Hamilton运动律／初始恒等、章动规则域、波动色散、非共振频差和分岔参数域也被拒绝；新增检查奇异Gram逆、转向点冒充正则章动支、正能量双曲线冒充零能量、忽略移动边界通量、错误杆端点和仅用均值／方差关闭三次力。错误候选证明的执行状态为 completed，判定为 inconclusive；独立反例另有实际命题证明。",
        "","按正式定义、模型定律、完整前提、实际证明和重放验收；不依赖 PDF、页码或目录台账。",
        "","缺检查器保留结构一致性 pass、动力学／推导 pending；来源改版使旧证据 stale。报告中的观察量常数与 SI 类型进入同一审核命题，没有预设容差。",
        "","[完整记录](textbooks.json) · [收录范围](../textbooks/textbook-mechanics.md)",
        "","实验摘要：`"+report["experiment_digest"]+"`",""])
    (ROOT/"docs/experiments/textbooks.md").write_text("\n".join(md))
    print(f"Completed {len(rows)} experiments, {len(kernel_instances)} kernel instances and {len(rejections)} rejections.",flush=True)


if __name__=="__main__":main()
