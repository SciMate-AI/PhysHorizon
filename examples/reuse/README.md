# 显式资源复用、前提匹配与来源角色

这是供人和未来外部调用方使用的普通库／CLI。请求显式指定资源和参数，先构造Bundle，再使用原有验收与重放接口；没有agent或自动选律。

在仓库根目录运行（六项观测语义定理和角色账本由 [build_bundle.py](build_bundle.py) 重建）：

```sh
python3 examples/reuse/build_bundle.py
PYTHONPATH=src python3 -m physhorizon run examples/reuse/behavior.bundle.json --output /tmp/behavior.assessment.json
PYTHONPATH=src python3 -m physhorizon resources "quadratic closure" --kind theorem
PYTHONPATH=src python3 -m physhorizon describe mechanics.coarse_graining/center_flow_bound
PYTHONPATH=src python3 -m physhorizon prepare core.certified_theorems/scalar_triangle examples/reuse/theorem-arguments.json --output /tmp/triangle.bundle.json
PYTHONPATH=src python3 -m physhorizon run /tmp/triangle.bundle.json --output /tmp/triangle.assessment.json
PYTHONPATH=src python3 -m physhorizon replay /tmp/triangle.bundle.json /tmp/triangle.assessment.json
PYTHONPATH=src python3 -m physhorizon match-theorem core.certified_theorems/scalar_triangle examples/reuse/complete.goal.lean
PYTHONPATH=src python3 -m physhorizon match-theorem core.certified_theorems/scalar_triangle examples/reuse/missing-premise.goal.lean
PYTHONPATH=src python3 -m physhorizon ledger examples/reuse/statement-ledger.json answer
python3 tools/experiment_reuse.py
```

[完整目标](complete.goal.lean) 的两个误差前提都在局部上下文，可完成实际证明。[缺前提目标](missing-premise.goal.lean) 只提供第一项误差，结果保留 `|b - c| ≤ y` 义务，complete=false，不会声称已证。[实验记录](../../docs/experiments/reuse.md)还实际匹配Newton惯性运动定理：删去零合力条件后，系统明确返回该未满足条件。

搜索覆盖625项资源，其中406项定理，其他为包语义声明和已安装适配器描述。搜索采用词元／标签匹配；命中标not_checked。describe的类型、隐式参数、命题前提、结论和公理由真实Lean导出。匿名binder名称可能由Lean生成，语义匹配使用类型。

```python
from physhorizon import installed_index, evaluate, replay
from physhorizon.discovery import match_theorem, replay_application

index = installed_index()
bundle = index.prepare("core.certified_theorems/scalar_triangle", {})
assessment = evaluate(bundle)
replayed = replay(bundle, assessment)

goal = "∀ a b c x y : ℝ, |a-b|≤x → |b-c|≤y → |a-c|≤x+y"
application = match_theorem(index, "core.certified_theorems/scalar_triangle", goal)
fresh = replay_application(index, "core.certified_theorems/scalar_triangle", goal, application)
```

match_theorem接受本机开发者Lean源码，执行一次apply／局部前提匹配；完整应用仍经过类型／内核／公理审计。prepare只调用显式注册的builder；没有builder的资源返回resource_no_builder。目前覆盖所有单定理、五类精确教材模型和有限矩投影。

StatementLedger以given／observed／model_assumption／unknown／candidate／derived保留来源，拒绝把解沿已声明依赖写回题设或模型前提。[四球样例](../contest_collision/README.md)展示来源场景、所选模型、观测规格和交卷的分离。support不是证明；未声明的自然语言语义依赖不在账本检查范围。

find_contract_paths只枚举调用者提供的兼容精确契约，返回pending路径；须由步骤插件和组合检查器验收才取得证据。六项Behavior通用定理以非空合法状态集合定义可确定／有界观测，允许整体状态不唯一和显式候选定律关系；系统不预置物理误差或概率。
