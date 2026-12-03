# 复用与缺失前提

先发现资源，再查看实际类型，最后显式请求应用。
搜索按文本和标签匹配，不证明定理适用。

```python
from physhorizon import installed_index
from physhorizon.discovery import match_theorem, replay_application

index = installed_index()
key = "core.certified_theorems/scalar_triangle"
goal = "∀ a b c x y : ℝ, |a-b|≤x → |b-c|≤y → |a-c|≤x+y"
application = match_theorem(index, key, goal)
application_replay = replay_application(index, key, goal, application)
print(application["complete"])
print(application_replay)

missing = "∀ a b c x y : ℝ, |a-b|≤x → |a-c|≤x+y"
result = match_theorem(index, key, missing)
print(result["complete"])
print(result["remaining_obligations"])
```

Lean 就绪时，第一个应用完成。第二个应用保留 `|b - c| ≤ y` 这项义务，
没有完成证书。若删除牛顿惯性运动定理中的合外力为零前提，也会留下该条件待证明。

匹配只进行一次 `apply` 并匹配局部假设，不执行多步证明搜索。
这是受信任本地开发者使用的 Lean 源码接口，不是面向不可信提交的公开 JSON 执行接口。

契约路径枚举同样只会在给定契约间提出兼容路径。
原始步骤插件和组合检查器必须实际执行。
