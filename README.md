# Rika Sales Assistant · Multi-Agent · Prompts-as-Code · Engineered Emergence

面向**智能销售**的三层多代理架构：
**AE(并行分析：ae1/ae2/ae3) → SC(策略选链) → DE(对话演绎)**，并以**提示词即代码（Prompts-as-Code）+ 角色隔离注入 + 涌现机制工程化**管理 DIP/Chain/Playbook 等高频资产。

**核心特性**：
- **Function Calling 强制输出**：所有节点使用 `generate_structured_data` 工具返回 Pydantic 校验对象
- **涌现机制工程化**：不依赖"提示词幻觉"，而是以 LangGraph 子图 + 策略治理 + 运行期注册的方式，让系统在现有资产无法覆盖时生成结构化的临时信号/情境/链路/DIP

---

## 0. 项目结构

```
.
├── langgraph.json               # LangGraph 入口映射
├── pyproject.toml               # Python 项目/依赖
├── run.sh                       # 运行/开发脚本（自定义）
├── agent/                       # 代码（graph/nodes/tools/promptkit/contracts/emergence/…）
│   ├── contracts/               # ★ Pydantic 输出模型（SSOT，含涌现字段）
│   └── emergence/               # ★ 涌现引擎（policies/detectors/generators/registry/subgraphs）
├── prompts/                     # 提示词&资产（核心+角色包+schema+校验）
│   ├── policies/                # ★ 涌现协议文本（提示性规则）
│   └── schemas/emergence/       # ★ 涌现资产 Schema
├── tests/                       # 用例、脚本、报告
│   └── script/test_emergence.py # ★ 涌现通道契约测试
├── docs/                        # 设计/规范文档
└── temp/                        # 临时输出（日志/草图/涌现 catalog）
```

> 详细目录设计与涌现机制说明见 `docs/structure.md` 和 `AGENTS.md`。

---

## 1. 目标与原则

* **可扩展**：三层职责清晰，节点纯函数化，轻耦合易演进。
* **协作友好**：提示词、角色、资产**全部版本化**，走 PR/评审/回滚。
* **强约束**：DIP/Chain/Playbook/Action/Milestone 统一 **JSONSchema**；pre-commit 或 CI 校验。
* **角色隔离**：核心提示词统一，**以角色包(`prompts/roles/<role>`)注入参数与资产**，人格与市场风格彻底隔离。
* **ARC 金律**：在复杂场景中执行**弧光式响应(3–4)**：**EMPATHY → AUTHORITY → HOPE/PROOF → COMMITMENT**（同回合连发，链尾仅一问）。
* **涌现可控**：通过 LangGraph 子图 + 策略治理，让系统在现有资产无法覆盖时生成结构化的临时产物，并通过 shadow/assist/auto 模式受控落地。

---

## 2. 快速开始

### 2.1 环境

* Python ≥ 3.10
* （可选）设置 OpenAI/自选 LLM 相关环境变量至 `.env`（`langgraph.json` 会读取）

  ```
  OPENAI_API_KEY=sk-xxx
  ```

### 2.2 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2.3 资产校验（必须通过后再提交）

```bash
python prompts/scripts/validate_assets.py        # 传统资产
python prompts/scripts/validate_emergence.py     # 涌现资产
# 或在 .git/hooks/pre-commit 中调用它们
```

### 2.4 运行（示例）

* 方式一：直接执行你的 `run.sh`

  ```bash
  bash run.sh
  ```
* 方式二：在 Python REPL 中调用

  ```python
  from agent.graph.agent import agent
  state = {
      "role": "role0",  # 或 role1
      "messages": [{"role": "user", "content": "我们在评估企业版，关注SLA与私有部署。"}]
  }
  result = agent.invoke(state)
  print(result.get("reply"))
  ```

---

## 3. 三层架构与数据流

### 3.1 层与职责

