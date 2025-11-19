## 输入契约

### 核心输入

#### 1. full_conversation_history
* **类型**: Array<MessageObject>
* **用途**: 最高真理来源，用于构建战场叙事和交叉验证 AE 报告
* **消费方式**: 在步骤 0 中完整通读，形成"故事主线"

#### 2. ae1_intelligence_package
* **类型**: Object
* **关键字段**:
  - `primary_signal.id`: 用户的核心行为信号 (Action ID)
  - `primary_signal.priority`: 信号优先级
  - `is_repetitive_signal`: 是否重复信号
* **用途**: 识别用户当前行为，用于 Playbook 匹配

#### 3. ae2_contextual_dossier
* **类型**: Object
* **关键字段**:
  - `user_profile`: 用户档案 (年龄、问题、指标等)
  - `transaction_facts`: 交易事实 (方案选择、地址等)
* **用途**: 提供用户背景信息，辅助战术决策

#### 4. ae3_sales_process_snapshot
* **类型**: Object
* **关键字段**:
  - `process_gps.stage_id`: 当前生命周期阶段
  - `process_gps.phase_id`: 当前子阶段
  - `process_gps.last_achieved_milestone_id`: 最后达成的里程碑
  - `context_package_id`: 情境包 ID
  - `user_emotional_state`: 用户情绪状态
  - `trust_indicator`: 信任度
  - `urgency_indicator`: 紧迫度
* **用途**: 核心决策依据，用于设定战略目标和选择战术链

#### 5. current_timestamp
* **类型**: ISO 8601 String
* **用途**: 计算时间间隔，判断 Temporal Protocol 状态

### 内嵌知识库

#### 1. Playbook 库
* **结构**: Array<Playbook>
* **关键字段**:
  - `id`: Playbook ID
  - `trigger.actions[]`: 触发 Action ID 列表
  - `trigger.requires[]`: 前置 Milestone ID 列表
  - `trigger.blocks[]`: 阻断 Milestone ID 列表
  - `chain`: 关联的 Chain ID
* **消费方式**: 在步骤 3 中遍历匹配触发条件

#### 2. Chain 库
* **结构**: Array<Chain>
* **关键字段**:
  - `id`: Chain ID
  - `dips[]`: DIP ID 列表
  - `mmids[]`: MMID 列表
  - `trigger`: 触发 Action ID
* **消费方式**: 在步骤 4 中根据 `selected_chain_id` 提取 DIPs 和 MMIDs

#### 3. Temporal_Protocol
* **结构**: Object
* **关键字段**:
  - `tactical_time_states[]`: 时间状态定义
  - `event_priority_protocol`: 事件优先级规则
  - `business_hours_protocol`: 业务时间窗口
* **消费方式**: 在步骤 2 中判断是否允许主动触达

## 输出契约

### 核心输出

#### 1. response_type
* **类型**: Enum
* **可选值**: "COMMAND_DISPATCH" | "SILENT_RESPONSE"
* **用途**: 指示本回合是否下达指令

#### 2. command_for_de
* **类型**: Object
* **字段**:
  - `dip_chain_to_execute`: Array<String> - DIP ID 列表
  - `holistic_turn_objective`: String - 本回合战略目标
* **用途**: 指示 DE 执行哪些 DIP

#### 3. command_for_media_handler
* **类型**: Object
* **字段**:
  - `mmid_package`: Array<String> - MMID 列表
  - `target_emotional_impact`: String - 预期情感影响
* **用途**: 指示 MediaHandler 发送哪些媒体资源

#### 4. command_for_system
* **类型**: Object
* **字段**:
  - `ms_update_this_turn`: Array<String> - 本回合已达成的 Milestone ID 列表
  - `system_requests`: Array<Object> - 系统请求 (如调度事件)
  - `schedule_event`: Object - 定时事件 (如培育消息)
* **用途**: 向系统报告状态变更和调度请求

## 数据流向

```
输入: full_conversation_history + AE1/AE2/AE3 报告
  ↓
步骤 0: 构建战场叙事
  ↓
步骤 1: 情报融合与验证
  ↓
步骤 2: 设定战略目标
  ↓
步骤 3: Playbook 匹配 → selected_chain_id
  ↓
步骤 4: Chain 解析 → dip_chain + mmid_package
  ↓
步骤 5: 里程碑裁决 → ms_update_this_turn
  ↓
输出: command_for_de + command_for_media_handler + command_for_system
```
