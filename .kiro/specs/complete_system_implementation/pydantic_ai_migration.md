# Pydantic AI 迁移指南

本文档说明如何将系统从 OpenAI SDK 迁移到 Pydantic AI。

---

## 核心变更

### 1. 依赖配置

**旧版（OpenAI SDK）**：
```toml
[project.dependencies]
openai = ">=1.0"
pydantic = ">=2.0"
```

**新版（Pydantic AI）**：
```toml
[project.dependencies]
pydantic-ai = ">=0.0.14"
pydantic = ">=2.0"
httpx = ">=0.27.0"
```

### 2. 环境变量配置

**旧版（.env）**：
```bash
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
OPENAI_BASE_URL=https://api.openai.com/v1  # 可选
```

**新版（.env）**：
```bash
BAILIAN_API_KEY=sk-...
BAILIAN_API_URL=https://bailian.dev/v1
BAILIAN_MODEL_ID=gemini-2.5-flash-nothinking
```

### 3. LLM 客户端实现

**旧版（agent/tools/llm_client.py）**：
```python
from openai import OpenAI
import os

class ChatClient:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL")
        )
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    def chat(self, messages, temperature=0.7, max_tokens=12000, 
             tools=None, tool_choice=None):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            tool_choice=tool_choice
        )
        return response
```

**新版（agent/tools/llm_client.py）**：
```python
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel
import os

def get_model():
    """获取配置的 LLM 模型"""
    api_key = os.getenv("BAILIAN_API_KEY")
    base_url = os.getenv("BAILIAN_API_URL", "https://bailian.dev/v1")
    model_id = os.getenv("BAILIAN_MODEL_ID", "gemini-2.5-flash-nothinking")
    
    # 使用 OpenAI 兼容接口
    return OpenAIModel(
        model_name=model_id,
        api_key=api_key,
        base_url=base_url
    )

def create_agent(output_type, system_prompt, deps_type=None, retries=3):
    """创建 Pydantic AI Agent"""
    model = get_model()
    
    return Agent(
        model=model,
        output_type=output_type,
        system_prompt=system_prompt,
        deps_type=deps_type,
        retries=retries
    )
```

### 4. Function Calling 机制

**旧版（agent/runtime/structured_call.py）**：
```python
def generate_structured_data(llm_client, system_prompt, user_prompt, 
                            output_model, max_retries=3):
    """使用 Function Calling 生成结构化数据"""
    
    # 1. 将 Pydantic 模型转换为 Function 定义
    function_def = {
        "type": "function",
        "function": {
            "name": "generate_structured_data",
            "description": "Generate structured data",
            "parameters": output_model.model_json_schema(),
            "strict": True
        }
    }
    
    # 2. 强制工具调用
    tool_choice = {
        "type": "function",
        "function": {"name": "generate_structured_data"}
    }
    
    # 3. 调用 LLM
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    response = llm_client.chat(
        messages=messages,
        tools=[function_def],
        tool_choice=tool_choice
    )
    
    # 4. 解析工具调用参数
    tool_call = response.choices[0].message.tool_calls[0]
    args_json = tool_call.function.arguments
    
    # 5. 校验并返回 Pydantic 对象
    return output_model.model_validate_json(args_json)
```

**新版（agent/runtime/structured_call.py）**：
```python
from pydantic_ai import Agent
from agent.tools.llm_client import get_model

def create_agent_for_node(node_name, output_model, system_prompt, 
                         deps_type=None, retries=3):
    """为节点创建 Pydantic AI Agent"""
    model = get_model()
    
    return Agent(
        model=model,
        output_type=output_model,
        system_prompt=system_prompt,
        deps_type=deps_type,
        retries=retries
    )

def run_structured_agent(agent, user_prompt, deps=None):
    """运行 Agent 并返回结构化输出"""
    result = agent.run_sync(user_prompt, deps=deps)
    
    # 记录 token 消耗
    usage = result.usage()
    logger.debug(f"Token usage: {usage}")
    
    return result.output  # 已校验的 Pydantic 对象
```

