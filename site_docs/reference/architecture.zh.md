# 架构

PhysHorizon 是带有显式计算适配器的形式化库。
系统分别处理三个问题：模型表达了什么，推导是否经过检查，以及是否满足调用方的验收标准。

## 数据流

```text
Source information
  -> Scenario + explicit modeling context
  -> Horizon + physical model
  -> mathematical claims and computation specifications
  -> registered adapters and checkers
  -> bound evidence, guarantees, and optional acceptance decisions
```

对应流程是：来源信息 → 场景与显式建模上下文 → 视域与物理模型 → 数学命题与计算规格
→ 已注册的适配器和检查器 → 绑定的证据、保证及可选验收判定。

公开 Python 运行时使用不可变工件和内容锁定的引用。
Bundle 是带有显式评估请求的依赖图。同一场景的不同模型可以联络，无需被强制排列为
一棵唯一的还原树。

## 主要组件

| 组件 | 职责 |
| --- | --- |
| Artifact / Bundle | 精确内容、引用、版本、依赖图 |
| 理论包 | 定义、定律、完整定理类型、支持的构造器 |
| 视域联络 | 模型解释、观测量对齐、适用域、误差契约 |
| Registry | 显式注册适配器与检查器 |
| Lean 后端 | 预期类型、内核与传递公理检查 |
| 资源索引 | 发现元数据与显式请求构造 |
| 来源角色账本 | 声明来源、假设、未知、候选、结果角色 |
| Assessment / replay | 独立结果与实际确定性重执行 |

索引不证明适用性，账本不认证证据，数值求解器不选择待验证的定理。

## 可扩展性

独立包可以注册描述符、构造器、适配器和检查器。
新物理应引入适合的语义结构，而非给无关的标量语言改名。
当前张量和流形支持限于仿射子集；求解器认证也不是通用 FEM/CFD/DFT 接口。

系统不包含 Agent、自动选律循环或将自然语言事实直接变成真理的捷径。
未来调用者可以使用普通的确定性接口。
