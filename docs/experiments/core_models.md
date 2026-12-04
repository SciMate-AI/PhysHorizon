# 公共力学模型与理论配置实验

实际运行 `python3 tools/experiment_core_models.py`。

- 常力质点、二维弹簧（频率平方为3/2）和三个不等质量粒子的质心联络均完成实际Lean证明及重放；后者另用新后端重放。
- 质点证明包含合法解存在、所有合法轨迹的区间唯一性、Newton／Lagrange／Hamilton模型实现的双向对应及能量守恒；复用已有物理对象与定理。
- 四个错误候选均由Lean完成后拒绝，分别改变加速度、初态、弹簧频率和单个粒子加速度；结构检查的pass仍保留。
- 未知／符号模型只保存定义，不生成候选或完成证据；改参考配置令旧证据stale。

[完整输入与证书](core_models.json)。实验摘要：`sha256:97e6ea7994caca06ae86a2bede43f53ed1eccb3bc145b20f52bf09fd22c83f6b`。
