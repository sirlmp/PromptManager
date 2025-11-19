# 状态管理模块

本模块提供 LangGraph 状态管理的核心类型和函数。

## 核心组件

### SalesState

`SalesState` 是一个 TypedDict，定义了销售对话系统的完整状态结构。包含 22 个字段：

**核心状态**
- `role`: 角色 ID（role0/role1）
- `messages`: 对话历史（使用 LangGraph 的 add_messages Reducer）
- `external_objective_facts`: 外部客观事实（只读，防止对话串改）

**节点输出字段**
- AE1: `intent`, `signals`, `ae1_emergent_signals`
- AE2: `user_profile`, `transaction_facts`
- AE3: `journey_stage`, `phase_id`, `archetype`, `context_snapshot`, `ae3_emergent_context`, `context_package_id`
- SC: `strategy`, `sc_emergent_plan`
- DE: `reply`, `content_foreign`, `de_emergent_scaffold`

**元数据**
- `current_timestamp`: 当前时间戳（ISO 8601）
- `is_fresh_user`: 是否为新用户

**历史记录**
- `dip_execution_history`: DIP 执行历史（用于反重复检测，保留最近 10 轮）

## 使用示例

### 初始化状态

```python
from agent.state import init_state
from datetime import datetime

state = init_state(
    role='role0',
    messages=[
        {
            'source': 'user',
            'content': 'Hola',
            'user_local_timestamp': datetime.now().isoformat()
        }
    ],
    is_fresh_user=True,
    external_objective_facts={
        'system_timestamp': {'utc_iso': datetime.now().isoformat()},
        'payment_status': {
            'payment_method': 'COD',
            'state': 'PENDING',
            'payment_amount': None,
            'payment_timestamp': None
        },
        'logistics_status': {
            'shipping_status': 'NOT_SHIPPED',
            'tracking_number': None,
            'delivery_confirmed': None,
            'delivery_timestamp': None
        }
    }
)
```

### 使用 Reducer

```python
from agent.state import messages_reducer, dip_execution_history_reducer

# 追加消息
existing_messages = [{'id': 1}]
new_messages = [{'id': 2}]
updated_messages = messages_reducer(existing_messages, new_messages)
# 结果: [{'id': 1}, {'id': 2}]

# 追加 DIP 执行历史（保留最近 10 轮）
existing_history = [{'turn': i} for i in range(8)]
new_history = [{'turn': 8}, {'turn': 9}, {'turn': 10}]
updated_history = dip_execution_history_reducer(existing_history, new_history)
# 结果: 保留最近 10 条记录
```

### 在 LangGraph 中使用

```python
from langgraph.graph import StateGraph
from agent.state import SalesState

# 定义图
graph = StateGraph(SalesState)

# 添加节点
graph.add_node("ae1", ae1_node)
graph.add_node("ae2", ae2_node)
# ...

# 编译图
app = graph.compile()

# 运行图
result = app.invoke(state)
```

## 设计原则

1. **类型安全**：使用 TypedDict 提供完整的类型提示
2. **不可变性**：状态通过 Reducer 机制更新，避免副作用
3. **职责分离**：每个节点只写入自己负责的字段
4. **防串改**：`external_objective_facts` 为只读字段，由外部系统更新
5. **历史管理**：自动保留最近 10 轮 DIP 执行历史，用于反重复检测

## 注意事项

- 所有节点输出字段初始值为 `None` 或空列表
- `context_package_id` 默认为 `"CP_STANDARD"`
- `messages` 字段使用 LangGraph 的 `add_messages` Reducer 自动追加
- `dip_execution_history` 使用自定义 Reducer 保留最近 10 轮