* **AE 层（并行）**

  * `ae1`：识别业务/触发信号（意图/主题/触达线索）。
  * `ae2`：抽取事实/画像洞察（痛点、预算、角色、行业关键词）。
  * `ae3`：判定**销售旅程阶段**与**情境原型（Archetype）**，产出情境包快照。
* **SC（策略引擎）**

  * 根据 AE 层产物 + 角色包资产，**选择 Playbook → Chain**；触发 `MMID`（多媒体）由 MediaHandler 下发。
* **DE（对话演绎）**

  * 严格**消费 Chain 内的 DIP**（遵从 ARC 金律与硬约束），在**同一回合**产生串联回复，链尾仅一问（微承诺）。

### 3.2 状态（示意）

```python
SalesState = {
  "messages": [...],
  "intent": "...",                # ae1
  "insights": {...},              # ae2
  "journey_stage": "VALUE",       # ae3
  "archetype": "Skeptical_Engineer",  # ae3
  "strategy": {                   # sc（选出的 playbook/chain 及要点）
    "play_id": "...",
    "chain_id": "...",
    "talking_points": [...],
    "next_actions": [...]
  },
  "reply": "..."                  # de（最终回复）
}
```

---

## 4. Prompts-as-Code 与角色隔离

### 4.1 核心提示词（不含角色偏好）

`prompts/core/<node>/` 采用 **7 段片段 + manifest**：

* `1_identity.md` / `2_mission.md` / `3_boundaries.md` / `4_methodology.md` /
  `5_io_contract.md` / `6_quality_checklist.md` / `7_activation.md`
* `<node>.manifest.yaml`：声明拼装顺序、共享协议继承、**所需变量**、默认推理参数。

### 4.2 共享协议

`prompts/_shared_protocols/`：

* `system_core_data_protocol.md`：输入输出字段命名、证据标注、会话 ID/时间戳等。
* `temporal_protocol.md`：活跃/冷却/再接触窗口与节奏冲突处理。

### 4.3 角色包（role0/role1）

```
prompts/roles/<role>/
├─ params/       # 角色参数卡（identity/products/ops/perception/engagement）
├─ asset/        # 角色专属资产（DIP/Chain/Playbook/Action/Milestone/Lifecycle）
└─ overlays/     # 可选：对 manifest 的轻量覆写（仅限该角色）
```

> **原则**：核心不改、角色包覆写或替换；不同角色的人格/术语/资产完全隔离。

---

## 5. 资产模型（Asset System & Naming）

### 5.1 DIP（Dialogue Interaction Protocol）

* **定位**：话术原子单元；1–3 条消息完成**1 心理战术 + 1 业务目标**；可跨场景复用。
* **ID**：`DIP_<PHASE>_<TACTIC>_<BRIEF>`，如 `DIP_SUPPORT_EMPATHY:VALIDATE_PESSIMISM`
* **字段**：

  ```json
  {
    "id": "...",
    "description": "...",
    "must_say": ["...", "...", "..."],          // 3–6
    "power_phrases": ["..."],                   // 1–3
    "format": { "pacing": "steady", "message_count": 1, "protocol": "EMPATHY:VALIDATE" },
    "context_adaptation": { "CP_*": "..." }     // 可选
  }
  ```
* **硬约束**：**同一 DIP 内不得混用冲突战术**（如 `CRISIS` 与 `EMPATHY:VALIDATE`）。

### 5.2 Chain（战术链）

* **定位**：单回合弧光式响应；**2–4** 个 DIP 按心理节奏编排，**链尾仅 1 问**（微承诺）。
* **ID**：`CHAIN_<PHASE>_<BRIEF>`
* **字段**：

  ```json
  { "id":"...", "description":"...", "dips":["DIP_*","..."], "trigger":"...", "mmids":[] }
  ```

### 5.3 Playbook（剧本）

