# 领域对象与主教材实际实验

由 `python3 tools/experiment_objects.py` 执行真实 Lean 内核检查及重放。

| 实验 | 执行状态 | 判定 | 重放 |
|---|---|---|---|
| universal_frames | completed | pass | pass |
| universal_bodies | completed | pass | pass |
| universal_analytical_nd | completed | pass | pass |
| universal_variational_quadratic | completed | pass | pass |
| same_entity_rigid_point_free | completed | pass | pass |
| accelerated_observer | completed | pass | pass |
| rotating_observer_and_body | completed | pass | pass |
| translated_and_boosted_observer | completed | pass | pass |
| rational_rotated_accelerated_forced | completed | pass | pass |
| balanced_external_forces_not_free | completed | pass | pass |
| internal_force_not_external | completed | pass | pass |
| unknown_inventory_partial_geometry_only | pending | None | pass |
| unknown_inventory_nonzero_candidate_acceleration | pending | None | pass |
| unequal_tetrahedron_exact_inertia | completed | pass | pass |
| single_material_point | completed | pass | pass |
| singleton_time_domain | completed | pass | pass |

16 项实验、24 项拒绝用例；来源版本变更后旧证据为 stale。未知相互作用的两例保留几何／构造证明通过和动力学 pending；候选加速度可非零，合外力仍为 Unknown。

拒绝用例包含错误旋转、实体／系统边界／质量／惯量／单位／投影，以及绕过 Python 的错误惯量和删除动力学、梯度或固定端点前提的候选证明。Lean 拒绝证明记为 completed/inconclusive。

梁昆淼与阿诺尔德为主，朗道检查补充；教材仅作可选参考；实验验收不要求 PDF 或出处台账。有限材料刚体、自转运动学、多维 Cartesian 自然系统与二次作用量驻值的范围见 [章节记录](../textbooks/objects-mechanics.md)。

[完整记录](objects.json)

实验摘要：`sha256:09f8a9fce49acb19109c0f2475e5cedd72a7d2b6cbca23702413f5ccc0bce3b5`
