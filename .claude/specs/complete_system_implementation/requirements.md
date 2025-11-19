# 系统完整实现需求文档

## 功能概述

这是一个基于 LangGraph 的智能销售多代理系统，采用 Prompts-as-Code 架构和涌现机制工程化设计。项目框架已完成搭建（目录结构、提示词模板、资产模式），但核心代码实现率仅 5%。本需求旨在完成从"设计骨架"到"可运行系统"的全部代码实现。

---

## 需求列表

### 1. 基础设施层实现

**用户故事**：作为系统开发者，我希望项目具备基础的依赖管理、LLM 调用能力和强类型输出机制，以便后续节点开发可以依赖稳定的底层设施。

**验收标准**：

1.1. **项目依赖配置 (pyproject.toml)**
   - 声明 Python >= 3.10
   - 包含 LangGraph、Pydantic v2、OpenAI SDK、jsonschema、PyYAML、python-dotenv 等依赖
   - 定义项目入口为 `agent` 包
   - 支持 `pip install -e .` 可编辑安装
   - 包含开发依赖（pytest、black、ruff）

1.2. **LLM 客户端 (agent/tools/llm_client.py)**
   - 实现 `ChatClient` 类，封装 OpenAI API 调用
   - 支持从 `.env` 读取 `OPENAI_API_KEY` 和 `OPENAI_MODEL`（默认 gpt-4）
   - 提供 `chat(messages, temperature, max_tokens)` 方法
   - 支持流式和非流式调用
   - 包含错误处理（API 超时、限流、网络异常）
   - 支持自定义 base_url（兼容 Azure/自建 LLM）

1.3. **Pydantic 输出模型 (agent/contracts/)**
   - 根据 AGENTS.md 和 structure.md 定义 6 个核心模型：
     - `AE1Output`: intent, signals, emergent_signals, confidence
     - `AE2Output`: insights, customer_profile, pain_points, budget_hints
     - `AE3Output`: journey_stage, archetype, context_snapshot, emergent_context
     - `SCOutput`: play_id, chain_id, talking_points, next_actions, mmids, emergent_plan
     - `DEOutput`: reply, dips_used, arc_structure, question_count, emergent_scaffold
     - `EmergentSignal` / `EmergentDIPScaffold`（涌现产物）
   - 所有字段添加 `Field(description=...)` 描述
   - 包含 `model_config = {"strict": True}` 确保严格校验
   - 定义嵌套模型（如 `ARCStructure`, `ContextSnapshot`）

1.4. **IO Schema 生成器 (prompts/scripts/gen_io_schema.py)**
   - 读取 `agent/contracts/*.py` 中的 Pydantic 模型
   - 使用 `model.model_json_schema()` 生成 JSON Schema
   - 写入 `prompts/schemas/io/<node>.output.schema.json`
   - 执行时打印生成文件清单
   - 支持 `--verify` 参数校验 Schema 有效性

1.5. **Function Calling 机制 (agent/runtime/structured_call.py)**
   - 实现 `generate_structured_data(llm_client, prompt, output_model)` 函数
   - 使用 OpenAI Function Calling（strict mode）
   - 强制模型调用工具返回 JSON
   - 解析工具调用参数为 Pydantic 对象
   - 包含重试机制（最多 3 次，处理格式错误）
   - 记录原始 LLM 响应到日志（可选）

1.6. **Python 包初始化**
   - 为所有子目录添加 `__init__.py` 文件（共 12 个）
   - 在顶层 `agent/__init__.py` 导出核心类型和函数

---

### 2. 提示词系统实现

**用户故事**：作为系统开发者，我希望提示词加载器能够解析 manifest、拼接片段、注入角色参数和资产，以便节点可以动态获取完整的系统提示词。

**验收标准**：

