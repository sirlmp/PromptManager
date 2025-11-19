# FastAPI + Redis + Kafka 架构升级设计文档

## 1. Overview

### 1.1 设计目标

本设计旨在为现有的 LangGraph 多代理销售系统添加高性能的 Web API 层、分布式缓存层和异步消息队列，实现以下目标：

1. **高并发支持**：通过 FastAPI + Redis 支持 1000+ QPS 的并发请求
2. **异步解耦**：通过 Kafka 实现 Web 层与 Agent 处理层的解耦
3. **水平扩展**：支持 FastAPI 和 Worker 的独立水平扩展
4. **向后兼容**：保持与现有 LangGraph Agent 系统 100% 兼容
5. **数据一致性**：通过 Redis + PostgreSQL 双层存储确保数据一致性

### 1.2 架构原则

- **最小侵入**：不修改现有 LangGraph Agent 的核心逻辑
- **渐进式升级**：支持 CLI 和 API 模式共存
- **故障隔离**：Web 层、Worker 层、数据层相互隔离
- **可观测性**：全链路追踪、结构化日志、性能指标

---

## 2. Architecture

### 2.1 整体架构图

```mermaid
graph TB
    Client[客户端/前端]
    LB[负载均衡器]

    subgraph "Web 层"
        API1[FastAPI Instance 1]
        API2[FastAPI Instance 2]
        API3[FastAPI Instance N]
    end

    subgraph "缓存层"
        Redis[(Redis<br/>会话状态/任务状态/热点数据)]
    end

    subgraph "消息队列"
        Kafka[Kafka<br/>Topic: agent-tasks<br/>DLQ: agent-tasks-dlq]
    end

    subgraph "Worker 层"
        Worker1[Worker 1<br/>Agent Executor]
        Worker2[Worker 2<br/>Agent Executor]
        Worker3[Worker N<br/>Agent Executor]
    end

    subgraph "Agent 系统"
        Agent[LangGraph Agent<br/>AE1/AE2/AE3 → SC → DE]
    end

    subgraph "持久化层"
        PG[(PostgreSQL<br/>会话/消息/用户画像/里程碑)]
    end

    subgraph "监控层"
        Prometheus[Prometheus]
        Grafana[Grafana]
        Jaeger[Jaeger<br/>分布式追踪]
    end

    Client --> LB
    LB --> API1
    LB --> API2
    LB --> API3

    API1 --> Redis
    API2 --> Redis
    API3 --> Redis

    API1 --> Kafka
    API2 --> Kafka
    API3 --> Kafka

    API1 --> PG
    API2 --> PG
    API3 --> PG

    Kafka --> Worker1
    Kafka --> Worker2
    Kafka --> Worker3

    Worker1 --> Agent
    Worker2 --> Agent
    Worker3 --> Agent

    Worker1 --> Redis
    Worker2 --> Redis
    Worker3 --> Redis

    Worker1 --> PG
    Worker2 --> PG
    Worker3 --> PG

    API1 -.-> Prometheus
    Worker1 -.-> Prometheus
    Prometheus --> Grafana

    API1 -.-> Jaeger
    Worker1 -.-> Jaeger
```

### 2.2 请求流程图

#### 2.2.1 异步请求流程（默认）

```mermaid
sequenceDiagram
    participant C as 客户端
    participant API as FastAPI
    participant Redis as Redis
    participant Kafka as Kafka
    participant PG as PostgreSQL
    participant Worker as Worker
    participant Agent as LangGraph Agent

    C->>API: POST /api/v1/chat<br/>{session_id, message}

    API->>Redis: 检查会话状态
    Redis-->>API: 返回会话信息

    API->>PG: 保存用户消息
    PG-->>API: message_uuid

    API->>Kafka: 发送任务消息<br/>{task_id, session_id, message}
    Kafka-->>API: ACK

    API->>Redis: 存储任务状态=pending
    Redis-->>API: OK

    API-->>C: 202 Accepted<br/>{task_id, status: "pending"}

    Note over Worker,Kafka: Worker 异步消费

    Kafka->>Worker: 拉取任务消息

    Worker->>Redis: 更新任务状态=processing

    Worker->>PG: 加载会话历史
    PG-->>Worker: messages[]

    Worker->>PG: 加载用户画像/里程碑
    PG-->>Worker: user_profile, milestones

    Worker->>Agent: 调用 agent.invoke(state)
    Agent-->>Worker: result (包含回复/画像/里程碑)

    Worker->>PG: 保存系统回复/更新画像/记录里程碑

    Worker->>Redis: 更新任务状态=completed<br/>存储结果

    Worker->>Kafka: 提交 Offset

    Note over C,API: 客户端轮询或 WebSocket

    C->>API: GET /api/v1/tasks/{task_id}
    API->>Redis: 读取任务状态和结果
    Redis-->>API: {status: "completed", result: {...}}
    API-->>C: 200 OK<br/>{status, result}
```

#### 2.2.2 同步请求流程（可选）

```mermaid
sequenceDiagram
    participant C as 客户端
    participant API as FastAPI
    participant Redis as Redis
    participant PG as PostgreSQL
    participant Agent as LangGraph Agent

    C->>API: POST /api/v1/chat?sync=true<br/>{session_id, message}

    API->>Redis: 检查会话状态
    Redis-->>API: 返回会话信息

    API->>PG: 保存用户消息
    PG-->>API: message_uuid

    API->>PG: 加载会话历史/用户画像/里程碑
    PG-->>API: state 数据

    API->>Agent: 直接调用 agent.invoke(state)
    Agent-->>API: result

    API->>PG: 保存系统回复/更新画像/里程碑

    API->>Redis: 更新会话缓存

    API-->>C: 200 OK<br/>{messages, user_profile}
```

### 2.3 数据流图

```mermaid
graph LR
    subgraph "写入路径"
        W1[API 接收消息] --> W2[写入 PostgreSQL]
        W2 --> W3[发送到 Kafka]
        W3 --> W4[Worker 消费]
        W4 --> W5[调用 Agent]
        W5 --> W6[写回 PostgreSQL]
        W6 --> W7[更新 Redis 缓存]
    end

    subgraph "读取路径"
        R1[API 接收查询] --> R2{Redis 缓存命中?}
        R2 -->|是| R3[返回缓存数据]
        R2 -->|否| R4[从 PostgreSQL 读取]
        R4 --> R5[回写 Redis]
        R5 --> R6[返回数据]
    end
```

---

## 3. Components and Interfaces

### 3.1 FastAPI Web 层

#### 3.1.1 核心职责

