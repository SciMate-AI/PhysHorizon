# Your first theorem

The triangle theorem says that explicit premises `|a-b| ≤ e1` and `|b-c| ≤ e2`
imply `|a-c| ≤ e1+e2` for arbitrary real values.

```python
from physhorizon import installed_index, evaluate
from physhorizon.discovery import describe_theorems

index = installed_index()
key = "core.certified_theorems/scalar_triangle"
description = describe_theorems(index, [key])
assessment = evaluate(index.prepare(key, {}))
print(description)
print(assessment["overall"])
```

The descriptor comes from actual Lean elaboration: complete type, binders,
proposition premises, conclusion, transitive axioms, and source/environment
bindings. Search metadata never substitutes for the type.

Assessment creates an explicit claim. Its checker verifies the expected
statement, checks the proof in Lean's kernel, and audits transitive axioms.
The certificate binds to that claim and its exact inputs.

A theorem remains conditional on its premises. Applying it to a physical
calculation needs those premises, compatible observations and units, and the
correct domain. Continue with [reuse and missing premises](reuse.md).