2.1. **PromptStore 核心功能 (agent/promptkit/loader.py)**
   - 实现 `PromptStore(root: str)` 类
   - 提供 `render(node: str, role: str, variables: dict)` 方法
   - 解析 `prompts/core/{node}/{node}.manifest.yaml`
   - 按 manifest 声明的顺序拼接 7 段片段
   - 加载共享协议（`_shared_protocols/*.md`）并插入指定位置
   - 加载角色包参数（`roles/{role}/params/*.json`）
   - 加载角色包资产（`roles/{role}/asset/*.json`）
   - 使用 Jinja2 渲染变量（支持 `{{ variable }}` 语法）
   - 验证 manifest 中 `variables.required` 字段，缺失时抛出异常
   - 返回字典：`{"system": "...", "user": "...", "style": {...}}`

2.2. **Manifest 扩展支持**
   - 支持角色包的 `overlays/{node}.override.yaml` 覆写
   - 实现文件指纹缓存（基于 mtime 的热更新）
   - 支持 `@include` 语法引用其他片段

2.3. **变量注入完整性**
   - 自动注入角色参数：`role_identity`, `products_services`, `ops_config`, `cust_perception`, `proactive_engagement`
   - 自动注入资产目录：`actions_catalog`, `chains_catalog`, `dips_catalog`, `playbooks`, `lifecycle_map`, `milestones`
   - 支持节点特定变量（如 DE 的 `talking_points`, `next_actions`）
   - 提供 Top-N 注入策略（仅注入相关资产，避免上下文溢出）

---

### 3. 核心节点实现

**用户故事**：作为系统开发者,我希望实现 5 个核心节点（ae1/ae2/ae3/sc/de），以便系统能够执行完整的"分析-策略-对话"三层流程。

**验收标准**：

3.1. **AE1 节点 (agent/nodes/ae1_node.py)**
   - 定义 `ae1_node(state: SalesState) -> SalesState` 函数
   - 使用 `PromptStore.render(node="ae1", role=state.role, variables={...})` 获取提示词
   - 将 `state.messages` 最新用户消息传入
   - 调用 `generate_structured_data(..., output_model=AE1Output)`
   - 将返回结果写入 `state.intent`, `state.signals`, `state.ae1_emergent_signals`
   - 记录置信度和元数据

3.2. **AE2 节点 (agent/nodes/ae2_node.py)**
   - 实现与 AE1 类似的结构
   - 输出 `state.insights`, `state.customer_profile`, `state.pain_points`, `state.budget_hints`
   - 使用 AE1 输出作为上下文（传入 variables）

3.3. **AE3 节点 (agent/nodes/ae3_node.py)**
   - 消费 AE1 + AE2 输出
   - 输出 `state.journey_stage`, `state.archetype`, `state.context_snapshot`
   - 根据 Milestone 定义判定阶段（基于对话证据，不使用 Action ID）
   - 识别情境原型（Archetype）

3.4. **SC 节点 (agent/nodes/sc_node.py)**
   - 消费 AE1/AE2/AE3 输出
   - 加载角色包的 `playbooks.json` 和 `chains.json`
   - 根据 `trigger.actions` 匹配 Playbook
   - 选择对应 Chain，解析 DIP 列表
   - 输出 `state.strategy = {play_id, chain_id, talking_points, next_actions}`
   - 如果需要 MMID，下发到 MediaHandler（可选）

3.5. **DE 节点 (agent/nodes/de_node.py)**
   - 消费 SC 输出的 Chain 和 DIP
   - 加载 `dips.json` 获取 `must_say`, `power_phrases`, `format`
   - 按 ARC 金律编排回复（2-4 个 DIP，链尾 1 问）
   - 输出 `state.reply`, `state.dips_used`, `state.arc_structure`, `state.question_count`
   - 自审：验证 `question_count ≤ 1`, `message_count ≤ 4`, 战术一致性
   - 将审核结果写入 `DEOutput.audit`

3.6. **状态类型定义 (agent/state/)**
   - 创建 `agent/state/types.py`
   - 定义 `SalesState` TypedDict（包含所有状态字段）
   - 定义 Reducer（如 `messages_reducer`）
   - 提供状态初始化函数 `init_state(role: str, messages: list)`

---

