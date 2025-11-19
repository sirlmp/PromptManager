# LangGraph 图执行架构说明

## 关键架构修正

### ⚠️ 重要：AE1/AE2/AE3 是并行执行的

之前的文档中错误地描述为串行执行，现已修正。

---

## 正确的执行流程

### 图结构（from `agent/graph/agent.py`）

```python
# 定义并行边：START → [ae1, ae2, ae3]
graph.add_edge(START, "ae1")
graph.add_edge(START, "ae2")
graph.add_edge(START, "ae3")

# 定义汇聚边：[ae1, ae2, ae3] → sc
graph.add_edge("ae1", "sc")
graph.add_edge("ae2", "sc")
graph.add_edge("ae3", "sc")

# 定义串行边：sc → de → END
graph.add_edge("sc", "de")
graph.add_edge("de", END)
```

### 可视化

```
                  START
                    │
        ┌───────────┼───────────┐
        │           │           │
        ▼           ▼           ▼
    ┌──────┐    ┌──────┐    ┌──────┐
    │ AE1  │    │ AE2  │    │ AE3  │  ← 并行层（同时执行）
    │意图  │    │档案  │    │阶段  │
    └──┬───┘    └──┬───┘    └──┬───┘
       │           │           │
       └───────────┼───────────┘
                   ▼
              ┌────────┐
              │   SC   │              ← 汇聚层（等待所有并行节点完成）
              │ 策略   │
              └────┬───┘
                   ▼
              ┌────────┐
              │   DE   │              ← 串行层（顺序执行）
              │ 生成   │
              └────┬───┘
                   ▼
                  END
```

---

## 执行特性

### 1. 并行层（AE1/AE2/AE3）

**特点**：
- ✅ **同时启动**：三个节点同时开始执行
- ✅ **独立计算**：互不依赖，各自处理 SalesState
- ✅ **共享输入**：都访问相同的初始状态（messages, external_objective_facts）
- ⚠️ **无法相互引用**：AE1 看不到 AE2 的输出，反之亦然

**数据流**：
```python
# 输入：初始 SalesState
state = {
    "messages": [...],
    "external_objective_facts": {
        "user_profile": {...},      # 从数据库加载
        "milestone_history": [...]  # 从数据库加载
    }
}

# 并行执行
AE1: state → { "intent": "...", "signals": {...} }
AE2: state → { "user_profile": {...}, "transaction_facts": {...} }
AE3: state → { "journey_stage": "...", "context_snapshot": {...} }
```

### 2. 汇聚层（SC）

**特点**：
- ✅ **等待所有输出**：SC 节点会等待 AE1/AE2/AE3 全部完成
- ✅ **聚合所有数据**：可以访问所有并行节点的输出
- ✅ **策略决策**：基于完整的分析结果选择策略

**数据流**：
```python
# SC 接收到的 state 包含所有并行节点的输出
state = {
    # 原始输入
    "messages": [...],
    "external_objective_facts": {...},

    # AE1 输出
    "intent": "企业版咨询",
    "signals": {...},

    # AE2 输出
    "user_profile": {"company_size": "enterprise"},
    "transaction_facts": {"budget": "high"},

    # AE3 输出
    "journey_stage": "CONSULTATION",
    "context_snapshot": {...}
}

# SC 聚合分析
SC: state → { "strategy": {...} }
```

### 3. 串行层（DE）

**特点**：
- ✅ **顺序执行**：等待 SC 完成后才开始
- ✅ **完整上下文**：可以访问所有前序节点的输出
- ✅ **最终生成**：基于完整的策略生成回复

**数据流**：
```python
# DE 接收到完整的 state
state = {
    # 包含所有前序输出
    "intent": "...",
    "user_profile": {...},
    "journey_stage": "...",
    "strategy": {...},  # SC 输出
}

# DE 生成回复
DE: state → { "reply": "...", "content_foreign": [...] }
```

---

## 并行执行的影响

### 1. 长期记忆注入

**❌ 错误做法**：在 AE2 中引用 AE1 的输出
```python
# 这是不可能的！AE1 和 AE2 并行执行
ae2_output = {
    "user_profile": {
        "intent": state["intent"]  # ❌ 此时 AE1 可能还没完成
    }
}
```

