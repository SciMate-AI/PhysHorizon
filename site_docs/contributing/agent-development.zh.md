# 借助编程助手参与开发

仓库提供可分发的
[physhorizon-development Skill](https://github.com/SciMate-AI/PhysHorizon/tree/main/skills/physhorizon-development)，
帮助外部编程助手贡献定义、定理、视域联络、适配器和文档。
PhysHorizon 仍然是确定性的形式化库；这个 Skill 不会给系统加入 Agent 运行时。

## 使用 Skill

让编程助手阅读仓库中的 `skills/physhorizon-development/SKILL.md` 并遵循其中流程。
支持 Agent Skills 的助手可以按自身安装方式安装整个目录。
如果使用本地 Codex Skill 目录，可在仓库中执行：

```sh
mkdir -p ~/.codex/skills
cp -R skills/physhorizon-development ~/.codex/skills/
```

然后在面向目标仓库的会话里调用 `$physhorizon-development`。
入口说明、工作流参考和可选的 Codex 界面元数据一起受版本管理。
其它助手可以直接阅读相同 Markdown 指令，无需使用这些界面元数据。

## 提出一个可以评审的任务

```text
Use $physhorizon-development in this checkout. Add an independent theorem
package for a stated physical observation. Reuse the community package
pattern; keep unknown inputs and modeling assumptions distinct. Supply
the complete proposition, actual proof/replay, and a rejected candidate
with a necessary premise missing. Update the interface and progress docs.
```

上例要求独立理论包、完整命题、真实证明与重放，以及删除必要前提后的拒绝结果。
一个清楚的任务应说明物理问题、模型范围、目标观测和允许修改的部分；
助手应先检查实际接口，再决定如何实现。安装 Skill 本身不授权发布软件包或修改凭证。

## Skill 会强调哪些约束

- 来源事实、建模假设、未知定律、候选与已推导答案具有不同角色。
- 找到定理后，仍要满足其真实前提；求解器结果仍需准确命题和证据。
- 验收容差由调用者给出。预算失败不应抹去已经成立的联络定理。
- 证明输入或检查器变化后，旧绑定失效，必须实际重新执行才能更新。
- 公开样例和译文共同检查，代码要解释到物理含义。

先读[代码设计与含义](../tutorials/reading-the-code.md)，
再按[开发与评审](development.md)中的命令验证。
[九页中文项目说明](../assets/PhysHorizon-zh.pdf)介绍了理念、具体算例、证据和开源协作方式。
