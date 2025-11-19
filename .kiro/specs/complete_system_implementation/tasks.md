# 实现任务列表

> 本任务列表基于 requirements.md 和 design.md，覆盖从当前代码状态到完整系统实现的所有编码任务。
> 标记 `*` 的子任务为可选任务（如单元测试），可根据需要跳过。

---

- [x] ## 1. 基础设施层实现
- [x] 1.1 配置项目依赖与环境
  - 完善 `pyproject.toml`，声明所有核心依赖（LangGraph, Pydantic, OpenAI, jsonschema, PyYAML, python-dotenv, Jinja2）
  - 创建 `.env.example` 文件，包含必要的环境变量模板（OPENAI_API_KEY, OPENAI_MODEL 等）
  - 确保项目可通过 `pip install -e .` 或 `uv sync` 安装
  - _需求: 1.1_

- [x] 1.2 实现 Pydantic AI 模型配置
  - 在 `agent/tools/llm_client.py` 实现 `get_model()` 函数
  - 支持从环境变量读取配置（BAILIAN_API_KEY, BAILIAN_API_URL, BAILIAN_MODEL_ID）
  - 使用 `OpenAIModel` 配置 OpenAI 兼容接口
  - 实现 `create_agent()` 辅助函数，用于创建 Pydantic AI Agent
  - 支持自定义 base_url（兼容自建 LLM）
  - _需求: 1.2_

- [x] 1.3 定义基础数据模型
  - 在 `agent/contracts/base.py` 定义 `RikaMessage` 模型（source, content, user_local_timestamp）
  - 定义 `SystemTimestamp` 模型（utc_iso）
  - 定义 `PaymentMethodEnum` 枚举（COD）
  - 定义 `PaymentStatus` 模型（payment_method, state, payment_amount, payment_timestamp）
  - 定义 `ShippingStatusEnum` 枚举（NOT_SHIPPED, SHIPPED, DELIVERY, DELIVERED, EXCEPTION）
  - 定义 `LogisticsStatus` 模型（shipping_status, tracking_number, delivery_confirmed, delivery_timestamp）
  - 定义 `ExternalObjectiveFact` 模型（system_timestamp, payment_status, logistics_status）
  - 确保所有字段包含完整的类型注解和描述，与 requirements.md 中的定义完全一致
  - _需求: 1.3_

- [x] 1.4 完善节点输出契约
  - 在 `agent/contracts/ae1.py` 完善 `AE1Output` 模型（primary_signal, is_repetitive_signal, basis_for_judgment）
  - 在 `agent/contracts/ae2.py` 完善 `AE2Output` 模型（user_profile, transaction_facts）
  - 在 `agent/contracts/ae3.py` 完善 `AE3Output` 模型（ae3_sales_process_snapshot, context_package_id）
  - 在 `agent/contracts/sc.py` 完善 `SCOutput` 模型（response_type, command_for_de, command_for_system）
  - 在 `agent/contracts/de.py` 完善 `DEOutput` 模型（content_foreign）
  - 在 `agent/contracts/emergence.py` 完善涌现模型（EmergentSignal, EmergentDIPScaffold）
  - 确保所有模型启用 `model_config = {"strict": True}`
  - _需求: 1.4_

- [x] 1.5 实现 IO Schema 生成器
  - 在 `prompts/scripts/gen_io_schema.py` 实现 Schema 生成逻辑
  - 读取 `agent/contracts/*.py` 中的 Pydantic 模型
  - 使用 `model.model_json_schema()` 生成 JSON Schema
  - 写入 `prompts/schemas/io/<node>.output.schema.json`
  - 支持 `--verify` 参数校验生成的 Schema 有效性
  - _需求: 1.4_