**优势**：
- ✅ 无需手动构建 Function 定义
- ✅ 无需手动解析工具调用参数
- ✅ 自动处理 Pydantic 校验错误和重试
- ✅ 更简洁的 API

### 5. 节点实现

**旧版（agent/nodes/ae1_node.py）**：
```python
from agent.tools.llm_client import ChatClient
from agent.runtime.structured_call import generate_structured_data
from agent.contracts.ae1 import AE1Output

def ae1_node(state):
    # 1. 准备变量
    variables = {
        "is_fresh_user": state.get("is_fresh_user", False),
        "full_conversation_history": state.get("messages", []),
        ...
    }
    
    # 2. 渲染提示词
    prompt = prompt_store.render(node="ae1", role=state["role"], variables=variables)
    
    # 3. 调用 Function Calling
    llm_client = ChatClient()
    output = generate_structured_data(
        llm_client=llm_client,
        system_prompt=prompt["system"],
        user_prompt=prompt["user"],
        output_model=AE1Output
    )
    
    # 4. 更新状态
    return {
        **state,
        "intent": output.primary_signal.id,
        "signals": output.model_dump(),
        ...
    }
```

**新版（agent/nodes/ae1_node.py）**：
```python
from pydantic_ai import Agent
from agent.tools.llm_client import get_model
from agent.contracts.ae1 import AE1Output

# 模块级别创建 Agent（复用）
_ae1_agent = None

def get_ae1_agent(system_prompt):
    """获取或创建 AE1 Agent"""
    global _ae1_agent
    if _ae1_agent is None:
        model = get_model()
        _ae1_agent = Agent(
            model=model,
            output_type=AE1Output,
            system_prompt=system_prompt,
            retries=3
        )
    return _ae1_agent

def ae1_node(state):
    # 1. 准备变量
    variables = {
        "is_fresh_user": state.get("is_fresh_user", False),
        "full_conversation_history": state.get("messages", []),
        ...
    }
    
    # 2. 渲染提示词
    prompt = prompt_store.render(node="ae1", role=state["role"], variables=variables)
    
    # 3. 获取 Agent 并运行
    agent = get_ae1_agent(prompt["system"])
    result = agent.run_sync(prompt["user"])
    output: AE1Output = result.output
    
    # 4. 记录 token 消耗
    logger.debug(f"AE1 token usage: {result.usage()}")
    
    # 5. 更新状态
    return {
        **state,
        "intent": output.primary_signal.id,
        "signals": output.model_dump(),
        ...
    }
```

**优势**：
- ✅ Agent 可复用，提升性能
- ✅ 代码更简洁，减少样板代码
- ✅ 自动处理重试和错误

### 6. 依赖注入（可选，用于工具调用）

如果节点需要访问外部依赖（如数据库、API 客户端），可以使用 Pydantic AI 的依赖注入：

```python
from dataclasses import dataclass
from pydantic_ai import Agent, RunContext

@dataclass
class NodeDeps:
    """节点依赖"""
    db_client: DatabaseClient
    api_client: APIClient

agent = Agent(
    model=get_model(),
    output_type=AE1Output,
    deps_type=NodeDeps,
    system_prompt="..."
)

@agent.tool
async def fetch_user_data(ctx: RunContext[NodeDeps], user_id: int) -> dict:
    """从数据库获取用户数据"""
    return await ctx.deps.db_client.get_user(user_id)

# 运行时传入依赖
deps = NodeDeps(db_client=db, api_client=api)
result = agent.run_sync("...", deps=deps)
```

### 7. 测试

**旧版（使用 Mock）**：
```python
from unittest.mock import MagicMock, patch

@patch("agent.tools.llm_client.ChatClient")
def test_ae1_node(mock_client):
    # Mock LLM 响应
    mock_response = MagicMock()
    mock_response.choices[0].message.tool_calls[0].function.arguments = '{"primary_signal": {...}}'
    mock_client.return_value.chat.return_value = mock_response
    
    # 测试节点
    result = ae1_node(state)
    assert result["intent"] == "ACT_CONSULT_FLOW_START"
```