* **定位**：**触发规则**（什么时候执行哪个 Chain）。
* **ID**：`PLAY_<PHASE>_<BRIEF>`
* **字段**：

  ```json
  {
    "id":"...",
    "description":"...",
    "trigger": { "actions": ["ACT_*"], "requires": [], "blocks": [] },
    "chain":"CHAIN_*"
  }
  ```

### 5.4 Action / Milestone

* **Action**：最小触发信号三件套。

  * `id = ACT_<PHASE>_<KIND>_<SIGNAL>`（`KIND ∈ {SIGNAL, STATE, INTENT, METRIC}`）
  * `{ "id":"...", "description":"...", "examples":["..."] }`
* **Milestone**：自然语言 `criteria` 做证据约束。

  * `id = MILE_<PHASE>_<OUTCOME>`
  * `{ "id":"...", "description":"...", "criteria":[{"indicator":"...","evidence":"..."}] }`
* **规则**：**AE3 不消费 Action ID 判里程碑**；仅依据对话证据。

### 5.5 Archetype（情境包）

* **定位**：DE 的**语气/强度适配器**；由 AE3 识别，并通过 `context_adaptation` 生效。

### 5.6 MMID（多媒体资源）

* **定位**：素材 ID + caption；由 MediaHandler 下发；**不承载流程逻辑**。

---

## 6. ARC 金律与编译门槛（由校验脚本强制）

* `2 ≤ Chain.dips.length ≤ 4`
* **问句数 ≤ 1 / 链**（仅末 DIP，作为**微承诺口令**）
* **消息总数 ≤ 4 / 链**（链内各 DIP 的 `message_count` 之和）
* **无中途等待**（链内禁 “若用户答复再继续”）
* **战术一致**（**单 DIP 不混冲突战术**；战术过渡发生在**链级**）

> 这些规则在 `prompts/scripts/validate_assets.py` 中实现了基础校验，可按需加强。

---

## 7. 涌现机制（Emergence）

### 7.1 核心理念

**旧范式**：用"纯提示词"让模型临时发明新信号/新DIP，依赖模型"幻觉"能力，不可控、不可复用。

**新范式**：将"涌现"变为 **LangGraph 子图 + Function Calling + 运行期注册与治理** 的工程能力：
- **触发判断**：由 `detectors/` 中的"不可描述检测器"判断现有资产是否无法覆盖当前上下文
- **结构化生成**：通过 `generators/` 使用 Function Calling 强制输出 Pydantic 校验对象
- **冲突治理**：`policies/` 中的策略代码进行去重、冲突检测、阈值评分
- **受控落地**：`registry/` 提供 shadow（仅记录）/assist（待审核）/auto（自动启用）三种模式

### 7.2 各节点涌现能力

| 节点 | 涌现产物 | 触发条件 | 写入字段 |
|------|---------|---------|---------|
| **ae1** | Emergent Signal（`EMG_*`） | Action 库无可用信号 | `state.ae1_emergent_signals[]` |
| **ae3** | 情境补丁/阶段修正 | 对话轨迹难以归类（跨阶段混合态） | `state.ae3_emergent_context` |
| **sc** | 临时策略链路 | 现有 Playbook/Chain 无法满足整体目标 | `state.sc_emergent_plan` (ephemeral) |
| **de** | Emergent DIP Scaffold | 选中链仍无法达成单回合目标 | `state.de_emergent_scaffold` |

### 7.3 运行模式

- **shadow**（默认）：只记录到 `temp/`，不影响在线决策，用于观察与调试
- **assist**：产出候选，写入待审核池，人工批注后生效并迁移到正式资产
- **auto**：满足阈值自动启用（谨慎使用），仍需通过 `validate_emergence.py` 校验

### 7.4 涌现资产命名

- **涌现信号**：`EMG_<CONTEXT>_<ACTION/STATE>`（如 `EMG_CRISIS_FINANCIAL_URGENCY`）
- **涌现 DIP**：`EMG_<PHASE>_<BRIEF>`（如 `EMG_DIAG_HYBRID_CONCERN`）

