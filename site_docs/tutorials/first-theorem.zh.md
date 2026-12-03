# 第一个定理

三角定理说明：对任意实数，在显式前提 `|a-b| ≤ e1` 和 `|b-c| ≤ e2` 下，
可以推出 `|a-c| ≤ e1+e2`。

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

这里的定理描述来自实际 Lean elaboration，包括完整类型、绑定参数、命题前提、
结论、传递公理，以及源码和环境绑定。搜索元数据不能代替定理类型。

评估会建立显式命题。检查器验证预期命题，在 Lean 内核中检查证明，并审计传递公理。
证书与该命题及其精确输入绑定。

定理的成立仍依赖其前提。用于物理计算时，还要满足这些前提，保持观测量和单位兼容，
并使用正确的适用域。继续阅读[复用与缺失前提](reuse.md)。
