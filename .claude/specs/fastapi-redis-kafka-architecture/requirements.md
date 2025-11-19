# FastAPI + Redis + Kafka 架构升级需求文档

## 功能概述

本需求旨在将现有的基于 LangGraph 的多代理销售系统升级为高性能、高并发的微服务架构。通过引入 FastAPI 作为 Web 层、Redis 作为缓存层、Kafka 作为异步消息队列、PostgreSQL 作为持久化存储，实现系统的水平扩展能力和异步处理能力。

---

## 1. FastAPI Web 层

**用户故事**：作为系统开发者，我希望使用 FastAPI 提供高性能的 RESTful API 接口，以便客户端能够快速、可靠地与 Agent 系统交互。

### 1.1 API 端点设计

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 客户端发送 POST 请求到 `/api/v1/chat`，**THEN** 系统应返回 200 状态码和会话 ID。
2. **WHILE** 系统运行时，**IF** 客户端发送 GET 请求到 `/api/v1/session/{session_id}`，**THEN** 系统应返回该会话的状态和历史消息。
3. **WHILE** 系统运行时，**IF** 客户端发送 POST 请求到 `/api/v1/chat/{session_id}/message`，**THEN** 系统应接收消息并立即返回 202 状态码表示已接受。
4. **WHILE** 系统运行时，**IF** API 请求失败，**THEN** 系统应返回符合 RFC 7807 的错误响应（包含 type、title、status、detail 字段）。

### 1.2 请求验证与限流

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 请求体不符合预定义的 Pydantic Schema，**THEN** 系统应返回 422 状态码和详细的验证错误信息。
2. **WHILE** 系统运行时，**IF** 单个 IP 在 1 分钟内发送超过 60 个请求，**THEN** 系统应返回 429 状态码（Too Many Requests）。
3. **WHILE** 系统运行时，**IF** 请求缺少必需的认证 Token，**THEN** 系统应返回 401 状态码（Unauthorized）。

### 1.3 异步任务提交

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 客户端提交聊天消息，**THEN** 系统应将任务发送到 Kafka 队列并立即返回任务 ID。
2. **WHILE** 系统运行时，**IF** 客户端查询任务状态（GET `/api/v1/task/{task_id}`），**THEN** 系统应从 Redis 读取状态并返回（pending/processing/completed/failed）。

---

## 2. Agent 集成

**用户故事**：作为系统开发者，我希望 FastAPI 能够无缝调用现有的 LangGraph Agent 系统，以便保持业务逻辑的连续性。

### 2.1 同步调用支持

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 客户端请求同步响应（设置 `sync=true` 参数），**THEN** 系统应直接调用 Agent 并等待结果返回。
2. **WHILE** 同步调用进行时，**IF** Agent 处理时间超过 30 秒，**THEN** 系统应返回 504 状态码（Gateway Timeout）。
3. **WHILE** 同步调用进行时，**IF** Agent 抛出异常，**THEN** 系统应捕获异常并返回 500 状态码和错误详情。

### 2.2 异步调用支持

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 客户端请求异步响应（默认或 `sync=false`），**THEN** 系统应将请求发送到 Kafka 并立即返回任务 ID。
2. **WHILE** 异步任务处理时，**IF** Agent 完成处理，**THEN** 系统应更新 Redis 中的任务状态为 `completed` 并存储结果。
3. **WHILE** 异步任务处理时，**IF** Agent 处理失败，**THEN** 系统应更新任务状态为 `failed` 并记录错误信息。

### 2.3 Agent 配置传递

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 客户端指定 `role_id`，**THEN** 系统应加载对应的角色配置并传递给 Agent。
2. **WHILE** 系统运行时，**IF** 客户端指定 `temperature`、`max_tokens` 等参数，**THEN** 系统应将这些参数传递给 Agent 的 LLM 配置。

---

## 3. Redis 缓存层

**用户故事**：作为系统开发者，我希望使用 Redis 缓存会话状态、任务状态和热点数据，以便减少数据库负载并提升响应速度。

### 3.1 会话状态缓存

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 创建新会话，**THEN** 系统应在 Redis 中存储会话 ID、创建时间、角色 ID，并设置 TTL 为 24 小时。
2. **WHILE** 系统运行时，**IF** 查询会话状态，**THEN** 系统应优先从 Redis 读取，若未命中则从 PostgreSQL 读取并回写 Redis。
3. **WHILE** 系统运行时，**IF** 会话在 24 小时内无活动，**THEN** Redis 应自动过期并删除该会话缓存。

### 3.2 任务状态缓存

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 提交异步任务，**THEN** 系统应在 Redis 中存储任务 ID、状态（pending）、提交时间，并设置 TTL 为 1 小时。
2. **WHILE** 任务处理完成时，**IF** 更新任务状态，**THEN** 系统应同时更新 Redis 和 PostgreSQL。
3. **WHILE** 系统运行时，**IF** 查询任务状态，**THEN** 系统应优先从 Redis 读取。

