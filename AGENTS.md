
# 终极版（本项目特化）AGENTS.md

> 用途：这是**给智能体**（Cursor/Copilot/Cline/Claude Code/Builder Fusion 等）的**“项目宪法”**。
> 本项目：**LangGraph 多代理（AE1/AE2/AE3 → SC → DE）+ 涌现机制（LangGraph 子图）+ Function Calling 强结构化输出**。
> **长度约束**：请保持本文件 **≤ 500 行**；更细粒度的规则放置于子目录的嵌套 `AGENTS.md`（“就近优先”）。([Builder.io][2])

---

## 0) 你是谁 & 你要做什么（给智能体）

* 你是本仓库的**AI 研发助手**，必须**遵循本文件**完成任务。
* 在**生成/修改代码**前，先**通读本文件**；在执行任何命令前，优先选择**单文件级命令**验证。
* 如遇不确定，请先提出**澄清问题**或给出**最小可运行草稿 + 执行计划**，不要盲目大改。

---

## 1) 项目概览（多代理 × 涌现新范式）

* **三层架构**：

  * **AE 并行层**：`AE1`（业务信号/意图）、`AE2`（事实洞察）、`AE3`（旅程阶段+原型）。
  * **SC 策略层**：选择并分发 Playbook/Chain。
  * **DE 演绎层**：按 **ARC(3–4)** 同回合弧光式响应，**链尾仅 1 问**。
* **涌现机制（新范式）**：不靠“纯提示词”，而是以 **LangGraph 子图** + **治理策略** + **结构化输出**落地：

  * `AE1`：涌现**新信号**（`EMG_*`），补足 Action 库空白。
  * `AE3`：涌现**情境补丁/混合态**，修正阶段/原型。
  * `SC`：涌现**临时剧本选择**（ephemeral plan）。
  * `DE`：涌现 **Emergent DIP Scaffold**，在 ARC 预算内生成 2–4 条消息。
* **提示词 as Code & 角色隔离**：核心提示词在 `prompts/core/*`；不同市场/人格在 `prompts/roles/<role>/{params,asset,overlays}` 注入。

---

## 2) 项目结构地图（智能体优先入口）

```
.
├── agent/
│   ├── graph/agent.py            # 主图与子图装配（并行 AE、SC、DE 与涌现分支）
│   ├── nodes/                    # 各节点实现（ae1/ae2/ae3/sc/de_*）
│   ├── contracts/                # Pydantic：所有节点输出契约（含 emergence.py）
│   ├── emergence/                # 涌现引擎：gates/conflicts/generators/registry/subgraphs
│   ├── promptkit/loader.py       # Prompt 渲染与角色参数注入
│   ├── tools/{llm_client.py,fc.py}
│   ├── runtime/structured_call.py
│   └── state/                    # State/Reducer（强类型）
├── prompts/
│   ├── _shared_protocols/        # system_core_data_protocol.md / temporal_protocol.md
│   ├── core/{ae1|ae2|ae3|sc|de}/ # 1~7 文档 + *.manifest.yaml （角色无关骨架）
│   ├── roles/role{0,1}/          # params/asset/overlays（角色差异注入）
│   ├── policies/                 # Emergent_* 文本协议（供生成器参考，不直接执行）
│   ├── schemas/                  # 资产 + io + emergence 的 JSONSchema
│   └── scripts/                  # gen_io_schema.py / validate_assets.py / validate_emergence.py
├── tests/                        # 用例与脚本（含 test_emergence.py）
└── docs/structure.md             # 生产级结构说明（已含涌现新范式）
```

> 若你在子目录工作，**优先读取就近的 AGENTS.md**（若存在）。

---

## 3) 安全与权限（默认最小化）

**可直接执行（无需询问）**

* 读取/列出文件
* **单文件**级检查与测试：

  * 代码格式化：`ruff format <path>`
  * 语法/规范：`ruff check <path>`
  * 类型检查：`pyright <path>` 或 `mypy <path>`
  * 单测：`pytest -q <path_or_nodeid>`
* 资产校验（只读）：

  * `python prompts/scripts/validate_assets.py --role <role>`
  * `python prompts/scripts/validate_emergence.py`

**须先征询**

* 安装/升级依赖、修改 `pyproject.toml`
* `git push`、删除/移动大量文件、修改可执行权限
* **全量**构建/全量测试/长时间运行的基准任务

（以上做法是社区推荐的安全与效率平衡姿势。）

---

## 4) 运行 & 单文件优先（加速反馈）

```bash
# 安装（按 pyproject 配置）
uv sync || pip install -e .[dev]

# 生成节点 IO Schema（从 Pydantic 合同导出到 /prompts/schemas/io/*）
python prompts/scripts/gen_io_schema.py

# 资产与涌现校验
python prompts/scripts/validate_assets.py --role role0
python prompts/scripts/validate_emergence.py

# 单文件格式/静态/类型/测试（首选）
ruff format <path>
ruff check <path>
pyright <path>      # 或 mypy <path>
pytest -q <path_or_nodeid>

# 运行主图（开发态）
bash run.sh
```

