# 长期记忆存储 - 使用指南

## 目录

1. [快速开始](#快速开始)
2. [架构概览](#架构概览)
3. [功能特性](#功能特性)
4. [安装配置](#安装配置)
5. [使用示例](#使用示例)
6. [API 文档](#api-文档)
7. [最佳实践](#最佳实践)
8. [故障排查](#故障排查)

---

## 快速开始

### 1. 配置数据库

在 `.env` 文件中配置数据库连接：

```bash
# 数据库配置
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sales_agent
DB_USER=postgres
DB_PASSWORD=your_password
```

### 2. 初始化数据库

```bash
# 创建表结构和索引
python scripts/init_database.py init

# 检查数据库状态
python scripts/init_database.py status
```

### 3. 运行测试

```bash
# 测试基础功能
python test_memory.py
```

### 4. 启动交互式对话（带长期记忆）

```bash
# 新用户首次对话
python -m agent.cli_with_memory \
  --role role0 \
  --customer-id user123 \
  --fresh-user

# 恢复已有会话
python -m agent.cli_with_memory \
  --role role0 \
  --customer-id user123 \
  --resume <session-uuid>
```

---

## 架构概览

### 三层架构

```
┌─────────────────────────────────────────┐
│   应用层（LangGraph）                     │
│   - agent/cli_with_memory.py            │
│   - agent/graph/agent.py                │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│   业务逻辑层（Memory）                    │
│   - SessionManager: 会话管理             │
│   - MemoryStore: 记忆存储                │
│   - Repositories: 数据访问               │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│   持久化层（Database）                   │
│   - PostgreSQL + asyncpg                │
│   - SQLAlchemy ORM (async)              │
│   - 64 个表模型                          │
└─────────────────────────────────────────┘
```

### 数据流

```
用户输入
   ↓
【会话管理】
   ├─ 恢复/创建会话
   ├─ 加载用户画像
   └─ 加载里程碑历史
   ↓
【图执行】
   [并行: AE1/AE2/AE3] → [汇聚: SC] → [串行: DE]
   ↓
【持久化】
   ├─ 保存消息
   ├─ 更新用户画像
   └─ 记录里程碑
   ↓
返回响应
```

---

## 功能特性

### 1. 会话持久化

- ✅ 自动保存所有对话消息
- ✅ 支持会话恢复
- ✅ 多会话并发管理
- ✅ 会话元数据追踪（创建时间、消息数、摘要）

### 2. 用户画像存储

- ✅ 自动提取并保存用户档案（AE2 输出）
- ✅ 支持自定义元数据（JSONB）
- ✅ 画像增量更新
- ✅ 支持标签系统

### 3. 里程碑追踪

- ✅ 记录销售生命周期阶段
- ✅ 追踪关键里程碑达成
- ✅ 阶段历史查询
- ✅ 时间轴可视化

### 4. 长期记忆检索（规划中）

- 🚧 基于向量的相似对话检索（需 pgvector）
- 🚧 用户偏好分析
- 🚧 历史策略复用
- 🚧 智能推荐

---

## 安装配置

### 前置条件

- Python ≥ 3.10
- PostgreSQL ≥ 13
- 已安装项目依赖（`pip install -e .`）

### 数据库设置

#### 方式 1：使用已有数据库

如果你已经有数据库（包含 64 个表模型），只需配置 `.env`：

```bash
DB_HOST=your_db_host
DB_PORT=5432
DB_NAME=your_db_name
DB_USER=your_username
DB_PASSWORD=your_password
```

#### 方式 2：创建新数据库

```bash
# 1. 创建数据库
psql -U postgres
CREATE DATABASE sales_agent;
\q

# 2. 运行初始化脚本
python scripts/init_database.py init
```

### 验证安装

```bash
# 检查数据库连接
python scripts/init_database.py status

# 运行功能测试
python test_memory.py
```

---

## 使用示例

### 示例 1：基础对话（带持久化）

```bash
# 启动对话
python -m agent.cli_with_memory \
  --role role0 \
  --customer-id customer_001 \
  --fresh-user

# 对话过程：
# 👤 用户: 我们正在评估企业版
# 🤖 系统: [自动保存消息和画像]
# 👤 用户: exit
# ✅ 会话已保存: <session-uuid>
```

### 示例 2：恢复会话

```bash
# 使用上次的 session-uuid 恢复
python -m agent.cli_with_memory \
  --role role0 \
  --customer-id customer_001 \
  --resume 12345678-1234-1234-1234-123456789abc

# 系统会自动加载：
# - 历史消息
# - 用户画像
# - 里程碑历史
```

### 示例 3：编程式使用

```python
import asyncio
from uuid import UUID
from agent.memory import SessionManager, MemoryStore

async def main():
    # 创建管理器
    session_manager = SessionManager()
    memory_store = MemoryStore()

    # 创建会话
    session_ctx = await session_manager.create_session(
        customer_uuid=UUID("..."),
        role="role0"
    )

    # 保存消息
    await session_manager.save_message(
        session_uuid=session_ctx.session_uuid,
        message={"role": "user", "content": "你好"},
        sender_type=0
    )

    # 保存用户画像
    await memory_store.save_user_profile(
        customer_uuid=UUID("..."),
        profile={"name": "张三", "language": "zh"}
    )

    # 关闭会话
    await session_manager.close_session(session_ctx.session_uuid)

asyncio.run(main())
```

---

## API 文档

### SessionManager

#### `create_session(customer_uuid, role, channel_id) -> SessionContext`

创建新会话。

**参数**：
- `customer_uuid` (UUID): 客户 UUID
- `role` (str): 角色 ID（role0/role1）
- `channel_id` (str, 可选): 渠道 ID

**返回**：
- `SessionContext`: 会话上下文对象

#### `load_session(session_uuid, message_limit=50) -> SessionContext`

加载已有会话。

**参数**：
- `session_uuid` (UUID): 会话 UUID
- `message_limit` (int): 加载的最大消息数

**返回**：
- `SessionContext`: 会话上下文对象

**异常**：
- `ValueError`: 会话不存在

#### `save_message(session_uuid, message, sender_type) -> UUID`

保存消息到会话。

**参数**：
- `session_uuid` (UUID): 会话 UUID
- `message` (Dict): 消息字典
- `sender_type` (int): 发送方类型（0=用户, 1=系统）

**返回**：
- `UUID`: 消息 UUID

#### `close_session(session_uuid, summary=None) -> None`

关闭会话。

**参数**：
- `session_uuid` (UUID): 会话 UUID
- `summary` (str, 可选): 会话摘要

---

### MemoryStore

#### `save_user_profile(customer_uuid, profile) -> None`

保存或更新用户画像。

**参数**：
- `customer_uuid` (UUID): 客户 UUID
- `profile` (Dict): 用户画像数据

#### `load_user_profile(customer_uuid) -> Dict`

加载用户画像。

**参数**：
- `customer_uuid` (UUID): 客户 UUID

**返回**：
- `Dict`: 用户画像数据

#### `save_milestone(customer_uuid, session_uuid, milestone_data) -> UUID`

保存里程碑。

**参数**：
- `customer_uuid` (UUID): 客户 UUID
- `session_uuid` (UUID): 会话 UUID
- `milestone_data` (Dict): 里程碑数据

**返回**：
- `UUID`: 阶段信息 UUID

#### `get_milestone_history(customer_uuid, limit=10) -> List[Dict]`

获取里程碑历史。

**参数**：
- `customer_uuid` (UUID): 客户 UUID
- `limit` (int): 返回数量限制

**返回**：
- `List[Dict]`: 里程碑历史列表

---

## 最佳实践

### 1. 会话管理

**✅ 推荐做法**：
- 每个用户每次对话创建一个新会话
- 使用有意义的 `customer_id`（如手机号、邮箱）
- 定期关闭不活跃的会话
- 为会话添加摘要，便于后续查找

**❌ 避免**：
- 长时间不关闭会话（>24小时）
- 在单个会话中混合多个主题
- 频繁创建和销毁会话

### 2. 用户画像

**✅ 推荐做法**：
- 使用 `custom_metadata` 存储自定义字段
- 定期更新画像（每轮对话后）
- 使用结构化数据（避免存储原始文本）

**❌ 避免**：
- 存储敏感信息（密码、信用卡）
- 画像数据过大（>1MB）
- 频繁覆盖完整画像（使用增量更新）

### 3. 性能优化

**✅ 推荐做法**：
- 限制消息历史加载数量（`message_limit=50`）
- 使用连接池（已默认配置）
- 批量操作时使用事务

**❌ 避免**：
- 在循环中频繁创建数据库连接
- 加载完整会话历史（使用分页）
- 同步阻塞数据库操作

---

## 故障排查

### 问题 1：数据库连接失败

**错误信息**：
```
asyncpg.exceptions.InvalidPasswordError: password authentication failed
```

**解决方案**：
1. 检查 `.env` 中的数据库配置
2. 确认数据库服务已启动
3. 验证用户名和密码

### 问题 2：表不存在

**错误信息**：
```
relation "conversation_session_v3" does not exist
```

**解决方案**：
```bash
# 运行数据库初始化
python scripts/init_database.py init
```

### 问题 3：会话恢复失败

**错误信息**：
```
ValueError: 会话不存在: <uuid>
```

**解决方案**：
1. 确认 UUID 正确（复制粘贴完整 UUID）
2. 检查会话是否被标记为已删除
3. 使用以下 SQL 查询：
```sql
SELECT * FROM conversation_session_v3
WHERE conversation_session_uuid = '<uuid>';
```

### 问题 4：性能缓慢

**现象**：
- 消息保存延迟 >1秒
- 会话加载缓慢

**解决方案**：
1. 检查数据库索引：
```bash
python scripts/init_database.py status
```

2. 限制消息加载数量：
```python
session_ctx = await session_manager.load_session(
    session_uuid=uuid,
    message_limit=20  # 减少加载数量
)
```

3. 启用连接池监控（添加日志）

---

## 高级功能（规划中）

### 1. 向量检索（需 pgvector）

```bash
# 安装 pgvector 扩展
psql -U postgres -d sales_agent
CREATE EXTENSION vector;
```

### 2. Redis 缓存层

```bash
# 配置 Redis
REDIS_HOST=localhost
REDIS_PORT=6379
```

### 3. 数据导出

```python
# 导出用户所有数据（GDPR 合规）
from agent.memory.export import export_user_data

data = await export_user_data(customer_uuid)
# 返回 JSON 格式的完整数据
```

---

## 参考文档

- [架构设计文档](./MEMORY_DESIGN.md)
- [数据库模型文档](../database/README.md)
- [API 参考](./API.md)
- [最佳实践](./BEST_PRACTICES.md)

---

## 支持与反馈

如有问题或建议，请：
1. 查看 [故障排查](#故障排查) 章节
2. 提交 Issue 到 GitHub
3. 联系开发团队

---

## 版本历史

### v1.0.0 (2025-01-11)
- ✅ 会话持久化
- ✅ 用户画像存储
- ✅ 里程碑追踪
- ✅ 基础 Repository 层
- ✅ CLI 集成

### v1.1.0 (规划中)
- 🚧 向量检索（pgvector）
- 🚧 Redis 缓存
- 🚧 批量写入优化
- 🚧 数据导出功能
