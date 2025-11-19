# API 文档

本文档描述各节点的输入输出契约。

---

## 节点概览

| 节点 | 职责 | 输入 | 输出 |
|------|------|------|------|
| **AE1** | 业务信号识别 | 对话历史、最新消息 | 主信号、重复性判断、判断依据 |
| **AE2** | 事实洞察提取 | 对话历史、最新消息 | 用户画像、交易事实 |
| **AE3** | 旅程阶段判定 | 对话历史、最新消息、时间戳 | 销售阶段、情境包ID、上下文快照 |
| **SC** | 策略选链 | AE 层输出、执行历史 | 响应类型、DE 指令、系统指令 |
| **DE** | 对话演绎 | SC 指令、用户情绪、资产库 | 外语回复内容 |

---

## AE1 节点

### 输入

```python
{
    "is_fresh_user": bool,                    # 是否新用户
    "full_conversation_history": List[dict],  # 完整对话历史
    "latest_message": str,                    # 最新用户消息
    "current_timestamp": str                  # 当前时间戳（ISO 8601）
}
```

### 输出

```python
class AE1Output(BaseModel):
    primary_signal: str                       # 主信号 ID（如 ACT_CONSULT_FLOW_START）
    is_repetitive_signal: bool                # 是否重复信号
    basis_for_judgment: str                   # 判断依据（证据摘要）
```

### 特殊逻辑

- **新用户检查**：当 `is_fresh_user=True` 时，强制返回 `ACT_CONSULT_FLOW_START`
- **涌现信号**：当 Action 库无可用信号时，可能产生 `ae1_emergent_signals`（写入 state）

---

## AE2 节点

### 输入

```python
{
    "full_conversation_history": List[dict],  # 完整对话历史
    "latest_message": str                     # 最新用户消息
}
```

### 输出

```python
class AE2Output(BaseModel):
    user_profile: dict                        # 用户画像（角色、行业、痛点等）
    transaction_facts: dict                   # 交易事实（预算、时间线、决策者等）
```

### 字段说明

**user_profile**:
- `role`: 用户角色（如 "技术负责人"）
- `industry`: 行业（如 "金融科技"）
- `pain_points`: 痛点列表
- `concerns`: 顾虑列表

**transaction_facts**:
- `budget_range`: 预算范围
- `timeline`: 时间线
- `decision_makers`: 决策者
- `competitors`: 竞品

---

## AE3 节点

### 输入

```python
{
    "full_conversation_history": List[dict],  # 完整对话历史
    "latest_message": str,                    # 最新用户消息
    "current_timestamp": str                  # 当前时间戳（ISO 8601）
}
```

### 输出

```python
class AE3Output(BaseModel):
    ae3_sales_process_snapshot: dict          # 销售流程快照
    context_package_id: str                   # 情境包 ID（如 CP_STANDARD）
```

### 字段说明

**ae3_sales_process_snapshot**:
- `journey_stage`: 旅程阶段（DIAG/VALUE/PLAN/SUPPORT）
- `phase_id`: 阶段 ID（如 PHASE_DIAG_INITIAL）
- `archetype`: 情境原型（如 Skeptical_Engineer）
- `rationale`: 判断理由
- `evidence`: 证据列表

---

## SC 节点

### 输入

```python
{
    "full_conversation_history": List[dict],  # 完整对话历史
    "ae1_intelligence_package": dict,         # AE1 输出
    "ae2_contextual_dossier": dict,           # AE2 输出
    "ae3_sales_process_snapshot": dict,       # AE3 输出
    "current_timestamp": str,                 # 当前时间戳
    "dip_execution_history": List[dict]       # DIP 执行历史（最近 10 轮）
}
```

### 输出

```python
class SCOutput(BaseModel):
    response_type: str                        # 响应类型（NORMAL_RESPONSE/SILENT_RESPONSE）
    command_for_de: dict                      # DE 指令
    command_for_system: dict                  # 系统指令（可选）
```

### 字段说明

**command_for_de**:
- `dip_chain_to_execute`: DIP 链 ID（如 CHAIN_DIAG_EMPATHY_AUTHORITY）
- `talking_points`: 要点列表
- `next_actions`: 下一步行动列表
- `mmids`: 多媒体资源 ID 列表（可选）

**command_for_system**:
- `trigger_crm_update`: 是否触发 CRM 更新
- `schedule_followup`: 是否安排跟进
- `escalate_to_human`: 是否升级到人工

---

## DE 节点

