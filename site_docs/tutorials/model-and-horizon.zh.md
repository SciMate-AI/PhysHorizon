# 场景、模型与视域

场景保存输入信息，模型选择表示和定律，Horizon 记录范围。
推导出的解不能悄悄变成输入事实。

这个构造器创建系统支持的精确牛顿恒力示例。
默认值属于该示例，不是对任意现实场景的默认事实。

```python
from physhorizon.newton import build_newton
from physhorizon import evaluate

bundle = build_newton()
for artifact in bundle.artifacts:
    print(artifact.id, artifact.kind)
assessment = evaluate(bundle)
print(assessment["overall"])
```

物理值使用 `"1/3"` 这样的精确字符串。`Unknown` 不是零。
符号定理可以对数值未知的参数全称量化，无需为其赋值。

## 信息角色

| 角色 | 含义 |
| --- | --- |
| `given` | 有来源的输入事实 |
| `observed` | 有来源的观测或边界数据 |
| `model_assumption` | 显式建模前提 |
| `unknown` | 尚未确定的输入或定律 |
| `candidate` | 提出的状态、表达式或模型 |
| `derived` | 带证据句柄的结论 |

`StatementLedger` 检查已声明的依赖边，不解释自然语言或认证证据句柄。
已求出的结果不能通过声明依赖重新充当输入前提。

## 请求真正关心的观测量

确定观测量不要求完整状态唯一。`CertifiedObservation` 要求合法行为集合非空，
并且观测性质对所有允许行为成立。`Identifies` 要求所有观测值等于同一答案。
候选定律可以保持量化，但共同保证必须对所有允许的定律都成立。

这样排除了在空解集上给出空泛认证。详见[证据与信任](../reference/evidence.md)。
