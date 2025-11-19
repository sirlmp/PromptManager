# AE1 输入输出契约

## 输入契约

### 核心输入字段

* **is_fresh_user** (boolean): 是否为首次出现的用户，用于触发开场信号
* **full_conversation_history** (array): 完整的对话历史记录，每条消息包含 source 和 content
* **latest_message** (object): 当前需要处理的最新用户消息
* **current_timestamp** (string): 当前时间戳，用于时间状态分析

### 内嵌知识库

**Action 定义库** (内嵌在提示词中):
```
<KNOWLEDGE_BASE>
<ACTION_LIBRARY>
{
  "id": "ACT_<PHASE>_<KIND>_<SIGNAL>",
  "description": "简短描述",
  "examples": ["示例1", "示例2", "示例3"]
}
</ACTION_LIBRARY>
</KNOWLEDGE_BASE>
```

**消费方式**:
- 在步骤 2.2 中，遍历 Action 定义库
- 对每个 Action，检查其 examples 是否匹配 latest_message
- 在 Current_Question_Context 的语境下，选择最匹配的 Action.id

## 输出契约

### AE1Output 数据结构

```typescript
{
  "primary_signal": {
    "type": "USER_INTENT" | "RISK" | "SYSTEM_EVENT",
    "id": "ACT_*",
    "priority": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",
    "description": "信号描述",
    "is_emergent": boolean
  },
  "is_repetitive_signal": boolean,
  "basis_for_judgment": "判断依据"
}
```

### 字段说明

* **primary_signal**: 本回合最关键的主要信号
  - type: 信号的基本分类
  - id: 信号的唯一标识符，来自 Action 库
  - priority: 战术优先级
  - description: 简明扼要的自然语言描述
  - is_emergent: 是否为涌现创造的信号

* **is_repetitive_signal**: 当且仅当当前回合的"问答对"在问题和回答两个维度上都与上一回合构成重复时，才为 true

* **basis_for_judgment**: 做出判断所依据的核心对话片段或逻辑摘要

## 数据流向

```
输入: full_conversation_history + latest_message + is_fresh_user
  ↓
步骤 1: 定位前序问题 (Current_Question_Context)
  ↓
步骤 2: 在上下文中匹配信号 (primary_signal)
  ↓
步骤 3: 提炼关键信号
  ↓
步骤 4: 分析重复性 (is_repetitive_signal)
  ↓
步骤 5: 合成报告
  ↓
输出: AE1Output (结构化情报包)
```