- [x] 1.6 实现 Pydantic AI 结构化输出机制
  - 在 `agent/runtime/structured_call.py` 实现 `create_agent_for_node()` 函数
  - 创建 Pydantic AI Agent 实例，配置 `output_type`、`system_prompt`、`deps_type`、`retries`
  - 实现 `run_structured_agent()` 函数，调用 `agent.run_sync()` 并返回结构化输出
  - 记录 token 消耗（`result.usage()`）到日志（DEBUG 级别）
  - 抛出有意义的异常（ModelError, ValidationError）
  - _需求: 1.5_

- [x] 1.7 添加 Python 包初始化文件
  - 为所有子目录添加 `__init__.py` 文件（agent/, agent/graph/, agent/nodes/, agent/contracts/, agent/emergence/, agent/emergence/detectors/, agent/emergence/generators/, agent/emergence/policies/, agent/emergence/registry/, agent/emergence/subgraphs/, agent/promptkit/, agent/runtime/, agent/tools/, agent/state/, agent/utils/）
  - 在顶层 `agent/__init__.py` 导出核心类型和函数
  - _需求: 1.6_

---

- [x] ## 2. 提示词系统实现

- [ ] 2.1 实现 PromptStore 核心功能
  - 在 `agent/promptkit/loader.py` 实现 `PromptStore` 类
  - 实现 `render(node, role, variables)` 方法
  - 解析 `prompts/core/{node}/{node}.manifest.yaml`
  - 按 manifest 顺序拼接 7 段片段（1_identity ~ 7_activation）
  - 加载共享协议（`_shared_protocols/*.md`）并插入指定位置
  - 加载节点特定协议（`core/{node}/protocols/*.md`）
  - 加载角色包参数（`roles/{role}/params/*.json`）
  - 加载角色包资产（`roles/{role}/asset/*.json`）
  - 使用 Jinja2 渲染变量
  - 验证 manifest 中 `variables.required` 字段，缺失时抛出异常
  - 返回字典：`{"system": "...", "user": "..."}`
  - _需求: 2.1_

- [ ] 2.2 实现提示词缓存机制
  - 在 `PromptStore` 中实现基于文件 mtime 的缓存失效机制
  - 实现 `_is_cache_valid()` 方法
  - 实现 `_get_max_mtime()` 方法，检查所有相关文件的 mtime
  - 缓存键为 `(node, role)` 元组
  - _需求: 2.1 (高级功能)_

- [ ] 2.3 实现 Top-N 注入策略
  - 在 `PromptStore` 中实现 `_filter_assets_by_relevance()` 方法
  - 对于 DE 节点，只加载 `command_for_de.dip_chain_to_execute` 中的 DIPs
  - 对于其他节点，加载全部资产（或根据需要进一步过滤）
  - _需求: 2.1 (高级功能)_

- [ ] 2.4 编写核心提示词内容
  - 为 AE1 节点编写完整的 7 段提示词（基于 Legacy v5.1 方法论）
  - 为 AE2 节点编写完整的 7 段提示词
  - 为 AE3 节点编写完整的 7 段提示词
  - 为 SC 节点编写完整的 7 段提示词
  - 为 DE 节点编写完整的 7 段提示词
  - 确保每个节点的 `5_io_contract.md` 引用正确的 IO Schema 文件路径
  - _需求: 2.2_

- [ ] 2.5 创建节点 Manifest 文件
  - 为每个节点创建 `{node}.manifest.yaml` 文件
  - 定义 `fragment_order`（7 段片段顺序）
  - 定义 `shared_protocols`（共享协议列表）
  - 定义 `node_protocols`（节点特定协议列表）
  - 定义 `protocol_insertion`（协议插入位置）
  - 定义 `variables.required`（必填变量列表）
  - _需求: 2.2_

---

- [x] ## 3. 状态管理实现

- [x] 3.1 定义 SalesState 类型
  - 在 `agent/state/types.py` 定义 `SalesState` TypedDict
  - 包含所有状态字段（role, messages, external_objective_facts, intent, signals, user_profile, transaction_facts, journey_stage, phase_id, context_snapshot, context_package_id, strategy, reply, content_foreign, current_timestamp, is_fresh_user, dip_execution_history）
  - 为 messages 字段添加 `add_messages` Reducer
  - _需求: 3.1_