- 接收 HTTP 请求，验证和限流
- 管理会话状态（会话创建、恢复、关闭）
- 异步任务调度（发送到 Kafka）
- 同步调用支持（直接调用 Agent）
- 缓存管理（Redis 读写）

#### 3.1.2 API 端点设计

```python
# api/v1/chat.py

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from uuid import UUID

router = APIRouter(prefix="/api/v1", tags=["chat"])

# ===== Request/Response Models =====

class ChatRequest(BaseModel):
    """聊天请求"""
    session_id: Optional[UUID] = None  # None 表示创建新会话
    message: str = Field(..., min_length=1, max_length=2000)
    role: str = Field(default="role0", pattern="^role[0-9]+$")
    customer_id: str = Field(..., max_length=100)
    channel_id: str = Field(default="api", max_length=50)
    sync: bool = False  # 是否同步处理
    metadata: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    """聊天响应（异步模式）"""
    task_id: UUID
    session_id: UUID
    status: str  # "pending" | "processing" | "completed" | "failed"
    submitted_at: str  # ISO 8601

class ChatSyncResponse(BaseModel):
    """聊天响应（同步模式）"""
    session_id: UUID
    messages: List[Dict[str, Any]]
    user_profile: Optional[Dict[str, Any]] = None
    processing_time_ms: float

class TaskStatusResponse(BaseModel):
    """任务状态响应"""
    task_id: UUID
    session_id: UUID
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None

class SessionResponse(BaseModel):
    """会话信息响应"""
    session_id: UUID
    customer_uuid: UUID
    role: str
    created_at: str
    updated_at: str
    is_active: bool
    total_messages: int

class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str  # "healthy" | "degraded" | "unhealthy"
    services: Dict[str, str]  # {service_name: status}
    timestamp: str

# ===== Endpoints =====

@router.post("/chat", response_model=ChatResponse, status_code=202)
async def create_chat_message(
    request: ChatRequest,
    background_tasks: BackgroundTasks
) -> ChatResponse:
    """
    创建聊天消息（异步模式）

    流程：
    1. 验证/创建会话
    2. 保存用户消息到 PostgreSQL
    3. 发送任务到 Kafka
    4. 创建任务状态记录（Redis）
    5. 立即返回 task_id
    """
    pass

@router.post("/chat/sync", response_model=ChatSyncResponse, status_code=200)
async def create_chat_message_sync(
    request: ChatRequest
) -> ChatSyncResponse:
    """
    创建聊天消息（同步模式）

    流程：
    1. 验证/创建会话
    2. 保存用户消息到 PostgreSQL
    3. 直接调用 LangGraph Agent
    4. 保存系统回复到 PostgreSQL
    5. 返回完整结果

    注意：超时时间 30 秒
    """
    pass

@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: UUID) -> TaskStatusResponse:
    """
    查询任务状态

    流程：
    1. 从 Redis 读取任务状态
    2. 如果 completed，返回结果
    3. 如果 failed，返回错误信息
    """
    pass

@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: UUID) -> SessionResponse:
    """
    获取会话信息

    流程：
    1. 优先从 Redis 读取
    2. 未命中则从 PostgreSQL 读取并回写 Redis
    """
    pass

@router.get("/sessions/{session_id}/messages")
async def get_session_messages(
    session_id: UUID,
    limit: int = 50,
    offset: int = 0
) -> Dict[str, Any]:
    """
    获取会话历史消息

    流程：
    1. 从 PostgreSQL 读取（分页）
    2. 返回消息列表和总数
    """
    pass

@router.post("/sessions/{session_id}/close")
async def close_session(
    session_id: UUID,
    summary: Optional[str] = None
) -> Dict[str, str]:
    """
    关闭会话

    流程：
    1. 更新 PostgreSQL (is_active=false)
    2. 删除 Redis 缓存
    """
    pass

@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    健康检查

    检查项：
    - Redis 连接
    - PostgreSQL 连接
    - Kafka 连接
    """
    pass

@router.get("/metrics")
async def metrics():
    """
    Prometheus 格式的指标

    指标包括：
    - http_requests_total
    - http_request_duration_seconds
    - redis_cache_hit_rate
    - kafka_messages_sent_total
    - agent_processing_duration_seconds
    """
    pass
```

#### 3.1.3 中间件设计

```python
# api/middleware.py

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time
import logging
from uuid import uuid4

class TraceMiddleware(BaseHTTPMiddleware):
    """分布式追踪中间件"""
    async def dispatch(self, request: Request, call_next):
        trace_id = request.headers.get("X-Trace-ID", str(uuid4()))
        request.state.trace_id = trace_id

        response = await call_next(request)
        response.headers["X-Trace-ID"] = trace_id
        return response

class LoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        response = await call_next(request)

        duration = (time.time() - start_time) * 1000
        logging.info({
            "trace_id": getattr(request.state, "trace_id", None),
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration,
        })
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """限流中间件（基于 Redis）"""
    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host
        # 使用 Redis INCR + EXPIRE 实现滑动窗口限流
        # 限制：每分钟 60 次请求
        pass
```

#### 3.1.4 依赖注入

```python
# api/dependencies.py

from fastapi import Depends, HTTPException, Header
from typing import Optional
from uuid import UUID
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from aiokafka import AIOKafkaProducer

from database import DatabaseContextManager
from agent.graph.agent import agent

# ===== 数据库连接 =====

async def get_db() -> AsyncSession:
    """获取数据库会话"""
    async with DatabaseContextManager() as db:
        yield db

# ===== Redis 连接 =====

_redis_client: Optional[redis.Redis] = None

async def get_redis() -> redis.Redis:
    """获取 Redis 客户端"""
    global _redis_client
    if _redis_client is None:
        _redis_client = await redis.from_url(
            "redis://localhost:6379",
            encoding="utf-8",
            decode_responses=True
        )
    return _redis_client

# ===== Kafka Producer =====

_kafka_producer: Optional[AIOKafkaProducer] = None

async def get_kafka_producer() -> AIOKafkaProducer:
    """获取 Kafka Producer"""
    global _kafka_producer
    if _kafka_producer is None:
        _kafka_producer = AIOKafkaProducer(
            bootstrap_servers="localhost:9092"
        )
        await _kafka_producer.start()
    return _kafka_producer

# ===== Agent 实例 =====

def get_agent():
    """获取 LangGraph Agent 实例"""
    return agent

# ===== 认证 =====

async def verify_api_key(x_api_key: str = Header(...)) -> str:
    """验证 API Key"""
    # 从数据库或环境变量验证 API Key
    if x_api_key != "valid_key":
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return x_api_key
```

---

### 3.2 Redis 缓存层

#### 3.2.1 数据结构设计

