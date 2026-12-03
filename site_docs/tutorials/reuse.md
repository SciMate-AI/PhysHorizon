# Reuse and missing premises

Discover a resource, inspect its actual type, and explicitly request an
application. Search is lexical/tag matching, not an applicability proof.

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

With Lean ready, the first application completes. The second leaves
`|b - c| ≤ y` as an obligation and has no completed certificate. Removing the
Newton inertial-motion theorem's zero-net-force premise similarly leaves that
condition to prove.

Matching performs one `apply` and matches local assumptions. It is not multi-step
proof search. This is trusted local developer Lean source, not an untrusted
public JSON execution interface.

Contract-path enumeration likewise proposes compatible paths over supplied
contracts. Original step plugins and the composition checker must still run.
