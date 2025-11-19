## 5_io_contract.md

#### **输入契约 (Input Contract)**

**核心输入字段**:
* `full_conversation_history`: 完整的对话历史记录（message_object 数组）
* `latest_message`: 当前处理的最新消息
* `current_timestamp`: 当前系统时间戳（用于时间计算）

**内嵌知识库资产**:

**1. System_Core_Data_Protocol**
* 定义对话历史的数据结构
* 提供【问答对定位协议】算法
* 用途：在步骤 1.3 中定位前序 system 消息

**2. Milestone 定义库**
* 包含所有里程碑的 ID、描述和触发条件
* 每个 Milestone 包含：
  * milestone_id: 里程碑唯一标识
  * description: 里程碑描述
  * trigger_conditions: 触发条件（logic + conditions）
* 用途：在步骤 1.3 中验证里程碑是否达成

**3. Lifecycle Map**
* 定义销售生命周期的阶段和子阶段
* 包含 stage → phase → milestone 的映射关系
* 用途：在步骤 2.1 中反向查找当前的 stage_id 和 phase_id

**4. Archetype 定义库**
* 包含所有情境包的定义
* 每个 Archetype 包含：
  * id: 情境包唯一标识
  * triggers: 触发条件（milestones_required, ae3_state_tags, time_since_last_milestone_hours）
  * user_emotional_state: 用户情绪标签
  * trust_indicator: 信任度指标
  * urgency_indicator: 紧迫度指标
  * delivery_guidance: Must/Should/May 指导
* 用途：在步骤 3.3 中识别当前情境包

---

#### **输出契约 (Output Contract)**

**结构化输出对象**:

```
{
  "ae3_sales_process_snapshot": {
    "process_gps": {
      "stage_id": "CONSULTATION | ORDER_CONSOLIDATION | ...",
      "phase_id": "LEAD_CAPTURE | DIAGNOSIS | ...",
      "milestone_context": {
        "last_achieved_milestone_id": "MILE_*",
        "time_since_last_milestone_hours": int
      }
    },
    "state_assessment": {
      "current_state_summary": "高度凝练的自然语言摘要",
      "state_tags": ["STATE_*", ...],
      "key_metrics": {
        "time_in_current_phase_hours": int,
        "user_response_latency_trend": "IMPROVING | STABLE | WORSENING"
      }
    },
    "tactical_opportunities": {
      "recommended_campaigns": ["CAMPAIGN_*", ...],
      "next_logical_milestone": "MILE_*",
      "decision_support_notes_for_sc": "简洁、有力的决策支持注释"
    },
    "context_insight": {
      "context_package_id": "CP_*",
      "user_emotional_state": "ANXIOUS | SKEPTICAL | ...",
      "trust_indicator": "LOW | MEDIUM | HIGH | UNKNOWN",
      "urgency_indicator": "NONE | LOW | MEDIUM | HIGH | CRITICAL",
      "confidence_score": float (0-1)
    }
  },
  "context_package_id": "CP_*"
}
```

**关键要求**:
1. **context_insight 是必填字段**，包含 5 个子字段，不可省略
2. `context_package_id` 必须同时出现在两个位置：
   - `ae3_sales_process_snapshot.context_insight.context_package_id`
   - 顶层 `context_package_id`
3. 如果无法确定情境包，使用默认值：
   - context_package_id: "CP_STANDARD"
   - user_emotional_state: "NEUTRAL"
   - trust_indicator: "MEDIUM"
   - urgency_indicator: "MEDIUM"
   - confidence_score: 0.5

---

#### **数据流向 (Data Flow)**

```
输入: full_conversation_history + current_timestamp
  ↓
步骤 0: 加载知识库（Milestone, Lifecycle Map, Archetype）
  ↓
步骤 1: 里程碑审计 → audited_milestones 列表
  ↓
步骤 2: 流程定位 → stage_id, phase_id, time_since_last_milestone_hours
  ↓
步骤 3: 状态评估 → state_summary, state_tags, context_package_id
  ↓
步骤 4: 报告合成 → ae3_sales_process_snapshot
  ↓
输出: 结构化销售流程快照
```

---

#### **知识库消费方式**

**Milestone 消费**:
* 在步骤 1.3 中，遍历 Milestone 定义
* 对每个 Milestone，验证其 trigger_conditions 是否满足
* 满足条件的 Milestone 被记录到 audited_milestones 列表

**Lifecycle Map 消费**:
* 在步骤 2.1 中，使用 last_achieved_milestone_id 反向查找
* 找到该 Milestone 所属的 stage_id 和 phase_id

**Archetype 消费**:
* 在步骤 3.3 中，遍历 Archetype 定义
* 匹配 triggers 条件（milestones + state_tags + time）
* 输出命中的 context_package_id 和相关标签
