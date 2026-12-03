# 快速上手

安装后，在任意目录创建 `quickstart.py`：

```python
import json
from pathlib import Path
from physhorizon import evaluate, installed_index, replay

index = installed_index()
print([r["resource_id"] for r in index.search("scalar triangle", kind="theorem")])
bundle = index.prepare("core.certified_theorems/scalar_triangle", {})
Path("triangle.bundle.json").write_text(json.dumps(bundle.to_dict(), indent=2))
assessment = evaluate(bundle)
Path("triangle.assessment.json").write_text(json.dumps(assessment, indent=2))
print(assessment["overall"])
print(replay(bundle, assessment))
```

```sh
python quickstart.py
physhorizon inspect triangle.bundle.json
physhorizon check triangle.bundle.json
physhorizon explain triangle.assessment.json
physhorizon replay triangle.bundle.json triangle.assessment.json
```

Lean 就绪时，定理检查和重放通过。否则结构检查可以通过，形式化证明仍保持待验证。
仅执行 `check` 不会证明定理。请查看结果，不要从退出码推断数学结论。

这个请求检查全称保证，不需要指定物理参数值或容差。
数值应用可以另外提供独立验收阈值。