```python
# cache/schemas.py

from typing import Literal, Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime

# ===== 缓存键命名规范 =====

# 会话状态：session:{session_uuid}
# 任务状态：task:{task_id}
# 用户画像：profile:{customer_uuid}
# 角色配置：role:{role_id}
# DIP 模板：dip:{dip_id}

# ===== 会话缓存模型 =====

class SessionCache(BaseModel):
    """会话缓存"""
    session_uuid: str
    customer_uuid: str
    role: str
    channel_id: str
    created_at: str
    updated_at: str
    is_active: bool
    total_messages: int

    # TTL: 24 小时（86400 秒）

# ===== 任务缓存模型 =====

class TaskCache(BaseModel):
    """任务缓存"""
    task_id: str
    session_id: str
    status: Literal["pending", "processing", "completed", "failed"]
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None

    # TTL: 1 小时（3600 秒）

# ===== 用户画像缓存模型 =====

class ProfileCache(BaseModel):
    """用户画像缓存"""
    customer_uuid: str
    profile_data: Dict[str, Any]
    updated_at: str

    # TTL: 1 小时（3600 秒）
```

#### 3.2.2 缓存管理器

```python
# cache/manager.py

import json
from typing import Optional, Dict, Any
from uuid import UUID
import redis.asyncio as redis
from pydantic import BaseModel

class CacheManager:
    """Redis 缓存管理器"""

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    # ===== 会话缓存 =====

    async def get_session(self, session_id: UUID) -> Optional[Dict[str, Any]]:
        """获取会话缓存"""
        key = f"session:{session_id}"
        data = await self.redis.get(key)
        return json.loads(data) if data else None

    async def set_session(
        self,
        session_id: UUID,
        session_data: Dict[str, Any],
        ttl: int = 86400  # 24 小时
    ):
        """设置会话缓存"""
        key = f"session:{session_id}"
        await self.redis.setex(key, ttl, json.dumps(session_data))

    async def delete_session(self, session_id: UUID):
        """删除会话缓存"""
        key = f"session:{session_id}"
        await self.redis.delete(key)

    # ===== 任务缓存 =====

    async def get_task(self, task_id: UUID) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        key = f"task:{task_id}"
        data = await self.redis.get(key)
        return json.loads(data) if data else None

    async def set_task(
        self,
        task_id: UUID,
        task_data: Dict[str, Any],
        ttl: int = 3600  # 1 小时
    ):
        """设置任务状态"""
        key = f"task:{task_id}"
        await self.redis.setex(key, ttl, json.dumps(task_data))

    async def update_task_status(
        self,
        task_id: UUID,
        status: str,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None
    ):
        """更新任务状态"""
        task = await self.get_task(task_id)
        if task:
            task["status"] = status
            if result:
                task["result"] = result
            if error:
                task["error"] = error
            if status in ["completed", "failed"]:
                task["completed_at"] = datetime.now().isoformat()
            await self.set_task(task_id, task)

    # ===== 用户画像缓存 =====

    async def get_profile(self, customer_uuid: UUID) -> Optional[Dict[str, Any]]:
        """获取用户画像"""
        key = f"profile:{customer_uuid}"
        data = await self.redis.get(key)
        return json.loads(data) if data else None

    async def set_profile(
        self,
        customer_uuid: UUID,
        profile_data: Dict[str, Any],
        ttl: int = 3600  # 1 小时
    ):
        """设置用户画像"""
        key = f"profile:{customer_uuid}"
        await self.redis.setex(key, ttl, json.dumps(profile_data))

    async def invalidate_profile(self, customer_uuid: UUID):
        """清除用户画像缓存"""
        key = f"profile:{customer_uuid}"
        await self.redis.delete(key)

    # ===== 缓存统计 =====

    async def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        info = await self.redis.info("stats")
        return {
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "hit_rate": self._calculate_hit_rate(info)
        }

    def _calculate_hit_rate(self, info: Dict) -> float:
        """计算缓存命中率"""
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        total = hits + misses
        return hits / total if total > 0 else 0.0
```

#### 3.2.3 缓存更新策略

| 场景 | 策略 | 说明 |
|------|------|------|
| 会话创建 | Write-Through | 写入 PostgreSQL 后立即写入 Redis |
| 会话查询 | Cache-Aside | 先查 Redis，未命中则查 PostgreSQL 并回写 |
| 任务状态更新 | Write-Through | Worker 完成任务后同时更新 Redis 和 PostgreSQL |
| 用户画像更新 | Write-Invalidate | 更新 PostgreSQL 后立即删除 Redis 缓存 |
| 会话关闭 | Write-Invalidate | 更新 PostgreSQL 后删除 Redis 缓存 |

---

### 3.3 Kafka 消息队列

#### 3.3.1 Topic 设计

```yaml
# kafka-topics.yaml

topics:
  - name: agent-tasks
    partitions: 6  # 支持 6 个并发 Worker
    replication_factor: 3
    config:
      retention.ms: 86400000  # 保留 24 小时
      max.message.bytes: 1048576  # 最大消息 1MB
    description: Agent 任务队列

  - name: agent-tasks-dlq
    partitions: 1
    replication_factor: 3
    config:
      retention.ms: 604800000  # 保留 7 天
    description: 失败任务死信队列
```

#### 3.3.2 消息格式

```python
# queue/schemas.py

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from uuid import UUID
from datetime import datetime

class AgentTaskMessage(BaseModel):
    """Agent 任务消息"""
    task_id: UUID = Field(..., description="任务唯一标识")
    session_id: UUID = Field(..., description="会话唯一标识")
    customer_uuid: UUID = Field(..., description="客户唯一标识")
    role: str = Field(..., description="角色 ID")
    message: str = Field(..., description="用户消息内容")
    message_uuid: UUID = Field(..., description="消息唯一标识")
    is_fresh_user: bool = Field(default=False, description="是否为新用户")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="附加元数据")
    trace_id: str = Field(..., description="分布式追踪 ID")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "550e8400-e29b-41d4-a716-446655440000",
                "session_id": "660e8400-e29b-41d4-a716-446655440000",
                "customer_uuid": "770e8400-e29b-41d4-a716-446655440000",
                "role": "role0",
                "message": "Hola, quiero comprar un producto",
                "message_uuid": "880e8400-e29b-41d4-a716-446655440000",
                "is_fresh_user": False,
                "trace_id": "990e8400-e29b-41d4-a716-446655440000",
                "created_at": "2025-01-12T10:30:00Z"
            }
        }
```

#### 3.3.3 Producer 实现

