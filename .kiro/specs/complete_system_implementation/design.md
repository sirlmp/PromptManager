# 系统设计文档

## 文档说明

本设计文档基于 `requirements_detailed.md` 和 Legacy v5.1 系统分析，提供系统实现的详细技术设计。

---

## 目录

- [1. 总体架构设计](#1-总体架构设计)
- [2. 核心组件设计](#2-核心组件设计)
- [3. 节点详细设计](#3-节点详细设计)
- [4. 提示词系统设计](#4-提示词系统设计)
- [5. LangGraph 主图设计](#5-langgraph-主图设计)
- [6. 数据模型设计](#6-数据模型设计)
- [7. 错误处理策略](#7-错误处理策略)
- [8. 性能优化策略](#8-性能优化策略)
- [9. 测试策略](#9-测试策略)
- [10. 部署架构](#10-部署架构)

---

## 1. 总体架构设计

### 1.1 三层架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Business Layer (业务层)                    │
│  - 角色包 (roles/role0, roles/role1)                         │
│  - 资产定义 (DIPs, Chains, Playbooks, Actions, Milestones)  │
│  - 情境包 (Archetypes)                                        │
│  - 多媒体资源 (MMIDs)                                         │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │ 加载/注入
                              │
┌─────────────────────────────────────────────────────────────┐
│              Orchestration Layer (编排层)                     │
│  - LangGraph 主图 (agent.graph.agent)                        │
│  - 状态管理 (SalesState)                                     │
│  - 节点编排 ([AE1, AE2, AE3] 并行 → SC → DE)                │
│  - 涌现子图 (可选)                                            │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │ 调用
                              │
┌─────────────────────────────────────────────────────────────┐
│                  Engine Layer (引擎层)                        │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐  │
│  │   AE1    │   AE2    │   AE3    │   SC     │   DE     │  │
│  │ 意图识别  │ 事实提取  │ 流程审计  │ 策略选择  │ 对话演绎 │  │
│  └──────────┴──────────┴──────────┴──────────┴──────────┘  │
│                              ▲                               │
│                              │ 使用                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           Core Infrastructure (核心基础设施)           │  │
│  │  - LLM 客户端 (ChatClient)                            │  │
│  │  - Function Calling (generate_structured_data)       │  │
│  │  - 提示词系统 (PromptStore)                           │  │
│  │  - Pydantic 模型 (contracts/)                         │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 数据流设计

```
用户输入
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│                         LangGraph 主图                        │
│                                                              │
│  ┌────────────────────── 并行执行 ──────────────────────┐   │
│  │                                                        │   │
│  │  1. AE1: 意图识别                                      │   │
│  │     Input: full_conversation_history, latest_message  │   │
│  │     Output: primary_signal, is_repetitive_signal      │   │
│  │                                                        │   │
│  │  2. AE2: 事实提取                                      │   │
│  │     Input: full_conversation_history                  │   │
│  │     Output: user_profile, transaction_facts           │   │
│  │                                                        │   │
│  │  3. AE3: 流程审计 & 情境识别                           │   │
│  │     Input: full_conversation_history, timestamp       │   │
│  │     Output: journey_stage, phase_id, context_pkg_id   │   │
│  │                                                        │   │
│  └────────────────────────────────────────────────────────┘   │
│                          │                                    │
│                          ▼ (汇聚)                              │
│  ──────────────────────────────────────────────────────────  │
│  4. SC: 策略选择 & Chain 匹配                                 │
│     Input: AE1+AE2+AE3 输出, full_conversation_history      │
│     Output: command_for_de (dip_chain, holistic_objective)  │
│  ──────────────────────────────────────────────────────────  │
│                          ▼                                   │
│  5. DE: 对话演绎                                              │
│     Input: command_for_de, user_profile, context_package_id │
│     Output: content_foreign (1-4 条西班牙语消息)              │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
西班牙语回复 (发送给用户)
```

### 1.3 核心设计原则

1. **职责分离**：每个节点单一职责，纯函数式设计
2. **类型安全**：使用 Pydantic 强制类型校验，避免运行时错误
3. **状态不可变**：状态通过 LangGraph 的 Reducer 机制更新，避免副作用
4. **协议驱动**：节点间通过明确的 IO 契约通信
5. **并行优先**：AE1/AE2/AE3 并行执行，最大化性能（总耗时 = max(AE1, AE2, AE3) 而非 AE1 + AE2 + AE3）
6. **可测试性**：所有组件可独立测试，支持 Mock
7. **可扩展性**：新增角色/资产无需修改代码

### 1.4 并行执行优势

**为什么 AE1/AE2/AE3 可以并行？**
- **AE1**：只依赖对话历史和最新消息，不需要其他节点输出
- **AE2**：只依赖对话历史，完全独立于 AE1/AE3
- **AE3**：只依赖对话历史和时间戳，可独立审计里程碑和识别情境

**性能提升**：
- 串行执行：总耗时 = 2-3 秒（假设每个节点 0.7-1 秒）
- 并行执行：总耗时 = 0.7-1 秒（取最慢节点）
- **性能提升：2-3倍**

---

## 2. 核心组件设计

### 2.1 Pydantic AI 模型配置 (agent/tools/llm_client.py)

#### 设计说明

使用 Pydantic AI 替代传统的 OpenAI SDK，提供更简洁的 API 和原生的结构化输出支持。

#### 函数设计

```python
from pydantic_ai.models.openai import OpenAIModel
import os

def get_model() -> OpenAIModel:
    """
    获取配置的 LLM 模型
    
    从环境变量读取配置：
    - BAILIAN_API_KEY: API 密钥
    - BAILIAN_API_URL: API 基础 URL（默认 https://bailian.dev/v1）
    - BAILIAN_MODEL_ID: 模型 ID（默认 gemini-2.5-flash-nothinking）
    
    Returns:
        OpenAIModel 实例（OpenAI 兼容接口）
    """
    api_key = os.getenv("BAILIAN_API_KEY")
    if not api_key:
        raise ValueError("BAILIAN_API_KEY environment variable is required")
    
    base_url = os.getenv("BAILIAN_API_URL", "https://bailian.dev/v1")
    model_id = os.getenv("BAILIAN_MODEL_ID", "gemini-2.5-flash-nothinking")
    
    return OpenAIModel(
        model_name=model_id,
        api_key=api_key,
        base_url=base_url
    )

def create_agent(
    output_type: Type[BaseModel],
    system_prompt: str,
    deps_type: Optional[Type] = None,
    retries: int = 3
) -> Agent:
    """
    创建 Pydantic AI Agent
    
    Args:
        output_type: 输出 Pydantic 模型类型
        system_prompt: 系统提示词
        deps_type: 依赖注入类型（可选）
        retries: 最大重试次数
    
    Returns:
        Agent 实例
    """
    model = get_model()
    
    return Agent(
        model=model,
        output_type=output_type,
        system_prompt=system_prompt,
        deps_type=deps_type,
        retries=retries
    )
```

#### 优势

- ✅ **原生结构化输出**：无需手动构建 Function 定义
- ✅ **自动重试**：内置 Pydantic 校验错误重试机制
- ✅ **类型安全**：完整的类型提示和校验
- ✅ **依赖注入**：支持工具调用时的依赖注入
- ✅ **统一接口**：支持多个 LLM 提供商（OpenAI, Anthropic, Gemini, Groq 等）
- ✅ **测试友好**：内置 TestModel 用于单元测试

#### 错误处理策略

```python
class LLMError(Exception):
    """LLM 相关错误基类"""
    pass

class LLMTimeoutError(LLMError):
    """LLM 请求超时"""
    pass

class LLMRateLimitError(LLMError):
    """LLM 限流"""
    pass

def chat_with_retry(self, messages, **kwargs):
    """带重试的 Chat 调用"""
    for attempt in range(self.max_retries):
        try:
            return self.chat(messages, **kwargs)
        except RateLimitError:
            wait_time = 2 ** attempt  # 指数退避
            logger.warning(f"遇到限流，等待 {wait_time} 秒后重试...")
            time.sleep(wait_time)
        except Timeout:
            if attempt == self.max_retries - 1:
                raise LLMTimeoutError("LLM 请求超时")
            logger.warning(f"请求超时，重试第 {attempt + 1} 次...")
    raise LLMError("达到最大重试次数")
```

---

### 2.2 Pydantic AI 结构化输出机制 (agent/runtime/structured_call.py)

#### 设计说明

使用 Pydantic AI 的原生结构化输出功能，无需手动构建 Function 定义和解析工具调用。

#### 核心函数设计

```python
from pydantic_ai import Agent
from agent.tools.llm_client import get_model
from typing import Type, Optional
from pydantic import BaseModel

def create_agent_for_node(
    node_name: str,
    output_model: Type[BaseModel],
    system_prompt: str,
    deps_type: Optional[Type] = None,
    retries: int = 3
) -> Agent:
    """
    为节点创建 Pydantic AI Agent
    
    Args:
        node_name: 节点名称（用于日志）
        output_model: 输出 Pydantic 模型类型
        system_prompt: 系统提示词
        deps_type: 依赖注入类型（可选）
        retries: 最大重试次数
    
    Returns:
        Agent 实例
    """
    model = get_model()
    
    agent = Agent(
        model=model,
        output_type=output_model,
        system_prompt=system_prompt,
        deps_type=deps_type,
        retries=retries
    )
    
    logger.debug(f"Created agent for node: {node_name}")
    return agent

def run_structured_agent(
    agent: Agent,
    user_prompt: str,
    deps: Optional[Any] = None
) -> BaseModel:
    """
    运行 Agent 并返回结构化输出
    
    Args:
        agent: Pydantic AI Agent 实例
        user_prompt: 用户提示词
        deps: 依赖注入对象（可选）
    
    Returns:
        已校验的 Pydantic 对象
    
    Raises:
        ModelError: LLM 调用失败
        ValidationError: Pydantic 校验失败（自动重试后仍失败）
    """
    try:
        # 运行 Agent
        result = agent.run_sync(user_prompt, deps=deps)
        
        # 记录 token 消耗
        usage = result.usage()
        logger.debug(
            f"Agent run completed: "
            f"input_tokens={usage.input_tokens}, "
            f"output_tokens={usage.output_tokens}, "
            f"requests={usage.requests}"
        )
        
        # 返回已校验的 Pydantic 对象
        return result.output
        
    except Exception as e:
        logger.error(f"Agent run failed: {e}")
        raise
```

#### 优势对比

**旧版（手动 Function Calling）**：
- ❌ 需要手动构建 Function 定义
- ❌ 需要手动解析工具调用参数
- ❌ 需要手动处理重试逻辑
- ❌ 需要手动记录 token 消耗
- ❌ 代码冗长，样板代码多

**新版（Pydantic AI）**：
- ✅ 自动处理结构化输出（无需 Function 定义）
- ✅ 自动校验和重试（内置 Pydantic 校验）
- ✅ 自动记录 token 消耗（`result.usage()`）
- ✅ 代码简洁，易于维护
- ✅ 类型安全，完整的类型提示

#### 使用示例

```python
from pydantic_ai import Agent
from agent.contracts.ae1 import AE1Output

# 创建 Agent（可在模块级别复用）
agent = Agent(
    model=get_model(),
    output_type=AE1Output,
    system_prompt="You are AE1 analyst...",
    retries=3
)

# 运行并获取结构化输出
result = agent.run_sync("Analyze this conversation...")
output: AE1Output = result.output  # 已校验的 Pydantic 对象

# 访问 token 消耗
print(result.usage())
# Output: RunUsage(input_tokens=100, output_tokens=50, requests=1)
```

---

### 2.3 PromptStore 设计 (agent/promptkit/loader.py)

#### 类设计

```python
class PromptStore:
    """提示词加载与渲染系统"""

    def __init__(self, root: str = "prompts"):
        """
        初始化 PromptStore

        Args:
            root: 提示词根目录
        """
        self.root = Path(root)
        self.cache = {}  # {(node, role): (mtime, rendered_prompt)}
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.root)),
            autoescape=False
        )

    def render(
        self,
        node: str,
        role: str,
        variables: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        渲染节点提示词

        Args:
            node: 节点名称 (ae1/ae2/ae3/sc/de)
            role: 角色 ID (role0/role1)
            variables: 节点特定变量

        Returns:
            {"system": "...", "user": "...", "style": {...}}
        """
        # 1. 检查缓存
        cache_key = (node, role)
        if cache_key in self.cache:
            cached_mtime, cached_prompt = self.cache[cache_key]
            if self._is_cache_valid(node, role, cached_mtime):
                logger.debug(f"使用缓存的提示词: {node}/{role}")
                return self._render_variables(cached_prompt, variables)

        # 2. 加载 manifest
        manifest = self._load_manifest(node, role)

        # 3. 加载并拼接片段
        fragments = self._load_fragments(node, manifest)

        # 4. 加载共享协议
        shared_protocols = self._load_shared_protocols(manifest)

        # 5. 加载节点特定协议
        node_protocols = self._load_node_protocols(node, manifest)

        # 6. 加载角色参数
        role_params = self._load_role_params(role)

        # 7. 加载角色资产
        role_assets = self._load_role_assets(role)

        # 8. 组装提示词模板
        prompt_template = self._assemble_prompt(
            fragments=fragments,
            shared_protocols=shared_protocols,
            node_protocols=node_protocols,
            manifest=manifest
        )

        # 9. 缓存
        current_mtime = self._get_max_mtime(node, role)
        self.cache[cache_key] = (current_mtime, {
            "template": prompt_template,
            "role_params": role_params,
            "role_assets": role_assets
        })

        # 10. 渲染变量
        return self._render_variables(self.cache[cache_key][1], variables)
```

#### 片段加载与拼接

```python
def _load_fragments(self, node: str, manifest: Dict) -> Dict[str, str]:
    """加载 7 个标准片段"""
    fragments = {}
    fragment_order = manifest.get("fragment_order", [
        "1_identity",
        "2_mission",
        "3_boundaries",
        "4_methodology",
        "5_io_contract",
        "6_quality_checklist",
        "7_activation"
    ])

    for fragment_name in fragment_order:
        fragment_path = self.root / "core" / node / f"{fragment_name}.md"
        if fragment_path.exists():
            fragments[fragment_name] = fragment_path.read_text(encoding="utf-8")
        else:
            logger.warning(f"片段不存在: {fragment_path}")
            fragments[fragment_name] = ""

    return fragments

def _assemble_prompt(
    self,
    fragments: Dict[str, str],
    shared_protocols: Dict[str, str],
    node_protocols: Dict[str, str],
    manifest: Dict
) -> str:
    """
    组装完整提示词模板

    组装顺序（根据 manifest）：
    1. identity
    2. mission
    3. shared_protocols (插入位置可配置)
    4. boundaries
    5. methodology
    6. node_protocols (插入位置可配置)
    7. io_contract
    8. quality_checklist
    9. activation
    """
    parts = []

    # 按 manifest 定义的顺序组装
    assembly_order = manifest.get("assembly_order", [
        "identity",
        "mission",
        "shared_protocols",
        "boundaries",
        "methodology",
        "node_protocols",
        "io_contract",
        "quality_checklist",
        "activation"
    ])

    for part_name in assembly_order:
        if part_name == "shared_protocols":
            for protocol_name, protocol_content in shared_protocols.items():
                parts.append(f"## 共享协议: {protocol_name}\n\n{protocol_content}")
        elif part_name == "node_protocols":
            for protocol_name, protocol_content in node_protocols.items():
                parts.append(f"## 节点协议: {protocol_name}\n\n{protocol_content}")
        elif part_name in fragments:
            parts.append(fragments[part_name])

    return "\n\n".join(parts)
```

#### 变量渲染

```python
def _render_variables(
    self,
    cached_prompt: Dict,
    variables: Dict[str, Any]
) -> Dict[str, Any]:
    """
    渲染变量

    Args:
        cached_prompt: 缓存的提示词（template + role_params + role_assets）
        variables: 节点特定变量

    Returns:
        {"system": "...", "user": "..."}
    """
    # 1. 合并变量
    all_variables = {
        **cached_prompt["role_params"],
        **cached_prompt["role_assets"],
        **variables
    }

    # 2. 验证必填变量（从 manifest 读取）
    # required_vars = manifest.get("variables", {}).get("required", [])
    # self._validate_required_vars(all_variables, required_vars)

    # 3. 使用 Jinja2 渲染
    template = self.jinja_env.from_string(cached_prompt["template"])
    rendered = template.render(**all_variables)

    # 4. 分割 system 和 user（根据约定的分隔符）
    # 假设提示词中包含 "---USER_PROMPT---" 分隔符
    if "---USER_PROMPT---" in rendered:
        system_prompt, user_prompt = rendered.split("---USER_PROMPT---", 1)
    else:
        system_prompt = rendered
        user_prompt = ""

    return {
        "system": system_prompt.strip(),
        "user": user_prompt.strip() if user_prompt else ""
    }
```

#### Top-N 注入策略

```python
def _filter_assets_by_relevance(
    self,
    assets: Dict,
    node: str,
    context: Dict
) -> Dict:
    """
    根据相关性过滤资产（Top-N 注入）

    Args:
        assets: 完整资产字典
        node: 节点名称
        context: 上下文信息（如 command_for_de）

    Returns:
        过滤后的资产字典
    """
    if node == "de":
        # DE 节点：只加载 command_for_de.dip_chain_to_execute 中的 DIPs
        dip_ids = context.get("command_for_de", {}).get("dip_chain_to_execute", [])
        filtered_dips = {
            dip_id: assets["dips_catalog"][dip_id]
            for dip_id in dip_ids
            if dip_id in assets["dips_catalog"]
        }
        return {
            **assets,
            "dips_catalog": filtered_dips
        }

    # 其他节点：加载全部资产（或根据需要进一步过滤）
    return assets
```

---

### 2.4 状态管理设计 (agent/state/types.py)

#### SalesState 完整定义

```python
from typing import TypedDict, List, Dict, Any, Optional, Annotated
from langgraph.graph import add_messages

class SalesState(TypedDict):
    """销售对话状态"""

    # ===== 核心状态 =====
    role: str  # 角色 ID（role0/role1）
    messages: Annotated[List[Dict[str, Any]], add_messages]  # 对话历史
    external_objective_facts: Optional[Dict[str, Any]]  # 外部客观事实（只读，防止对话串改）

    # ===== AE1 输出 =====
    intent: Optional[str]  # 主要意图 ID
    signals: Optional[Dict[str, Any]]  # 完整的 AE1Output
    ae1_emergent_signals: Optional[List[Dict[str, Any]]]  # 涌现信号列表

    # ===== AE2 输出 =====
    user_profile: Optional[Dict[str, Any]]  # 用户档案
    transaction_facts: Optional[Dict[str, Any]]  # 交易事实

    # ===== AE3 输出 =====
    journey_stage: Optional[str]  # 当前生命周期阶段
    phase_id: Optional[str]  # 当前子阶段
    archetype: Optional[str]  # 情境包 ID（废弃，使用 context_package_id）
    context_snapshot: Optional[Dict[str, Any]]  # 完整的 AE3Output
    ae3_emergent_context: Optional[Dict[str, Any]]  # 涌现情境
    context_package_id: Optional[str]  # 情境包 ID（顶层字段供 DE 消费）

    # ===== SC 输出 =====
    strategy: Optional[Dict[str, Any]]  # 完整的 SCOutput
    sc_emergent_plan: Optional[Dict[str, Any]]  # 涌现策略

    # ===== DE 输出 =====
    reply: Optional[str]  # 最终回复（拼接后的字符串）
    content_foreign: Optional[List[str]]  # 西班牙语消息列表（1-4 条）
    de_emergent_scaffold: Optional[Dict[str, Any]]  # 涌现 DIP 脚手架

    # ===== 元数据 =====
    current_timestamp: Optional[str]  # 当前时间戳（ISO 8601）
    is_fresh_user: Optional[bool]  # 是否为新用户（首次对话）

    # ===== 历史记录 =====
    dip_execution_history: Optional[List[Dict[str, Any]]]  # DIP 执行历史（用于反重复检测）
```

#### Reducer 设计

```python
def messages_reducer(existing: List[Dict], new: List[Dict]) -> List[Dict]:
    """
    消息 Reducer：追加新消息到历史

    Args:
        existing: 现有消息列表
        new: 新消息列表

    Returns:
        合并后的消息列表
    """
    return existing + new

def dip_execution_history_reducer(
    existing: Optional[List[Dict]],
    new: Optional[List[Dict]]
) -> List[Dict]:
    """
    DIP 执行历史 Reducer：追加新执行记录

    保留最近 10 轮的执行历史（用于反重复检测）
    """
    if existing is None:
        existing = []
    if new is None:
        new = []

    combined = existing + new
    # 只保留最近 10 轮
    return combined[-10:]
```

#### 状态初始化

```python
def init_state(
    role: str,
    messages: List[Dict[str, str]],
    is_fresh_user: bool = False
) -> SalesState:
    """
    初始化销售对话状态

    Args:
        role: 角色 ID
        messages: 初始消息列表（通常包含首条用户消息）
        is_fresh_user: 是否为新用户

    Returns:
        初始化的 SalesState
    """
    return {
        "role": role,
        "messages": messages,
        "current_timestamp": datetime.now().isoformat(),
        "is_fresh_user": is_fresh_user,
        # 其他字段保持 None/空
        "intent": None,
        "signals": None,
        "ae1_emergent_signals": [],
        "user_profile": None,
        "transaction_facts": None,
        "journey_stage": None,
        "phase_id": None,
        "archetype": None,
        "context_snapshot": None,
        "ae3_emergent_context": None,
        "context_package_id": "CP_STANDARD",  # 默认情境包
        "strategy": None,
        "sc_emergent_plan": None,
        "reply": None,
        "content_foreign": [],
        "de_emergent_scaffold": None,
        "dip_execution_history": []
    }
```

---

## 3. 节点详细设计

### 3.1 AE1 节点设计

#### 输入输出接口

```python
# 输入（从 SalesState 提取）
{
    "is_fresh_user": bool,
    "full_conversation_history": List[Dict],
    "latest_message": Dict,
    "current_timestamp": str
}

# 输出（AE1Output）
{
    "primary_signal": {
        "type": "USER_INTENT" | "RISK" | "SYSTEM_EVENT",
        "id": str,  # ACT_*
        "priority": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",
        "description": str,
        "is_emergent": bool
    },
    "is_repetitive_signal": bool,
    "basis_for_judgment": str
}
```

#### 核心算法流程

```python
def ae1_node(state: SalesState) -> SalesState:
    """
    AE1 节点：意图识别与信号检测

    执行流程：
    1. 新用户检查（步骤 0）
    2. 准备输入变量
    3. 渲染提示词
    4. 调用 Function Calling
    5. 更新状态
    """
    # 步骤 0：新用户检查
    if state.get("is_fresh_user"):
        return {
            **state,
            "intent": "ACT_CONSULT_FLOW_START",
            "signals": {
                "primary_signal": {
                    "type": "USER_INTENT",
                    "id": "ACT_CONSULT_FLOW_START",
                    "priority": "HIGH",
                    "description": "用户发起首次对话",
                    "is_emergent": False
                },
                "is_repetitive_signal": False,
                "basis_for_judgment": "is_fresh_user=True，强制设定开场信号"
            },
            "ae1_emergent_signals": []
        }

    # 步骤 1-2：准备输入
    variables = {
        "is_fresh_user": state.get("is_fresh_user", False),
        "full_conversation_history": state.get("messages", []),
        "latest_message": state["messages"][-1] if state.get("messages") else None,
        "current_timestamp": state.get("current_timestamp", datetime.now().isoformat())
    }

    # 步骤 3：渲染提示词
    prompt = prompt_store.render(
        node="ae1",
        role=state["role"],
        variables=variables
    )

    # 步骤 4：调用 Function Calling
    output: AE1Output = generate_structured_data(
        llm_client=llm_client,
        system_prompt=prompt["system"],
        user_prompt=prompt["user"],
        output_model=AE1Output
    )

    # 步骤 5：更新状态
    return {
        **state,
        "intent": output.primary_signal.id,
        "signals": output.model_dump(),
        "ae1_emergent_signals": (
            [output.primary_signal.model_dump()]
            if output.primary_signal.is_emergent
            else []
        )
    }
```

#### 错误处理

```python
try:
    output = generate_structured_data(...)
except StructuredCallError as e:
    logger.error(f"AE1 Function Calling 失败: {e}")
    # 降级策略：返回默认信号
    return {
        **state,
        "intent": "ACT_SUPPORT_SIGNAL_GENERIC",
        "signals": {"error": str(e)},
        "ae1_emergent_signals": []
    }
except ValidationError as e:
    logger.error(f"AE1 输出校验失败: {e}")
    raise
```

---

### 3.2 SC 节点设计

#### 核心算法流程（重点：反重复检测）

```python
def sc_node(state: SalesState) -> SalesState:
    """
    SC 节点：策略选择与 Chain 匹配

    执行流程：
    1. 准备输入变量
    2. 渲染提示词
    3. 调用 Function Calling
    4. 提取 DIP 执行历史（用于反重复检测）
    5. 更新状态
    """
    # 步骤 1：准备输入
    variables = {
        "full_conversation_history": state.get("messages", []),
        "ae1_intelligence_package": state.get("signals", {}),
        "ae2_contextual_dossier": {
            "user_profile": state.get("user_profile", {}),
            "transaction_facts": state.get("transaction_facts", {})
        },
        "ae3_sales_process_snapshot": state.get("context_snapshot", {}),
        "current_timestamp": state.get("current_timestamp", datetime.now().isoformat()),
        "dip_execution_history": state.get("dip_execution_history", [])  # 传入历史
    }

    # 步骤 2-3：渲染 & 调用
    prompt = prompt_store.render(node="sc", role=state["role"], variables=variables)
    output: SCOutput = generate_structured_data(
        llm_client=llm_client,
        system_prompt=prompt["system"],
        user_prompt=prompt["user"],
        output_model=SCOutput
    )

    # 步骤 4：提取当前 DIP 链（用于记录到执行历史）
    if output.response_type == "COMMAND_DISPATCH" and output.command_for_de:
        current_dips = output.command_for_de.dip_chain_to_execute
        execution_record = {
            "turn_id": len(state.get("messages", [])),
            "timestamp": state.get("current_timestamp"),
            "executed_dips": current_dips
        }
    else:
        execution_record = None

    # 步骤 5：更新状态
    return {
        **state,
        "strategy": output.model_dump(),
        "sc_emergent_plan": (
            output.command_for_de.model_dump()
            if output.response_type == "COMMAND_DISPATCH"
            else None
        ),
        "dip_execution_history": (
            state.get("dip_execution_history", []) + [execution_record]
            if execution_record
            else state.get("dip_execution_history", [])
        )
    }
```

---

### 3.3 DE 节点设计

#### 核心算法流程（重点：Top-N 注入 + 情境感知演绎）

```python
def de_node(state: SalesState) -> SalesState:
    """
    DE 节点：对话演绎

    执行流程：
    1. 静默检查
    2. 准备输入变量（包含 Top-N 过滤的 DIPs）
    3. 渲染提示词
    4. 调用 Function Calling
    5. 更新状态
    """
    # 步骤 0：静默检查
    strategy = state.get("strategy", {})
    if strategy.get("response_type") == "SILENT_RESPONSE":
        return {
            **state,
            "content_foreign": [],
            "reply": ""
        }

    # 步骤 1：准备输入（Top-N 注入）
    command_for_de = strategy.get("command_for_de", {})

    variables = {
        "full_conversation_history": state.get("messages", []),
        "latest_message": state["messages"][-1] if state.get("messages") else None,
        "command_for_de": command_for_de,
        "ae2_contextual_dossier": {
            "user_profile": state.get("user_profile", {}),
            "transaction_facts": state.get("transaction_facts", {})
        },
        "context_package_id": state.get("context_package_id", "CP_STANDARD"),
        "user_emotional_state": (
            state.get("context_snapshot", {})
            .get("context_insight", {})
            .get("user_emotional_state", "NEUTRAL")
        ),
        "trust_indicator": (
            state.get("context_snapshot", {})
            .get("context_insight", {})
            .get("trust_indicator", "MEDIUM")
        ),
        "urgency_indicator": (
            state.get("context_snapshot", {})
            .get("context_insight", {})
            .get("urgency_indicator", "MEDIUM")
        )
    }

    # 步骤 2-3：渲染 & 调用（PromptStore 内部会进行 Top-N 过滤）
    prompt = prompt_store.render(
        node="de",
        role=state["role"],
        variables=variables
    )

    output: DEOutput = generate_structured_data(
        llm_client=llm_client,
        system_prompt=prompt["system"],
        user_prompt=prompt["user"],
        output_model=DEOutput
    )

    # 步骤 4：更新状态
    return {
        **state,
        "content_foreign": output.content_foreign,
        "reply": "\n\n".join(output.content_foreign)
    }
```

---

## 4. 提示词系统设计

### 4.1 文件组织结构

```
prompts/
├── _shared_protocols/
│   ├── system_core_data_protocol.md
│   └── temporal_protocol.md
├── core/
│   ├── ae1/
│   │   ├── 1_identity.md
│   │   ├── 2_mission.md
│   │   ├── 3_boundaries.md
│   │   ├── 4_methodology.md
│   │   ├── 5_io_contract.md
│   │   ├── 6_quality_checklist.md
│   │   ├── 7_activation.md
│   │   ├── ae1.manifest.yaml
│   │   └── protocols/
│   │       ├── FC_Request_Framework.md
│   │       ├── Loop_Prevention_Rules.md
│   │       └── Emergent_Signal_Construction_Protocol.md
│   ├── ae2/
│   ├── ae3/
│   ├── sc/
│   └── de/
├── roles/
│   ├── role0/
│   │   ├── params/
│   │   │   ├── card1_identity.json
│   │   │   ├── card2_products.json
│   │   │   ├── card3_ops.json
│   │   │   ├── card4_perception.json
│   │   │   └── card5_engagement.json
│   │   ├── asset/
│   │   │   ├── actions.json
│   │   │   ├── chains.json
│   │   │   ├── dips.json
│   │   │   ├── playbooks.json
│   │   │   ├── lifecycleMap.json
│   │   │   └── milestones.json
│   │   └── overlays/
│   │       └── ae1.override.yaml (可选)
│   └── role1/
├── schemas/
│   ├── io/
│   │   ├── ae1.output.schema.json
│   │   ├── ae2.output.schema.json
│   │   ├── ae3.output.schema.json
│   │   ├── sc.output.schema.json
│   │   └── de.output.schema.json
│   ├── dip.schema.json
│   ├── chain.schema.json
│   ├── playbook.schema.json
│   ├── action.schema.json
│   └── milestone.schema.json
└── scripts/
    ├── gen_io_schema.py
    ├── validate_assets.py
    └── validate_emergence.py
```

### 4.2 Manifest 设计

```yaml
# prompts/core/ae1/ae1.manifest.yaml

# 节点标识
node_id: ae1
node_name: "意图识别与信号检测"
protocol_version: "2.0"

# 片段组装顺序
fragment_order:
  - 1_identity
  - 2_mission
  - 3_boundaries
  - 4_methodology
  - 5_io_contract
  - 6_quality_checklist
  - 7_activation

# 共享协议（按顺序插入）
shared_protocols:
  - system_core_data_protocol
  - temporal_protocol

# 节点特定协议
node_protocols:
  - FC_Request_Framework
  - Loop_Prevention_Rules
  - Emergent_Signal_Construction_Protocol

# 协议插入位置
protocol_insertion:
  shared_protocols:
    after: 2_mission  # 在 mission 之后插入
  node_protocols:
    after: 4_methodology  # 在 methodology 之后插入

# 变量定义
variables:
  required:
    - is_fresh_user
    - full_conversation_history
    - latest_message
    - current_timestamp
  optional:
    - actions_catalog  # 自动注入

# 推理参数（默认值）
inference_params:
  temperature: 0.7
  max_tokens: 12000

# 角色覆写支持
allow_role_override: true
```

### 4.3 变量注入策略

#### 自动注入（PromptStore 内部）

```python
def _prepare_auto_inject_vars(self, role: str, node: str) -> Dict:
    """
    准备自动注入的变量

    Returns:
        {
            "role_identity": {...},
            "products_services": {...},
            "ops_config": {...},
            "cust_perception": {...},
            "proactive_engagement": {...},
            "actions_catalog": [...],
            "chains_catalog": [...],
            "dips_catalog": {...},
            "playbooks": [...],
            "lifecycle_map": {...},
            "milestones": [...]
        }
    """
    role_path = self.root / "roles" / role

    return {
        # 角色参数（5 张卡片）
        "role_identity": self._load_json(role_path / "params" / "card1_identity.json"),
        "products_services": self._load_json(role_path / "params" / "card2_products.json"),
        "ops_config": self._load_json(role_path / "params" / "card3_ops.json"),
        "cust_perception": self._load_json(role_path / "params" / "card4_perception.json"),
        "proactive_engagement": self._load_json(role_path / "params" / "card5_engagement.json"),

        # 资产目录
        "actions_catalog": self._load_json(role_path / "asset" / "actions.json"),
        "chains_catalog": self._load_json(role_path / "asset" / "chains.json"),
        "dips_catalog": self._load_json(role_path / "asset" / "dips.json"),
        "playbooks": self._load_json(role_path / "asset" / "playbooks.json"),
        "lifecycle_map": self._load_json(role_path / "asset" / "lifecycleMap.json"),
        "milestones": self._load_json(role_path / "asset" / "milestones.json")
    }
```

---

## 5. LangGraph 主图设计

### 5.1 主图拓扑（并行执行 AE1/AE2/AE3）

```python
from langgraph.graph import StateGraph, END, START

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

#### 并行执行说明

**LangGraph 并行语义**：
- 当多个边指向同一个节点（如 ae1/ae2/ae3 → sc），LangGraph 会等待所有前置节点完成后再执行 SC
- 执行顺序：
  1. START → [AE1, AE2, AE3] 同时启动
  2. 等待 max(AE1_time, AE2_time, AE3_time)
  3. SC 执行（此时 state 已包含 AE1/AE2/AE3 的全部输出）
  4. DE 执行
  5. END

**注意事项**：
- 确保 AE1/AE2/AE3 之间没有共享可变状态（通过 Reducer 机制保证）
- SC 必须正确消费 AE1/AE2/AE3 的全部输出字段
- 如果任一节点失败，整个图执行失败（可通过错误处理策略降级）

### 5.2 条件分支（涌现机制，可选）

```python
# 如需启用涌现机制，添加条件边

def should_trigger_ae1_emergence(state: SalesState) -> str:
    """判断是否触发 AE1 涌现"""
    if state.get("ae1_emergent_signals"):
        return "ae1_emergence"
    return "ae2"

# 添加涌现子图节点
graph.add_node("ae1_emergence", ae1_emergence_subgraph)

# 修改边
graph.add_conditional_edges(
    "ae1",
    should_trigger_ae1_emergence,
    {
        "ae1_emergence": "ae1_emergence",
        "ae2": "ae2"
    }
)
graph.add_edge("ae1_emergence", "ae2")
```

### 5.3 状态快照与检查点

```python
# 启用检查点（可选，用于调试和恢复）
from langgraph.checkpoint.memory import MemorySaver

checkpointer = MemorySaver()
agent = graph.compile(checkpointer=checkpointer)

# 使用
result = agent.invoke(
    state,
    config={"configurable": {"thread_id": "conversation_123"}}
)
```

---

## 6. 数据模型设计

### 6.1 基础数据模型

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

### 6.2 资产数据模型

#### DIP 模型

```python
class DIP(BaseModel):
    """对话意图片段"""
    id: str  # DIP_<STAGE>_<ACTION>
    description: str
    must_say: List[MustSay]
    power_phrases: List[PowerPhrase]
    format: Format
    context_adaptation: Dict[str, ContextAdaptation]

class MustSay(BaseModel):
    """必须说的要点"""
    point: str
    requirement: str
    why_critical: str

class PowerPhrase(BaseModel):
    """金句"""
    text: str
    guide: str

class Format(BaseModel):
    """格式控制"""
    pacing: Literal["quick", "moderate", "slow"]
    message_count: int
    protocol: str  # whatsapp_standard

class ContextAdaptation(BaseModel):
    """情境微调"""
    adjustment: str  # 调整策略描述
```

#### Chain 模型

```python
class Chain(BaseModel):
    """战术链"""
    id: str  # CHAIN_<STAGE>_<ACTION>
    description: str
    dips: List[str]  # DIP ID 列表
    mmids: List[str]  # MMID 列表
    trigger: str  # 触发描述
```

#### Playbook 模型

```python
class Playbook(BaseModel):
    """剧本"""
    id: str  # PLAY_<STAGE>_<ACTION>
    description: str
    trigger: Trigger
    chain: str  # Chain ID

class Trigger(BaseModel):
    """触发条件"""
    actions: List[str]  # Action ID 列表（或）
    requires: List[str]  # 前置 Milestone ID 列表（与）
    blocks: List[str]  # 阻断 Milestone ID 列表（与）
```

---

## 7. 错误处理策略

### 7.1 异常分类

```python
# 基础异常类
class AgentError(Exception):
    """Agent 系统错误基类"""
    pass

# LLM 相关错误
class LLMError(AgentError):
    """LLM 调用错误"""
    pass

class LLMTimeoutError(LLMError):
    """LLM 超时"""
    pass

class LLMRateLimitError(LLMError):
    """LLM 限流"""
    pass

# Function Calling 相关错误
class StructuredCallError(AgentError):
    """Function Calling 错误"""
    pass

# 提示词相关错误
class PromptError(AgentError):
    """提示词加载/渲染错误"""
    pass

class MissingVariableError(PromptError):
    """缺少必填变量"""
    pass

# 节点相关错误
class NodeError(AgentError):
    """节点执行错误"""
    pass
```

### 7.2 重试机制

```python
def retry_with_backoff(func, max_retries=3, backoff_factor=2):
    """
    指数退避重试装饰器

    Args:
        func: 要重试的函数
        max_retries: 最大重试次数
        backoff_factor: 退避因子
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except LLMRateLimitError:
                if attempt == max_retries - 1:
                    raise
                wait_time = backoff_factor ** attempt
                logger.warning(f"遇到限流，等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
            except LLMTimeoutError:
                if attempt == max_retries - 1:
                    raise
                logger.warning(f"请求超时，重试第 {attempt + 1} 次...")
        raise LLMError("达到最大重试次数")
    return wrapper
```

### 7.3 降级策略

```python
def ae1_node_with_fallback(state: SalesState) -> SalesState:
    """
    AE1 节点（带降级策略）

    降级策略：
    1. Function Calling 失败 → 返回默认信号 ACT_SUPPORT_SIGNAL_GENERIC
    2. Pydantic 校验失败 → 抛出异常（不降级，因为数据结构错误）
    """
    try:
        return ae1_node(state)
    except StructuredCallError as e:
        logger.error(f"AE1 Function Calling 失败，使用降级策略: {e}")
        return {
            **state,
            "intent": "ACT_SUPPORT_SIGNAL_GENERIC",
            "signals": {
                "primary_signal": {
                    "type": "USER_INTENT",
                    "id": "ACT_SUPPORT_SIGNAL_GENERIC",
                    "priority": "MEDIUM",
                    "description": "无法识别意图，使用通用信号",
                    "is_emergent": False
                },
                "is_repetitive_signal": False,
                "basis_for_judgment": f"降级策略（错误: {e}）"
            },
            "ae1_emergent_signals": []
        }
    except ValidationError as e:
        logger.error(f"AE1 输出校验失败: {e}")
        raise NodeError(f"AE1 节点失败: {e}") from e
```

---

## 8. 性能优化策略

### 8.1 Top-N 注入优化

**问题**：角色资产可能包含数百个 DIPs/Chains/Playbooks，全部注入会超出上下文窗口。

**解决方案**：按需加载

```python
# DE 节点优化
def _filter_dips_for_de(
    dips_catalog: Dict,
    dip_chain: List[str]
) -> Dict:
    """
    只加载 dip_chain 中的 DIPs

    Args:
        dips_catalog: 完整 DIPs 目录
        dip_chain: 要执行的 DIP ID 列表

    Returns:
        过滤后的 DIPs 目录
    """
    return {
        dip_id: dips_catalog[dip_id]
        for dip_id in dip_chain
        if dip_id in dips_catalog
    }

# 在 PromptStore.render 中应用
if node == "de":
    command_for_de = variables.get("command_for_de", {})
    dip_chain = command_for_de.get("dip_chain_to_execute", [])
    all_variables["dips_catalog"] = _filter_dips_for_de(
        all_variables["dips_catalog"],
        dip_chain
    )
```

### 8.2 提示词缓存优化

**策略**：基于文件 mtime 的缓存失效

```python
def _is_cache_valid(self, node: str, role: str, cached_mtime: float) -> bool:
    """
    检查缓存是否有效

    Args:
        node: 节点名称
        role: 角色 ID
        cached_mtime: 缓存的最大 mtime

    Returns:
        True 如果缓存有效
    """
    current_mtime = self._get_max_mtime(node, role)
    return current_mtime <= cached_mtime

def _get_max_mtime(self, node: str, role: str) -> float:
    """
    获取所有相关文件的最大 mtime

    检查文件：
    - core/{node}/*.md
    - core/{node}/protocols/*.md
    - roles/{role}/params/*.json
    - roles/{role}/asset/*.json
    """
    files_to_check = []

    # 核心片段
    node_path = self.root / "core" / node
    files_to_check.extend(node_path.glob("*.md"))
    files_to_check.extend((node_path / "protocols").glob("*.md"))

    # 角色文件
    role_path = self.root / "roles" / role
    files_to_check.extend((role_path / "params").glob("*.json"))
    files_to_check.extend((role_path / "asset").glob("*.json"))

    return max(f.stat().st_mtime for f in files_to_check if f.exists())
```

### 8.3 并行执行（已实现）

**默认设计**：AE1/AE2/AE3 并行执行

```python
# AE1/AE2/AE3 并行启动（已在主图中实现）
graph.add_edge(START, "ae1")
graph.add_edge(START, "ae2")
graph.add_edge(START, "ae3")

# 汇聚到 SC
graph.add_edge("ae1", "sc")
graph.add_edge("ae2", "sc")
graph.add_edge("ae3", "sc")
```

**性能对比**：

| 方案 | AE1 | AE2 | AE3 | 总耗时 | 说明 |
|------|-----|-----|-----|--------|------|
| 串行（假设）| 0.8s | 0.7s | 0.9s | 2.4s | ae1 → ae2 → ae3（顺序执行）|
| 并行（默认）| 0.8s | 0.7s | 0.9s | **0.9s** | [ae1, ae2, ae3] 同时执行 |

**加速比**：2.67x（理论值，实际取决于 LLM API 响应时间）

**进一步优化方向**（可选）：
- **批量调用优化**：如果 LLM 支持批量请求，可以将 AE1/AE2/AE3 的请求合并为一次批量调用
- **预热策略**：在用户输入前预加载提示词模板和角色资产到内存
- **结果缓存**：对于相同的输入（如重复消息），缓存 AE1/AE2/AE3 的输出

---

## 9. 测试策略

### 9.1 单元测试

#### Pydantic 模型测试

```python
def test_ae1_output_validation():
    """测试 AE1Output 模型校验"""
    # 正常情况
    valid_data = {
        "primary_signal": {
            "type": "USER_INTENT",
            "id": "ACT_CONSULT_FLOW_START",
            "priority": "HIGH",
            "description": "用户发起首次对话",
            "is_emergent": False
        },
        "is_repetitive_signal": False,
        "basis_for_judgment": "用户发送了首条消息"
    }
    output = AE1Output(**valid_data)
    assert output.primary_signal.id == "ACT_CONSULT_FLOW_START"

    # 异常情况：缺少必填字段
    invalid_data = {"primary_signal": {}}
    with pytest.raises(ValidationError):
        AE1Output(**invalid_data)
```

#### Function Calling 测试

```python
@patch("agent.tools.llm_client.ChatClient.chat")
def test_generate_structured_data(mock_chat):
    """测试 Function Calling 机制"""
    # Mock LLM 返回
    mock_chat.return_value = MagicMock(
        choices=[MagicMock(
            message=MagicMock(
                tool_calls=[MagicMock(
                    function=MagicMock(
                        arguments='{"primary_signal": {...}, ...}'
                    )
                )]
            )
        )]
    )

    output = generate_structured_data(
        llm_client=mock_client,
        system_prompt="...",
        user_prompt="...",
        output_model=AE1Output
    )

    assert isinstance(output, AE1Output)
    assert output.primary_signal.id != ""
```

### 9.2 集成测试

```python
def test_ae_nodes_independently():
    """测试 AE 节点独立执行（注意：实际运行时 AE1/AE2/AE3 是并行的）"""
    # 初始化状态
    state = init_state(
        role="role0",
        messages=[{"role": "user", "content": "Hola"}],
        is_fresh_user=True
    )

    # 测试 AE1（独立测试）
    state_after_ae1 = ae1_node(state)
    assert "intent" in state_after_ae1
    assert state_after_ae1["intent"] == "ACT_CONSULT_FLOW_START"

    # 测试 AE2（独立测试）
    state_after_ae2 = ae2_node(state)
    assert "user_profile" in state_after_ae2
    assert "transaction_facts" in state_after_ae2
    
    # 测试 AE3（独立测试）
    state_after_ae3 = ae3_node(state)
    assert "journey_stage" in state_after_ae3
```

### 9.3 端到端测试

```python
def test_agent_end_to_end_new_user():
    """测试新用户完整流程"""
    state = init_state(
        role="role0",
        messages=[{"role": "user", "content": "Hola"}],
        is_fresh_user=True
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

    # 验证西班牙语（简单检查）
    assert any(word in result["content_foreign"][0].lower()
               for word in ["hola", "buenos", "doctor", "ayuda"])
```

### 9.4 Mock 策略

```python
@pytest.fixture
def mock_llm_client():
    """Mock LLM 客户端"""
    client = MagicMock(spec=ChatClient)
    # 预定义返回值
    client.chat.return_value = MagicMock(...)
    return client

@pytest.fixture
def mock_prompt_store():
    """Mock PromptStore"""
    store = MagicMock(spec=PromptStore)
    store.render.return_value = {
        "system": "你是 AE1 分析师...",
        "user": "分析以下对话：..."
    }
    return store
```

---

## 10. 部署架构

### 10.1 配置管理

#### 环境变量 (.env)

```bash
# LLM 配置（Pydantic AI + OpenAI 兼容接口）
BAILIAN_API_KEY=your-api-key
BAILIAN_API_URL=https://bailian.dev/v1
BAILIAN_MODEL_ID=gemini-2.5-flash-nothinking

# 日志配置
LOG_LEVEL=INFO
LOG_DIR=temp/logs

# 性能配置
LLM_TIMEOUT=60
LLM_MAX_RETRIES=3
CACHE_ENABLED=true
```

#### 配置文件 (langgraph.json)

```json
{
  "graphs": {
    "agent": "agent.graph.agent:agent"
  },
  "env": ".env",
  "dependencies": [".", "../prompts"],
  "python_version": "3.10"
}
```

### 10.2 目录结构

```
.
├── .env
├── .env.example
├── pyproject.toml
├── langgraph.json
├── run.sh
├── agent/
│   ├── __init__.py
│   ├── cli.py
│   ├── graph/
│   │   ├── __init__.py
│   │   └── agent.py
│   ├── nodes/
│   │   ├── __init__.py
│   │   ├── ae1_node.py
│   │   ├── ae2_node.py
│   │   ├── ae3_node.py
│   │   ├── sc_node.py
│   │   └── de_node.py
│   ├── contracts/
│   ├── tools/
│   ├── runtime/
│   ├── promptkit/
│   ├── state/
│   └── utils/
├── prompts/
│   ├── _shared_protocols/
│   ├── core/
│   ├── roles/
│   ├── schemas/
│   └── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
└── temp/
    ├── logs/
    └── emergence/
```

### 10.3 日志系统

```python
import logging
from pathlib import Path
from datetime import datetime

def setup_logging(log_level: str = "INFO", log_dir: str = "temp/logs"):
    """
    配置日志系统

    Args:
        log_level: 日志级别
        log_dir: 日志目录
    """
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    log_file = Path(log_dir) / f"{datetime.now().strftime('%Y-%m-%d')}.log"

    logging.basicConfig(
        level=getattr(logging, log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )

    # 为关键模块设置独立 logger
    logging.getLogger("agent.tools.llm_client").setLevel(logging.DEBUG)
    logging.getLogger("agent.runtime.structured_call").setLevel(logging.DEBUG)
```

### 10.4 CLI 工具

```python
# agent/cli.py

import argparse
from agent.graph.agent import agent
from agent.state.types import init_state

def main():
    """CLI 主入口"""
    parser = argparse.ArgumentParser(description="Rika Sales Assistant CLI")
    parser.add_argument("--role", required=True, help="角色 ID (role0/role1)")
    parser.add_argument("--message", help="单次消息")
    parser.add_argument("--interactive", action="store_true", help="交互模式")
    parser.add_argument("--debug", action="store_true", help="调试模式")

    args = parser.parse_args()

    # 设置日志
    log_level = "DEBUG" if args.debug else "INFO"
    setup_logging(log_level=log_level)

    if args.interactive:
        run_interactive_mode(args.role)
    else:
        run_single_message(args.role, args.message)

def run_interactive_mode(role: str):
    """交互模式"""
    print(f"=== Rika Sales Assistant ({role}) ===")
    print("输入 'exit' 退出\n")

    messages = []
    is_fresh_user = True

    while True:
        user_input = input("用户: ").strip()
        if user_input.lower() == "exit":
            break

        # 添加用户消息
        messages.append({"role": "user", "content": user_input})

        # 初始化状态
        state = init_state(
            role=role,
            messages=messages,
            is_fresh_user=is_fresh_user
        )
        is_fresh_user = False  # 首次对话后设为 False

        # 调用 agent
        try:
            result = agent.invoke(state)

            # 打印回复
            reply = result.get("content_foreign", [])
            if reply:
                print(f"\nDr. Juan:")
                for msg in reply:
                    print(f"  {msg}")
                print()

            # 更新消息历史
            for msg in reply:
                messages.append({"role": "assistant", "content": msg})

        except Exception as e:
            print(f"\n错误: {e}\n")
            logger.exception("Agent 执行失败")

def run_single_message(role: str, message: str):
    """单次消息模式"""
    if not message:
        print("错误: 必须提供 --message")
        return

    state = init_state(
        role=role,
        messages=[{"role": "user", "content": message}],
        is_fresh_user=True
    )

    result = agent.invoke(state)

    reply = result.get("content_foreign", [])
    if reply:
        print("\n回复:")
        for msg in reply:
            print(f"  {msg}")
    else:
        print("\n（静默响应）")

if __name__ == "__main__":
    main()
```

---

## 总结

本设计文档提供了系统实现的详细技术设计，包括：

1. **三层架构**：Engine Layer (节点) / Orchestration Layer (主图) / Business Layer (资产)
2. **核心组件**：LLM 客户端、Function Calling、PromptStore、状态管理
3. **节点设计**：每个节点的详细算法流程、错误处理、性能优化
4. **提示词系统**：文件组织、Manifest 设计、变量注入策略
5. **LangGraph 主图**：节点编排、条件分支、状态传递
6. **数据模型**：SalesState、Reducer、资产模型
7. **错误处理**：异常分类、重试机制、降级策略
8. **性能优化**：Top-N 注入、缓存机制、并行优化
9. **测试策略**：单元测试、集成测试、端到端测试、Mock 策略
10. **部署架构**：配置管理、目录结构、日志系统、CLI 工具

所有设计决策均基于 Legacy v5.1 系统的最佳实践和 requirements_detailed.md 的需求。

---

**版本**：v1.0
**创建日期**：2025-11-11
**状态**：待审核