---

## 8. Schema 与校验

* `prompts/schemas/*.schema.json`：

  * `dip.schema.json` / `chain.schema.json` / `playbook.schema.json` / `action.schema.json` / `milestone.schema.json`
  * `emergence/emergent_signal.schema.json` / `emergent_dip_scaffold.schema.json`（★ 涌现资产）
* `prompts/scripts/validate_assets.py`：

  * JSONSchema 验证
  * ARC/冲突战术等硬约束
  * 可扩展：**问句预算**、**消息预算**、**TACTICS 冲突对照表**、**Playbook → Chain → DIP 引用完整性**。
* `prompts/scripts/validate_emergence.py`（★ 新增）：

  * 涌现资产命名规范（`EMG_*` 前缀）
  * 结构完整性（符合 Schema）
  * 与既有资产去重与冲突检测
  * 阈值与得分合规性

**本地校验：**

```bash
python prompts/scripts/validate_assets.py        # 传统资产
python prompts/scripts/validate_emergence.py     # 涌现资产
```

**在 Git 提交前自动校验：**

* 将脚本挂入 `.git/hooks/pre-commit` 或在 CI（GitHub Actions/GitLab CI）中执行。

---

## 9. 角色注入与 Prompt 渲染

* `agent/promptkit/loader.py`：统一加载与渲染（**manifest + 核心片段 + 共享协议 + 角色包**）。
* 变量注入（示例）：

  * `role_identity` / `products_services` / `ops_config` / `cust_perception` / `proactive_engagement`
  * `actions_catalog` / `chains_catalog` / `dips_catalog` / `playbooks` / `lifecycle_map` / `milestones`
* 节点调用（示意）：

  ```python
  from agent.promptkit.loader import PromptStore
  store = PromptStore(root="prompts")

  prompt = store.render(node="de", role="role0", variables={
      "user_text": "...",
      "talking_points": ["..."],
      "next_actions": ["..."]
  })
  # prompt = {"system": "...", "user": "...", "style": {...}}
  ```

> **约定**：函数传入变量的优先级 > 角色包默认；缺失 manifest `variables.required` 必填变量会直接抛错，阻止误用。

---

## 10. 典型工作流

### 9.1 新增一个角色（role2）

1. 复制 `prompts/roles/role1 → role2`。
2. 编辑 `params/*.json`（人格/市场/语气/运营策略），以及 `asset/*.json`（DIP/Chain/Playbook 等）。
3. （可选）在 `overlays/` 中为特定节点覆写 manifest（增补协议、调整推理参数）。
4. 运行校验脚本并提交 PR。

### 9.2 新增一个 DIP/Chain/Playbook

* **DIP**：`prompts/roles/<role>/asset/dips.json` 添加新条目，遵守命名与字段约束。
* **Chain**：在 `chains.json` 中引用 DIP（2–4 个），确保 ARC 规则。
* **Playbook**：在 `playbooks.json` 中定义 `trigger.actions` 与 `chain`。

> 提交前务必跑校验；推荐为关键 DIP/Chain 在 `tests/usecase/` 写用例，并在 `tests/script/` 中落地 A/B 基线。

---

## 11. 测试与评测

* `tests/usecase/`：真实对话片段/意图样本。
* `tests/script/case_generator.py`：构造多种意图/情感/阶段的组合样本。
* `tests/script/muticase_testor.py`：批量运行，结果写入 `tests/result/raw_data/`，汇总报告到 `tests/result/report/`。
* `tests/script/test_emergence.py`（★ 新增）：涌现通道契约测试
  - Gate 命中率/误触率
  - 生成器输出是否满足 Pydantic/Schema
  - 冲突检测是否拦截
  - shadow/assist/auto 模式行为是否正确

**建议的评测指标：**