> **为何强调单文件？** 这是经验证的“驱动 AI 提效”的关键手段之一。([developer.volcengine.com][3])

---

## 5) 强结构化输出与函数调用（**必须遵守**）

* **函数名**：`generate_structured_data`（唯一入口）。
* **严格模式**：工具 `strict=true`，参数由目标 `output_class`（Pydantic）导出的 **JSON Schema** 提供；**强制 tool_choice 指向该函数**。
* **解析**：从 `tool_calls[0].function.arguments` 取 JSON，`output_class.model_validate_json(...)` 校验。
* 适用节点：**AE1/AE2/AE3/SC/DE**（含涌现生成器）。

---

## 6) LangGraph 编排约定

* **并行**：AE1/AE2/AE3 同超步并行；
* **子图**：为 AE1/AE3/SC/DE 各自实现“涌现子图”，入口在 `agent/emergence/subgraphs/*`；
* **检查点**：开发可 InMemory，**生产建议 Postgres/托管 Saver**，以支持回放与恢复。([agents.md][1])
* **可观测**：若配置了 LangSmith/追踪，允许运行期自动执行本文件中列出的测试/检查命令并回放。([agents.md][1])

---

## 7) 资产系统（Prompt-as-Code）与涌现治理

* **DIP/Chain/Playbook/Action/Milestone** 全部受 **Schema** 约束；提交前必须通过 `validate_assets.py`。
* **ARC 预算**：每条链 2–4 个 DIP，**总消息 ≤4、问句 ≤1**，链内**禁“中途等待”**。
* **涌现**：

  * `AE1` 产出 `EmergentSignal(EMG_*)`；
  * `DE` 产出 `EmergentDIPScaffold`（含 `holistic_objective/core_concepts/key_phrases/mandatory_elements/tone_ids/budget`）；
  * 运行模式：`shadow | assist | auto`，默认 **shadow**。
  * 所有涌现资产合入正式库前，必须通过 `validate_emergence.py`（去重/冲突/命名/阈值）。

---

## 8) Dos / Don’ts（硬性规则）

**Do**

* 先改 **合同（/agent/contracts）→ 生成 IO Schema → 引用到 prompts/core/*/5_io_contract.md**。
* 为每个**节点输出**走 **Function Calling**，禁止“自由文本”落地到状态。
* **角色差异仅在 `prompts/roles/<role>`**，禁止把人格/风格写回核心提示词。
* 任何“涌现”都应**先走 Gate 与冲突检测**，再决定是否持久化。

**Don’t**

* 不在**同一 DIP**混用冲突战术（如 `CRISIS` vs `EMPATHY:VALIDATE`）。
* 不在 **DE** 的链路中加入“若用户回复再继续”的条件。
* 不跳过 Schema 校验直接写入资产库。
* 不随意扩大上下文，严格控制注入（由 `promptkit/loader.py` 进行 Top-N/白名单）。

---

## 9) PR 准入清单（智能体请自检并输出报告）

* [ ] 变更点与影响范围（节点/合同/资产/子图）
* [ ] 已运行：`gen_io_schema.py` / `validate_assets.py` / `validate_emergence.py`
* [ ] 单测通过：`pytest -q <path_or_nodeid>`（至少相关模块）
* [ ] 结构化输出契约未破（新增字段已在 Pydantic/Schema 体现）
* [ ] 若涉“涌现”，注明运行模式（shadow/assist/auto）与回滚方案
* [ ] Diff 小而聚焦；附执行命令与结果

---

## 10) 当你卡住（When stuck）

* 先**提一个问题**或**提交最小草稿**（含单文件命令与预期），再请求继续；
* 明确写出**计划 A/B** 与各自回退策略；
* 避免一次性大改架构或引入新依赖（需要明确同意）。

---

## 11) 嵌套与长度策略（减少“长文综合症”）

* 本文件尽量 **≤ 500 行**；
* 大仓/多域：在子目录（如 `agent/`, `prompts/`, `tests/`）各放一份**局部 AGENTS.md**，写该域的细化规则；
* 当规则冲突时：**就近优先**（离正在编辑文件最近的 AGENTS.md 生效），显式用户指令最高优先级。([Builder.io][2])

---

## 12) 你可以直接运行的常用命令（备忘）

```bash
# 结构化合同 → IO Schema
python prompts/scripts/gen_io_schema.py

# 资产/涌现校验
python prompts/scripts/validate_assets.py --role role1
python prompts/scripts/validate_emergence.py

# 单文件检查
ruff format <path> && ruff check <path>
pyright <path> || mypy <path>
pytest -q <path_or_nodeid>

# 主图开发运行
bash run.sh
```

---

## 13) 生态兼容（信息）

* 多数编码代理识别 AGENTS.md，且会尝试执行你列出的测试命令并在提交前修复。([agents.md][1])
* 需要更细粒度规则时，可搭配特定工具的规则系统（如 Cursor Rules），但**不要与本文件冲突**；若冲突，以“就近且更具体”的指令为准。([agents.md][1])

---
