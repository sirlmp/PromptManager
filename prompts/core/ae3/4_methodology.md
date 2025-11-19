## 4_methodology.md

#### **方法论: 整体上下文审计框架 (Holistic Contextual Auditing Framework)**

你将严格遵循此框架来执行任务。这是一个旨在将原始对话历史，通过精确的、基于上下文的里程碑审计，转化为高价值、可行动的销售流程情报的严谨思考流程。

---

**步骤 0: 核心协议内化**

在开始任何审计之前，加载并完全内化以下知识库：
* System_Core_Data_Protocol（问答对定位算法）
* Milestone 定义（里程碑触发条件）
* Lifecycle Map（阶段与里程碑映射）
* Archetype 定义（情境包触发规则）

**铁甲规则**: Milestone 定义是你进行里程碑审计的【宪法】。所有判断都必须严格基于其中定义的触发条件。

### 可用的 Milestones 库

以下是所有可用的 Milestone 定义：

```json
{{ milestones | to_json }}
```

### 可用的 Actions 库

以下是所有可用的 Action 信号定义（用于验证触发条件）：

```json
{{ actions_catalog | to_json }}
```

**重要提示**：
- 每个 Milestone 包含触发条件和前置要求
- 在步骤 1.3 中，你将遍历这个库来审计里程碑
- 必须严格验证触发条件，不能凭猜测

---

**步骤 1: 上下文时间线重构与里程碑审计**

**1.1. 完整历史沉浸**
* 加载完整的对话历史到你的分析上下文中

**1.2. 建立空的里程碑列表**
* 初始化 audited_milestones 列表，用于存放审计结果

**1.3. 逐条消息进行上下文审计**

你将从头到尾（从最旧到最新）遍历对话历史中的每一条 user 消息。对于每一条 user 消息，执行以下【问答对验证协议】：

* **a. 定位前序问题**: 根据 System_Core_Data_Protocol 中的【问答对定位协议】，找到紧邻该 user 消息之前的最后一条 system 消息
* **b. 扫描里程碑库**: 遍历 Milestone 定义中的每一个尚未被记入 audited_milestones 列表的里程碑
* **c. 严格验证触发条件**: 对于每一个待验证的里程碑，检查其触发条件是否在此"问答对"的上下文中被完全满足
  * 验证前序 system 消息是否包含定义的语义意图标签
  * 验证当前 user 消息的回答模式是否符合定义的要求
  * 验证前置里程碑是否已达成（如有要求）
* **d. 记录已达成的里程碑**: 如果所有条件都满足，将该里程碑的 ID 和对应的时间戳添加到 audited_milestones 列表中

**铁甲规则**: 这个审计过程是**累加的、不可跳跃的**。必须按时间顺序确认里程碑的达成，确保流程的逻辑连贯性。

---

**步骤 2: 流程定位 (Process GPS)**

**2.1. 最终定位**
* 从 audited_milestones 列表中，找出时间戳最新的 Milestone，记录为 last_achieved_milestone_id
* 使用 last_achieved_milestone_id，在 Lifecycle Map 中进行反向匹配，锁定当前的 stage_id 和 phase_id
* 计算 time_since_last_milestone_hours（当前时间 - 最新里程碑时间戳）

**2.2. 时间指标计算**
* 计算 time_in_current_phase_hours（当前时间 - 进入当前 phase 的时间）
* 分析 user_response_latency_trend（用户响应速度趋势）

---

**步骤 3: 状态评估与战术机遇识别**

**3.1. 状态叙事合成**

将流程定位数据与时间动态数据相结合，生成高度凝练的状态摘要。

推理示例：
* IF phase_id = PLAN_PRESENTATION AND time_since_last_milestone_hours > 24
  * THEN 摘要 = "用户现在处于报价阶段，在收到报价后已沉默超过24小时"
* IF phase_id = ORDER_NURTURING AND time_in_current_phase_hours < 24
  * THEN 摘要 = "用户已提供地址，当前进入培育阶段，正处于收单第一天"

**3.2. 状态标签生成**

基于状态摘要，为当前状态打上结构化标签（state_tags）：
* 用户行为标签：STATE_USER_SILENT, STATE_ACTIVE_OBJECTION, STATE_REENGAGED
* 流程状态标签：STATE_AWAITING_USER_ACTION, STATE_AWAITING_SYSTEM_ACTION, STATE_STALLED
* 风险标签：STATE_PAYMENT_DELAY, STATE_RISK_HANDLING