* 阶段命中率（AE3）
* 情境包准确率（AE3）
* ARC 结构完整率（DE）
* 微承诺触达率（DE）
* Playbook→Chain 选择一致率（SC）
* 战术族维度：`AUTHORITY/CRISIS/HOPE/COMMITMENT/SCARCITY` 的**服从率/行动率/继续率**（用于 A/B）。

---

## 12. 运行与部署

* `langgraph.json` 将 `agent/graph/agent.py:agent` 暴露为 Graph 入口。
* 本地运行：`bash run.sh` 或 Python REPL 调用。
* 部署时：将 `.env` 注入到运行环境；保留 `prompts/` 目录只读挂载，支持**热更新 + 文件指纹缓存**。

---

## 13. 贡献与治理

* **分支策略**：`main`（稳定） / `dev`（集成） / `feat/*`（功能） / `prompt/*`（提示词/资产）。
* **PR 模板**（建议在 `.github/PULL_REQUEST_TEMPLATE.md`）：

  * 变更范围（core/roles/哪个节点/哪些资产）
  * 影响的角色/市场
  * 评测结果（关键指标对比）
  * 风险与回滚
* **版本标签**：在各 manifest `id` 使用 semver（如 `de.v1.2`），并将版本写入 `state.messages` 的 meta，支持溯源。
* **灰度发布**：引入 `feature_flags/prompt_version`，对部分会话打新版本，观测指标后再放开。

---

## 14. 常见问题（FAQ）

**Q：如何确保 DE 不越权自行“改剧本”？**
A：DE 的提示词明确“**严格消费 Chain → DIP**”，回复结构由 DIP 的 `must_say/power_phrases/format` 驱动；并在校验与回归测试中抽查“链结构/问句数/消息数”是否符合 ARC 门槛。

**Q：AE3 为什么不使用 Action 判 Milestone？**
A：Action 是触发信号；Milestone 由**对话证据**判定，避免将“触发”与“达成”混淆，减少误判。

**Q：如何控制注入大小？**
A：在 `loader` 中对 JSON 资产进行**紧凑化/截断**或 Top-N 摘要；同时将长 KB 拆分为短片段并按需注入。

**Q：涌现机制与"提示词让模型自己发明"有什么区别？**
A：旧方式依赖模型"幻觉"，不可控、不可复用；新方式通过 LangGraph 子图 + Function Calling + 策略治理，让涌现产物结构化、可校验、可追溯，并通过 shadow/assist/auto 模式受控落地。

**Q：涌现产物如何进入正式资产库？**
A：shadow 模式仅记录；assist 模式产出候选，人工审核后迁移到正式资产；auto 模式自动启用但仍需通过 `validate_emergence.py` 校验与 CI 审核，不通过则回滚。

---

## 15. 下一步建议

* 在 `agent/promptkit/loader.py` 补全或接入你的 PromptStore/Manifest/RoleKit 实现（包含缓存/热更新）。
* 在 `prompts/core/*/*.manifest.yaml` 的 `variables.required` 精确声明每个节点的必需变量。
* 强化 `validate_assets.py`：

  * **DIP 战术冲突表**（白名单/黑名单矩阵）
  * **Playbook/Chain/DIP 引用完整性**（ID 必须存在）
  * **问句预算**（从 DIP 模板中解析问句数，或在 DIP 增加 `question_hint` 字段）
* 完善涌现引擎：

  * 在 `validate_emergence.py` 中补充冲突矩阵与阈值策略
  * 在 `test_emergence.py` 中完善 Gate 命中率与误触率测试
  * 在 `registry/catalog.py` 中实现 assist 模式的人工审核工作流
  * 默认使用 shadow 模式，评估后再灰度到 assist，严禁直接 auto 上线

---

### 版权与许可

本仓库模板与脚本可在团队内部复用与修改。
如需对外开源，请补充 `LICENSE` 并清理敏感资产。