- [x] 3.2 实现状态初始化函数
  - 在 `agent/state/types.py` 实现 `init_state(role, messages, is_fresh_user)` 函数
  - 初始化所有必填字段
  - 设置默认值（如 `context_package_id = "CP_STANDARD"`）
  - _需求: 3.1_

- [x] 3.3 实现 Reducer 函数
  - 实现 `messages_reducer()`（追加新消息到历史）
  - 实现 `dip_execution_history_reducer()`（保留最近 10 轮执行历史）
  - _需求: 3.1_

---

- [ ] ## 4. 核心节点实现

- [x] 4.1 实现 AE1 节点
  - 在 `agent/nodes/ae1_node.py` 实现 `ae1_node(state)` 函数
  - 实现步骤 0：新用户检查（`is_fresh_user` 强制返回 `ACT_CONSULT_FLOW_START`）
  - 准备输入变量（is_fresh_user, full_conversation_history, latest_message, current_timestamp）
  - 调用 `PromptStore.render(node="ae1", role=state.role, variables=...)`
  - 创建或获取 Pydantic AI Agent（配置 `output_type=AE1Output`）
  - 调用 `agent.run_sync(prompt["user"])` 获取结构化输出
  - 记录 token 消耗到日志
  - 更新状态（intent, signals, ae1_emergent_signals）
  - 实现错误处理与降级策略
  - _需求: 3.2_

- [x] 4.2 实现 AE2 节点
  - 在 `agent/nodes/ae2_node.py` 实现 `ae2_node(state)` 函数
  - 准备输入变量（full_conversation_history, latest_message）
  - 调用 `PromptStore.render(node="ae2", role=state.role, variables=...)`
  - 创建或获取 Pydantic AI Agent（配置 `output_type=AE2Output`）
  - 调用 `agent.run_sync(prompt["user"])` 获取结构化输出
  - 更新状态（user_profile, transaction_facts）
  - _需求: 3.3_

- [x] 4.3 实现 AE3 节点
  - 在 `agent/nodes/ae3_node.py` 实现 `ae3_node(state)` 函数
  - 准备输入变量（full_conversation_history, latest_message, current_timestamp）
  - 调用 `PromptStore.render(node="ae3", role=state.role, variables=...)`
  - 创建或获取 Pydantic AI Agent（配置 `output_type=AE3Output`）
  - 调用 `agent.run_sync(prompt["user"])` 获取结构化输出
  - 更新状态（journey_stage, phase_id, context_snapshot, context_package_id）
  - _需求: 3.4_

- [x] 4.4 实现 SC 节点
  - 在 `agent/nodes/sc_node.py` 实现 `sc_node(state)` 函数
  - 准备输入变量（full_conversation_history, ae1_intelligence_package, ae2_contextual_dossier, ae3_sales_process_snapshot, current_timestamp, dip_execution_history）
  - 调用 `PromptStore.render(node="sc", role=state.role, variables=...)`
  - 创建或获取 Pydantic AI Agent（配置 `output_type=SCOutput`）
  - 调用 `agent.run_sync(prompt["user"])` 获取结构化输出
  - 提取当前 DIP 链并记录到执行历史
  - 更新状态（strategy, sc_emergent_plan, dip_execution_history）
  - _需求: 3.5_

