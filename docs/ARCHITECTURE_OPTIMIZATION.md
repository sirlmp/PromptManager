# 架构优化方案：数据库连接稳定性与性能提升

**日期**: 2025-11-12  
**状态**: 提案  
**优先级**: 中高

---

## 问题背景

### 当前问题

1. **数据库连接不稳定**
   - 长时间 LLM 调用（5-10秒）后，数据库连接可能超时
   - 错误：`ConnectionDoesNotExistError: connection was closed in the middle of operation`

2. **性能瓶颈**
   - 每次消息保存都创建新的数据库连接
   - 对话循环中频繁的数据库 I/O
   - 用户画像和里程碑的同步写入阻塞响应

3. **扩展性限制**
   - 单点数据库连接
   - 无缓存层
   - 无异步写入队列

---

## 解决方案对比

### 方案 1：优化现有数据库连接（已实施）✅

**改动**：
- ✅ 启用 `pool_pre_ping=True`（连接健康检查）
- ✅ 增加重试机制（指数退避）
- ✅ 优化连接池配置

**代码示例**：
```python
# database/__init__.py
self.engine = create_async_engine(
    url,
    pool_size=10,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=3600,
    pool_pre_ping=True,  # 关键：每次使用前检查连接
    echo=False
)

# agent/memory/session_manager.py
async def save_message(self, ..., max_retries=3):
    for attempt in range(max_retries):
        try:
            async with DatabaseContextManager() as db:
                # 数据库操作
                return result
        except (OperationalError, DBAPIError) as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # 指数退避
            else:
                raise
```

**优点**：
- ✅ 无需新依赖
- ✅ 改动最小（< 50 行代码）
- ✅ 立即生效
- ✅ 风险可控

**缺点**：
- ⚠️ 未解决性能瓶颈
- ⚠️ 高并发下仍有压力

**适用场景**：
- 当前开发阶段 ✅
- 中小规模部署（< 100 并发）

---

### 方案 2：引入 Redis 缓存层 🟡

**架构**：
```
┌─────────────┐
│   Agent     │
└──────┬──────┘
       │
       ├─────────────┐
       ↓             ↓
┌─────────────┐  ┌─────────────┐
│   Redis     │  │ PostgreSQL  │
│  (缓存)     │  │  (持久化)   │
└─────────────┘  └─────────────┘
```

**实施计划**：

#### 2.1 缓存用户画像
```python
# agent/memory/memory_store.py
import redis.asyncio as redis

class MemoryStore:
    def __init__(self):
        self.redis = redis.from_url("redis://localhost:6379")
    
    async def load_user_profile(self, customer_uuid: UUID):
        # 1. 尝试从 Redis 读取
        cache_key = f"profile:{customer_uuid}"
        cached = await self.redis.get(cache_key)
        
        if cached:
            return json.loads(cached)
        
        # 2. 缓存未命中，从数据库读取
        async with DatabaseContextManager() as db:
            profile = await db.get_user_profile(customer_uuid)
        
        # 3. 写入缓存（TTL 1小时）
        await self.redis.setex(
            cache_key,
            3600,
            json.dumps(profile)
        )
        
        return profile
```

#### 2.2 缓存会话数据
```python
async def get_session_messages(self, session_uuid: UUID):
    cache_key = f"session:{session_uuid}:messages"
    
    # 使用 Redis List 存储消息
    messages = await self.redis.lrange(cache_key, 0, -1)
    
    if messages:
        return [json.loads(m) for m in messages]
    
    # 从数据库加载并缓存
    # ...
```

**依赖**：
```toml
# pyproject.toml
dependencies = [
    "redis[hiredis]>=5.0.0",
]
```

**优点**：
- ✅ 大幅减少数据库读取压力
- ✅ 提升响应速度（缓存命中 < 1ms）
- ✅ 支持分布式部署

**缺点**：
- ❌ 需要维护 Redis 实例
- ❌ 数据一致性需要额外处理
- ❌ 增加运维复杂度

**成本估算**：
- 开发时间：2-3 天
- 运维成本：Redis 实例（约 $20/月）
- 维护成本：中等

**适用场景**：
- 生产环境
- 高并发读取（> 100 QPS）
- 多实例部署

---

### 方案 3：引入 Kafka 消息队列 🟡

**架构**：
```
┌─────────────┐
│   Agent     │
└──────┬──────┘
       │
       ├──────────────────┐
       ↓                  ↓
┌─────────────┐    ┌─────────────┐
│   Kafka     │    │ PostgreSQL  │
│  (异步写)   │    │  (同步读)   │
└──────┬──────┘    └─────────────┘
       │
       ↓
┌─────────────┐
│  Consumer   │
│  (批量写)   │
└──────┬──────┘
       │
       ↓
┌─────────────┐
│ PostgreSQL  │
└─────────────┘
```

**实施计划**：

#### 3.1 异步消息写入
```python
# agent/memory/async_writer.py
from aiokafka import AIOKafkaProducer

class AsyncMessageWriter:
    def __init__(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers='localhost:9092'
        )
    
    async def save_message_async(self, session_uuid, message):
        # 发送到 Kafka，不等待写入数据库
        await self.producer.send(
            'conversation-messages',
            key=str(session_uuid).encode(),
            value=json.dumps(message).encode()
        )
```