### 4. LangGraph 主图编排

**用户故事**：作为系统开发者，我希望使用 LangGraph 将 5 个节点编排为可执行的主图，并提供涌现分支入口，以便系统能够完整运行三层流程。

**验收标准**：

4.1. **主图定义 (agent/graph/agent.py)**
   - 导入 `StateGraph` 和所有节点
   - 定义 `SalesState` 为状态 schema
   - 添加 5 个节点：`ae1`, `ae2`, `ae3`, `sc`, `de`
   - 定义边：
     - `__start__ → ae1`
     - `ae1 → ae2 | ae1_emergence`（条件分支）
     - `ae2 → ae3`
     - `ae3 → sc | ae3_emergence`（条件分支）
     - `sc → de | sc_emergence`（条件分支）
     - `de → __end__`
   - 编译图：`agent = graph.compile()`
   - 导出 `agent` 供 `langgraph.json` 引用

4.2. **涌现分支条件判断**
   - 实现 `should_trigger_ae1_emergence(state)` 等条件函数
   - 基于检测器结果决定是否进入涌现子图
   - 默认返回 `False`（涌现机制可后续启用）

4.3. **LangGraph 配置 (langgraph.json)**
   - 声明 `graphs: {"agent": "agent.graph.agent:agent"}`
   - 配置 `env: ".env"`
   - 设置默认模型和参数

4.4. **启动脚本 (run.sh)**
   - 支持交互式运行：`python -m agent.cli --role role0 --interactive`
   - 支持单次调用：`python -m agent.cli --role role0 --message "..."`
   - 支持 LangGraph Studio 模式：`langgraph up`
   - 包含环境检查（验证 .env 存在、依赖已安装）

---

### 5. 涌现机制实现

**用户故事**：作为系统架构师，我希望实现涌现引擎的检测-生成-治理-注册全链路，以便系统能够在现有资产无法覆盖时生成结构化的临时产物并受控落地。

**验收标准**：

5.1. **检测器 (agent/emergence/detectors/)**
   - `ae1_detector.py`: 判断现有 Action 库是否无可用信号
     - 基于意图匹配度阈值（< 0.6 触发）
     - 返回 `should_emerge: bool` 和 `context: dict`
   - `ae3_detector.py`: 判断对话轨迹是否难以归类
     - 检测跨阶段混合态（同时含 DISCOVERY + NEGOTIATION 信号）
   - `sc_detector.py`: 判断现有 Playbook 是否无法满足
     - 检查 Playbook trigger 匹配数 = 0
   - `de_detector.py`: 判断选中 Chain 是否无法达成目标
     - 基于 DIP 覆盖度检查

5.2. **生成器 (agent/emergence/generators/)**
   - `signal_generator.py`: 生成 `EmergentSignal`
     - 使用 FC 强制输出 `EmergentSignal` Pydantic 对象
     - 格式：`{id: "EMG_<CONTEXT>_<ACTION>", description, examples, confidence, source_context}`
   - `dip_generator.py`: 生成 `EmergentDIPScaffold`
     - 强制输出 `{id: "EMG_<PHASE>_<BRIEF>", must_say, power_phrases, format, rationale}`

5.3. **策略治理 (agent/emergence/policies/)**
   - `gates.py`: 触发门槛判断
     - 定义阈值：`MIN_CONFIDENCE=0.7`, `MIN_GAP=0.3`
     - 实现 `should_trigger(detector_result) -> bool`
   - `conflicts.py`: 冲突检测
     - 检查新信号是否与现有 Action/DIP 重复（文本相似度 > 0.85）
     - 检查战术冲突（如 CRISIS vs EMPATHY:VALIDATE）
     - 返回 `conflicts: List[str]` 和 `is_safe: bool`
   - `scoring.py`: 得分评估
     - 基于 `confidence`, `novelty`, `alignment` 计算综合得分
     - 返回 `score: float` 和 `recommendation: str` (approve/review/reject)