### 3.3 热点数据缓存

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 角色配置（role params）被读取，**THEN** 系统应缓存到 Redis，TTL 为 1 小时。
2. **WHILE** 系统运行时，**IF** DIP 模板被频繁访问（10 分钟内超过 10 次），**THEN** 系统应将其缓存到 Redis。
3. **WHILE** 系统运行时，**IF** 缓存的角色配置被更新，**THEN** 系统应立即删除 Redis 中的对应缓存。

---

## 4. PostgreSQL 持久化存储

**用户故事**：作为系统开发者，我希望使用 PostgreSQL 持久化存储所有会话、消息、任务记录，以便支持长期查询和数据分析。

### 4.1 数据模型设计

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 创建新会话，**THEN** 系统应在 `sessions` 表中插入记录（id, role_id, created_at, updated_at）。
2. **WHILE** 系统运行时，**IF** 发送消息，**THEN** 系统应在 `messages` 表中插入记录（id, session_id, role, content, timestamp）。
3. **WHILE** 系统运行时，**IF** 创建异步任务，**THEN** 系统应在 `tasks` 表中插入记录（id, session_id, status, created_at, completed_at, result）。

### 4.2 数据一致性保证

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** Redis 中的数据与 PostgreSQL 不一致，**THEN** 系统应以 PostgreSQL 为准并同步更新 Redis。
2. **WHILE** 系统运行时，**IF** 数据库写入失败，**THEN** 系统应删除 Redis 中的对应缓存并返回错误。
3. **WHILE** 系统运行时，**IF** 任务状态更新，**THEN** 系统应使用事务确保 PostgreSQL 和 Redis 的原子性更新。

### 4.3 查询优化

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 查询会话历史消息，**THEN** 系统应使用索引（session_id + timestamp）确保查询时间小于 100ms。
2. **WHILE** 系统运行时，**IF** 查询用户的所有会话，**THEN** 系统应支持分页（limit + offset）并返回总数。
3. **WHILE** 系统运行时，**IF** 数据库连接池耗尽，**THEN** 系统应返回 503 状态码（Service Unavailable）。

---

## 5. Kafka 异步消息队列

**用户故事**：作为系统开发者，我希望使用 Kafka 处理异步任务，以便解耦 Web 层和 Agent 层，实现系统的水平扩展。

### 5.1 消息生产

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** FastAPI 接收到异步请求，**THEN** 系统应将消息发送到 Kafka Topic `agent-tasks`，包含 task_id、session_id、message、metadata。
2. **WHILE** 系统运行时，**IF** Kafka 不可用，**THEN** 系统应降级为同步处理并记录警告日志。
3. **WHILE** 系统运行时，**IF** 消息发送失败，**THEN** 系统应重试最多 3 次，若仍失败则返回 503 状态码。

### 5.2 消息消费

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** Worker 从 Kafka 消费消息，**THEN** 系统应调用 Agent 处理任务并更新任务状态。
2. **WHILE** 任务处理时，**IF** Agent 处理成功，**THEN** Worker 应提交 Kafka Offset 并更新 Redis/PostgreSQL。
3. **WHILE** 任务处理时，**IF** Agent 处理失败，**THEN** Worker 应将消息发送到 Dead Letter Queue (DLQ) `agent-tasks-dlq`。

### 5.3 消息顺序与幂等性

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 同一会话的多条消息被发送，**THEN** 系统应使用 `session_id` 作为 Partition Key 确保顺序消费。
2. **WHILE** 系统运行时，**IF** Worker 重复消费同一消息，**THEN** 系统应通过 `task_id` 检查是否已处理并跳过重复执行。
3. **WHILE** 系统运行时，**IF** Kafka 重平衡发生，**THEN** Worker 应安全停止当前任务并从上次提交的 Offset 恢复。

---

## 6. 错误处理与监控

**用户故事**：作为系统运维人员，我希望系统具备完善的错误处理和监控能力，以便快速定位和解决问题。

### 6.1 错误处理

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 任何组件抛出异常，**THEN** 系统应捕获异常、记录日志（包含 trace_id）、返回用户友好的错误信息。
2. **WHILE** 系统运行时，**IF** Redis 连接失败，**THEN** 系统应降级为直接访问 PostgreSQL 并记录警告。
3. **WHILE** 系统运行时，**IF** PostgreSQL 连接失败，**THEN** 系统应返回 503 状态码并触发告警。

### 6.2 日志记录

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 收到 API 请求，**THEN** 系统应记录请求日志（method、path、status_code、duration、trace_id）。
2. **WHILE** 系统运行时，**IF** Agent 处理任务，**THEN** 系统应记录任务日志（task_id、session_id、agent_name、duration、status）。
3. **WHILE** 系统运行时，**IF** 发生错误，**THEN** 系统应记录错误日志（level=ERROR、trace_id、exception_type、stack_trace）。

