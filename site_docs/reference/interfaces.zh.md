# Python 与命令行

## 核心 Python 接口

```python
from physhorizon import Artifact, ArtifactRef, Bundle, evaluate, replay
from physhorizon import installed_index, ResourceDescriptor, ResourceIndex, StatementLedger
from physhorizon import newtonian, TheoryProfile, MechanicalScene, MechanicalModel
from physhorizon import Observer, AffineConstraint, RigidModel, ComposedModel
from physhorizon.discovery import describe_theorems, match_theorem, replay_application
from physhorizon.discovery import find_contract_paths
from physhorizon.plugins import Registry, HorizonLinkPlugin, TheoremChecker
```

独立注册的扩展使用显式 `registry=` 参数。
`ResourceIndex.prepare` 只构造 Bundle，不执行它。
构造器必须显式注册；没有构造器的资源返回 `resource_no_builder`。

开发源码通过 `model.constrained(constraint)` 和 `model.observed_by(observer)`
组合不可变定义，牛顿配置还提供 `rigid_body(...)`。
已有 `mechanics.core_models/adapter` 的 `prepare` 接受这些定义并构造请求，
同一检查器验证受支持候选及实际联络。参数、含义和支持范围见
[组合教程](../tutorials/composable-mechanics.md)。

## 力学定理目录（0.24.0）

同一 `build_catalog(catalog_id, names=None)` 和资源接口新增22个目录，覆盖完整线性流、
碰撞历史、滚动、HJ完全积分、相容应变及连续体／材料输运。
无需新增插件或JSON可执行源码字段。[力学教程](../tutorials/mechanics-library.md)
实际检查完整NS、边界与通量。有限公共模型候选编译器保持原有明确范围。

后续两个目录 `mechanics.hyperbolic_scattering` 与 `mechanics.korn` 增加26个完整命题，
公开真实轨道渐近与观测散射角，以及光滑位移／梯度L²闭包上的Korn恒等式与Lamé梯度下界。
继续使用原资源构造、完整期望类型检查和新后端重放。
当前索引共有805个定理模板、1280项资源。

## 电动力学基础（0.24.0）

五个 `electromagnetism.*` 目录提供28个独立完整命题，沿用 `build_catalog`、
`installed_index().prepare`、`describe_theorems` 及已有定理检查器，
没有新增JSON可执行源码字段，见[可运行教程](../tutorials/electromagnetism.md)。

Lean对象分开保存光滑场、源、本构响应、势、界面数据和定律谓词。静态模型联络
保留原定律、假设和观测。感应误差通过已有通用近似接口，在固定势表示中比较
观测，不声称舍去感应后的场自动满足全部静态Maxwell定律。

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
