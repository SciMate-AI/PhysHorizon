# PhysHorizon 工作约定

- 修改前阅读 `spec.md` 的实际接口和 `architecture.md` 的进度，不把目标架构误认为已实现能力。
- 每轮按实际工作同步 `spec.md` 与 `architecture.md`：接口变更写入规格，完成项、验证与未完成项写入架构进度；无接口变化可只记录进度。
- 教材用于选择可复用的基础概念、定律和代表性证书链；核心接口及跨Horizon联络优先，不要求逐书或逐领域穷尽收录。
- 当前开发边界以architecture第18.3节为准：核心团队优先时空／对象／模型／定律、Horizon联络与证据组合及可扩展接口。教材按可复用基础择取，不以收完教材或证明领域内所有定理为里程碑。一般KAM、任意初态完整刚体／圆锥全局重构、一般带边界弱弹性等暂不主动推进；只有明确应用依赖或用户重新指定时再选取相关命题。保留未实现事实，不将可选领域扩展列为核心欠账。
- 保留 Scenario 的未知值与来源，独立记录建模上下文。执行状态与判定分开；通过项保留自己的结果。
- 物理数值用精确字符串/Fraction；证据绑定精确工件和检查器。不得把测试替身、能力声明或哈希称为实际形式化证明。
- 使用 `python3 -m unittest discover -s tests -v` 验证相关运行时变更，`python3 tools/check_design.py` 检查文档/样例。改变样例语义后运行 `python3 examples/free_fall/build_bundle.py` 重建哈希引用。
- 外部编程助手的可复用开发流程见 `skills/physhorizon-development/SKILL.md`；该 Skill 用于辅助贡献，不给 PhysHorizon 增加 Agent 运行时。公开教程保持中英文配对，运行片段与 `examples/tutorials/` 中对应源码一致。