### 输入

```python
{
    "full_conversation_history": List[dict],  # 完整对话历史
    "latest_message": str,                    # 最新用户消息
    "command_for_de": dict,                   # SC 指令
    "ae2_contextual_dossier": dict,           # AE2 输出（用户画像）
    "context_package_id": str,                # 情境包 ID
    "user_emotional_state": str,              # 用户情绪状态（可选）
    "trust_indicator": float,                 # 信任指标（0-1，可选）
    "urgency_indicator": float                # 紧迫性指标（0-1，可选）
}
```

### 输出

```python
class DEOutput(BaseModel):
    content_foreign: str                      # 外语回复内容（西班牙语）
```

### 特殊逻辑

- **静默检查**：当 `response_type == "SILENT_RESPONSE"` 时，返回空回复
- **Top-N 过滤**：PromptStore 内部会根据 `command_for_de.dip_chain_to_execute` 只加载相关 DIPs
- **ARC 约束**：严格消费 Chain 内的 DIPs，遵循 2-4 消息、链尾仅 1 问的规则

---

## 状态管理

### SalesState

```python
class SalesState(TypedDict):
    # 基础字段
    role: str                                 # 角色 ID（role0/role1）
    messages: Annotated[List[dict], add_messages]  # 对话历史（带 Reducer）
    external_objective_facts: dict            # 外部客观事实（支付、物流等）
    current_timestamp: str                    # 当前时间戳
    is_fresh_user: bool                       # 是否新用户
    
    # AE1 输出
    intent: str                               # 用户意图
    signals: List[str]                        # 信号列表
    
    # AE2 输出
    user_profile: dict                        # 用户画像
    transaction_facts: dict                   # 交易事实
    
    # AE3 输出
    journey_stage: str                        # 旅程阶段
    phase_id: str                             # 阶段 ID
    context_snapshot: dict                    # 上下文快照
    context_package_id: str                   # 情境包 ID
    
    # SC 输出
    strategy: dict                            # 策略（Playbook/Chain/要点）
    
    # DE 输出
    reply: str                                # 回复（内部格式）
    content_foreign: str                      # 外语回复
    
    # 执行历史
    dip_execution_history: Annotated[List[dict], dip_execution_history_reducer]
```

### 初始化

```python
from agent.state.types import init_state

state = init_state(
    role="role0",
    messages=[{"role": "user", "content": "你好"}],
    is_fresh_user=True
)
```

---

## 错误处理

所有节点在遇到错误时应：

1. **记录详细日志**（包含节点名、输入摘要、异常堆栈）
2. **抛出有意义的异常**（ModelError, ValidationError, PromptError）
3. **不阻塞下游**（可选：返回降级输出）

### 示例

```python
from agent.utils.logging import get_logger

logger = get_logger("ae1")

try:
    result = agent.run_sync(prompt["user"])
except Exception as e:
    logger.error(f"AE1 节点执行失败", exc_info=e)
    raise
```

---

## 性能指标

### Token 消耗

每个节点调用后应记录：
- `prompt_tokens`: 提示词 token 数
- `completion_tokens`: 生成 token 数
- `total_tokens`: 总 token 数

### 执行耗时

每个节点应记录：
- `duration_ms`: 执行耗时（毫秒）

### 日志示例

```
2025-11-11 19:45:34 [INFO] agent.ae1 - 节点 ae1 执行完成 [耗时=1234.56ms] [tokens=1500 (prompt=1000, completion=500)]
```

---

## 调用示例

### Python REPL

```python
from agent.graph.agent import agent
from agent.state.types import init_state

# 初始化状态
state = init_state(
    role="role0",
    messages=[{"role": "user", "content": "我们在评估企业版"}],
    is_fresh_user=True
)

# 调用主图
result = agent.invoke(state)

# 获取回复
print(result.get("content_foreign"))
```

### CLI

```bash
# 交互模式
python -m agent.cli --role role0 --interactive

# 单次模式
python -m agent.cli --role role0 --message "我们在评估企业版"
```

---

## 扩展节点

如需添加新节点：

1. 在 `agent/contracts/` 定义输出模型
2. 在 `agent/nodes/` 实现节点函数
3. 在 `prompts/core/` 创建提示词目录
4. 在 `agent/graph/agent.py` 注册节点
5. 运行 `python prompts/scripts/gen_io_schema.py` 生成 Schema
6. 更新本文档

---

**版本**：v1.0  
**更新日期**：2025-11-11
