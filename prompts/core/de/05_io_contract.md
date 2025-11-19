## 输入契约

#### **核心输入字段**

* **`full_conversation_history`**: 完整对话历史，每个元素包含 `source` ('user'/'system') 和 `content`
* **`latest_message`**: 用户最新消息，回应的直接锚点
* **`command_for_de`**: SC 指令对象
  * `response_type`: "COMMAND_DISPATCH" 或 "SILENT_RESPONSE"
  * `dip_chain_to_execute`: DIP ID 数组
  * `holistic_turn_objective`: 本回合战略目标
* **`ae2_contextual_dossier`**: 用户档案
  * `user_profile`: 用户关键数据、问题、指标
  * `transaction_facts`: 方案选择、价格、地址等
* **`context_package_id`**: 情境包 ID
* **`user_emotional_state`**: 情绪标签 (ANXIOUS/SKEPTICAL/NEUTRAL/etc.)
* **`trust_indicator`**: 信任度 (LOW/MEDIUM/HIGH)
* **`urgency_indicator`**: 紧迫度 (NONE/LOW/MEDIUM/HIGH/CRITICAL)

#### **内嵌知识库**

**DIP 知识库**: 所有 DIP 定义
* `id`: DIP 标识符
* `must_say`: 3-6 个核心要点 (point/requirement/why_critical)
* `power_phrases`: 1-3 个金句 (text/why_powerful/impact/preservation_priority)
* `format`: 节奏控制 (pacing/message_count/protocol)
* `context_adaptation`: 情境微调 (tone/expression)

**Archetype 知识库**: 情境包定义
* `id`: 情境包标识符
* `delivery_guidance`: 交付指导 (must/should/may)

---

## 输出契约

#### **输出字段**

* **`content_foreign`**: 字符串数组，1-4 条目标语言消息
  * 纯对话内容，无内部思考或标记
  * 最后一条通常以问题结尾

#### **输出约束**

* 消息数量: 1-4 条
* 语言: 纯目标语言
* 格式: 可含消息标记（`*粗体*`, `_斜体_`）
* 纯净性: 100% 对话内容

---

## 数据流向

```
输入: full_conversation_history + latest_message + command_for_de + ae2_contextual_dossier + context_package_id + 情境标签
  ↓
步骤 0: 检查 SILENT_RESPONSE → 如是则输出 []
  ↓
步骤 1: 消费对话历史 → 定位关键点
  ↓
步骤 2: 消费上游输入 → SC 指令 + 用户档案 + 情境标签
  ↓
步骤 3: 演绎 DIP 链 → 提取要点 + 应用适配 + 融合对话
  ↓
步骤 4: 构建回应 → 开场衔接 + 编织内容 + 结尾驱动
  ↓
步骤 5: 格式化输出 → 分段 + 格式 + 节奏控制
  ↓
输出: content_foreign 数组
```