#### 3.2 消费者批量写入
```python
# agent/memory/consumer.py
from aiokafka import AIOKafkaConsumer

async def consume_messages():
    consumer = AIOKafkaConsumer(
        'conversation-messages',
        bootstrap_servers='localhost:9092',
        group_id='db-writer'
    )
    
    batch = []
    async for msg in consumer:
        batch.append(json.loads(msg.value))
        
        # 批量写入（每 100 条或 5 秒）
        if len(batch) >= 100:
            await batch_insert_to_db(batch)
            batch = []
```

**依赖**：
```toml
dependencies = [
    "aiokafka>=0.10.0",
]
```

**优点**：
- ✅ 完全异步，不阻塞主流程
- ✅ 数据持久化保证（Kafka 日志）
- ✅ 支持重试和死信队列
- ✅ 批量写入提升性能

**缺点**：
- ❌ 架构复杂度大幅增加
- ❌ 需要维护 Kafka 集群
- ❌ 读取操作仍需直连数据库
- ❌ 数据延迟（最终一致性）

**成本估算**：
- 开发时间：1-2 周
- 运维成本：Kafka 集群（约 $100/月）
- 维护成本：高

**适用场景**：
- 大规模生产环境
- 高吞吐量写入（> 1000 QPS）
- 需要事件溯源
- 微服务架构

---

### 方案 4：混合方案（生产级）🟢

**架构**：
```
                    ┌─────────────┐
                    │   Agent     │
                    └──────┬──────┘
                           │
        ┌──────────────────┼──────────────────┐
        ↓                  ↓                  ↓
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Redis     │    │   Kafka     │    │ PostgreSQL  │
│  (缓存读)   │    │  (异步写)   │    │  (同步读)   │
└─────────────┘    └──────┬──────┘    └─────────────┘
                          │
                          ↓
                   ┌─────────────┐
                   │  Consumer   │
                   │  (批量写)   │
                   └──────┬──────┘
                          │
                          ↓
                   ┌─────────────┐
                   │ PostgreSQL  │
                   └─────────────┘
```

**数据流**：
1. **读取路径**：Agent → Redis (缓存) → PostgreSQL (持久化)
2. **写入路径**：Agent → Kafka (队列) → Consumer → PostgreSQL

**优点**：
- ✅ 读写分离，性能最优
- ✅ 高可用、高扩展
- ✅ 数据一致性保证

**缺点**：
- ❌ 架构复杂度最高
- ❌ 运维成本最高
- ❌ 开发周期最长

**适用场景**：
- 企业级生产环境
- 超高并发（> 10000 QPS）
- 多地域部署

---

## 推荐实施路线图

### 阶段 1：立即修复（已完成）✅
**时间**：1 天  
**状态**：已完成 90%

- [x] 启用 `pool_pre_ping`
- [x] 增加重试机制
- [x] 优化连接池配置
- [ ] 全面测试验证

### 阶段 2：性能优化（1-2 周）🔄
**优先级**：中

- [ ] 引入 Redis 缓存用户画像
- [ ] 缓存会话消息（最近 N 条）
- [ ] 实现缓存失效策略
- [ ] 性能基准测试

**预期收益**：
- 数据库读取压力 ↓ 70%
- 响应时间 ↓ 30%

### 阶段 3：异步写入（2-4 周）🔄
**优先级**：低

- [ ] 引入 Kafka 消息队列
- [ ] 实现异步消息写入
- [ ] 开发消费者服务
- [ ] 监控和告警

**预期收益**：
- 写入阻塞时间 ↓ 90%
- 吞吐量 ↑ 5x

### 阶段 4：生产优化（持续）🔄
**优先级**：低

- [ ] 读写分离
- [ ] 数据库分片
- [ ] 多地域部署
- [ ] 灾难恢复

---

## 技术决策矩阵

| 方案 | 开发成本 | 运维成本 | 性能提升 | 复杂度 | 推荐场景 |
|------|---------|---------|---------|--------|---------|
| 方案 1：优化连接 | 低 (1天) | 低 | +20% | 低 | ✅ 当前阶段 |
| 方案 2：Redis | 中 (1周) | 中 | +50% | 中 | 🟡 生产环境 |
| 方案 3：Kafka | 高 (2周) | 高 | +80% | 高 | 🟡 大规模 |
| 方案 4：混合 | 很高 (1月) | 很高 | +200% | 很高 | 🔴 企业级 |

---

## 当前建议

### 立即执行（本周）✅
1. ✅ 完成方案 1 的全部改动
2. 🔄 进行压力测试验证
3. 🔄 监控数据库连接池状态

### 短期规划（1 个月）
1. 评估 Redis 引入的必要性
2. 进行性能基准测试
3. 制定详细的 Redis 集成方案

### 中期规划（3 个月）
1. 根据实际负载决定是否引入 Kafka
2. 优化数据库查询性能
3. 实现更完善的监控体系

---

## 监控指标

### 关键指标
- 数据库连接池使用率
- 平均响应时间
- 数据库操作失败率
- 重试次数统计

### 告警阈值
- 连接池使用率 > 80%
- 响应时间 > 5 秒
- 失败率 > 1%
- 重试率 > 5%

---

## 参考资料

- [SQLAlchemy Connection Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html)
- [Redis Best Practices](https://redis.io/docs/manual/patterns/)
- [Kafka Use Cases](https://kafka.apache.org/uses)
- [Database Connection Pool Sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing)

---

**最后更新**: 2025-11-12  
**下次审查**: 2025-11-19