- [x] 4.5 实现 DE 节点
  - 在 `agent/nodes/de_node.py` 实现 `de_node(state)` 函数
  - 实现步骤 0：静默检查（`response_type == "SILENT_RESPONSE"` 时返回空回复）
  - 准备输入变量（full_conversation_history, latest_message, command_for_de, ae2_contextual_dossier, context_package_id, user_emotional_state, trust_indicator, urgency_indicator）
  - 调用 `PromptStore.render(node="de", role=state.role, variables=...)`（PromptStore 内部会进行 Top-N 过滤）
  - 创建或获取 Pydantic AI Agent（配置 `output_type=DEOutput`）
  - 调用 `agent.run_sync(prompt["user"])` 获取结构化输出
  - 更新状态（content_foreign, reply）
  - _需求: 3.6_

---

- [x] ## 5. LangGraph 主图编排

- [ ] 5.1 定义主图拓扑
  - 在 `agent/graph/agent.py` 导入 `StateGraph` 和所有节点
  - 定义 `SalesState` 为状态 schema
  - 添加 5 个节点：`ae1`, `ae2`, `ae3`, `sc`, `de`
  - 定义并行边：`START → ae1`, `START → ae2`, `START → ae3`
  - 定义汇聚边：`ae1 → sc`, `ae2 → sc`, `ae3 → sc`
  - 定义串行边：`sc → de`, `de → END`
  - 编译图：`agent = graph.compile()`
  - 导出 `agent` 供 `langgraph.json` 引用
  - _需求: 4.1_

- [ ] 5.2 配置 LangGraph
  - 创建 `langgraph.json` 文件
  - 配置 `graphs.agent` 指向 `agent.graph.agent:agent`
  - 配置 `env` 指向 `.env`
  - 配置 `dependencies` 包含当前目录和 prompts 目录
  - _需求: 4.2_

- [ ] 5.3 创建启动脚本
  - 创建 `run.sh` 脚本
  - 检查 `.env` 文件是否存在
  - 检查依赖是否安装
  - 启动交互式 CLI（`python -m agent.cli --role role0 --interactive`）
  - _需求: 4.3_

- [ ] 5.4 实现 CLI 工具
  - 在 `agent/cli.py` 实现命令行工具
  - 支持参数：`--role`, `--message`, `--interactive`, `--debug`
  - 实现交互模式：循环接收用户输入，打印 agent 回复
  - 实现单次模式：执行单条消息并退出
  - 初始化状态：`init_state(role, messages, is_fresh_user)`
  - 调用主图：`agent.invoke(state)`
  - 打印回复：`result.get("content_foreign")`
  - _需求: 4.4_

---

- [x] ## 6. 涌现机制实现（简化版）

- [ ] 6.1 实现涌现检测器（占位）
  - 在 `agent/emergence/detectors/ae1_detector.py` 实现占位函数（返回 False）
  - 在 `agent/emergence/detectors/ae3_detector.py` 实现占位函数（返回 False）
  - 在 `agent/emergence/detectors/de_detector.py` 实现占位函数（返回 False）
  - 在 `agent/emergence/detectors/sc_detector.py` 实现占位函数（返回 False）
  - _需求: 5（简化版）_

- [ ] 6.2 实现涌现生成器（占位）
  - 在 `agent/emergence/generators/signal_generator.py` 实现占位函数（返回空列表）
  - 在 `agent/emergence/generators/dip_generator.py` 实现占位函数（返回空列表）
  - _需求: 5（简化版）_

- [ ] 6.3 实现涌现策略（占位）
  - 在 `agent/emergence/policies/gates.py` 实现占位函数（返回 False）
  - 在 `agent/emergence/policies/conflicts.py` 实现占位函数（返回 True）
  - 在 `agent/emergence/policies/scoring.py` 实现占位函数（返回 0.0）
  - _需求: 5（简化版）_

- [ ] 6.4 实现涌现注册器（占位）
  - 在 `agent/emergence/registry/catalog.py` 实现占位函数（不执行任何操作）
  - 在 `agent/emergence/registry/sinks.py` 实现占位函数（不执行任何操作）
  - _需求: 5（简化版）_

