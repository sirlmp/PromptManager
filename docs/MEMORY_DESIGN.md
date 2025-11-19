# 长期记忆存储设计文档

## 1. 架构概览

### 1.1 三层架构

```
┌─────────────────────────────────────────┐
│   LangGraph 图执行层（agent/graph/）      │
│   - AE1/AE2/AE3/SC/DE 节点              │
│   - SalesState 内存状态                  │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│   业务逻辑层（agent/memory/）             │
│   - SessionManager: 会话管理             │
│   - MemoryStore: 记忆存储接口            │
│   - Repository: 数据访问对象             │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│   持久化层（database/）                   │
│   - ORM 模型（64个表）                   │
│   - AsyncSession 数据库连接              │
│   - PostgreSQL + JSONB                  │
└─────────────────────────────────────────┘
```

### 1.2 数据流

```
用户输入
   ↓
【会话恢复】
   ├─ 查询历史会话
   ├─ 加载用户画像
   ├─ 加载里程碑历史
   └─ 构建初始 SalesState
   ↓
【图执行】[并行: AE1/AE2/AE3] → [汇聚: SC] → [串行: DE]
   ↓
【持久化】
   ├─ 保存消息
   ├─ 更新用户画像
   ├─ 记录里程碑
   └─ 更新会话元数据
   ↓
【长期记忆检索】（可选）
   ├─ 查询相似历史对话
   ├─ 提取用户偏好
   └─ 注入到提示词
   ↓
返回响应
```

---

## 2. 核心组件设计

### 2.1 SessionManager（会话管理器）

**职责**：
- 会话生命周期管理（创建、恢复、结束）
- 协调 Repository 层的调用
- 会话元数据维护

**接口**：
```python
class SessionManager:
    async def create_session(
        customer_uuid: UUID,
        role: str,
        channel_id: str
    ) -> SessionContext

    async def load_session(
        session_uuid: UUID
    ) -> SessionContext

    async def save_message(
        session_uuid: UUID,
        message: Dict[str, Any],
        sender_type: int
    ) -> UUID

    async def update_session_metadata(
        session_uuid: UUID,
        updates: Dict[str, Any]
    ) -> None

    async def close_session(
        session_uuid: UUID
    ) -> None
```

### 2.2 MemoryStore（记忆存储）

**职责**：
- 用户画像存储与检索
- 里程碑历史管理
- 长期记忆检索（相似对话、用户偏好）

**接口**：
```python
class MemoryStore:
    # 用户画像
    async def save_user_profile(
        customer_uuid: UUID,
        profile: Dict[str, Any]
    ) -> None

    async def load_user_profile(
        customer_uuid: UUID
    ) -> Dict[str, Any]

    # 里程碑
    async def save_milestone(
        customer_uuid: UUID,
        session_uuid: UUID,
        milestone_data: Dict[str, Any]
    ) -> None

    async def get_milestone_history(
        customer_uuid: UUID,
        limit: int = 10
    ) -> List[Dict[str, Any]]

    # 长期记忆检索
    async def search_similar_conversations(
        customer_uuid: UUID,
        query: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]

    async def get_user_preferences(
        customer_uuid: UUID
    ) -> Dict[str, Any]
```

### 2.3 Repository 层

**ConversationRepository**：
```python
class ConversationRepository:
    async def create_session(
        session_data: ConversationSessionV3
    ) -> UUID

    async def get_session_by_uuid(
        session_uuid: UUID
    ) -> Optional[ConversationSessionV3]

    async def list_customer_sessions(
        customer_uuid: UUID,
        limit: int = 10
    ) -> List[ConversationSessionV3]

    async def add_message(
        message_data: ConversationMessageV3
    ) -> UUID

    async def get_session_messages(
        session_uuid: UUID,
        limit: int = 50
    ) -> List[ConversationMessageV3]
```

**CustomerRepository**：
```python
class CustomerRepository:
    async def get_or_create_customer(
        channel_customer_id: str,
        channel_uuid: UUID
    ) -> CustomerV2

    async def update_metadata(
        customer_uuid: UUID,
        metadata: Dict[str, Any]
    ) -> None

    async def get_customer_tags(
        customer_uuid: UUID
    ) -> List[str]
```

