# 参与 PhysHorizon

[English](CONTRIBUTING.md) | **简体中文**

感谢你参与建设共享、可检查的物理理论库。一个定义、一条定理、一个模型构造器、
一项视域联络、一个求解器适配器、一份反例或一篇教程，都是有用的贡献，
无需先形式化整本教材。公开文档支持英文和简体中文，请同步维护成对页面。
欢迎使用任一语言讨论和贡献；代码使用稳定的英文标识符，并清楚说明物理含义。

## 建立开发环境

```sh
python -m venv .venv
# Activate the environment, then:
python -m pip install -e '.[dev,docs]'
physhorizon doctor
physhorizon setup-lean
```

阅读[贡献方向](site_docs/contributing/contribution-map.zh.md)和
[开发指南](site_docs/contributing/development.zh.md)。
[社区包示例](examples/community_package/README.md)展示完整的外部扩展，
包括实际验证和重放，无需编辑内置目录。

编程助手的工作流见受版本管理的
[开发 Skill](skills/physhorizon-development/SKILL.md) 和
[使用指南](site_docs/contributing/agent-development.zh.md)。扩展接口前，建议先运行
[粒子系统示例](site_docs/tutorials/micro-macro.zh.md)，再读
[代码设计与含义](site_docs/tutorials/reading-the-code.zh.md)。
Skill 是贡献工具，不会给库加入 Agent。

## 提交一个小而完整的贡献

1. 明确物理对象、模型范围、定律和目标观测量。
2. 分别保存题设、观测、假设、未知量、候选和推导结果，不用方便的数值填补未知量。
3. 给出精确定义与完整量化命题；建模前提保留在定理类型中，物理值使用精确字符串或分数。
4. 显式注册资源和构造器。资源描述或插件能力声明不是证明，候选路径不是已检查的联络。
5. 提供可运行示例和有意义的拒绝用例，例如缺失假设、不兼容单位或适用域、错误输出、过期证据。
6. 执行相关测试和实际 Lean 检查，更新接口规格与架构进度，并写明尚未完成的范围。

## 发起 Pull Request 前

```sh
python -m unittest discover -s tests -v
python tools/check_design.py
python tools/check_release.py
mkdocs build --strict
```

修改形式化语义时，还需执行必需后端的完整测试和 `python tools/check_lean.py`。
运行时或形式化源码变化后的绑定实验报告刷新流程见开发指南。

保持变更集中，解释物理与数学含义，并报告实际执行过的检查。
不能把哈希、测试、求解器执行成功或未验证假设称为证明。
复用已有工作时保留相应许可证。不要上传教材扫描件或私人数据。

## 评审与协作

评审会检查数学正确性、物理解释、接口兼容性、证据绑定和表达清晰度。
新的通用抽象应有可运行示例支撑；重大不兼容变更先提出简短设计方案。
维护者自己的贡献遵循同样规则。

提交贡献即表示同意将原创贡献以 Apache-2.0 发布，署名和贡献历史会保留。
另见 [GOVERNANCE.md](GOVERNANCE.md)、[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
和 [CITATION.cff](CITATION.cff)。