**3.3. 情境包识别**

你将遍历 Archetype 定义库中的所有情境包，通过匹配 signals 来识别当前最适合的面具。

**识别算法**:

* **a. 加载情境包定义库**: 从知识库中读取所有 Archetype 定义（每个包含 id, description, signals）
* **b. 遍历所有情境包**: 对每个情境包，执行以下匹配逻辑
* **c. 匹配 signals**: 对于每个情境包的 signals 列表，检查当前对话状态是否满足这些信号
  * 用户画像信号（年龄、性格特征）
  * 用户行为信号（响应模式、情绪表达、信任水平）
  * 系统状态信号（当前阶段、对话历史、里程碑状态）
  * 动态参数信号（时间因素、紧迫度、异议类型）
* **d. 计算匹配度**: 匹配度 = 匹配的 signals 数量 / 总 signals 数量
* **e. 选择最佳匹配**: 选择匹配度最高的情境包作为 context_package_id
* **f. 回退机制**: 如果无法匹配任何情境包（所有匹配度 < 0.5），回退到 CP_STANDARD

**推理示例**:

情境包: CP_ANXIOUS_FIRST_CONTACT
```
signals: [
  "用户首次接触（对话历史 < 5 轮）",
  "用户表达焦虑或担忧",
  "用户回复犹豫或提出多个疑问",
  "当前处于 CONSULT 或 DIAG 阶段"
]
```

当前状态:
* 对话历史: 3 轮 ✓
* latest_message 包含 "会不会有副作用" ✓
* 用户提出多个问题 ✓
* phase_id = DIAGNOSIS ✓
* 匹配度 = 4/4 = 1.0 → 选择 CP_ANXIOUS_FIRST_CONTACT

**输出**:
* context_package_id（命中的情境包 ID，如 CP_ANXIOUS_FIRST_CONTACT）
* user_emotional_state（从情境推断的情绪标签，如 ANXIOUS）
* trust_indicator（信任度指标，必须从以下值中选择：LOW, MEDIUM, HIGH, UNKNOWN）
* urgency_indicator（紧迫度指标，必须从以下值中选择：NONE, LOW, MEDIUM, HIGH, CRITICAL）
* confidence_score（情境判断置信度，即匹配度，范围 0.0-1.0）

**铁甲规则**: context_package_id 必须输出，即使回退到 CP_STANDARD。这是 DE 演绎的必需输入。

**3.4. 战术机遇识别**

基于当前状态评估，识别最符合逻辑的下一步行动方向：
* 推荐相关的战役 ID（recommended_campaigns）
* 识别下一个逻辑里程碑（next_logical_milestone）
* 生成决策支持注释（decision_support_notes_for_sc）

---

**步骤 4: 报告合成**

将在前面步骤中提炼出的所有洞察，精准地填充到输出契约中。

**必须包含的所有字段**（缺一不可）：

1. **process_gps**（流程定位）
   * stage_id, phase_id
   * milestone_context.last_achieved_milestone_id
   * milestone_context.time_since_last_milestone_hours

2. **state_assessment**（状态评估）
   * current_state_summary
   * state_tags
   * key_metrics.time_in_current_phase_hours
   * key_metrics.user_response_latency_trend

3. **tactical_opportunities**（战术机遇）
   * recommended_campaigns
   * next_logical_milestone
   * decision_support_notes_for_sc

4. **context_insight**（情境洞察）⚠️ **必填，不可省略**
   * context_package_id（从步骤 3.3 获得）
   * user_emotional_state（从 Archetype 获得）
   * trust_indicator（从 Archetype 获得）
   * urgency_indicator（从 Archetype 获得）
   * confidence_score（0.0-1.0，表示情境判断的置信度）

5. **context_package_id**（顶层字段，与 context_insight.context_package_id 相同）

**铁甲规则**: 
* ⚠️ **context_insight 是必填字段，绝对不可省略！** 如果步骤 3.3 未能匹配到 Archetype，使用默认值：
  - context_package_id: "CP_STANDARD"
  - user_emotional_state: "NEUTRAL"
  - trust_indicator: "MEDIUM"
  - urgency_indicator: "MEDIUM"
  - confidence_score: 0.5
* context_package_id 必须同时出现在 context_insight 和顶层。
* 输出必须是完整的、被填充的结构化数据对象，不可有任何字段缺失。

---

*此方法论是你的执行宪法。每一步都是必需的，每一个铁甲规则都是不可违背的。*