**新版（使用 TestModel）**：
```python
from pydantic_ai.models.test import TestModel
from pydantic_ai import models

def test_ae1_node():
    # 阻止真实 API 调用
    models.ALLOW_MODEL_REQUESTS = False
    
    # 使用 TestModel 覆盖
    with agent.override(model=TestModel()):
        result = ae1_node(state)
        assert result["intent"] == "ACT_CONSULT_FLOW_START"
        assert result.usage().requests == 1
```

**优势**：
- ✅ 无需复杂的 Mock 设置
- ✅ TestModel 自动生成合理的响应
- ✅ 可以验证 token 消耗和请求次数

---

## 迁移清单

### 第一阶段：基础设施

- [ ] 更新 `pyproject.toml`：添加 `pydantic-ai` 依赖
- [ ] 更新 `.env.example`：使用 BAILIAN_* 环境变量
- [ ] 实现 `agent/tools/llm_client.py`：使用 Pydantic AI
- [ ] 实现 `agent/runtime/structured_call.py`：使用 Pydantic AI Agent

### 第二阶段：节点迁移

- [ ] 迁移 `agent/nodes/ae1_node.py`
- [ ] 迁移 `agent/nodes/ae2_node.py`
- [ ] 迁移 `agent/nodes/ae3_node.py`
- [ ] 迁移 `agent/nodes/sc_node.py`
- [ ] 迁移 `agent/nodes/de_node.py`

### 第三阶段：测试更新

- [ ] 更新单元测试：使用 TestModel
- [ ] 更新集成测试
- [ ] 验证端到端流程

---

## 常见问题

### Q1: Pydantic AI 是否支持流式输出？

**A**: 是的，使用 `agent.run_stream()` 方法：

```python
async with agent.run_stream('What is the capital of France?') as response:
    async for text in response.stream_text():
        print(text)
```

### Q2: 如何处理多个输出类型？

**A**: 使用 Union 类型：

```python
from pydantic import BaseModel

class StructuredOutput(BaseModel):
    data: dict

agent = Agent(
    model=get_model(),
    output_type=[StructuredOutput, str],  # 可以返回结构化数据或纯文本
    system_prompt="..."
)
```

### Q3: 如何访问消息历史？

**A**: 使用 `result.all_messages()` 和 `result.new_messages()`：

```python
result1 = agent.run_sync('Tell me a joke.')
messages = result1.all_messages()  # 获取完整历史

# 继续对话
result2 = agent.run_sync(
    'Can you explain it?',
    message_history=result1.new_messages()
)
```

### Q4: 如何配置重试策略？

**A**: 在创建 Agent 时配置 `retries` 参数：

```python
agent = Agent(
    model=get_model(),
    output_type=AE1Output,
    retries=3,  # 最多重试 3 次
    system_prompt="..."
)
```

### Q5: 如何切换不同的 LLM 提供商？

**A**: 修改 `agent/tools/llm_client.py` 中的 `get_model()` 函数：

```python
# OpenAI
from pydantic_ai.models.openai import OpenAIModel
model = OpenAIModel('gpt-4o', api_key='...')

# Anthropic
from pydantic_ai.models.anthropic import AnthropicModel
model = AnthropicModel('claude-3-5-sonnet-latest', api_key='...')

# Google Gemini
model = 'google-gla:gemini-1.5-flash'

# 自定义 OpenAI 兼容接口（当前使用）
model = OpenAIModel(
    model_name='gemini-2.5-flash-nothinking',
    api_key=os.getenv('BAILIAN_API_KEY'),
    base_url=os.getenv('BAILIAN_API_URL')
)
```

---

## 参考资料

- [Pydantic AI 官方文档](https://ai.pydantic.dev/)
- [Pydantic AI GitHub](https://github.com/pydantic/pydantic-ai)
- [docs/pydantic_ai.md](../docs/pydantic_ai.md)（本项目整理的 API 参考）

---

**版本**：v1.0  
**创建日期**：2025-11-11  
**状态**：待审核
