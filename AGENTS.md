# PhysHorizon 工作约定

- 修改前阅读 `spec.md` 的实际接口和 `architecture.md` 的进度，不把目标架构误认为已实现能力。
- 每轮按实际工作同步 `spec.md` 与 `architecture.md`：接口变更写入规格，完成项、验证与未完成项写入架构进度；无接口变化可只记录进度。
- 教材级物理理论的系统形式化已列入后续计划，在接口成熟后启动；当前优先完成核心接口及样例证书链。
- 保留 Scenario 的未知值与来源，独立记录建模上下文。执行状态与判定分开；通过项保留自己的结果。
- 物理数值用精确字符串/Fraction；证据绑定精确工件和检查器。不得把测试替身、能力声明或哈希称为实际形式化证明。
- 使用 `python3 -m unittest discover -s tests -v` 验证相关运行时变更，`python3 tools/check_design.py` 检查文档/样例。改变样例语义后运行 `python3 examples/free_fall/build_bundle.py` 重建哈希引用。
- 外部编程助手的可复用开发流程见 `skills/physhorizon-development/SKILL.md`；该 Skill 用于辅助贡献，不给 PhysHorizon 增加 Agent 运行时。公开教程保持中英文配对，运行片段与 `examples/tutorials/` 中对应源码一致。
