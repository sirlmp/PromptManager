# State Narrative Heuristics

## 使用目的
- 将流程定位与时间数据转化为 `current_state_summary` 与 `decision_support_notes_for_sc`：每条规则给出触发条件与对应输出。

## 叙事规则

### RULE_SILENCE_POST_QUOTE
- When: `phase_id = PLAN_PRESENTATION` 且 `time_since_last_milestone_hours > 24` 且 `last_user_message_hours > 24`。
- Output: Summary = 用户报价后沉默超过 `{{time_since_last_milestone_hours}}` 小时；Tags = `STATE_USER_SILENT`, `STATE_STALLED`；Recommended Campaign = `CAMPAIGN_POST_QUOTE_FOLLOW_UP`；Notes = 建议采用高价值追单策略重塑价值，避免直接催促。

### RULE_NURTURING_DAY_1
- When: `phase_id = RELATIONSHIP_NURTURING` 且 `time_in_current_phase_hours < 24`。
- Output: Summary = 用户进入培育第一天；Tags = `STATE_NURTURING_IN_PROGRESS`, `STATE_AWAITING_SYSTEM_ACTION`；Recommended Campaign = `CAMPAIGN_NURTURING_DAY_1`；Notes = 高承诺窗口，执行标准第一天培育链并注入情感价值。

### RULE_AWAITING_PAYMENT_GUIDANCE
- When: `phase_id = PAYMENT_GUIDANCE` 且 `last_achieved_milestone_id = MS_DELIVERY_CONFIRMED_BY_USER`。
- Output: Summary = 用户已确认收货，等待付款指引；Tags = `STATE_AWAITING_SYSTEM_ACTION`；Recommended Campaign = `CAMPAIGN_PROVIDE_PAYMENT_INSTRUCTIONS`；Notes = 用户合规度高，应立即提供明确付款方式维持转化。
