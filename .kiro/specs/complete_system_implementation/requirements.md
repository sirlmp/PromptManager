# 系统完整实现需求文档（基于 Legacy v5.1 分析）

## 文档说明

本需求文档基于对 `legacy/old_prompt/v5.1` 的深度分析，提取了原系统的核心方法论、IO 协议和最佳实践，用于指导新系统的实现。

---

## 需求索引

- [1. 基础设施层实现](#1-基础设施层实现)
- [2. 提示词系统实现](#2-提示词系统实现)
- [3. 核心节点实现（基于 Legacy 方法论）](#3-核心节点实现基于-legacy-方法论)
- [4. LangGraph 主图编排](#4-langgraph-主图编排)
- [5. 涌现机制实现](#5-涌现机制实现)
- [6. 资产校验与测试](#6-资产校验与测试)
- [7. 补充功能与优化](#7-补充功能与优化)

---

## 1. 基础设施层实现

### 1.1 项目依赖配置 (pyproject.toml)

**验收标准**：
- 声明 Python >= 3.10
- 包含核心依赖：
  * LangGraph >= 0.2.0
  * Pydantic >= 2.0
  * **Pydantic AI >= 0.0.14**（替代 OpenAI SDK）
  * jsonschema >= 4.0
  * PyYAML >= 6.0
  * python-dotenv >= 1.0
  * Jinja2 >= 3.0（用于提示词模板渲染）
  * httpx >= 0.27.0（Pydantic AI 依赖）
- 定义项目入口为 `agent` 包
- 支持 `pip install -e .` 可编辑安装
- 包含开发依赖：pytest, black, ruff

---

### 1.2 Pydantic AI Agent 配置 (agent/tools/llm_client.py)

**验收标准**：
- 使用 Pydantic AI 的 `Agent` 类替代传统 LLM 客户端
- 支持从 `.env` 读取配置：
  * `BAILIAN_API_KEY`：API 密钥
  * `BAILIAN_API_URL`：API 基础 URL（默认 https://bailian.dev/v1）
  * `BAILIAN_MODEL_ID`：模型 ID（默认 gemini-2.5-flash-nothinking）
- 配置 OpenAI 兼容模型：`openai:<model_id>`，使用自定义 base_url
- 原生支持结构化输出（通过 `output_type` 参数指定 Pydantic 模型）
- 支持依赖注入（通过 `deps_type` 和 `RunContext`）
- 支持工具定义（通过 `@agent.tool` 装饰器）
- 包含错误处理（API 超时、限流、网络异常、重试机制）
- 支持流式和非流式调用（`run_sync()` / `run()` / `run_stream()`）

---

### 1.3 基础数据模型 (agent/contracts/base.py)

**目的**：定义系统核心的数据结构，包括消息模型和外部客观事实。

#### RikaMessage - 消息模型

```python
from pydantic import BaseModel, Field
from typing import Annotated, Union, Dict

class RikaMessage(BaseModel):
    """Rika 系统的标准消息格式"""
    source: Annotated[str, Field(description="消息来源: 'user' | 'system' | 'assistant'")]
    content: Annotated[Union[str, Dict], Field(description="消息内容（字符串或对象）")]
    user_local_timestamp: Annotated[str, Field(description="用户当地时间（ISO 8601 格式）")]
```

#### ExternalObjectiveFact - 外部客观事实

**设计目的**：
- 提供不可辩驳的客观事实，防止用户通过对话串改关键数据
- 连接虚拟对话与物理世界（支付、物流等真实业务状态）
- 所有节点可访问但不能修改（只读）

```python
from pydantic import BaseModel, Field
from typing import Annotated, Optional, Literal
from enum import Enum
from datetime import datetime

class SystemTimestamp(BaseModel):
    """系统当前时间"""
    utc_iso: Annotated[str, Field(description="系统当前的UTC时间 (ISO 8601格式)")]

class PaymentMethodEnum(str, Enum):
    """支付方式代码"""
    COD = "COD"  # 货到付款

class PaymentStatus(BaseModel):
    """支付状态"""
    payment_method: Annotated[PaymentMethodEnum, Field(description="支付方式")]
    state: Annotated[
        Literal['PENDING', 'RECEIVED', 'FAILED', 'REFUNDED'],
        Field(description="支付的当前状态")
    ]
    payment_amount: Annotated[Optional[float], Field(description="支付金额")] = None
    payment_timestamp: Annotated[
        Optional[str],
        Field(description="该状态最后更新的UTC时间戳 (ISO 8601格式)")
    ] = None

class ShippingStatusEnum(str, Enum):
    """物流状态代码"""
    NOT_SHIPPED = "NOT_SHIPPED"  # 未发货
    SHIPPED = "SHIPPED"  # 已发货
    DELIVERY = "DELIVERY"  # 派送中
    DELIVERED = "DELIVERED"  # 已签收
    EXCEPTION = "EXCEPTION"  # 异常状态

class LogisticsStatus(BaseModel):
    """物流状态"""
    shipping_status: Annotated[ShippingStatusEnum, Field(description="包裹的当前物流状态")]
    tracking_number: Annotated[Optional[str], Field(description="物流单号")] = None
    delivery_confirmed: Annotated[Optional[bool], Field(description="物流收货确认状态")] = None
    delivery_timestamp: Annotated[
        Optional[datetime],
        Field(description="该状态最后更新的UTC时间戳 (ISO 8601格式)")
    ] = None

class ExternalObjectiveFact(BaseModel):
    """
    外部客观事实（不可辩驳）

    由外部系统提供，连接虚拟对话与物理世界的桥梁。
    这些事实不能被用户的对话内容修改，只能由外部系统更新。
    """
    system_timestamp: Annotated[SystemTimestamp, Field(description="系统当前时间")]
    payment_status: Annotated[PaymentStatus, Field(description="外部支付网关同步的支付状态")]
    logistics_status: Annotated[LogisticsStatus, Field(description="物流状态")]
```

**安全性设计**：
- ✅ **防串改**：即使用户在对话中声称"我已经付款了"，系统仍以 `payment_status.state` 为准
- ✅ **单一真相来源**：支付和物流状态只能由外部系统（支付网关、物流 API）更新
- ✅ **审计追溯**：每个状态变更都有时间戳，可追溯历史
- ✅ **节点只读**：所有节点可以读取 `external_objective_facts`，但不能修改

**使用示例**：
```python
# SC 节点判断是否可以发货
if state["external_objective_facts"]["payment_status"]["state"] == "RECEIVED":
    # 支付已确认，可以选择发货相关的 Playbook
    ...
else:
    # 支付未确认，选择催款相关的 Playbook
    ...
```

---

### 1.4 节点输出模型 (agent/contracts/)

**基于 Legacy IO 协议提取**

#### AE1Output (agent/contracts/ae1.py)

```python
from pydantic import BaseModel, Field
from typing import Literal, Optional

class PrimarySignal(BaseModel):
    """主要信号对象"""
    type: Literal["USER_INTENT", "RISK", "SYSTEM_EVENT"] = Field(
        description="信号的基本分类"
    )
    id: str = Field(
        description="信号的唯一标识符，来自 Action 库，格式: ACT_<PHASE>_<KIND>_<SIGNAL>"
    )
    priority: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"] = Field(
        description="战术优先级"
    )
    description: str = Field(
        description="简明扼要的自然语言描述，为 SC 提供即时上下文"
    )
    is_emergent: bool = Field(
        default=False,
        description="是否为涌现创造的信号"
    )

class AE1Output(BaseModel):
    """AE1 节点输出契约"""
    model_config = {"strict": True}

    primary_signal: PrimarySignal = Field(
        description="本回合最关键的主要信号"
    )
    is_repetitive_signal: bool = Field(
        default=False,
        description="当且仅当当前回合的"问答对"在问题和回答两个维度上都与上一回合构成重复时，才为 true"
    )
    basis_for_judgment: str = Field(
        description="做出判断所依据的核心对话片段或逻辑摘要"
    )
```

#### AE2Output (agent/contracts/ae2.py)

```python
from pydantic import BaseModel, Field
from typing import List, Optional

class PersonalMetrics(BaseModel):
    """个人指标"""
    age: int = Field(default=0, description="年龄（岁）")
    duration_minutes: int = Field(default=0, description="持续时长（分钟）")
    size_cm: int = Field(default=0, description="当前尺寸（厘米）")
    hardness_level: int = Field(default=0, description="硬度等级（1-4）", ge=0, le=4)
    ideal_size_cm: int = Field(default=0, description="理想尺寸（厘米）")
    erectile_dysfunction_duration_months: int = Field(default=0, description="勃起障碍持续时长（月）")
    has_morning_erection: str = Field(default="NOT_CAPTURED", description="是否有晨勃")
    past_medication_used: str = Field(default="NOT_CAPTURED", description="过往用药")
    chronic_diseases: str = Field(default="NOT_CAPTURED", description="慢性病")
    masturbation_frequency: str = Field(default="NOT_CAPTURED", description="手淫频率")

class InteractionHistory(BaseModel):
    """交互历史"""
    objections_raised: List[str] = Field(default_factory=list, description="提出的异议列表")
    questions_asked: List[str] = Field(default_factory=list, description="提出的问题列表")

class UserProfile(BaseModel):
    """用户档案"""
    personal_metrics: PersonalMetrics
    reported_problems: List[str] = Field(
        default_factory=list,
        description="报告的问题列表: EARLY_EJACULATION | INSUFFICIENT_HARDNESS | ERECTILE_DYSFUNCTION | SMALL_PENIS"
    )
    interaction_history: InteractionHistory

class ShippingAddress(BaseModel):
    """收货地址"""
    full_address: str = Field(default="NOT_CAPTURED", description="完整地址")
    recipient_name: str = Field(default="NOT_CAPTURED", description="收件人姓名")
    phone_number: str = Field(default="NOT_CAPTURED", description="电话号码")

class TransactionFacts(BaseModel):
    """交易事实"""
    selected_plan: str = Field(default="NOT_CAPTURED", description="选择的方案（A | B）")
    confirmed_price: int = Field(default=0, description="确认的价格")
    shipping_address: ShippingAddress

class AE2Output(BaseModel):
    """AE2 节点输出契约"""
    model_config = {"strict": True}

    user_profile: UserProfile
    transaction_facts: TransactionFacts
```

#### AE3Output (agent/contracts/ae3.py)

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class MilestoneContext(BaseModel):
    """里程碑上下文"""
    last_achieved_milestone_id: str = Field(description="最后达成的里程碑 ID")
    time_since_last_milestone_hours: int = Field(description="距离最后里程碑的时间（小时）")

class ProcessGPS(BaseModel):
    """流程定位"""
    stage_id: str = Field(description="当前生命周期阶段")
    phase_id: str = Field(description="当前子阶段")
    milestone_context: MilestoneContext

class KeyMetrics(BaseModel):
    """关键指标"""
    time_in_current_phase_hours: int = Field(description="在当前 phase 停留的时间（小时）")
    user_response_latency_trend: Literal["IMPROVING", "STABLE", "WORSENING"] = Field(
        description="用户响应延迟趋势"
    )

class StateAssessment(BaseModel):
    """状态评估"""
    current_state_summary: str = Field(description="高度凝练的自然语言摘要")
    state_tags: List[str] = Field(description="状态标签数组")
    key_metrics: KeyMetrics

class TacticalOpportunities(BaseModel):
    """战术机遇"""
    recommended_campaigns: List[str] = Field(description="推荐的战役 ID 列表")
    next_logical_milestone: str = Field(description="下一个逻辑里程碑")
    decision_support_notes_for_sc: str = Field(description="为 SC 提供的决策支持注释")

class ContextInsight(BaseModel):
    """情境洞察"""
    context_package_id: str = Field(description="情境包 ID")
    user_emotional_state: str = Field(description="用户情绪状态")
    trust_indicator: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"] = Field(description="信任度指标")
    urgency_indicator: Literal["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(description="紧迫度指标")
    confidence_score: float = Field(ge=0.0, le=1.0, description="情境判断置信度（0-1）")

class SalesProcessSnapshot(BaseModel):
    """销售流程快照"""
    process_gps: ProcessGPS
    state_assessment: StateAssessment
    tactical_opportunities: TacticalOpportunities
    context_insight: ContextInsight

class AE3Output(BaseModel):
    """AE3 节点输出契约"""
    model_config = {"strict": True}

    ae3_sales_process_snapshot: SalesProcessSnapshot
    context_package_id: str = Field(description="情境包 ID（顶层字段，供 DE 直接消费）")
```

#### SCOutput (agent/contracts/sc.py)

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any

class CommandForDE(BaseModel):
    """给 DE 的指令"""
    dip_chain_to_execute: List[str] = Field(description="DIP ID 列表")
    holistic_turn_objective: str = Field(description="本回合战略目标")

class CommandForMediaHandler(BaseModel):
    """给 MediaHandler 的指令"""
    mmid_package: List[str] = Field(default_factory=list, description="MMID 列表")
    target_emotional_impact: str = Field(default="", description="预期情感影响")

class ScheduleEvent(BaseModel):
    """定时事件"""
    event_type: str = Field(description="事件类型")
    scheduled_time: str = Field(description="调度时间（ISO 8601）")
    payload: Dict[str, Any] = Field(default_factory=dict, description="事件载荷")

class CommandForSystem(BaseModel):
    """给系统的指令"""
    ms_update_this_turn: List[str] = Field(
        default_factory=list,
        description="本回合已达成的 Milestone ID 列表（只报告 AE3 审计确认的）"
    )
    system_requests: List[Dict[str, Any]] = Field(default_factory=list, description="系统请求")
    schedule_event: Optional[ScheduleEvent] = Field(None, description="定时事件（可选）")

class SCOutput(BaseModel):
    """SC 节点输出契约"""
    model_config = {"strict": True}

    response_type: Literal["COMMAND_DISPATCH", "SILENT_RESPONSE"] = Field(
        description="指示本回合是否下达指令"
    )
    command_for_de: Optional[CommandForDE] = Field(None, description="给 DE 的指令")
    command_for_media_handler: Optional[CommandForMediaHandler] = Field(None, description="给 MediaHandler 的指令")
    command_for_system: CommandForSystem
```

#### DEOutput (agent/contracts/de.py)

```python
from pydantic import BaseModel, Field
from typing import List

class DEOutput(BaseModel):
    """DE 节点输出契约"""
    model_config = {"strict": True}

    content_foreign: List[str] = Field(
        description="1-4 条西班牙语消息，纯对话内容，无内部思考或标记，可直接发送给用户"
    )
```

#### EmergenceModels (agent/contracts/emergence.py)

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class EmergentSignal(BaseModel):
    """涌现信号"""
    id: str = Field(description="信号 ID，格式: EMG_<Context>_<Action/State>")
    description: str = Field(description="用一句话清晰地描述这个新行为及其关键上下文")
    examples: List[str] = Field(description="示例列表")
    type: str = Field(description="USER_INTENT 或 RISK")
    priority: str = Field(description="CRITICAL/HIGH/MEDIUM/LOW")
    confidence: float = Field(ge=0.0, le=1.0, description="置信度（0-1）")
    source_context: str = Field(description="触发涌现的上下文摘要")

class EmergentDIPScaffold(BaseModel):
    """涌现 DIP 脚手架"""
    dip_id: str = Field(description="DIP ID，格式: EMG_<Context>_<Action>")
    is_emergent: bool = Field(default=True, description="标记为涌现产物")
    holistic_objective: str = Field(description="明确单一目的")
    core_concepts_to_convey: List[str] = Field(description="必须传达的骨干要点")
    key_phrases_to_include: List[str] = Field(description="高精度关键词")
    mandatory_elements: Dict[str, Any] = Field(description="强制结构（question/call_to_action 等）")
    tone_ids: List[str] = Field(description="从 Tone_Palette 选取的声调组合")
```

---

### 1.4 IO Schema 生成器 (prompts/scripts/gen_io_schema.py)

**验收标准**：
- 读取 `agent/contracts/*.py` 中的 Pydantic 模型
- 使用 `model.model_json_schema()` 生成 JSON Schema
- 写入 `prompts/schemas/io/<node>.output.schema.json`
- 执行时打印生成文件清单
- 支持 `--verify` 参数校验 Schema 有效性
- 在 Schema 中保留字段描述和约束

---

### 1.5 Pydantic AI 结构化输出机制 (agent/runtime/structured_call.py)

**验收标准**：
- 使用 Pydantic AI 的原生结构化输出功能（无需手动构建 Function 定义）
- 实现 `create_agent_for_node(node_name, output_model, system_prompt, deps_type=None)` 函数
  - 创建 Pydantic AI Agent 实例
  - 配置模型：`openai:<BAILIAN_MODEL_ID>`，使用 `BAILIAN_API_URL` 作为 base_url
  - 配置 `output_type=output_model`（自动启用结构化输出）
  - 配置 `system_prompt`（系统提示词）
  - 配置 `deps_type`（依赖注入类型，可选）
  - 配置 `retries=3`（自动重试机制）
- 实现 `run_structured_agent(agent, user_prompt, deps=None)` 函数
  - 调用 `agent.run_sync(user_prompt, deps=deps)`
  - 返回 `result.output`（已校验的 Pydantic 对象）
  - 记录 `result.usage()`（token 消耗）到日志
- 自动处理 Pydantic 校验错误（Pydantic AI 内置重试）
- 记录原始响应到日志（DEBUG 级别）
- 抛出有意义的异常（ModelError, ValidationError）

**示例用法**：
```python
from pydantic_ai import Agent

# 创建 Agent（可复用）
agent = Agent(
    'openai:gemini-2.5-flash-nothinking',
    output_type=AE1Output,
    system_prompt=prompt["system"],
    retries=3
)

# 运行并获取结构化输出
result = agent.run_sync(prompt["user"])
output: AE1Output = result.output  # 已校验的 Pydantic 对象
print(result.usage())  # 打印 token 消耗
```

---

### 1.6 Python 包初始化

**验收标准**：
- 为所有子目录添加 `__init__.py` 文件（共 12 个）：
  * `agent/__init__.py`
  * `agent/graph/__init__.py`
  * `agent/nodes/__init__.py`
  * `agent/contracts/__init__.py`
  * `agent/emergence/__init__.py`
  * `agent/emergence/detectors/__init__.py`
  * `agent/emergence/generators/__init__.py`
  * `agent/emergence/policies/__init__.py`
  * `agent/emergence/registry/__init__.py`
  * `agent/emergence/subgraphs/__init__.py`
  * `agent/promptkit/__init__.py`
  * `agent/runtime/__init__.py`
  * `agent/tools/__init__.py`
  * `agent/state/__init__.py`
  * `agent/utils/__init__.py`
- 在顶层 `agent/__init__.py` 导出核心类型和函数

---

## 2. 提示词系统实现

### 2.1 PromptStore 核心功能 (agent/promptkit/loader.py)

**基于 Legacy 片段组织最佳实践**

**验收标准**：

#### 基础功能
- 实现 `PromptStore(root: str)` 类
- 提供 `render(node: str, role: str, variables: dict) -> dict` 方法
- 解析 `prompts/core/{node}/{node}.manifest.yaml`
- 按 manifest 声明的顺序拼接 7 段片段：
  * `1_identity.md`
  * `2_mission.md`
  * `3_boundaries.md`
  * `4_methodology.md`
  * `5_io_contract.md`
  * `6_quality_checklist.md`
  * `7_activation.md`
- 加载共享协议（`_shared_protocols/*.md`）并插入指定位置
- 加载节点特定协议（`core/{node}/protocols/*.md`）
- 加载角色包参数（`roles/{role}/params/*.json`）
- 加载角色包资产（`roles/{role}/asset/*.json`）
- 使用 Jinja2 渲染变量（支持 `{{ variable }}` 语法）
- 验证 manifest 中 `variables.required` 字段，缺失时抛出异常
- 返回字典：`{"system": "...", "user": "...", "style": {...}}`

#### 变量注入完整性

**自动注入角色参数**：
- `role_identity`：从 `roles/{role}/params/card1_identity.json` 加载
- `products_services`：从 `roles/{role}/params/card2_products.json` 加载
- `ops_config`：从 `roles/{role}/params/card3_ops.json` 加载
- `cust_perception`：从 `roles/{role}/params/card4_perception.json` 加载
- `proactive_engagement`：从 `roles/{role}/params/card5_engagement.json` 加载

**自动注入资产目录**：
- `actions_catalog`：从 `roles/{role}/asset/actions.json` 加载
- `chains_catalog`：从 `roles/{role}/asset/chains.json` 加载
- `dips_catalog`：从 `roles/{role}/asset/dips.json` 加载（按阶段组织）
- `playbooks`：从 `roles/{role}/asset/playbooks.json` 加载
- `lifecycle_map`：从 `roles/{role}/asset/lifecycleMap.json` 加载
- `milestones`：从 `roles/{role}/asset/milestones.json` 加载

**支持节点特定变量**（从 `variables` 参数传入）：
- AE1: `is_fresh_user`, `full_conversation_history`, `latest_message`, `current_timestamp`
- AE2: `full_conversation_history`, `latest_message`
- AE3: `full_conversation_history`, `latest_message`, `current_timestamp`
- SC: `full_conversation_history`, `ae1_intelligence_package`, `ae2_contextual_dossier`, `ae3_sales_process_snapshot`, `current_timestamp`
- DE: `full_conversation_history`, `latest_message`, `command_for_de`, `ae2_contextual_dossier`, `context_package_id`, `user_emotional_state`, `trust_indicator`, `urgency_indicator`

#### 高级功能
- 支持角色包的 `overlays/{node}.override.yaml` 覆写
- 实现文件指纹缓存（基于 mtime 的热更新）
- 提供 Top-N 注入策略（仅注入相关资产，避免上下文溢出）

**Top-N 注入示例**（DE 节点）：
```python
# 如果 command_for_de.dip_chain_to_execute = ["DIP_CONSULT_GREET_AND_FRAME"]
# 只加载该 DIP 的完整定义，而非所有 DIPs
filtered_dips = filter_dips_by_ids(dips_catalog, command_for_de.dip_chain_to_execute)
variables["dips_catalog"] = filtered_dips
```

---

### 2.2 提示词内容编写

**基于 Legacy 方法论提取**

#### 共享协议 (_shared_protocols/)

**system_core_data_protocol.md**：
- 定义 `full_conversation_history` 数据结构
- 提供【问答对定位协议】算法
  * 核心原则：用户消息的上下文意义由紧邻其前的最后一条系统消息定义
  * 定位算法：定位当前 user 消息 → 向前回溯找到第一条 system 消息
- 定义边界情况处理
  * 用户主动发起新话题（异议/问题）
  * 连续 user 消息

**temporal_protocol.md**：
- 定义战术时间状态（TTS）
  * TTS_ACTIVE_ENGAGEMENT：< 0.5 小时，禁止主动联系
  * TTS_COOLING_DOWN：>= 0.5 小时 且 < 12 小时，冷却期
  * TTS_RE_ENGAGEMENT_WINDOW：>= 12 小时 且 < 48 小时，最佳重新接触窗口
  * TTS_DORMANT：>= 48 小时，休眠状态
- 定义事件优先级协议
  * Level 1: CRITICAL_OVERRIDE（关键覆盖）
  * Level 2: HIGH_PRIORITY（高优先级）
  * Level 3: ROUTINE（常规）
- 定义营业时间协议
  * 本地时间窗口：07:00 - 23:50

#### 节点提示词示例（AE1）

**1_identity.md**：
```markdown
# 角色身份

你是 **AE1 - 意图识别与信号检测分析师**。

你的存在目的是从用户的每一条消息中，精准识别其核心意图和行为信号，为下游节点提供清晰的战术输入。
```

**4_methodology.md**（核心方法论，基于 Legacy 提取）：
```markdown
# 执行方法论

## 核心原则

### 问答对分析宪法
所有分析必须基于"问答对定位协议"，用户消息的意义由紧邻其前的最后一条 system 消息定义。

### 意图优先解读
在标记为风险或无效之前，必须先从"用户在努力回答上一个问题"的角度正面解读。

### 上下文驱动识别
禁止脱离上下文的纯关键词匹配。

## 执行步骤

### 步骤 0：新用户检查
- 检查 `is_fresh_user` 标志
- 如为 true，强制设定 `primary_signal = ACT_CONSULT_FLOW_START`，跳过所有后续分析

### 步骤 1：情境沉浸与问答对定位
1. **完整历史吸收**：通读 `full_conversation_history`，构建整体印象
2. **定位本轮前序问题**：在历史中找到紧邻 `latest_message` 之前的最后一条 system 消息
3. **提取问题意图**：分析 system 消息的核心提问意图，记为 `Current_Question_Context`

### 步骤 2：上下文驱动的信号匹配
1. **意图优先分析**：在 `Current_Question_Context` 指引下理解用户意图
2. **情绪与意图的区分**：
   - 信息请求（中性询问）→ 匹配 INTENT 类型 Action
   - 情绪反应（负面表达）→ 匹配 SIGNAL 类型 Action
3. **信号库匹配**：基于上下文理解，遍历 Action 知识库的 examples
4. **适应性评估**：评估匹配信号是否能精准描述情境

### 步骤 3：关键信号提炼
1. **确定主信号**：选择最关键的 Action 作为 `primary_signal`
2. **设定属性**：type, priority, description, is_emergent

### 步骤 4：高级重复性分析
1. **识别本轮问答对**：`Current_Question_Context + primary_signal.id`
2. **历史回溯**：找到上一轮 user 消息及其对应的问答对
3. **上下文对比裁决**：只有当问题和回答两个维度都构成重复时，才标记 `is_repetitive_signal = true`

### 步骤 5：报告合成
- 填充 AE1Output 数据结构
- 在 `basis_for_judgment` 中提供核心对话片段或逻辑摘要

## 铁甲规则

**最高优先级**：你的最终输出必须是一个完整的、被填充的 AE1Output 对象。**绝对禁止**以任何其他形式输出。
```

**节点特定协议（protocols/）**：
- `FC_Request_Framework.md`：事实核查启发式规则
- `Loop_Prevention_Rules.md`：循环检测心智检查清单
- `Emergent_Signal_Construction_Protocol.md`：涌现信号构建规则

---

## 3. 核心节点实现（基于 Legacy 方法论）

### 3.1 状态定义 (agent/state/types.py)

**验收标准**：
- 定义 `SalesState` TypedDict（包含所有状态字段）
- 定义 Reducer（如 `messages_reducer`）
- 提供状态初始化函数 `init_state(role: str, messages: list)`

```python
from typing import TypedDict, List, Dict, Any, Optional, Annotated
from langgraph.graph import add_messages

class SalesState(TypedDict):
    """销售对话状态"""
    # 核心状态
    role: str  # 角色 ID（role0/role1）
    messages: Annotated[List[Dict[str, Any]], add_messages]  # 对话历史
    external_objective_facts: Optional[Dict[str, Any]]  # 外部客观事实（只读，由外部系统更新）

    # AE1 输出
    intent: Optional[str]
    signals: Optional[Dict[str, Any]]
    ae1_emergent_signals: Optional[List[Dict[str, Any]]]

    # AE2 输出
    user_profile: Optional[Dict[str, Any]]
    transaction_facts: Optional[Dict[str, Any]]

    # AE3 输出
    journey_stage: Optional[str]
    phase_id: Optional[str]
    archetype: Optional[str]
    context_snapshot: Optional[Dict[str, Any]]
    ae3_emergent_context: Optional[Dict[str, Any]]
    context_package_id: Optional[str]  # 顶层字段供 DE 消费

    # SC 输出
    strategy: Optional[Dict[str, Any]]
    sc_emergent_plan: Optional[Dict[str, Any]]

    # DE 输出
    reply: Optional[str]
    content_foreign: Optional[List[str]]
    de_emergent_scaffold: Optional[Dict[str, Any]]

    # 元数据
    current_timestamp: Optional[str]
    is_fresh_user: Optional[bool]
```

---

### 3.2 AE1 节点 (agent/nodes/ae1_node.py)

**基于 Legacy AE1 方法论**

**验收标准**：

#### 核心功能
- 定义 `ae1_node(state: SalesState) -> SalesState` 函数
- 使用 `PromptStore.render(node="ae1", role=state.role, variables={...})` 获取提示词
- 将 `state.messages` 和节点特定变量传入
- 调用 `generate_structured_data(..., output_model=AE1Output)`
- 将返回结果写入 `state.intent`, `state.signals`, `state.ae1_emergent_signals`

#### 方法论实现

**步骤 0：新用户检查**：
```python
if state.get("is_fresh_user"):
    # 强制设定开场信号
    return {
        **state,
        "intent": "FLOW_START",
        "signals": {"primary_signal": {"id": "ACT_CONSULT_FLOW_START", ...}},
        "ae1_emergent_signals": []
    }
```

**输入变量准备**：
```python
variables = {
    "is_fresh_user": state.get("is_fresh_user", False),
    "full_conversation_history": state.get("messages", []),
    "latest_message": state["messages"][-1] if state.get("messages") else None,
    "current_timestamp": state.get("current_timestamp", datetime.now().isoformat())
}
```

**调用 Function Calling**：
```python
prompt = prompt_store.render(node="ae1", role=state["role"], variables=variables)
output: AE1Output = generate_structured_data(
    llm_client=llm_client,
    system_prompt=prompt["system"],
    user_prompt=prompt["user"],
    output_model=AE1Output
)
```

**状态更新**：
```python
return {
    **state,
    "intent": output.primary_signal.id,
    "signals": output.model_dump(),
    "ae1_emergent_signals": [output.primary_signal.model_dump()] if output.primary_signal.is_emergent else []
}
```

---

### 3.3 AE2 节点 (agent/nodes/ae2_node.py)

**基于 Legacy AE2 方法论**

**验收标准**：

#### 核心功能
- 定义 `ae2_node(state: SalesState) -> SalesState` 函数
- 使用 `PromptStore.render(node="ae2", role=state.role, variables={...})` 获取提示词
- 调用 `generate_structured_data(..., output_model=AE2Output)`
- 将返回结果写入 `state.user_profile`, `state.transaction_facts`

#### 方法论实现

**两阶段强制内在思考链审计法**（在提示词的 methodology 中实现，代码只负责调用）：
- 第一阶段：证据草稿构建（模型内在过程）
- 第二阶段：档案合成（输出到 AE2Output）

**输入变量准备**：
```python
variables = {
    "full_conversation_history": state.get("messages", []),
    "latest_message": state["messages"][-1] if state.get("messages") else None
}
```

**调用 Function Calling**：
```python
prompt = prompt_store.render(node="ae2", role=state["role"], variables=variables)
output: AE2Output = generate_structured_data(
    llm_client=llm_client,
    system_prompt=prompt["system"],
    user_prompt=prompt["user"],
    output_model=AE2Output
)
```

**状态更新**：
```python
return {
    **state,
    "user_profile": output.user_profile.model_dump(),
    "transaction_facts": output.transaction_facts.model_dump()
}
```

---

### 3.4 AE3 节点 (agent/nodes/ae3_node.py)

**基于 Legacy AE3 方法论**

**验收标准**：

#### 核心功能
- 定义 `ae3_node(state: SalesState) -> SalesState` 函数
- 使用 `PromptStore.render(node="ae3", role=state.role, variables={...})` 获取提示词
- 调用 `generate_structured_data(..., output_model=AE3Output)`
- 将返回结果写入 `state.journey_stage`, `state.phase_id`, `state.archetype`, `state.context_package_id`

#### 方法论实现

**步骤 1：上下文时间线重构与里程碑审计**（在提示词中实现）：
- 完整历史沉浸
- 逐条消息进行上下文审计（问答对验证协议）
- 记录已达成的里程碑列表

**步骤 2：流程定位（Process GPS）**：
- 从 `audited_milestones` 中找出时间戳最新的 Milestone
- 在 Lifecycle Map 中反向匹配，锁定当前 `stage_id` 和 `phase_id`

**步骤 3：情境包识别（Archetype Matching Algorithm）**：
- 遍历所有 Archetype
- 匹配 signals（用户画像/行为/系统状态/动态参数）
- 计算匹配度：匹配的 signals 数量 / 总 signals 数量
- 选择匹配度最高的情境包（如 < 0.5，回退到 CP_STANDARD）

**输入变量准备**：
```python
variables = {
    "full_conversation_history": state.get("messages", []),
    "latest_message": state["messages"][-1] if state.get("messages") else None,
    "current_timestamp": state.get("current_timestamp", datetime.now().isoformat())
}
```

**调用 Function Calling**：
```python
prompt = prompt_store.render(node="ae3", role=state["role"], variables=variables)
output: AE3Output = generate_structured_data(
    llm_client=llm_client,
    system_prompt=prompt["system"],
    user_prompt=prompt["user"],
    output_model=AE3Output
)
```

**状态更新**：
```python
return {
    **state,
    "journey_stage": output.ae3_sales_process_snapshot.process_gps.stage_id,
    "phase_id": output.ae3_sales_process_snapshot.process_gps.phase_id,
    "archetype": output.ae3_sales_process_snapshot.context_insight.context_package_id,
    "context_snapshot": output.ae3_sales_process_snapshot.model_dump(),
    "context_package_id": output.context_package_id  # 顶层字段供 DE 消费
}
```

---

### 3.5 SC 节点 (agent/nodes/sc_node.py)

**基于 Legacy SC 方法论**

**验收标准**：

#### 核心功能
- 定义 `sc_node(state: SalesState) -> SalesState` 函数
- 使用 `PromptStore.render(node="sc", role=state.role, variables={...})` 获取提示词
- 调用 `generate_structured_data(..., output_model=SCOutput)`
- 将返回结果写入 `state.strategy`, `state.sc_emergent_plan`

#### 方法论实现

**步骤 0：直接解读对话历史**（在提示词中实现）：
- 亲自通读完整的 `full_conversation_history`
- 重构对话关键节点，形成"故事主线"

**步骤 1：情报融合与交叉验证**：
- 接收 AE1、AE2、AE3 报告
- 与步骤 0 构建的"故事主线"进行比对
- 如 AE 报告与叙事相悖，以叙事为准

**步骤 2：战略目标设定**：
- 基于统一战场态势，设定 `holistic_turn_objective`

**步骤 3：Playbook 匹配与 Chain 选择（含反重复检测）**：

**3.1 Playbook 初步匹配**：
```python
# 在提示词中实现：遍历 Playbook 库，匹配 trigger.actions, trigger.requires, trigger.blocks
```

**3.2 反重复检测（关键）**：
```python
# 在提示词中实现：
# - 提取最近 3 轮的执行历史
# - 计算重复度（100% / 75%+ / 50-75%）
# - 应用反重复策略（禁止执行 / 降低优先级 / 添加变化指令）
```

**3.3 优先级排序**：
- CRITICAL 信号优先
- 低重复风险优先
- 推进流程优先

**3.4 Chain 选择**：
- 选择优先级最高的 Playbook
- 提取其 `chain` 字段

**3.5 变化指令生成**：
- 如 Chain 被标记为"中重复风险"，在 `holistic_turn_objective` 中添加变化指令

**步骤 5：里程碑裁决与指令下达**：

**铁甲规则 - 裁决优先级**：
1. **最高优先级 - 审计确认**：检查 AE3 的 `last_achieved_milestone_id`，如在本轮新达成，填入 `ms_update_this_turn`
2. **绝对禁止**：绝对禁止将本回合预期要达成的 `milestone_to_achieve` 直接填入 `ms_update_this_turn`

**输入变量准备**：
```python
variables = {
    "full_conversation_history": state.get("messages", []),
    "ae1_intelligence_package": state.get("signals", {}),
    "ae2_contextual_dossier": {
        "user_profile": state.get("user_profile", {}),
        "transaction_facts": state.get("transaction_facts", {})
    },
    "ae3_sales_process_snapshot": state.get("context_snapshot", {}),
    "current_timestamp": state.get("current_timestamp", datetime.now().isoformat())
}
```

**调用 Function Calling**：
```python
prompt = prompt_store.render(node="sc", role=state["role"], variables=variables)
output: SCOutput = generate_structured_data(
    llm_client=llm_client,
    system_prompt=prompt["system"],
    user_prompt=prompt["user"],
    output_model=SCOutput
)
```

**状态更新**：
```python
return {
    **state,
    "strategy": output.model_dump(),
    "sc_emergent_plan": output.command_for_de.model_dump() if output.response_type == "COMMAND_DISPATCH" else None
}
```

---

### 3.6 DE 节点 (agent/nodes/de_node.py)

**基于 Legacy DE 方法论**

**验收标准**：

#### 核心功能
- 定义 `de_node(state: SalesState) -> SalesState` 函数
- 使用 `PromptStore.render(node="de", role=state.role, variables={...})` 获取提示词
- 调用 `generate_structured_data(..., output_model=DEOutput)`
- 将返回结果写入 `state.reply`, `state.content_foreign`

#### 方法论实现

**步骤 0：静默检查**：
```python
if state.get("strategy", {}).get("response_type") == "SILENT_RESPONSE":
    return {
        **state,
        "content_foreign": [],
        "reply": ""
    }
```

**步骤 1：消费对话历史**（在提示词中实现）：
- 通读历史，理解对话脉络
- 定位关键点

**步骤 2：消费上游输入**：
- 消费 SC 指令（`dip_chain_to_execute`, `holistic_turn_objective`）
- 消费用户档案（年龄、问题、指标等）
- 消费情境标签（`context_package_id`, `user_emotional_state`, `trust_indicator`, `urgency_indicator`）

**步骤 3：演绎 DIP 链**：

**3.1 提取 DIP 定义**（在提示词中实现，通过 Top-N 注入）：
```python
# PromptStore 在渲染时，根据 command_for_de.dip_chain_to_execute 过滤 DIPs
filtered_dips = filter_dips_by_ids(dips_catalog, command_for_de.dip_chain_to_execute)
variables["dips_catalog"] = filtered_dips
```

**3.2 应用情境感知演绎（Context-Aware Rendition）**：
- 读取 `context_package_id`
- 检查 DIP 的 `context_adaptation`
- 应用调整策略（省略型/强化型/替换型/综合型）

**3.3 融合进对话（灵活演绎）**：
- 检查重复警告
- 灵活演绎 `must_say`（用自己的话表达核心要点，而非机械复制）
- 创造性使用 `power_phrases`（参考 guide，选择未使用过的变体）
- 避免机械重复的策略（换比喻/换角度/换证据/换语气）
- 个性化表达（使用用户的具体数据）

**步骤 4：构建回应**：
- 开场衔接 - 展现专家本能
- 编织 DIP 内容 - 让战术活起来
- 结尾驱动 - 推动对话前进

**步骤 5：格式化输出**：
- 消息分段（根据 DIP 的 `format.message_count` 总和决定）
- 应用 WhatsApp 格式（粗体/斜体标记）
- 节奏控制（quick/moderate/slow）

**输入变量准备**：
```python
variables = {
    "full_conversation_history": state.get("messages", []),
    "latest_message": state["messages"][-1] if state.get("messages") else None,
    "command_for_de": state.get("strategy", {}).get("command_for_de", {}),
    "ae2_contextual_dossier": {
        "user_profile": state.get("user_profile", {}),
        "transaction_facts": state.get("transaction_facts", {})
    },
    "context_package_id": state.get("context_package_id", "CP_STANDARD"),
    "user_emotional_state": state.get("context_snapshot", {}).get("context_insight", {}).get("user_emotional_state", "NEUTRAL"),
    "trust_indicator": state.get("context_snapshot", {}).get("context_insight", {}).get("trust_indicator", "MEDIUM"),
    "urgency_indicator": state.get("context_snapshot", {}).get("context_insight", {}).get("urgency_indicator", "MEDIUM")
}
```

**调用 Function Calling**：
```python
prompt = prompt_store.render(node="de", role=state["role"], variables=variables)
output: DEOutput = generate_structured_data(
    llm_client=llm_client,
    system_prompt=prompt["system"],
    user_prompt=prompt["user"],
    output_model=DEOutput
)
```

**状态更新**：
```python
return {
    **state,
    "content_foreign": output.content_foreign,
    "reply": "\n\n".join(output.content_foreign)
}
```

---

## 4. LangGraph 主图编排

### 4.1 主图定义 (agent/graph/agent.py)

**验收标准**：
- 导入 `StateGraph` 和所有节点
- 定义 `SalesState` 为状态 schema
- 添加 5 个节点：`ae1`, `ae2`, `ae3`, `sc`, `de`
- 定义边（**并行执行 AE1/AE2/AE3**）：
  * `START → ae1`（并行启动）
  * `START → ae2`（并行启动）
  * `START → ae3`（并行启动）
  * `ae1 → sc`（汇聚）
  * `ae2 → sc`（汇聚）
  * `ae3 → sc`（汇聚）
  * `sc → de`
  * `de → END`
- 编译图：`agent = graph.compile()`
- 导出 `agent` 供 `langgraph.json` 引用

**示例代码**：
```python
from langgraph.graph import StateGraph, END, START
from agent.state.types import SalesState
from agent.nodes.ae1_node import ae1_node
from agent.nodes.ae2_node import ae2_node
from agent.nodes.ae3_node import ae3_node
from agent.nodes.sc_node import sc_node
from agent.nodes.de_node import de_node

# 定义图
graph = StateGraph(SalesState)

# 添加节点
graph.add_node("ae1", ae1_node)
graph.add_node("ae2", ae2_node)
graph.add_node("ae3", ae3_node)
graph.add_node("sc", sc_node)
graph.add_node("de", de_node)

# 并行执行 AE1/AE2/AE3
graph.add_edge(START, "ae1")
graph.add_edge(START, "ae2")
graph.add_edge(START, "ae3")

# 汇聚到 SC（SC 会等待 AE1/AE2/AE3 全部完成）
graph.add_edge("ae1", "sc")
graph.add_edge("ae2", "sc")
graph.add_edge("ae3", "sc")

# SC → DE → END
graph.add_edge("sc", "de")
graph.add_edge("de", END)

# 编译
agent = graph.compile()
```

**性能优势**：
- 串行执行：总耗时 = AE1_time + AE2_time + AE3_time ≈ 2-3 秒
- 并行执行：总耗时 = max(AE1_time, AE2_time, AE3_time) ≈ 0.7-1 秒
- **加速比：2-3倍**

---

### 4.2 LangGraph 配置 (langgraph.json)

**验收标准**：
```json
{
  "graphs": {
    "agent": "agent.graph.agent:agent"
  },
  "env": ".env",
  "dependencies": [".", "../prompts"]
}
```

---

### 4.3 启动脚本 (run.sh)

**验收标准**：
```bash
#!/bin/bash

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "错误: .env 文件不存在，请创建并配置 OPENAI_API_KEY"
    exit 1
fi

# 检查依赖
python -c "import langgraph" 2>/dev/null || {
    echo "错误: 依赖未安装，请运行: pip install -e ."
    exit 1
}

# 启动交互式 CLI
python -m agent.cli --role role0 --interactive
```

---

### 4.4 CLI 工具 (agent/cli.py)

**验收标准**：
- 实现 `python -m agent.cli` 命令
- 支持参数：`--role`, `--message`, `--interactive`, `--debug`
- 交互模式：循环接收用户输入，打印 agent 回复
- 单次模式：执行单条消息并退出
- 初始化状态：`init_state(role, messages)`
- 调用主图：`agent.invoke(state)`
- 打印回复：`result.get("content_foreign")`

---

## 5. 涌现机制实现

**涌现机制暂时简化**：在初期实现中，涌现机制可以简化为：
1. 检测器返回 `False`（不触发涌现）
2. 生成器返回空列表
3. 注册器不执行任何操作

**后续可根据需要完整实现 legacy 系统的涌现引擎。**

---

## 6. 资产校验与测试

### 6.1 传统资产校验 (prompts/scripts/validate_assets.py)

**已完整实现**，需确保：
- JSONSchema 验证
- ARC 规则校验（Chain DIP 数量 2-4，问句数 ≤ 1，消息数 ≤ 4）
- 战术冲突检测（简化版）
- 引用完整性（Playbook → Chain → DIP）

---

### 6.2 节点契约测试 (tests/script/test_fc_nodes.py)

**验收标准**：
- 为每个节点编写单元测试
- 验证 Function Calling 是否正确返回 Pydantic 对象
- 验证输出字段完整性（无缺失必填字段）
- 验证输出符合 JSONSchema
- Mock LLM 客户端以加速测试

**示例**：
```python
def test_ae1_node_output_structure():
    """测试 AE1 节点输出结构"""
    # Mock LLM 返回
    mock_output = {
        "primary_signal": {
            "type": "USER_INTENT",
            "id": "ACT_CONSULT_FLOW_START",
            "priority": "HIGH",
            "description": "用户发起首次对话",
            "is_emergent": False
        },
        "is_repetitive_signal": False,
        "basis_for_judgment": "用户发送了首条消息: Hola"
    }

    # 验证可以解析为 Pydantic 对象
    output = AE1Output(**mock_output)

    # 验证字段完整性
    assert output.primary_signal.id == "ACT_CONSULT_FLOW_START"
    assert output.is_repetitive_signal == False
    assert output.basis_for_judgment != ""
```

---

### 6.3 集成测试

**验收标准**：
- 端到端测试：从用户输入到 agent 回复
- 验证主图流程：[ae1, ae2, ae3] 并行 → sc → de
- 验证状态传递：每个节点正确消费上游输出
- 验证最终回复：DE 输出西班牙语对话

**示例**：
```python
def test_agent_end_to_end():
    """测试 agent 端到端流程"""
    state = init_state(
        role="role0",
        messages=[{"role": "user", "content": "Hola"}]
    )

    result = agent.invoke(state)

    # 验证流程完整性
    assert "intent" in result
    assert "user_profile" in result
    assert "journey_stage" in result
    assert "strategy" in result
    assert "content_foreign" in result

    # 验证最终回复
    assert len(result["content_foreign"]) > 0
    assert isinstance(result["content_foreign"][0], str)
```

---

## 7. 补充功能与优化

### 7.1 日志系统

**验收标准**：
- 使用 Python `logging` 模块
- 输出到 `temp/logs/{date}.log`
- 包含：节点调用耗时、LLM token 消耗、异常堆栈
- 支持日志级别配置（INFO/DEBUG）

---

### 7.2 热更新机制

**验收标准**：
- PromptStore 基于文件 mtime 实现缓存失效
- 角色包资产修改后自动重载（无需重启）

---

### 7.3 文档补充

**验收标准**：
- 更新 README.md 的"快速开始"章节（补充依赖安装和运行命令）
- 创建 `docs/API.md`（节点输入输出文档）
- 创建 `docs/METHODOLOGY.md`（各节点方法论摘要）

---

## 边界条件与约束

### 核心铁甲规则（从 Legacy 提取）

1. **问答对分析宪法**（AE1/AE2）：
   - 用户消息的上下文意义由紧邻其前的最后一条系统消息定义
   - 禁止脱离上下文的纯关键词匹配

2. **绝对认知内化**（DE）：
   - 通过**使用信息**而非**宣告理解**证明已收到
   - 禁止机械重复用户提供的数据

3. **里程碑只报告历史**（SC）：
   - 只报告 AE3 审计确认的里程碑
   - 绝对禁止将预期要达成的里程碑直接填入 `ms_update_this_turn`

4. **反重复检测**（SC）：
   - 禁止在最近 3 轮内执行完全相同的 DIP 链

5. **情境感知演绎**（DE）：
   - 必须根据 `context_package_id` 应用 DIP 的 `context_adaptation` 策略

6. **Function Calling 强制**：
   - 所有节点输出必须通过 `generate_structured_data` 工具
   - 不允许 freeform 文本解析

---

## 成功指标

- ✅ 所有 33 个 Python 文件均有实际实现（非占位）
- ✅ `pyproject.toml`, `langgraph.json`, `run.sh`, `agent/cli.py` 配置完整
- ✅ 12 个 `__init__.py` 文件全部添加
- ✅ 所有节点能独立通过契约测试
- ✅ 主图能完整执行 `[ae1, ae2, ae3] 并行 → sc → de` 流程
- ✅ 提示词系统能正确加载和渲染（7 段片段 + 协议 + 角色资产）
- ✅ Function Calling 机制能稳定返回 Pydantic 对象
- ✅ 资产校验脚本（传统资产）全部通过
- ✅ 端到端测试通过率 = 100%
- ✅ 交互式 CLI 能正常对话（`bash run.sh` 成功运行）
- ✅ 提示词热更新生效（修改 MD 文件后无需重启）

---

## 风险与依赖

- **LLM API 稳定性**：依赖 OpenAI API，需处理限流和异常
- **提示词质量**：当前提示词需根据 legacy 方法论补充实质内容
- **角色资产覆盖度**：role0/role1 需从 legacy 系统迁移完整的 DIP/Chain/Playbook
- **循环依赖**：contracts → IO Schema → prompts → nodes，需确保 gen_io_schema.py 正确打破循环
- **上下文窗口限制**：需实现 Top-N 注入策略，避免上下文溢出

---

## 交付物清单

完成本需求后，项目应包含：

1. **完整的代码实现**（33 个 Python 文件 + 15 个 __init__.py）
2. **可运行的配置**（pyproject.toml, langgraph.json, run.sh, .env.example, agent/cli.py）
3. **生成的 IO Schema**（5 个 JSON 文件）
4. **测试套件**（节点契约测试 + 端到端测试）
5. **校验脚本**（传统资产校验，已完整实现）
6. **CLI 工具**（agent/cli.py）
7. **日志与临时文件目录**（temp/logs）
8. **补充文档**（API.md, METHODOLOGY.md）
9. **可执行演示**（能够通过 `bash run.sh` 交互对话）
10. **从 legacy 迁移的提示词内容**（基于 v5.1 方法论的完整提示词）

---

**版本**：v2.0（基于 Legacy v5.1 分析）
**创建日期**：2025-11-11
**状态**：待审核