5.4. **注册器 (agent/emergence/registry/)**
   - `sinks.py`: 持久化实现
     - 实现 `FileSink(base_path="temp/emergence")`
     - 提供 `write(node, product, mode)` 方法
     - Shadow 模式：仅写 JSON 到 `temp/emergence/shadow/`
     - Assist 模式：写到 `temp/emergence/pending/` 并创建审核记录
     - Auto 模式：直接写入角色包 `asset/` 目录
   - `catalog.py`: 运行期注册
     - 实现 `EmergenceCatalog` 单例
     - 提供 `register(product, mode, metadata)` 方法
     - 管理内存中的涌现产物索引
     - 支持查询接口 `get_by_node(node)`, `get_pending()`

5.5. **涌现子图 (agent/emergence/subgraphs/)**
   - `ae1_emergence.py`: AE1 涌现通道
     - 调用 `ae1_detector → gates → signal_generator → conflicts → catalog → sinks`
     - 将产物写回 `state.ae1_emergent_signals`
   - 类似地实现 `ae3_emergence.py`, `sc_emergence.py`, `de_emergence.py`
   - 子图结构：`detect → gate → generate → validate → register → integrate`

5.6. **涌现资产 Schema 完善**
   - 完善 `prompts/schemas/emergence/emergent_signal.schema.json` 字段定义
   - 完善 `prompts/schemas/emergence/emergent_dip_scaffold.schema.json` 字段定义
   - 与 `agent/contracts/emergence.py` 保持同步

---

### 6. 资产校验与测试

**用户故事**：作为系统质量保障者，我希望有完整的校验脚本和测试框架，以便在提交前自动检测资产和代码问题。

**验收标准**：

6.1. **涌现资产校验 (prompts/scripts/validate_emergence.py)**
   - 读取 `temp/emergence/` 和角色包 `asset/` 中的涌现产物
   - 校验命名规范（必须 `EMG_*` 前缀）
   - 校验 JSONSchema 一致性
   - 检测与既有资产去重（基于 ID 和文本相似度）
   - 检测冲突（战术/阶段不一致）
   - 验证阈值与得分合规性
   - 输出报告：`✅ 通过 / ❌ 失败 + 详细错误列表`

6.2. **节点契约测试 (tests/script/test_fc_nodes.py)**
   - 为每个节点编写单元测试
   - 验证 Function Calling 是否正确返回 Pydantic 对象
   - 验证输出字段完整性（无缺失必填字段）
   - 验证输出符合 JSONSchema
   - Mock LLM 客户端以加速测试

6.3. **涌现通道契约测试 (tests/script/test_emergence.py)**
   - 测试 Gate 命中率和误触率
     - 边界用例：低置信度、高匹配度应拦截
     - 正常用例：高置信度、低匹配度应通过
   - 测试生成器输出是否满足 Pydantic/Schema
   - 测试冲突检测是否拦截重复/冲突产物
   - 测试 shadow/assist/auto 模式行为
     - Shadow: 仅记录，不影响 state
     - Assist: 写入 pending，不自动生效
     - Auto: 直接写入资产并生效

6.4. **用例生成器 (tests/script/case_generator.py)**
   - 实现 `generate_cases(intent_types, emotion_levels, stages)` 函数
   - 生成多种意图/情感/阶段的组合样本
   - 写入 `tests/usecase/*.json`
   - 支持从真实对话日志提取（可选）

6.5. **批量测试器 (tests/script/muticase_testor.py)**
   - 读取 `tests/usecase/*.json`
   - 批量运行 agent.invoke()
   - 收集结果到 `tests/result/raw_data/{timestamp}.json`
   - 生成汇总报告到 `tests/result/report/{timestamp}.md`
   - 统计指标：
     - 阶段命中率（AE3）
     - 情境包准确率（AE3）
     - ARC 结构完整率（DE）
     - 微承诺触达率（DE）
     - Playbook 选择一致率（SC）

---

### 7. 补充功能与优化

**用户故事**：作为系统维护者，我希望系统具备日志、监控、热更新等运维能力，以便在生产环境中稳定运行。

