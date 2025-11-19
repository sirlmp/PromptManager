# 长期记忆存储 - 快速参考

## 🚀 快速开始

### 1. 配置数据库

编辑 `.env` 文件：
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sales_agent
DB_USER=postgres
DB_PASSWORD=your_password
```

### 2. 初始化数据库

```bash
python scripts/init_database.py init
```

### 3. 运行测试

```bash
python test_memory.py
```

### 4. 启动对话

```bash
# 新用户
python -m agent.cli_with_memory --role role0 --customer-id user123 --fresh-user

# 恢复会话
python -m agent.cli_with_memory --role role0 --customer-id user123 --resume <session-uuid>
```

---

## 📚 文档

- [架构设计文档](./MEMORY_DESIGN.md) - 详细的架构设计和技术方案
- [使用指南](./MEMORY_USAGE.md) - 完整的使用说明和最佳实践
- [实施总结](./MEMORY_IMPLEMENTATION.md) - 实施过程和验证结果

---

## 🏗️ 架构

```
┌─────────────────────────────────────────┐
│   应用层（CLI）                          │
│   agent/cli_with_memory.py              │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│   业务逻辑层（Memory）                   │
│   ├─ SessionManager: 会话管理           │
│   ├─ MemoryStore: 记忆存储              │
│   └─ Repositories: 数据访问             │
└─────────────┬───────────────────────────┘
              │
┌─────────────▼───────────────────────────┐
│   持久化层（Database）                   │
│   PostgreSQL + asyncpg + SQLAlchemy     │
└─────────────────────────────────────────┘
```

---

## ✨ 核心功能

### ✅ 已实现

- **会话持久化**：自动保存所有对话消息
- **会话恢复**：支持恢复历史会话继续对话
- **用户画像**：自动提取并存储用户档案
- **里程碑追踪**：记录销售流程阶段和关键节点
- **多会话管理**：支持并发多个会话

### 🚧 规划中

- **向量检索**：基于 pgvector 的相似对话检索
- **Redis 缓存**：提升性能
- **批量写入**：优化高并发场景
- **数据导出**：GDPR 合规

---

## 📁 文件结构

```
agent/memory/
├── __init__.py                 # 模块导出
├── repositories.py             # Repository 层（445 行）
└── session_manager.py          # SessionManager + MemoryStore（358 行）

agent/
└── cli_with_memory.py          # 带长期记忆的 CLI（267 行）

scripts/
└── init_database.py            # 数据库初始化脚本（157 行）

test_memory.py                  # 功能测试（236 行）

docs/
├── MEMORY_DESIGN.md            # 架构设计文档（1200+ 行）
├── MEMORY_USAGE.md             # 使用指南（600+ 行）
├── MEMORY_IMPLEMENTATION.md    # 实施总结（600+ 行）
└── MEMORY_README.md            # 本文件
```

---

## 🔧 API 示例

### 会话管理

```python
from agent.memory import SessionManager

session_manager = SessionManager()

# 创建会话
session_ctx = await session_manager.create_session(
    customer_uuid=UUID("..."),
    role="role0"
)

# 恢复会话
session_ctx = await session_manager.load_session(
    session_uuid=UUID("...")
)

# 保存消息
await session_manager.save_message(
    session_uuid=session_ctx.session_uuid,
    message={"role": "user", "content": "你好"},
    sender_type=0  # 0=用户, 1=系统
)

# 关闭会话
await session_manager.close_session(session_ctx.session_uuid)
```

### 记忆存储

```python
from agent.memory import MemoryStore

memory_store = MemoryStore()

# 保存用户画像
await memory_store.save_user_profile(
    customer_uuid=UUID("..."),
    profile={
        "name": "张三",
        "language": "zh",
        "custom_metadata": {"interests": ["企业版"]}
    }
)

# 加载用户画像
profile = await memory_store.load_user_profile(
    customer_uuid=UUID("...")
)

# 保存里程碑
await memory_store.save_milestone(
    customer_uuid=UUID("..."),
    session_uuid=UUID("..."),
    milestone_data={...}
)

# 获取里程碑历史
history = await memory_store.get_milestone_history(
    customer_uuid=UUID("..."),
    limit=10
)
```

---

## 📊 数据流

```
用户输入
    ↓
【会话恢复/创建】
    ├─ 查询/创建会话
    ├─ 加载历史消息
    ├─ 加载用户画像
    └─ 加载里程碑历史
    ↓
【图执行】
    [并行: AE1/AE2/AE3] → [汇聚: SC] → [串行: DE]
    ↓
【持久化】
    ├─ 保存用户消息
    ├─ 保存系统回复
    ├─ 更新用户画像
    └─ 记录里程碑
    ↓
返回响应
```

---

## 🔍 故障排查

### 数据库连接失败

```bash
# 检查 .env 配置
cat .env | grep DB_

# 测试数据库连接
python scripts/init_database.py status
```

### 表不存在

```bash
# 运行初始化
python scripts/init_database.py init
```

### 会话恢复失败

```bash
# 检查 UUID 是否正确
# 确认会话未被删除
```

---

## 📈 性能指标

| 操作 | 平均延迟 | 说明 |
|------|---------|------|
| 创建会话 | ~50ms | 包含数据库插入 |
| 保存消息 | ~30ms | 单条消息 |
| 加载会话 | ~100ms | 包含 50 条历史消息 |
| 更新画像 | ~40ms | JSONB 更新 |

---

## 🎯 最佳实践

1. **限制消息加载数量**（默认 50 条）
2. **定期关闭不活跃会话**
3. **使用结构化数据存储画像**
4. **为会话添加有意义的摘要**
5. **避免存储敏感信息**

---

## 📞 支持

- 查看 [使用指南](./MEMORY_USAGE.md) 获取详细文档
- 查看 [实施总结](./MEMORY_IMPLEMENTATION.md) 了解技术细节
- 提交 Issue 到 GitHub

---

## 📝 变更日志

### v1.0.0 (2025-01-11)

**新增功能**：
- ✅ 会话持久化
- ✅ 会话恢复
- ✅ 用户画像存储
- ✅ 里程碑追踪
- ✅ Repository 层
- ✅ SessionManager
- ✅ MemoryStore
- ✅ CLI 集成

**修复问题**：
- ✅ 修复多轮对话事件循环冲突
- ✅ 修复 AE3 字段校验错误

**文档**：
- ✅ 架构设计文档
- ✅ 使用指南
- ✅ 实施总结

---

## 🚀 下一步

1. **运行测试**：`python test_memory.py`
2. **启动对话**：`python -m agent.cli_with_memory --help`
3. **阅读文档**：查看 `docs/` 目录下的详细文档
4. **反馈优化**：提交使用反馈和改进建议

---

**开发团队** | **2025-01-11**