```python
# queue/producer.py

import json
import logging
from typing import Dict, Any
from uuid import UUID
from aiokafka import AIOKafkaProducer
from .schemas import AgentTaskMessage

logger = logging.getLogger(__name__)

class TaskProducer:
    """任务消息生产者"""

    def __init__(self, producer: AIOKafkaProducer, topic: str = "agent-tasks"):
        self.producer = producer
        self.topic = topic

    async def send_task(
        self,
        task_message: AgentTaskMessage,
        partition_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        发送任务到 Kafka

        Args:
            task_message: 任务消息
            partition_key: 分区键（用于确保同一会话的消息顺序）

        Returns:
            发送结果（包含 partition, offset）
        """
        try:
            # 序列化消息
            message_value = task_message.model_dump_json().encode("utf-8")

            # 使用 session_id 作为分区键，确保同一会话的消息顺序
            key = (partition_key or str(task_message.session_id)).encode("utf-8")

            # 发送消息
            metadata = await self.producer.send_and_wait(
                self.topic,
                value=message_value,
                key=key
            )

            logger.info(
                f"任务已发送到 Kafka: task_id={task_message.task_id}, "
                f"partition={metadata.partition}, offset={metadata.offset}"
            )

            return {
                "partition": metadata.partition,
                "offset": metadata.offset,
                "timestamp": metadata.timestamp
            }

        except Exception as e:
            logger.error(f"发送任务到 Kafka 失败: {e}", exc_info=True)
            raise
```

#### 3.3.4 Consumer 实现（Worker）

```python
# queue/consumer.py

import json
import logging
from typing import Callable, Dict, Any
from aiokafka import AIOKafkaConsumer
from .schemas import AgentTaskMessage

logger = logging.getLogger(__name__)

class TaskConsumer:
    """任务消息消费者"""

    def __init__(
        self,
        consumer: AIOKafkaConsumer,
        handler: Callable[[AgentTaskMessage], None]
    ):
        self.consumer = consumer
        self.handler = handler

    async def start(self):
        """启动消费者"""
        await self.consumer.start()
        logger.info("Kafka Consumer 已启动")

        try:
            async for message in self.consumer:
                await self._process_message(message)
        finally:
            await self.consumer.stop()
            logger.info("Kafka Consumer 已停止")

    async def _process_message(self, message):
        """处理单条消息"""
        try:
            # 解析消息
            task_data = json.loads(message.value.decode("utf-8"))
            task_message = AgentTaskMessage(**task_data)

            logger.info(
                f"接收到任务: task_id={task_message.task_id}, "
                f"partition={message.partition}, offset={message.offset}"
            )

            # 调用处理器
            await self.handler(task_message)

            # 提交 Offset（自动提交或手动提交）
            await self.consumer.commit()

            logger.info(f"任务处理完成: task_id={task_message.task_id}")

        except Exception as e:
            logger.error(
                f"处理消息失败: partition={message.partition}, "
                f"offset={message.offset}, error={e}",
                exc_info=True
            )
            # TODO: 发送到 DLQ
```

---

### 3.4 Worker 层

#### 3.4.1 Worker 架构