**StageRepository**：
```python
class StageRepository:
    async def save_stage_info(
        stage_data: StageInfoV2
    ) -> UUID

    async def get_latest_stage(
        customer_uuid: UUID
    ) -> Optional[StageInfoV2]

    async def get_stage_history(
        customer_uuid: UUID,
        limit: int = 10
    ) -> List[StageInfoV2]
```

---

## 3. 工作流集成

### 3.1 会话启动流程

```python
# agent/cli.py 改进版

async def run_interactive_with_memory(
    role: str,
    customer_id: str,
    channel_id: str,
    resume_session_id: Optional[str] = None
):
    # 1. 初始化会话管理器
    session_manager = SessionManager()
    memory_store = MemoryStore()

    # 2. 恢复或创建会话
    if resume_session_id:
        session_ctx = await session_manager.load_session(
            UUID(resume_session_id)
        )
        print(f"✅ 恢复会话: {session_ctx.session_uuid}")
    else:
        session_ctx = await session_manager.create_session(
            customer_uuid=UUID(customer_id),
            role=role,
            channel_id=channel_id
        )
        print(f"✅ 创建新会话: {session_ctx.session_uuid}")

    # 3. 加载长期记忆
    user_profile = await memory_store.load_user_profile(
        session_ctx.customer_uuid
    )
    milestone_history = await memory_store.get_milestone_history(
        session_ctx.customer_uuid
    )

    # 4. 构建初始状态
    state = init_state(
        role=role,
        messages=session_ctx.messages,
        is_fresh_user=(len(session_ctx.messages) == 0),
        external_objective_facts={
            "user_profile": user_profile,
            "milestone_history": milestone_history
        }
    )

    # 5. 对话循环
    while True:
        user_input = input("👤 用户: ").strip()
        if user_input.lower() in ['exit', 'quit']:
            break

        # 5.1 保存用户消息
        user_message = {
            "role": "user",
            "content": user_input,
            "user_local_timestamp": datetime.now().isoformat()
        }
        await session_manager.save_message(
            session_uuid=session_ctx.session_uuid,
            message=user_message,
            sender_type=0  # 0=用户
        )
        state["messages"].append(user_message)

        # 5.2 执行图
        result = await agent.ainvoke(state)  # 使用异步接口
        state = result

        # 5.3 保存系统回复
        content_foreign = result.get("content_foreign", [])
        for msg in content_foreign:
            await session_manager.save_message(
                session_uuid=session_ctx.session_uuid,
                message={"role": "assistant", "content": msg},
                sender_type=1  # 1=系统
            )

        # 5.4 更新用户画像和里程碑
        if result.get("user_profile"):
            await memory_store.save_user_profile(
                customer_uuid=session_ctx.customer_uuid,
                profile=result["user_profile"]
            )

        if result.get("context_snapshot"):
            await memory_store.save_milestone(
                customer_uuid=session_ctx.customer_uuid,
                session_uuid=session_ctx.session_uuid,
                milestone_data=result["context_snapshot"]
            )

        # 5.5 显示回复
        print(f"\n🤖 系统:")
        for msg in content_foreign:
            print(f"  {msg}")

    # 6. 关闭会话
    await session_manager.close_session(session_ctx.session_uuid)
    print("\n👋 会话已保存，再见！")
```

### 3.2 节点集成示例（可选）

如果需要在节点内部访问长期记忆：

```python
# agent/nodes/ae2_node.py 改进版

async def ae2_node_with_memory(state: SalesState) -> Dict[str, Any]:
    """AE2 节点：带长期记忆增强"""

    # 1. 从 external_objective_facts 获取历史画像
    external_facts = state.get("external_objective_facts", {})
    historical_profile = external_facts.get("user_profile", {})

    # 2. 准备输入变量（注入历史画像）
    messages = state.get("messages", [])
    variables = {
        "full_conversation_history": messages,
        "latest_message": messages[-1] if messages else None,
        "historical_user_profile": historical_profile  # 新增
    }

    # 3. 渲染提示词
    prompt_store = get_prompt_store()
    prompt = prompt_store.render(
        node="ae2",
        role=state["role"],
        variables=variables
    )

    # 4. 调用 Agent（LLM 会考虑历史画像）
    output: AE2Output = run_structured_agent(agent_and_model, user_prompt)

    # 5. 返回更新
    return {
        "user_profile": output.user_profile.model_dump(),
        "transaction_facts": output.transaction_facts.model_dump()
    }
```

---

## 4. 数据库 Schema 扩展

### 4.1 现有表复用