**验收标准**：

7.1. **日志系统**
   - 使用 Python `logging` 模块
   - 输出到 `temp/logs/{date}.log`
   - 包含：节点调用耗时、LLM token 消耗、涌现触发事件、异常堆栈
   - 支持日志级别配置（INFO/DEBUG）

7.2. **热更新机制**
   - PromptStore 基于文件 mtime 实现缓存失效
   - 角色包资产修改后自动重载（无需重启）
   - 提供 `/reload` 端点（如果部署为 API）

7.3. **CLI 工具 (agent/cli.py)**
   - 实现 `python -m agent.cli` 命令
   - 支持参数：`--role`, `--message`, `--interactive`, `--debug`
   - 交互模式：循环接收用户输入，打印 agent 回复
   - 单次模式：执行单条消息并退出

7.4. **文档补充**
   - 更新 README.md 的"快速开始"章节（补充依赖安装和运行命令）
   - 创建 `docs/API.md`（节点输入输出文档）
   - 创建 `docs/EMERGENCE.md`（涌现机制详细说明）

---

## 边界条件与约束

- **不使用 Action ID 判定 Milestone**：AE3 仅基于对话证据判定里程碑，避免将触发信号与达成混淆
- **严格 ARC 金律**：DE 输出必须符合 `2 ≤ DIP 数 ≤ 4`, `问句数 ≤ 1`, `消息数 ≤ 4`, 无中途等待
- **涌现产物命名**：必须以 `EMG_` 前缀，如 `EMG_CRISIS_FINANCIAL_URGENCY`
- **默认 Shadow 模式**：涌现机制默认仅记录，不自动生效，需手动审核后迁移
- **Function Calling 强制**：所有节点输出必须通过 `generate_structured_data` 工具，不允许 freeform 文本解析
- **角色隔离**：核心提示词不含角色特定内容，所有人格/市场/术语通过角色包注入

---

## 成功指标

- ✅ 所有 33 个 Python 文件均有实际实现（非占位）
- ✅ `pyproject.toml`, `langgraph.json`, `run.sh` 配置完整
- ✅ 12 个 `__init__.py` 文件全部添加
- ✅ 所有节点能独立通过契约测试
- ✅ 主图能完整执行 `ae1 → ae2 → ae3 → sc → de` 流程
- ✅ 涌现机制能触发、生成、校验、注册（shadow 模式）
- ✅ 资产校验脚本（传统 + 涌现）全部通过
- ✅ 批量测试通过率 ≥ 90%
- ✅ 交互式 CLI 能正常对话（`bash run.sh` 成功运行）
- ✅ 提示词热更新生效（修改 MD 文件后无需重启）

---

## 风险与依赖

- **LLM API 稳定性**：依赖 OpenAI API，需处理限流和异常
- **提示词质量**：当前提示词为骨架级，需后续补充实质内容（不在本需求范围）
- **角色资产覆盖度**：role0/role1 仅有最小示例，生产环境需扩充（不在本需求范围）
- **涌现机制复杂度**：涌现子图涉及多个策略组件，需充分测试
- **循环依赖**：contracts → IO Schema → prompts → nodes，需确保 gen_io_schema.py 正确打破循环

---

## 交付物清单

完成本需求后，项目应包含：

1. **完整的代码实现**（33 个 Python 文件 + 12 个 __init__.py）
2. **可运行的配置**（pyproject.toml, langgraph.json, run.sh, .env.example）
3. **生成的 IO Schema**（5 个 JSON 文件）
4. **测试套件**（4 个测试脚本 + 用例目录）
5. **校验脚本**（2 个：传统资产 + 涌现资产）
6. **CLI 工具**（agent/cli.py）
7. **日志与临时文件目录**（temp/logs, temp/emergence）
8. **补充文档**（API.md, EMERGENCE.md）
9. **可执行演示**（能够通过 `bash run.sh` 交互对话）

---

**版本**：v1.0
**创建日期**：2025-11-11
**状态**：待审核