```python
# worker/agent_worker.py

import asyncio
import logging
from typing import Dict, Any
from uuid import UUID
from datetime import datetime

from aiokafka import AIOKafkaConsumer
from agent.graph.agent import agent
from agent.state.types import init_state
from agent.memory import SessionManager, MemoryStore
from cache.manager import CacheManager
from queue.schemas import AgentTaskMessage
from queue.consumer import TaskConsumer
from database import DatabaseContextManager

logger = logging.getLogger(__name__)

class AgentWorker:
    """Agent 任务处理器"""

    def __init__(
        self,
        cache_manager: CacheManager,
        session_manager: SessionManager,
        memory_store: MemoryStore
    ):
        self.cache = cache_manager
        self.session_manager = session_manager
        self.memory_store = memory_store
        self.agent = agent

    async def process_task(self, task_message: AgentTaskMessage):
        """
        处理 Agent 任务

        流程：
        1. 更新任务状态为 processing
        2. 加载会话历史和用户画像
        3. 构建 SalesState
        4. 调用 Agent
        5. 保存结果到数据库
        6. 更新任务状态为 completed
        7. 更新缓存
        """
        task_id = task_message.task_id
        session_id = task_message.session_id
        customer_uuid = task_message.customer_uuid

        try:
            # 1. 更新任务状态为 processing
            await self.cache.update_task_status(task_id, "processing")

            # 2. 加载会话历史
            session_ctx = await self.session_manager.load_session(session_id)

            # 3. 加载用户画像和里程碑
            user_profile = await self.memory_store.load_user_profile(customer_uuid)
            milestone_history = await self.memory_store.get_milestone_history(customer_uuid)

            # 4. 构建状态
            state = init_state(
                role=task_message.role,
                messages=session_ctx.messages + [
                    {
                        "role": "user",
                        "content": task_message.message,
                        "user_local_timestamp": datetime.now().isoformat()
                    }
                ],
                is_fresh_user=task_message.is_fresh_user,
                external_objective_facts={
                    "user_profile": user_profile,
                    "milestone_history": milestone_history
                }
            )

            # 5. 调用 Agent（同步调用）
            logger.info(f"开始处理任务: task_id={task_id}")
            result = await asyncio.to_thread(self.agent.invoke, state)
            logger.info(f"Agent 处理完成: task_id={task_id}")

            # 6. 保存系统回复
            content_foreign = result.get("content_foreign", [])
            for msg in content_foreign:
                await self.session_manager.save_message(
                    session_uuid=session_id,
                    message={"role": "assistant", "content": msg},
                    sender_type=1  # 1=系统
                )

            # 7. 更新用户画像
            if result.get("user_profile"):
                await self.memory_store.save_user_profile(
                    customer_uuid=customer_uuid,
                    profile=result["user_profile"]
                )
                # 清除画像缓存
                await self.cache.invalidate_profile(customer_uuid)

            # 8. 记录里程碑
            if result.get("context_snapshot"):
                await self.memory_store.save_milestone(
                    customer_uuid=customer_uuid,
                    session_uuid=session_id,
                    milestone_data=result["context_snapshot"],
                    message_uuid=task_message.message_uuid
                )

            # 9. 更新任务状态为 completed
            await self.cache.update_task_status(
                task_id,
                "completed",
                result={
                    "messages": content_foreign,
                    "user_profile": result.get("user_profile"),
                    "context_snapshot": result.get("context_snapshot")
                }
            )

            # 10. 更新会话缓存
            await self.cache.set_session(session_id, {
                "session_uuid": str(session_id),
                "customer_uuid": str(customer_uuid),
                "role": task_message.role,
                "updated_at": datetime.now().isoformat(),
                "is_active": True,
                "total_messages": len(session_ctx.messages) + len(content_foreign) + 1
            })

        except Exception as e:
            logger.error(f"任务处理失败: task_id={task_id}, error={e}", exc_info=True)

            # 更新任务状态为 failed
            await self.cache.update_task_status(
                task_id,
                "failed",
                error=str(e)
            )

            raise

async def main():
    """Worker 主函数"""
    # 初始化依赖
    cache_manager = CacheManager(...)
    session_manager = SessionManager()
    memory_store = MemoryStore()

    worker = AgentWorker(cache_manager, session_manager, memory_store)

    # 创建 Kafka Consumer
    consumer = AIOKafkaConsumer(
        "agent-tasks",
        bootstrap_servers="localhost:9092",
        group_id="agent-workers",
        enable_auto_commit=False,  # 手动提交
        auto_offset_reset="earliest"
    )

    # 启动消费者
    task_consumer = TaskConsumer(consumer, worker.process_task)
    await task_consumer.start()

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 4. Data Models

### 4.1 数据库 Schema 设计

#### 4.1.1 现有表结构（保持不变）

```sql
-- 会话表（已存在）
CREATE TABLE conversation_session_v3 (
    conversation_session_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_uuid UUID NOT NULL,
    platform_uuid UUID NOT NULL,
    channel_uuid UUID NOT NULL,
    channel_from_id VARCHAR(64),
    channel_to_id VARCHAR(64),
    channel_session_id VARCHAR(64),
    platform_from_id VARCHAR(64),
    platform_to_id VARCHAR(64),
    platform_session_id VARCHAR(64),
    belonging_robot_uuid UUID,
    total_messages INTEGER DEFAULT 0,
    session_summary TEXT,
    is_active BOOLEAN DEFAULT true,
    is_deleted BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- 消息表（已存在）
CREATE TABLE conversation_message_v3 (
    message_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_session_uuid UUID NOT NULL REFERENCES conversation_session_v3(conversation_session_uuid),
    sender_type SMALLINT NOT NULL,  -- 0=用户, 1=系统
    message_type SMALLINT NOT NULL,
    conversation_message_content JSONB NOT NULL,
    message_overview TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
);

-- 索引（已存在）
CREATE INDEX idx_conversation_session_customer ON conversation_session_v3(customer_uuid);
CREATE INDEX idx_conversation_session_active ON conversation_session_v3(is_active) WHERE is_active = true;
CREATE INDEX idx_conversation_message_session ON conversation_message_v3(conversation_session_uuid, created_at);
```

#### 4.1.2 新增表结构

```sql
-- 任务记录表（新增）
CREATE TABLE agent_tasks (
    task_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_session_uuid UUID NOT NULL REFERENCES conversation_session_v3(conversation_session_uuid),
    customer_uuid UUID NOT NULL,
    status VARCHAR(20) NOT NULL,  -- pending, processing, completed, failed
    error_message TEXT,
    kafka_partition INTEGER,
    kafka_offset BIGINT,
    trace_id UUID,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    processing_time_ms FLOAT
);

CREATE INDEX idx_agent_tasks_session ON agent_tasks(conversation_session_uuid);
CREATE INDEX idx_agent_tasks_status ON agent_tasks(status, created_at);
CREATE INDEX idx_agent_tasks_trace ON agent_tasks(trace_id);

-- 用户画像表（复用现有的 stage_controller_v3）
-- 里程碑表（复用现有的 stage_info_v2）

-- API 密钥表（新增）
CREATE TABLE api_keys (
    api_key_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    key_hash VARCHAR(255) NOT NULL UNIQUE,
    customer_uuid UUID,
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    last_used_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_api_keys_hash ON api_keys(key_hash) WHERE is_active = true;
```

### 4.2 数据迁移策略

#### 4.2.1 从 Supabase 到 PostgreSQL

由于现有系统已经使用 PostgreSQL（通过 Supabase），无需数据迁移。只需：

1. 确保现有表结构与代码兼容
2. 添加新表（agent_tasks, api_keys）
3. 添加必要的索引

#### 4.2.2 迁移脚本

```python
# database/migrations/add_agent_tasks.py

from sqlalchemy import text
from database import DatabaseContextManager

async def upgrade():
    """添加任务表和 API 密钥表"""
    async with DatabaseContextManager() as db:
        # 创建任务表
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS agent_tasks (
                task_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                conversation_session_uuid UUID NOT NULL REFERENCES conversation_session_v3(conversation_session_uuid),
                customer_uuid UUID NOT NULL,
                status VARCHAR(20) NOT NULL,
                error_message TEXT,
                kafka_partition INTEGER,
                kafka_offset BIGINT,
                trace_id UUID,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
                started_at TIMESTAMP WITH TIME ZONE,
                completed_at TIMESTAMP WITH TIME ZONE,
                processing_time_ms FLOAT
            );

            CREATE INDEX IF NOT EXISTS idx_agent_tasks_session
            ON agent_tasks(conversation_session_uuid);

            CREATE INDEX IF NOT EXISTS idx_agent_tasks_status
            ON agent_tasks(status, created_at);

            CREATE INDEX IF NOT EXISTS idx_agent_tasks_trace
            ON agent_tasks(trace_id);
        """))

        # 创建 API 密钥表
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS api_keys (
                api_key_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                key_hash VARCHAR(255) NOT NULL UNIQUE,
                customer_uuid UUID,
                description TEXT,
                is_active BOOLEAN DEFAULT true,
                expires_at TIMESTAMP WITH TIME ZONE,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
                last_used_at TIMESTAMP WITH TIME ZONE
            );

            CREATE INDEX IF NOT EXISTS idx_api_keys_hash
            ON api_keys(key_hash) WHERE is_active = true;
        """))

        await db.commit()

async def downgrade():
    """回滚迁移"""
    async with DatabaseContextManager() as db:
        await db.execute(text("DROP TABLE IF EXISTS agent_tasks CASCADE;"))
        await db.execute(text("DROP TABLE IF EXISTS api_keys CASCADE;"))
        await db.commit()
```

---

## 5. Error Handling

### 5.1 错误分类

```python
# api/exceptions.py

from fastapi import HTTPException, status

class BaseAPIException(HTTPException):
    """API 异常基类"""
    def __init__(self, detail: str, status_code: int = 500):
        super().__init__(status_code=status_code, detail=detail)

class SessionNotFoundException(BaseAPIException):
    """会话不存在"""
    def __init__(self, session_id: str):
        super().__init__(
            detail=f"Session {session_id} not found",
            status_code=status.HTTP_404_NOT_FOUND
        )