| 表名 | 用途 | 关键字段 |
|------|------|---------|
| `conversation_session_v3` | 会话元数据 | `conversation_session_uuid`, `customer_uuid`, `total_messages` |
| `conversation_message_v3` | 消息历史 | `message_uuid`, `conversation_session_uuid`, `conversation_message_content` (JSONB) |
| `customer_metadata` | 用户画像 | `customer_uuid`, `customer_metadata` (JSONB) |
| `stage_info_v2` | 里程碑历史 | `customer_uuid`, `stage`, `key_milestones` |
| `entity_tag` | 用户标签 | `entity_uuid`, `tag_uuid` |

### 4.2 新增表（可选）

**长期记忆摘要表**：

```sql
CREATE TABLE conversation_memory_summary (
    memory_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_uuid UUID NOT NULL,
    conversation_session_uuid UUID NOT NULL,
    memory_type VARCHAR(50) NOT NULL,  -- 'preference', 'concern', 'goal'
    memory_content JSONB NOT NULL,
    confidence_score FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,  -- 记忆过期时间

    FOREIGN KEY (customer_uuid) REFERENCES customer_v2(customer_uuid),
    FOREIGN KEY (conversation_session_uuid) REFERENCES conversation_session_v3(conversation_session_uuid)
);

CREATE INDEX idx_memory_customer ON conversation_memory_summary(customer_uuid);
CREATE INDEX idx_memory_type ON conversation_memory_summary(memory_type);
```

**向量检索表（相似对话）**：

```sql
CREATE EXTENSION IF NOT EXISTS vector;  -- 需要 pgvector 扩展

CREATE TABLE conversation_embeddings (
    embedding_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_session_uuid UUID NOT NULL,
    message_uuid UUID,
    embedding vector(1536),  -- OpenAI text-embedding-ada-002
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    FOREIGN KEY (conversation_session_uuid) REFERENCES conversation_session_v3(conversation_session_uuid)
);

CREATE INDEX idx_embedding_vector ON conversation_embeddings
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

---

## 5. 长期记忆检索策略

### 5.1 检索触发点

| 触发点 | 检索内容 | 注入位置 |
|--------|---------|---------|
| **会话启动** | 用户画像、里程碑历史 | `external_objective_facts` |
| **AE2 节点** | 历史交易事实、偏好 | `historical_user_profile` 变量 |
| **AE3 节点** | 历史阶段轨迹 | `milestone_history` 变量 |
| **SC 节点** | 成功的策略历史 | `strategy_precedents` 变量 |
| **DE 节点** | 用户语气偏好、禁忌词 | `user_communication_style` 变量 |

### 5.2 检索算法

**基于规则的检索**：
```python
async def retrieve_relevant_memories(
    customer_uuid: UUID,
    current_stage: str,
    current_intent: str
) -> Dict[str, Any]:
    """基于规则检索相关记忆"""

    # 1. 获取同阶段的历史对话
    stage_history = await db.execute(
        select(ConversationSessionV3)
        .join(StageInfoV2)
        .where(
            StageInfoV2.customer_uuid == customer_uuid,
            StageInfoV2.stage == current_stage
        )
        .order_by(StageInfoV2.created_at.desc())
        .limit(3)
    )

    # 2. 获取相似意图的历史
    similar_intents = await db.execute(
        select(ConversationMessageV3)
        .where(
            ConversationMessageV3.conversation_session_uuid.in_(
                select(ConversationSessionV3.conversation_session_uuid)
                .where(ConversationSessionV3.customer_uuid == customer_uuid)
            ),
            ConversationMessageV3.conversation_message_content['intent'].astext == current_intent
        )
        .limit(5)
    )

    return {
        "stage_history": [s.session_summary for s in stage_history],
        "similar_intents": [m.message_overview for m in similar_intents]
    }
```

**基于向量的检索**（需要 pgvector）：
```python
async def search_similar_conversations_vector(
    customer_uuid: UUID,
    query_embedding: List[float],
    limit: int = 5
) -> List[Dict[str, Any]]:
    """使用向量相似度检索历史对话"""

    results = await db.execute(
        select(
            ConversationEmbeddings,
            ConversationMessageV3
        )
        .join(ConversationMessageV3)
        .where(
            ConversationSessionV3.customer_uuid == customer_uuid
        )
        .order_by(
            ConversationEmbeddings.embedding.cosine_distance(query_embedding)
        )
        .limit(limit)
    )

    return [
        {
            "content": r.ConversationMessageV3.conversation_message_content,
            "similarity": 1 - cosine_distance(r.ConversationEmbeddings.embedding, query_embedding)
        }
        for r in results
    ]
