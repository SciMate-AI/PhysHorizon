# Quickstart

After installation, create `quickstart.py` in any directory:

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

With Lean ready, the theorem and replay pass. Otherwise structure checks can
pass while formal verification remains pending. `check` alone does not prove a
theorem. Read results instead of inferring success from exit codes.

This request needs no physical parameter values or tolerance: it checks a
universal guarantee. Numerical applications can supply separate thresholds.
