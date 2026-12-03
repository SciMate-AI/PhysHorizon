# Python 与命令行

## 核心 Python 接口

```python
from physhorizon import Artifact, ArtifactRef, Bundle, evaluate, replay
from physhorizon import installed_index, ResourceDescriptor, ResourceIndex, StatementLedger
from physhorizon.discovery import describe_theorems, match_theorem, replay_application
from physhorizon.discovery import find_contract_paths
from physhorizon.plugins import Registry, HorizonLinkPlugin, TheoremChecker
```

独立注册的扩展使用显式 `registry=` 参数。
`ResourceIndex.prepare` 只构造 Bundle，不执行它。
构造器必须显式注册；没有构造器的资源返回 `resource_no_builder`。

## 命令行

| 命令 | 用途 |
| --- | --- |
| `doctor` | 报告包版本与锁定后端的就绪状态，不下载 |
| `setup-lean [--build-only] [--project PATH]` | 显式准备或构建验证环境 |
| `resources QUERY [--kind KIND] [--tag TAG]` | 搜索已安装元数据 |
| `describe RESOURCE_ID...` | 导出实际 Lean 定理类型 |
| `prepare RESOURCE_ID ARGUMENTS_JSON_FILE --output FILE` | 构造请求 |
| `inspect BUNDLE` | 查看引用和依赖顺序 |
| `check BUNDLE` | 验证结构与方言 |
| `run BUNDLE --output FILE` | 执行已注册检查 |
| `explain ASSESSMENT` | 阅读结果摘要 |
| `replay BUNDLE ASSESSMENT` | 重新执行并比较 |
| `match-theorem RESOURCE_ID GOAL_FILE` | 执行一次显式本地定理应用 |
| `ledger LEDGER_JSON STATEMENT_ID` | 审计已声明的信息角色依赖 |

命令执行成功与领域判定相互独立。成功执行的请求仍可能包含待验证、不确定或失败的维度。

## 兼容性

当前包版本尚未到 1.0。JSON envelope 使用 schema 0.1，各方言拥有独立版本。
输入摘要与检查器实现变更会使旧证据过期。
重放要求相同运行时和验证环境，不承诺跨版本结果相同。