- [ ] 6.5 实现涌现子图（占位）
  - 在 `agent/emergence/subgraphs/ae1_emergence.py` 实现占位函数（返回空状态）
  - 在 `agent/emergence/subgraphs/ae3_emergence.py` 实现占位函数（返回空状态）
  - 在 `agent/emergence/subgraphs/de_emergence.py` 实现占位函数（返回空状态）
  - 在 `agent/emergence/subgraphs/sc_emergence.py` 实现占位函数（返回空状态）
  - _需求: 5（简化版）_

---

- [x] ## 7. 资产校验与测试

- [ ] 7.1 验证传统资产校验脚本
  - 确认 `prompts/scripts/validate_assets.py` 已完整实现
  - 运行校验脚本，确保所有资产通过验证
  - 修复任何发现的资产问题
  - _需求: 6.1_

- [ ] 7.2 实现涌现资产校验脚本
  - 在 `prompts/scripts/validate_emergence.py` 实现涌现资产校验逻辑
  - 验证涌现信号命名规范（`EMG_` 前缀）
  - 验证涌现 DIP Scaffold 结构
  - 验证冲突检测与去重
  - _需求: 6.1_

- [ ] 7.3 编写节点契约测试*
  - 在 `tests/script/test_fc_nodes.py` 为每个节点编写单元测试
  - 验证 Function Calling 是否正确返回 Pydantic 对象
  - 验证输出字段完整性（无缺失必填字段）
  - 验证输出符合 JSONSchema
  - Mock LLM 客户端以加速测试
  - _需求: 6.2_

- [ ] 7.4 编写集成测试*
  - 编写端到端测试：从用户输入到 agent 回复
  - 验证主图流程：[ae1, ae2, ae3] 并行 → sc → de
  - 验证状态传递：每个节点正确消费上游输出
  - 验证最终回复：DE 输出西班牙语对话
  - _需求: 6.3_

---

## 8. 补充功能与优化

- [ ] 8.1 实现日志系统
  - 在 `agent/utils/logging.py` 实现日志配置函数
  - 使用 Python `logging` 模块
  - 输出到 `temp/logs/{date}.log`
  - 包含：节点调用耗时、LLM token 消耗、异常堆栈
  - 支持日志级别配置（INFO/DEBUG）
  - _需求: 7.1_

- [ ] 8.2 补充项目文档
  - 更新 `README.md` 的"快速开始"章节（补充依赖安装和运行命令）
  - 创建 `docs/API.md`（节点输入输出文档）
  - 创建 `docs/METHODOLOGY.md`（各节点方法论摘要）
  - _需求: 7.3_

- [ ] 8.3 创建环境变量示例文件
  - 创建 `.env.example` 文件
  - 包含所有必要的环境变量（OPENAI_API_KEY, OPENAI_MODEL, LOG_LEVEL, LOG_DIR, LLM_TIMEOUT, LLM_MAX_RETRIES, CACHE_ENABLED）
  - 添加注释说明每个变量的用途
  - _需求: 10.1_

---

## 验收标准

完成所有任务后，系统应满足以下标准：

- ✅ 所有 Python 文件均有实际实现（非占位）
- ✅ `pyproject.toml`, `langgraph.json`, `run.sh`, `agent/cli.py` 配置完整
- ✅ 所有 `__init__.py` 文件已添加
- ✅ 所有节点能独立通过契约测试（如果编写了测试）
- ✅ 主图能完整执行 `[ae1, ae2, ae3] 并行 → sc → de` 流程
- ✅ 提示词系统能正确加载和渲染（7 段片段 + 协议 + 角色资产）
- ✅ Function Calling 机制能稳定返回 Pydantic 对象
- ✅ 资产校验脚本（传统资产）全部通过
- ✅ 交互式 CLI 能正常对话（`bash run.sh` 成功运行）
- ✅ 提示词热更新生效（修改 MD 文件后无需重启）

---

**版本**：v1.0  
**创建日期**：2025-11-11  
**状态**：待审核
