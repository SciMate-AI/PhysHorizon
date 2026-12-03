#!/usr/bin/env python3
"""Generate the brief's tables, macros, figures and snippets from actual runs."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction as F
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon import __version__, installed_index
from physhorizon.engine import implementation_digest


def frac(value):
    n = F(value)
    return str(n.numerator) if n.denominator == 1 else rf"\frac{{{n.numerator}}}{{{n.denominator}}}"


def number(value, precision=7):
    with localcontext() as context:
        context.prec = 100
        n = F(value)
        d = Decimal(n.numerator) / Decimal(n.denominator)
        text = format(d, f".{precision}g")
    if "e" in text.lower():
        coefficient, exponent = text.lower().split("e")
        return coefficient + rf"\times 10^{{{int(exponent)}}}"
    return text


def table(headers, rows, widths):
    spec = "@{}" + "".join(rf"p{{{width}\linewidth}}" for width in widths) + "@{}"
    lines = [r"\begin{briefTable}", r"\begin{tabular}{" + spec + "}", r"\toprule",
             " & ".join(r"\textbf{" + str(h) + "}" for h in headers) + r" \\", r"\midrule"]
    lines.extend(" & ".join(row) + r" \\" for row in rows)
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{briefTable}"])
    return "\n".join(lines) + "\n"


def snippet(path, marker):
    source = path.read_text()
    match = re.findall(r"# \[start:" + re.escape(marker) + r"\]\n(.*?)# \[end:" + re.escape(marker) + r"\]", source, re.S)
    if len(match) != 1:
        raise ValueError("Expected exactly one snippet marker: " + marker)
    return match[0]


def make_outputs(report):
    assert report["runtime_digest"] == implementation_digest(), "Teaching data is stale for this runtime"
    free, micro = report["cases"]["free_fall"], report["cases"]["micro_macro"]
    for case in (free, micro):
        assert case["guarantee"]["verdict"] == "pass", "This brief describes actual checked examples"
        assert case["replay"]["verdict"] == "pass"
        assert case["acceptance"] is None
        assert case["certificate_count"] > 0
    assert micro["strict_guarantee"]["verdict"] == "pass"
    assert micro["strict_acceptance"]["verdict"] == "fail"
    moments, enclosures = micro["moments"], free["enclosures"]
    parameters = {k:F(v["value"]) for k,v in free["parameters"].items()}
    H, R, g = (parameters[k] for k in ("H", "R", "g0"))
    delta = g*(1-(R/(R+H))**2)
    assert F(enclosures["delta_g_m_per_s2"]["exact_rational_endpoints"][0]) == delta
    assert F(enclosures["position_bound_expression_at_T0_m"]["exact_rational_endpoints"][0]) == delta*H/g
    with localcontext() as context:
        context.prec=100
        decimal = lambda n: Decimal(n.numerator)/Decimal(n.denominator)
        t=(decimal(2*H/g)).sqrt()
        interval=enclosures["constant_gravity_impact_time_s"]["exact_rational_endpoints"]
        assert decimal(F(interval[0])) <= t <= decimal(F(interval[1]))
        delay=enclosures["impact_delay_bound_expression_s"]["exact_rational_endpoints"]
        assert decimal(F(delay[0])) <= t*decimal(H/R) <= decimal(F(delay[1]))
    assert F(moments["micro_acceleration"])-F(moments["macro_acceleration"]) == F(moments["closure"])
    assert F(moments["closure"]) == 3*F(moments["position_variance"])
    assert F(moments["micro_energy"]) == F(moments["bulk_energy"])+F(moments["internal_energy"])

    counter = report["cases"]["closure_counterexample"]
    for name in ("cloud", "point", "theorems"):
        assert counter[name]["guarantee"]["verdict"] == "pass"
        assert counter[name]["replay"]["verdict"] == "pass"
        assert counter[name]["certificate_count"] > 0
    for name in ("cloud", "point"):
        row = counter[name]
        m, x, v = ([F(q) for q in row["inputs"][key]] for key in ("masses", "positions", "velocities"))
        assert row["inputs"]["field"] == ["-1", "0", "1"]
        total = sum(m)
        center = sum(mi*xi for mi, xi in zip(m,x))/total
        variance = sum(mi*(xi-center)**2 for mi,xi in zip(m,x))/total
        actual = row["moments"]
        for key, value in dict(total_mass=total, center_position=center,
            center_velocity=sum(mi*vi for mi,vi in zip(m,v))/total,
            position_variance=variance, closure=variance,
            macro_acceleration=center**2-1,
            micro_acceleration=sum(mi*(xi**2-1) for mi,xi in zip(m,x))/total).items():
            assert F(actual[key]) == value, (name, key)
    cloud, point = (counter[n]["moments"] for n in ("cloud", "point"))
    for key in ("total_mass", "center_position", "center_velocity"):
        assert F(cloud[key]) == F(point[key])
    assert F(cloud["micro_acceleration"]) != F(point["micro_acceleration"])

    resources=installed_index().snapshot()["resources"]
    theorem_count=sum(row["kind"]=="theorem" for row in resources)
    module_count=len(list((ROOT/"lean/PhysHorizon").glob("*.lean")))
    metadata=dict(resource_count=len(resources),theorem_count=theorem_count,
                  declaration_module_count=module_count,package_version=__version__)
    minimum_python=re.search(r'requires-python = ">=([\d.]+)"',(ROOT/"pyproject.toml").read_text()).group(1)
    macros = {"ResourceCount":str(metadata["resource_count"]), "TheoremCount":str(metadata["theorem_count"]),
              "ModuleCount":str(metadata["declaration_module_count"]), "PackageVersion":metadata["package_version"],
              "PythonMinimum":minimum_python, "LicenseName":re.search(r'license = "([^"]+)"',(ROOT/"pyproject.toml").read_text()).group(1),
              "Height":frac(H),"Radius":frac(R),"Gravity":number(g),
              "Closure":frac(moments["closure"]), "MicroAcceleration":frac(moments["micro_acceleration"]),
              "MacroAcceleration":frac(moments["macro_acceleration"]),
              "PositionVariance":frac(moments["position_variance"]),"CenterPosition":frac(moments["center_position"]),
              "CenterVelocity":frac(moments["center_velocity"]), "MicroEnergy":frac(moments["micro_energy"]),
              "BulkEnergy":frac(moments["bulk_energy"]),"InternalEnergy":frac(moments["internal_energy"])}
    macros.update({"Field"+letter:frac(value) for letter,value in zip("ABC",micro["inputs"]["field"])})
    macros.update({prefix+key:frac(row[name]) for prefix,row in (("Cloud",cloud),("Point",point))
        for key,name in (("Acceleration","micro_acceleration"),("NaiveAcceleration","macro_acceleration"),
                         ("Variance","position_variance"),("Center","center_position"),("Velocity","center_velocity"))})
    outputs={"generated/numbers.tex":"% Generated from checked examples; do not edit.\n"+
             "\n".join("\\newcommand{\\"+key+"}{"+value+"}" for key,value in macros.items())+"\n"}
    free_rows=[]
    for title,key,unit in [(r"常重力首次落地 $T_0$","constant_gravity_impact_time_s",r"$\mathrm{s}$"),
                            (r"场差上界 $\Delta g$","delta_g_m_per_s2",r"$\mathrm{m/s^2}$"),
                            (r"$T_0$ 时位置差上界","position_bound_expression_at_T0_m",r"$\mathrm{m}$"),
                            (r"首次落地延迟上界","impact_delay_bound_expression_s",r"$\mathrm{s}$")]:
        value=enclosures[key]["exact_rational_endpoints"][1]
        free_rows.append([title,"$"+number(value)+"$",unit])
    outputs["generated/free-fall-table.tex"]=table(["计算／保证","近似显示","单位"],free_rows,[.49,.29,.14])
    outputs["generated/gravity-comparison.tex"]=table(["同一次释放，比较什么","得到的保证（近似显示）"],[
        [r"共同参考时刻 $T_0$", "$"+number(enclosures["constant_gravity_impact_time_s"]["exact_rational_endpoints"][1])+r"\,\mathrm s$"],
        [r"此刻两个位置相差不超过", "$"+number(F(enclosures["position_bound_expression_at_T0_m"]["exact_rational_endpoints"][1])*1000)+r"\,\mathrm{mm}$"],
        [r"两次首次落地相隔不超过", "$"+number(F(enclosures["impact_delay_bound_expression_s"]["exact_rational_endpoints"][1])*1000000)+r"\,\mu\mathrm s$"],
    ],[.52,.41])
    rows=[]
    for title,key,unit in [(r"质心位置 $X$","center_position",r"\mathrm m"),
                           (r"质心速度 $V$","center_velocity",r"\mathrm{m/s}"),
                           (r"位置方差 $\sigma_x^2$","position_variance",r"\mathrm{m^2}"),
                           (r"实际质心加速度 $\langle a\rangle_m$","micro_acceleration",r"\mathrm{m/s^2}"),
                           (r"直接代入质心所得 $a(X)$","macro_acceleration",r"\mathrm{m/s^2}")]:
        rows.append([title,"$"+frac(cloud[key])+r"\,"+unit+"$","$"+frac(point[key])+r"\,"+unit+"$"])
    outputs["generated/closure-comparison.tex"]=table(["在给定初始时刻","分散的粒子 A","重合的粒子 B"],rows,[.47,.22,.22])
    outputs["generated/closure-pair.py"]=snippet(HERE/"counterexample.py","closure-pair")
    micro_rows=[]
    for title,key,unit in [(r"总质量 $M$","total_mass",r"$\mathrm{kg}$"),
                            (r"质心位置 $X$／速度 $V$",None,""),
                            (r"位置方差 $\mathrm{Var}_m(x)$","position_variance",r"$\mathrm{m^2}$"),
                            (r"微观平均／质心处加速度",None,""),
                            (r"闭合修正 $c\,\mathrm{Var}_m(x)$","closure",r"$\mathrm{m/s^2}$")]:
        if key:
            micro_rows.append([title,"$"+frac(moments[key])+"$",unit])
        elif "质心位置" in title:
            micro_rows.append([title,"$"+frac(moments["center_position"])+r"\;/\;"+frac(moments["center_velocity"])+"$",r"$\mathrm{m}\;/\;\mathrm{m/s}$"])
        else:
            micro_rows.append([title,"$"+frac(moments["micro_acceleration"])+r"\;/\;"+frac(moments["macro_acceleration"])+"$",r"$\mathrm{m/s^2}$"])
    outputs["generated/micro-table.tex"]=table(["物理量","精确值","单位"],micro_rows,[.48,.23,.21])
    policy_rows=[["仅要求形式化保证","pass","未要求"],
                 [r"显式预算：加速度 $\le "+frac(micro["caller_limits"]["acceleration"])+r"\,\mathrm{m/s^2}$；内部动能 $\le "+frac(micro["caller_limits"]["kinetic_energy"])+r"\,\mathrm J$","pass","fail"]]
    outputs["generated/policy-table.tex"]=table(["同一物理状态的请求","保证","验收"],policy_rows,[.62,.14,.14])
    for name, source, marker in [("projection","micro_macro.py","projection"),("budget","micro_macro.py","budget"),("free-fall","free_fall.py","free-fall")]:
        outputs["generated/"+name+".py"]=snippet(ROOT/"examples/tutorials"/source,marker)
    source=(ROOT/"examples/tutorials/free_fall.py").read_text()
    outputs["generated/free-fall-full.py"]="\n".join(line for line in source.splitlines() if not re.match(r"# \[(?:start|end):",line))+"\n"
    law=re.search(r"^def SecondLaw[^\n]*\n[^\n]*\n",(ROOT/"lean/PhysHorizon/Newton.lean").read_text(),re.M)
    if law is None:raise ValueError("Actual SecondLaw declaration not found")
    outputs["generated/second-law.lean"]=law.group(0)

    clean=dict(report,inventory=metadata)
    outputs["generated/data.json"]=json.dumps(clean,ensure_ascii=False,indent=2)+"\n"
    return outputs


def validate_outputs(outputs, base):
    for relative, content in outputs.items():
        path=base/relative
        if not path.is_file() or path.read_text()!=content:
            raise ValueError("Generated content differs: "+relative)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,default=ROOT/".physhorizon/tutorial-showcases/results.json")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    report=json.loads(args.results.read_text())
    outputs=make_outputs(report)
    if args.self_test:
        import copy
        corrupt=copy.deepcopy(report)
        corrupt["cases"]["micro_macro"]["moments"]["closure"]="123/7"
        try:make_outputs(corrupt)
        except AssertionError:pass
        else:raise AssertionError("A fabricated numeric output was not rejected")
        corrupt=copy.deepcopy(report)
        corrupt["cases"]["closure_counterexample"]["cloud"]["moments"]["micro_acceleration"]="-1"
        try:make_outputs(corrupt)
        except AssertionError:pass
        else:raise AssertionError("An incorrect center acceleration was not rejected")
        import tempfile
        with tempfile.TemporaryDirectory(prefix="physhorizon-brief-check-") as directory:
            base=Path(directory)
            for relative,content in outputs.items():
                path=base/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
            altered=base/"generated/closure-comparison.tex"
            original=altered.read_text()
            changed=original.replace(r"$0\,\mathrm{m/s^2}$",r"$999\,\mathrm{m/s^2}$",1)
            assert changed != original
            altered.write_text(changed)
            try:validate_outputs(outputs,base)
            except ValueError:pass
            else:raise AssertionError("An edited table cell was not rejected")
        print("Rejected a fabricated result, an incorrect center acceleration, and an edited table cell")
    if args.check:
        validate_outputs(outputs,HERE)
    else:
        for relative,content in outputs.items():
            path=HERE/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
    print("Brief data, arithmetic cross-checks, tables and source snippets passed")


if __name__=="__main__":main()