class TaskNotFoundException(BaseAPIException):
    """任务不存在"""
    def __init__(self, task_id: str):
        super().__init__(
            detail=f"Task {task_id} not found",
            status_code=status.HTTP_404_NOT_FOUND
        )

class RateLimitExceededException(BaseAPIException):
    """超过限流"""
    def __init__(self):
        super().__init__(
            detail="Rate limit exceeded. Please try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS
        )

class DatabaseConnectionException(BaseAPIException):
    """数据库连接失败"""
    def __init__(self):
        super().__init__(
            detail="Database connection failed",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE
        )

class KafkaConnectionException(BaseAPIException):
    """Kafka 连接失败"""
    def __init__(self):
        super().__init__(
            detail="Message queue unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE
        )

class AgentTimeoutException(BaseAPIException):
    """Agent 处理超时"""
    def __init__(self):
        super().__init__(
            detail="Request timeout",
            status_code=status.HTTP_504_GATEWAY_TIMEOUT
        )
```

### 5.2 错误处理策略

| 错误类型 | 处理策略 | HTTP 状态码 |
|----------|----------|------------|
| 验证错误 | 返回详细错误信息 | 422 |
| 会话不存在 | 返回 404 | 404 |
| 任务不存在 | 返回 404 | 404 |
| 限流超出 | 返回 429 + Retry-After | 429 |
| 认证失败 | 返回 401 | 401 |
| Redis 连接失败 | 降级到 PostgreSQL | 200 (降级) |
| Kafka 连接失败 | 降级到同步处理 | 200 (降级) |
| PostgreSQL 连接失败 | 返回 503 | 503 |
| Agent 超时 | 返回 504 | 504 |
| Agent 内部错误 | 记录日志，返回 500 | 500 |

### 5.3 降级策略

```python
# api/degradation.py

import logging
from typing import Dict, Any, Optional
from uuid import UUID

logger = logging.getLogger(__name__)

class DegradationService:
    """服务降级管理"""

    async def handle_redis_failure(
        self,
        operation: str,
        fallback_func: callable,
        *args,
        **kwargs
    ) -> Any:
        """
        处理 Redis 失败，降级到 PostgreSQL

        Args:
            operation: 操作名称
            fallback_func: 降级函数（通常是数据库查询）
        """
        try:
            # 尝试从 Redis 执行
            return await operation(*args, **kwargs)
        except Exception as e:
            logger.warning(
                f"Redis 操作失败，降级到 PostgreSQL: operation={operation}, error={e}"
            )
            return await fallback_func(*args, **kwargs)

    async def handle_kafka_failure(
        self,
        task_data: Dict[str, Any],
        sync_handler: callable
    ) -> Dict[str, Any]:
        """
        处理 Kafka 失败，降级到同步处理

        Args:
            task_data: 任务数据
            sync_handler: 同步处理函数
        """
        logger.warning("Kafka 不可用，降级为同步处理")
        return await sync_handler(task_data)
```

---

## 6. Testing Strategy

### 6.1 测试层次

```
单元测试 (Unit Tests)
    ├── API 端点测试
    ├── 缓存管理器测试
    ├── Kafka Producer/Consumer 测试
    └── Worker 逻辑测试

集成测试 (Integration Tests)
    ├── FastAPI + Redis 集成测试
    ├── FastAPI + PostgreSQL 集成测试
    ├── FastAPI + Kafka 集成测试
    └── Worker + Agent 集成测试

端到端测试 (E2E Tests)
    ├── 异步流程测试（完整链路）
    ├── 同步流程测试
    ├── 会话管理测试
    └── 错误恢复测试

性能测试 (Performance Tests)
    ├── 负载测试（1000 QPS）
    ├── 压力测试（峰值测试）
    ├── 缓存命中率测试
    └── 长时间运行测试（24 小时）
```

### 6.2 单元测试示例

```python
# tests/test_cache_manager.py

import pytest
from unittest.mock import AsyncMock, patch
from uuid import uuid4
from cache.manager import CacheManager

@pytest.fixture
async def cache_manager():
    """创建测试用的 CacheManager"""
    redis_mock = AsyncMock()
    return CacheManager(redis_mock)

@pytest.mark.asyncio
async def test_set_and_get_session(cache_manager):
    """测试会话缓存设置和读取"""
    session_id = uuid4()
    session_data = {
        "session_uuid": str(session_id),
        "customer_uuid": str(uuid4()),
        "role": "role0",
        "is_active": True
    }

    # 设置缓存
    await cache_manager.set_session(session_id, session_data)

    # 读取缓存
    result = await cache_manager.get_session(session_id)

    assert result == session_data

@pytest.mark.asyncio
async def test_update_task_status(cache_manager):
    """测试任务状态更新"""
    task_id = uuid4()

    # 初始状态
    await cache_manager.set_task(task_id, {
        "task_id": str(task_id),
        "status": "pending",
        "created_at": "2025-01-12T10:00:00Z"
    })

    # 更新为 processing
    await cache_manager.update_task_status(task_id, "processing")

    task = await cache_manager.get_task(task_id)
    assert task["status"] == "processing"

    # 更新为 completed
    await cache_manager.update_task_status(
        task_id,
        "completed",
        result={"messages": ["Hello"]}
    )

    task = await cache_manager.get_task(task_id)
    assert task["status"] == "completed"
    assert task["result"]["messages"] == ["Hello"]
```

### 6.3 集成测试示例

```python
# tests/test_api_integration.py

import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient
from uuid import uuid4

@pytest.mark.asyncio
async def test_create_chat_async(async_client: AsyncClient):
    """测试异步聊天接口"""
    response = await async_client.post(
        "/api/v1/chat",
        json={
            "customer_id": "test_user_123",
            "role": "role0",
            "message": "Hola",
            "sync": False
        },
        headers={"X-API-Key": "test_key"}
    )

    assert response.status_code == 202
    data = response.json()
    assert "task_id" in data
    assert "session_id" in data
    assert data["status"] == "pending"