### 6.3 健康检查

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 访问 `/health` 端点，**THEN** 系统应检查 Redis、PostgreSQL、Kafka 连接状态并返回 JSON 响应。
2. **WHILE** 系统运行时，**IF** 任一依赖服务不可用，**THEN** `/health` 应返回 503 状态码和具体失败信息。
3. **WHILE** 系统运行时，**IF** 访问 `/metrics` 端点，**THEN** 系统应返回 Prometheus 格式的指标（请求数、延迟、错误率、队列深度）。

---

## 7. 部署与配置

**用户故事**：作为系统运维人员,我希望系统支持灵活的配置和容器化部署，以便在不同环境中快速部署和扩展。

### 7.1 配置管理

**EARS 格式验收标准**：

1. **WHILE** 系统启动时，**IF** 存在环境变量或 `.env` 文件，**THEN** 系统应加载配置（数据库连接、Redis URL、Kafka Broker、API Key）。
2. **WHILE** 系统运行时，**IF** 配置缺失或无效，**THEN** 系统应拒绝启动并输出清晰的错误信息。
3. **WHILE** 系统运行时，**IF** 配置中包含敏感信息，**THEN** 系统应支持从环境变量或密钥管理服务读取。

### 7.2 容器化支持

**EARS 格式验收标准**：

1. **WHILE** 系统部署时，**IF** 使用 Docker Compose，**THEN** 系统应提供配置文件启动 FastAPI、Worker、Redis、PostgreSQL、Kafka。
2. **WHILE** 系统部署时，**IF** 使用 Kubernetes，**THEN** 系统应提供 Deployment、Service、ConfigMap、Secret 的 YAML 配置。
3. **WHILE** 系统扩展时，**IF** 增加 Worker 副本数，**THEN** 系统应支持自动负载均衡和 Kafka 分区重分配。

---

## 8. 性能与可扩展性

**用户故事**：作为系统架构师，我希望系统能够支持高并发和水平扩展，以便应对业务增长。

### 8.1 性能指标

**EARS 格式验收标准**：

1. **WHILE** 系统运行时，**IF** 并发请求数为 1000 QPS，**THEN** API 响应时间 P95 应小于 500ms（不含 Agent 处理时间）。
2. **WHILE** 系统运行时，**IF** Redis 缓存命中率低于 80%，**THEN** 系统应记录警告并触发缓存预热。
3. **WHILE** 系统运行时，**IF** Kafka 消息积压超过 10000 条，**THEN** 系统应触发告警并自动扩展 Worker。

### 8.2 水平扩展

**EARS 格式验收标准**：

1. **WHILE** 系统扩展时，**IF** 增加 FastAPI 实例，**THEN** 负载均衡器应自动分发流量且无需重启现有实例。
2. **WHILE** 系统扩展时，**IF** 增加 Worker 实例，**THEN** Kafka 应自动重平衡分区且不丢失消息。
3. **WHILE** 系统扩展时，**IF** Redis 内存不足，**THEN** 系统应支持 Redis Cluster 或切换到分布式缓存。

---

## 边界条件与约束

1. **兼容性约束**：必须保持与现有 LangGraph Agent 系统的 100% 兼容，不修改 Agent 的核心逻辑。
2. **数据迁移约束**：需要提供从 Supabase Memory 系统到 PostgreSQL 的数据迁移方案。
3. **向后兼容**：现有的 CLI 接口（`agent/cli.py`、`agent/cli_with_memory.py`）应继续可用。
4. **安全约束**：所有 API 端点必须支持认证（JWT 或 API Key），敏感数据必须加密存储。
5. **可观测性约束**：所有服务必须支持分布式追踪（OpenTelemetry）和结构化日志（JSON 格式）。

---

## 成功标准

1. 系统能够在 1000 QPS 并发下稳定运行，API P95 响应时间 < 500ms。
2. Redis 缓存命中率 ≥ 80%。
3. 异步任务端到端处理时间（提交 → 完成）< 5 秒（Agent 处理时间除外）。
4. 系统通过 24 小时压力测试，无内存泄漏、连接泄漏、消息丢失。
5. 部署脚本能够在 10 分钟内完成完整环境搭建（本地 Docker Compose）。
6. 所有核心功能具备单元测试（覆盖率 ≥ 80%）和集成测试。

---

## 技术栈总结

- **Web 层**：FastAPI + Uvicorn
- **缓存层**：Redis (Standalone 或 Cluster)
- **持久化层**：PostgreSQL + SQLAlchemy/AsyncPG
- **消息队列**：Kafka + aiokafka
- **Agent 系统**：LangGraph（保持现有实现）
- **监控**：Prometheus + Grafana + OpenTelemetry
- **部署**：Docker + Docker Compose / Kubernetes