```

---

## 6. 性能优化

### 6.1 缓存策略

```python
from functools import lru_cache
import redis.asyncio as redis

class CachedMemoryStore(MemoryStore):
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.cache_ttl = 3600  # 1小时

    async def load_user_profile(self, customer_uuid: UUID) -> Dict[str, Any]:
        # 1. 尝试从 Redis 读取
        cache_key = f"profile:{customer_uuid}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)

        # 2. 从数据库读取
        profile = await super().load_user_profile(customer_uuid)

        # 3. 写入缓存
        await self.redis.setex(
            cache_key,
            self.cache_ttl,
            json.dumps(profile)
        )

        return profile
```

### 6.2 批量写入

```python
class BatchedSessionManager(SessionManager):
    def __init__(self, batch_size: int = 10):
        self.message_buffer = []
        self.batch_size = batch_size

    async def save_message(self, session_uuid: UUID, message: Dict, sender_type: int):
        self.message_buffer.append({
            "session_uuid": session_uuid,
            "message": message,
            "sender_type": sender_type
        })

        if len(self.message_buffer) >= self.batch_size:
            await self._flush()

    async def _flush(self):
        """批量写入数据库"""
        if not self.message_buffer:
            return

        async with DatabaseContextManager() as db:
            messages = [
                ConversationMessageV3(
                    message_uuid=uuid4(),
                    conversation_session_uuid=m["session_uuid"],
                    sender_type=m["sender_type"],
                    conversation_message_content=m["message"],
                    created_at=datetime.now()
                )
                for m in self.message_buffer
            ]
            db.add_all(messages)
            await db.commit()

        self.message_buffer.clear()
```

---

## 7. 实施路线图

### Phase 1：基础持久化（1-2天）
- [x] 实现 Repository 层（Conversation, Customer, Stage）
- [x] 实现 SessionManager
- [x] 改造 CLI 集成持久化
- [x] 测试会话创建、恢复、消息保存

### Phase 2：长期记忆（2-3天）
- [ ] 实现 MemoryStore
- [ ] 设计记忆检索策略
- [ ] 在 AE2/AE3 节点注入历史画像
- [ ] 测试记忆增强效果

### Phase 3：高级检索（3-5天）
- [ ] 集成 pgvector 扩展
- [ ] 实现向量嵌入生成
- [ ] 实现相似对话检索
- [ ] 添加 Redis 缓存层

### Phase 4：监控与优化（1-2天）
- [ ] 添加性能监控
- [ ] 优化数据库索引
- [ ] 实现批量写入
- [ ] 压力测试

---

## 8. 配置示例

**.env 新增配置**：
```bash
# 数据库配置
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sales_agent
DB_USER=postgres
DB_PASSWORD=your_password

# Redis 配置（可选）
REDIS_HOST=localhost
REDIS_PORT=6379

# 记忆配置
MEMORY_CACHE_TTL=3600          # 缓存过期时间（秒）
MEMORY_MAX_HISTORY=50          # 最大历史消息数
MEMORY_EMBEDDING_MODEL=text-embedding-ada-002  # 嵌入模型
```

---

## 9. 监控指标

| 指标 | 说明 | 告警阈值 |
|------|------|---------|
| `session_create_latency` | 会话创建延迟 | > 500ms |
| `message_save_latency` | 消息保存延迟 | > 200ms |
| `memory_load_latency` | 记忆加载延迟 | > 300ms |
| `db_connection_pool_usage` | 连接池使用率 | > 80% |
| `cache_hit_rate` | 缓存命中率 | < 60% |

---

## 10. 安全考虑

1. **数据加密**：敏感字段（手机号、邮箱）使用 `pgcrypto` 加密
2. **访问控制**：Repository 层强制 `customer_uuid` 过滤，防止跨用户访问
3. **审计日志**：记录所有数据库写操作到 `audit_log` 表
4. **GDPR 合规**：实现 `right_to_be_forgotten()` 方法完全删除用户数据

---

【交付物】

✅ 完整的架构设计文档
✅ 三层架构图
✅ 详细的接口定义
✅ 工作流集成方案
✅ 性能优化策略
✅ 实施路线图