@pytest.mark.asyncio
async def test_create_chat_sync(async_client: AsyncClient):
    """测试同步聊天接口"""
    response = await async_client.post(
        "/api/v1/chat/sync",
        json={
            "customer_id": "test_user_123",
            "role": "role0",
            "message": "Hola",
            "sync": True
        },
        headers={"X-API-Key": "test_key"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "messages" in data
    assert len(data["messages"]) > 0
```

### 6.4 性能测试

```python
# tests/performance/test_load.py

import asyncio
import httpx
from locust import HttpUser, task, between

class ChatUser(HttpUser):
    """模拟用户负载"""
    wait_time = between(1, 3)

    def on_start(self):
        """初始化"""
        self.customer_id = f"user_{self.id}"
        self.headers = {"X-API-Key": "test_key"}

    @task(weight=3)
    def send_chat_message_async(self):
        """异步发送消息（占 75%）"""
        self.client.post(
            "/api/v1/chat",
            json={
                "customer_id": self.customer_id,
                "role": "role0",
                "message": "Hola, ¿cómo estás?",
                "sync": False
            },
            headers=self.headers
        )

    @task(weight=1)
    def send_chat_message_sync(self):
        """同步发送消息（占 25%）"""
        self.client.post(
            "/api/v1/chat/sync",
            json={
                "customer_id": self.customer_id,
                "role": "role0",
                "message": "Hola",
                "sync": True
            },
            headers=self.headers,
            timeout=30
        )

    @task(weight=2)
    def get_task_status(self):
        """查询任务状态"""
        # 假设有任务 ID
        task_id = "550e8400-e29b-41d4-a716-446655440000"
        self.client.get(
            f"/api/v1/tasks/{task_id}",
            headers=self.headers
        )
```

---

## 7. Deployment

### 7.1 Docker Compose 部署

```yaml
# docker-compose.yml

version: '3.8'

services:
  # FastAPI Web 服务
  api:
    build:
      context: .
      dockerfile: Dockerfile.api
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@postgres:5432/sales_db
      - REDIS_URL=redis://redis:6379/0
      - KAFKA_BOOTSTRAP_SERVERS=kafka:9092
      - LOG_LEVEL=INFO
    depends_on:
      - postgres
      - redis
      - kafka
    deploy:
      replicas: 3
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      timeout: 5s
      retries: 3

  # Worker 服务
  worker:
    build:
      context: .
      dockerfile: Dockerfile.worker
    environment:
      - DATABASE_URL=postgresql://user:pass@postgres:5432/sales_db
      - REDIS_URL=redis://redis:6379/0
      - KAFKA_BOOTSTRAP_SERVERS=kafka:9092
      - LOG_LEVEL=INFO
    depends_on:
      - postgres
      - redis
      - kafka
    deploy:
      replicas: 3

  # PostgreSQL
  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
      - POSTGRES_DB=sales_db
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  # Redis
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"

  # Zookeeper (Kafka 依赖)
  zookeeper:
    image: confluentinc/cp-zookeeper:7.5.0
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181
      ZOOKEEPER_TICK_TIME: 2000

  # Kafka
  kafka:
    image: confluentinc/cp-kafka:7.5.0
    depends_on:
      - zookeeper
    ports:
      - "9092:9092"
    environment:
      KAFKA_BROKER_ID: 1
      KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://kafka:9092
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1

  # Prometheus
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./config/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus

  # Grafana
  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
      - ./config/grafana/dashboards:/etc/grafana/provisioning/dashboards

volumes:
  postgres_data:
  redis_data:
  prometheus_data:
  grafana_data:
```

### 7.2 Kubernetes 部署（可选）

```yaml
# k8s/deployment.yaml

apiVersion: apps/v1
kind: Deployment
metadata:
  name: fastapi-deployment
spec:
  replicas: 3
  selector:
    matchLabels:
      app: fastapi
  template:
    metadata:
      labels:
        app: fastapi
    spec:
      containers:
      - name: fastapi
        image: sales-agent-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secrets
              key: url
        - name: REDIS_URL
          value: "redis://redis-service:6379"
        - name: KAFKA_BOOTSTRAP_SERVERS
          value: "kafka-service:9092"
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: worker-deployment
spec:
  replicas: 3
  selector:
    matchLabels:
      app: worker
  template:
    metadata:
      labels:
        app: worker
    spec:
      containers:
      - name: worker
        image: sales-agent-worker:latest
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secrets
              key: url
        - name: REDIS_URL
          value: "redis://redis-service:6379"
        - name: KAFKA_BOOTSTRAP_SERVERS
          value: "kafka-service:9092"
        resources:
          requests:
            memory: "1Gi"
            cpu: "1000m"
          limits:
            memory: "2Gi"
            cpu: "2000m"
```

### 7.3 配置管理

```python
# config/settings.py

from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """应用配置"""

    # 应用配置
    APP_NAME: str = "Sales Agent API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # 数据库配置
    DATABASE_URL: str
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_MAX_CONNECTIONS: int = 50

    # Kafka 配置
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_CONSUMER_GROUP: str = "agent-workers"
    KAFKA_TOPIC_TASKS: str = "agent-tasks"
    KAFKA_TOPIC_DLQ: str = "agent-tasks-dlq"

    # API 配置
    API_KEY_HEADER: str = "X-API-Key"
    RATE_LIMIT_PER_MINUTE: int = 60
    REQUEST_TIMEOUT_SECONDS: int = 30

    # 缓存配置
    CACHE_SESSION_TTL: int = 86400  # 24 小时
    CACHE_TASK_TTL: int = 3600  # 1 小时
    CACHE_PROFILE_TTL: int = 3600  # 1 小时

    # 监控配置
    ENABLE_METRICS: bool = True
    ENABLE_TRACING: bool = True
    JAEGER_ENDPOINT: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

---

## 8. Security

### 8.1 认证与授权

```python
# api/security.py

import hashlib
import secrets
from typing import Optional
from fastapi import Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import ApiKeys
from config.settings import settings

class APIKeyAuth:
    """API Key 认证"""

    @staticmethod
    def generate_api_key() -> tuple[str, str]:
        """
        生成 API Key

        Returns:
            (原始 key, hash 后的 key)
        """
        raw_key = f"sk_{secrets.token_urlsafe(32)}"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        return raw_key, key_hash

    @staticmethod
    async def verify_api_key(
        db: AsyncSession,
        api_key: str
    ) -> Optional[ApiKeys]:
        """验证 API Key"""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()

        # 从数据库查询
        result = await db.execute(
            select(ApiKeys).where(
                ApiKeys.key_hash == key_hash,
                ApiKeys.is_active == True
            )
        )
        key_record = result.scalars().first()

        if not key_record:
            return None

        # 更新最后使用时间
        key_record.last_used_at = datetime.now()
        await db.commit()

        return key_record

async def verify_api_key_dependency(
    x_api_key: str = Header(..., alias="X-API-Key"),
    db: AsyncSession = Depends(get_db)
) -> ApiKeys:
    """API Key 验证依赖"""
    key_record = await APIKeyAuth.verify_api_key(db, x_api_key)

    if not key_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired API Key"
        )

    return key_record
```

### 8.2 数据加密

- **传输加密**：所有 API 端点强制使用 HTTPS/TLS 1.3
- **存储加密**：敏感字段（API Key）使用 SHA-256 哈希存储
- **日志脱敏**：自动过滤日志中的敏感信息（API Key、密码、用户消息）

### 8.3 安全检查清单

- [ ] 所有 API 端点需要认证（除 /health 和 /metrics）
- [ ] 实施速率限制（每 IP 每分钟 60 次请求）
- [ ] SQL 注入防护（使用参数化查询）
- [ ] XSS 防护（输入验证和输出转义）
- [ ] CSRF 防护（Token 验证）
- [ ] 日志中不记录敏感信息
- [ ] 定期轮换 API Key
- [ ] 数据库连接使用连接池
- [ ] Redis 启用密码认证
- [ ] Kafka 启用 SASL/SSL 认证

---

## 9. Monitoring and Observability

### 9.1 指标收集

```python
# api/metrics.py

from prometheus_client import Counter, Histogram, Gauge
from functools import wraps
import time

# 请求计数器
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status_code']
)

# 请求延迟
http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

# Redis 缓存命中率
redis_cache_hits = Counter('redis_cache_hits_total', 'Redis cache hits', ['key_type'])
redis_cache_misses = Counter('redis_cache_misses_total', 'Redis cache misses', ['key_type'])

# Kafka 消息
kafka_messages_sent = Counter('kafka_messages_sent_total', 'Kafka messages sent')
kafka_messages_failed = Counter('kafka_messages_failed_total', 'Kafka messages failed')

# Agent 处理时间
agent_processing_duration = Histogram(
    'agent_processing_duration_seconds',
    'Agent processing time',
    ['role']
)

# 活跃会话数
active_sessions = Gauge('active_sessions_total', 'Number of active sessions')

def track_request_metrics(func):
    """装饰器：追踪请求指标"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()

        try:
            response = await func(*args, **kwargs)
            status_code = getattr(response, 'status_code', 200)
        except Exception as e:
            status_code = 500
            raise
        finally:
            duration = time.time() - start_time

            # 记录指标
            http_requests_total.labels(
                method=request.method,
                endpoint=request.url.path,
                status_code=status_code
            ).inc()

            http_request_duration_seconds.labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(duration)

        return response

    return wrapper
```

### 9.2 日志规范

```python
# api/logging_config.py

import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    """JSON 格式日志"""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "trace_id": getattr(record, "trace_id", None),
            "session_id": getattr(record, "session_id", None),
            "task_id": getattr(record, "task_id", None),
        }

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)
```

### 9.3 分布式追踪

```python
# api/tracing.py

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter

def setup_tracing(service_name: str):
    """配置分布式追踪"""
    trace.set_tracer_provider(TracerProvider())

    jaeger_exporter = JaegerExporter(
        agent_host_name="localhost",
        agent_port=6831,
    )

    trace.get_tracer_provider().add_span_processor(
        BatchSpanProcessor(jaeger_exporter)
    )

    return trace.get_tracer(service_name)

tracer = setup_tracing("sales-agent-api")

# 使用示例
async def process_chat_request(request):
    with tracer.start_as_current_span("process_chat") as span:
        span.set_attribute("session_id", request.session_id)
        span.set_attribute("role", request.role)

        # 处理逻辑...
```

---

## 10. Performance Optimization

### 10.1 数据库优化

1. **连接池配置**：
   - 最小连接数：5
   - 最大连接数：20
   - 连接超时：30 秒

2. **索引优化**：
   - `conversation_message_v3(conversation_session_uuid, created_at)` - 会话消息查询
   - `agent_tasks(status, created_at)` - 任务状态查询
   - `api_keys(key_hash)` - API Key 验证

3. **查询优化**：
   - 使用 `LIMIT` 和 `OFFSET` 进行分页
   - 避免 `SELECT *`，只查询必需字段
   - 使用 `EXPLAIN ANALYZE` 分析慢查询

### 10.2 缓存优化

1. **缓存预热**：启动时预加载热点角色配置
2. **缓存穿透防护**：使用布隆过滤器
3. **缓存雪崩防护**：随机化 TTL（±10%）
4. **缓存并发控制**：使用 Redis SETNX 实现分布式锁

### 10.3 Kafka 优化

1. **分区策略**：按 `session_id` 分区，确保顺序消费
2. **批量发送**：配置 `linger.ms=10` 和 `batch.size=16384`
3. **压缩**：启用 Snappy 压缩
4. **副本配置**：3 副本，`min.insync.replicas=2`

---

## 11. Rollout Strategy

### 11.1 阶段性部署

**Phase 1: 基础设施部署（Week 1-2）**
- 部署 Redis、Kafka、PostgreSQL
- 配置监控和日志系统
- 性能基准测试

**Phase 2: API 层部署（Week 3-4）**
- 部署 FastAPI 服务
- 集成 Redis 缓存
- 集成 PostgreSQL
- 同步模式测试

**Phase 3: Worker 层部署（Week 5-6）**
- 部署 Worker 服务
- 集成 Kafka 消息队列
- 异步模式测试
- 端到端测试

**Phase 4: 灰度发布（Week 7-8）**
- 10% 流量切换到新系统
- 监控性能和错误率
- 逐步提升至 100%

### 11.2 回滚计划

- 保留 CLI 接口作为备用方案
- 数据库保持向后兼容
- 支持一键切换回旧系统

---

## 12. Success Metrics

| 指标 | 目标值 | 监控方式 |
|------|--------|----------|
| API P95 响应时间 | < 500ms | Prometheus + Grafana |
| Redis 缓存命中率 | ≥ 80% | Redis INFO 命令 |
| Kafka 消息处理延迟 | < 5s | Kafka Lag Monitor |
| 系统可用性 | ≥ 99.9% | Uptime Monitor |
| 并发支持 | 1000 QPS | Locust 负载测试 |
| Agent 处理成功率 | ≥ 95% | 任务状态统计 |
| 数据库连接池利用率 | 60-80% | SQLAlchemy Pool Stats |

---

## 附录

### A. 技术选型理由

- **FastAPI**：高性能、原生异步支持、自动文档生成
- **Redis**：高性能、丰富的数据结构、TTL 支持
- **Kafka**：高吞吐、持久化、分区消费
- **PostgreSQL**：成熟稳定、JSONB 支持、丰富的索引
- **Prometheus + Grafana**：开源、社区活跃、可视化强大
- **OpenTelemetry**：标准化追踪、多语言支持

### B. 参考文档

- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [Redis 最佳实践](https://redis.io/docs/manual/patterns/)
- [Kafka 设计指南](https://kafka.apache.org/documentation/)
- [LangGraph 文档](https://langchain-ai.github.io/langgraph/)
- [Pydantic AI 文档](https://ai.pydantic.dev/)