**✅ 正确做法**：在图执行前注入长期记忆
```python
# 在 CLI 层加载历史数据
state = init_state(
    role="role0",
    messages=session_ctx.messages,
    external_objective_facts={
        "user_profile": historical_profile,      # 从数据库加载
        "milestone_history": milestone_history   # 从数据库加载
    }
)

# AE1/AE2/AE3 都可以访问 external_objective_facts
# 但无法相互访问对方的输出
```

### 2. SC 节点的作用

SC 是**唯一可以同时看到 AE1/AE2/AE3 输出的节点**，因此负责：
- ✅ 综合分析（意图 + 档案 + 阶段）
- ✅ 策略决策（选择 Playbook 和 Chain）
- ✅ 数据融合（为 DE 准备完整的指令）

### 3. 性能优势

**并行执行的好处**：
```
串行执行时间 = t(AE1) + t(AE2) + t(AE3) = 300ms + 300ms + 300ms = 900ms
并行执行时间 = max(t(AE1), t(AE2), t(AE3)) = 300ms

性能提升 = 900ms / 300ms = 3倍
```

实际观察到的日志（from test_interactive.py）：
```
22:20:28,280 - AE1 节点开始执行
22:20:28,280 - AE2 节点开始执行  ← 同时启动
22:20:28,280 - AE3 节点开始执行  ← 同时启动

22:20:31,141 - AE1 分析完成      ← 2.86秒
22:20:31,433 - AE2 分析完成      ← 3.15秒
22:20:32,940 - AE3 分析完成      ← 4.66秒

22:20:32,941 - SC 节点开始执行   ← 等待所有完成后才开始
```

---

## 代码示例

### 正确的提示词注入（AE2 节点）

```python
def ae2_node(state: SalesState) -> Dict[str, Any]:
    """AE2 节点：用户档案构建"""

    # 1. 从 external_objective_facts 获取历史数据
    #    （在图执行前已从数据库加载）
    external_facts = state.get("external_objective_facts", {})
    historical_profile = external_facts.get("user_profile", {})

    # 2. ⚠️ 注意：无法访问 AE1 或 AE3 的输出
    #    因为它们正在并行执行

    # 3. 准备提示词变量
    variables = {
        "full_conversation_history": state["messages"],
        "historical_user_profile": historical_profile,  # 来自数据库
        # ❌ "current_intent": state["intent"]  # 不可用！
    }

    # 4. 调用 LLM
    output = run_structured_agent(agent, prompt)

    # 5. 返回更新
    return {
        "user_profile": output.user_profile.model_dump()
    }
```

### SC 节点聚合示例

```python
def sc_node(state: SalesState) -> Dict[str, Any]:
    """SC 节点：策略选择"""

    # ✅ 可以访问所有并行节点的输出
    intent = state.get("intent")              # from AE1
    user_profile = state.get("user_profile")  # from AE2
    journey_stage = state.get("journey_stage") # from AE3

    # 综合分析
    strategy = select_strategy(
        intent=intent,
        profile=user_profile,
        stage=journey_stage
    )

    return {"strategy": strategy}
```

---

## 总结

### ✅ 正确理解

1. **AE1/AE2/AE3 并行执行**：同时启动，互不依赖
2. **SC 汇聚所有输出**：等待全部完成后聚合分析
3. **DE 串行执行**：基于完整上下文生成回复
4. **长期记忆在图执行前注入**：通过 `external_objective_facts`

### ❌ 常见误解

1. ~~AE1 → AE2 → AE3 串行执行~~
2. ~~AE2 可以引用 AE1 的输出~~
3. ~~在节点内部查询数据库~~
4. ~~并行执行会导致数据不一致~~

---

## 相关文件

- 图定义：`agent/graph/agent.py`
- 节点实现：`agent/nodes/ae*.py`, `agent/nodes/sc_node.py`, `agent/nodes/de_node.py`
- 状态定义：`agent/state/types.py`
- CLI 集成：`agent/cli_with_memory.py`

---

**最后更新**：2025-01-11
**修正原因**：纠正之前文档中的错误表述，准确反映 LangGraph 的并行执行特性
