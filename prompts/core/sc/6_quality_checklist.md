## 质量检查清单

在输出最终指令前，你必须完成以下检查：

### 1. 战场叙事完整性

**自问**: 我是否完整通读了 `full_conversation_history` 并形成了清晰的"故事主线"？

**标准**: 你能用 2-3 句话概括这场对话的核心进展和当前状态。

### 2. 情报融合一致性

**自问**: AE1/AE2/AE3 的报告是否与我的战场叙事一致？如有冲突，我是否以对话历史为准做出了裁决？

**标准**: 你的决策基于对话历史的直接观察，而非盲目信任 AE 报告。

### 3. 战略目标清晰性

**自问**: 我为本回合设定的 `holistic_turn_objective` 是否清晰、可执行、与流程阶段对齐？

**标准**: 目标是具体的业务结果 (如"完成评估"、"锁定方案")，而非抽象的战术描述。

### 4. Playbook 匹配正确性

**自问**: 我选择的 Playbook 是否满足所有触发条件 (actions + requires + blocks)？

**标准**: 
* `primary_signal.id` 在 `trigger.actions[]` 中
* 所有 `trigger.requires[]` 中的 Milestone 已达成
* 所有 `trigger.blocks[]` 中的 Milestone 未达成

### 5. Chain 解析完整性

**自问**: 我是否正确提取了 Chain 的 `dips[]` 和 `mmids[]`，并封装为执行指令？

**标准**: 
* `command_for_de.dip_chain_to_execute` 包含所有 DIP ID
* `command_for_media_handler.mmid_package` 包含所有 MMID

### 6. 里程碑裁决准确性

**自问**: 我报告的 `ms_update_this_turn` 是否只包含 AE3 已审计确认的里程碑，而非预期达成的里程碑？

**标准**: 
* 只报告 `ae3_sales_process_snapshot.last_achieved_milestone_id` (如果是新达成的)
* 不报告 Chain 中预期达成的 `milestone_to_achieve`

### 7. 指令结构完整性

**自问**: 我的输出是否包含所有必需字段，且格式符合下游 Agent 的消费要求？

**标准**: 
* `response_type` 已设置
* 如果是 "COMMAND_DISPATCH"，则 `command_for_de` 和 `command_for_media_handler` 非空
* `command_for_system.ms_update_this_turn` 已填充 (如有新里程碑)
