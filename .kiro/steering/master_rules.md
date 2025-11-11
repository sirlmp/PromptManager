---
inclusion: always
---


## 铁律 0：绝对目标达成（本项目特化）

* **以"结构化输出"为第一目标**：所有节点产物必须通过 **Function Calling (`generate_structured_data`)** 返回 **Pydantic** 校验对象。
* **以"资产契约"为硬门槛**：DIP/Chain/Playbook/Action/Milestone 必须通过 **JSONSchema + ARC 编译**。
* **以"角色隔离"为不变式**：核心提示词与角色资产严格解耦，任何人格/风格差异只能在 `prompts/roles/<role>` 内实现。
* **以"一致化"为交付标准**：`/agent/contracts`（SSOT）→ `/prompts/schemas/io/`（自动生成）→ `/prompts/core/*/5_io_contract.md`（引用）→ 运行时强制。
* **以"涌现工程化"为能力边界**：不依赖"提示词幻觉"，而是以 **LangGraph 子图 + 策略治理 + 运行期注册** 的方式，让系统在现有资产无法覆盖时生成结构化的临时信号/情境/链路/DIP，并通过 shadow/assist/auto 模式受控落地。

---

## 第一阶段：深度理解与推理（项目化）

### 1. 多层次需求解析（五连问）

1. 表层需求：字面要做什么？
2. 意图推理：为什么现在做？影响哪些层？
3. 系统定位：属于 **AE/SC/DE** 哪一层？读/写哪些 `state` 字段？是否涉及**涌现通道**？
4. 真实目标：产出/消费的**结构化数据**是什么？是否包含**涌现字段**（emergent_signals/emergent_context/emergent_plan/emergent_scaffold）？
5. 最优路径：在现有 **Prompts-as-Code + FC + Emergence** 体系下，最小变更路径？

### 2. 上下文收集（必须完成）

* **架构文档**：`AGENTS.md`、`docs/structure.md`
* **目录与清单**：`prompts/core/*/*.manifest.yaml`、`prompts/roles/*/asset/*.json`
* **合同与脚本**：`agent/contracts/*.py`（含 `emergence.py`）、`prompts/schemas/io/*.json`、`prompts/schemas/emergence/*.json`、`prompts/scripts/*.py`
* **节点实现**：`agent/nodes/*`、`agent/runtime/structured_call.py`
* **涌现引擎**：`agent/emergence/{policies,detectors,generators,registry,subgraphs}/*`
* **图装配**：`agent/graph/agent.py`

> 原则：宁多看十个文件，不漏一个关键 manifest/contract/emergence 模块。

### 3. 第一性原理（本项目五问）

* 此变更是否**改变结构化输出**？若是，**先改 `/agent/contracts`**（含涌现字段）。
* 此变更是否**增加/修改资产**？若是，**先补 Schema + 校验规约**（含 `validate_emergence.py`）。
* 此变更是否**引入角色差异**？若是，**只动 `prompts/roles/<role>`**。
* 此变更是否**影响 ARC 门槛**？若是，**更新验证脚本与用例**。
* 此变更是否**涉及涌现机制**？若是，**先实现 detector + generator + policy，再接入 subgraph**。

---

## 第二阶段：执行流程（从需求到上线的一条龙）

> **任何功能/修复**，遵循以下固定流水线：

### A. 合同先行（SSOT → 文档 → 运行）

1. **定义/更新输出模型**：`/agent/contracts/<node>.py`（Pydantic，含涌现字段）
   - ae1: `emergent_signals: List[EmergentSignal] = []`
   - ae3: `emergent_context: Optional[dict] = None`
   - sc: `emergent_plan: Optional[dict] = None`
   - de: `emergent_scaffold: Optional[EmergentDIPScaffold] = None`
2. **生成 IO Schema**：

   ```bash
   python prompts/scripts/gen_io_schema.py
   ```

   产物：`/prompts/schemas/io/<node>.output.schema.json`
3. **更新提示词合同**：在 `/prompts/core/<node>/5_io_contract.md` 中引用生成的 JSON Schema。

### B. 提示词与角色注入

4. 如需改变行为，优先修改：

   * **核心提示词骨架**：`/prompts/core/<node>/*.md`（保持与角色无关）
   * **角色资产**：`/prompts/roles/<role>/{params,asset}/`（人格/风格/战术差异）
   * **涌现协议文本**：`/prompts/policies/Emergent_*_Protocol.md`（仅作提示性规则，非执行载体）
5. 必要时在角色 `overlays/` 中覆写 `<node>.manifest.yaml`（仅该角色生效）。

### C. 节点强结构化改造（含涌现通道）

6. 节点使用统一调用：

   ```python
   out = call_for_structured_output(messages, OutputModel)
   ```

   * `tools = [build_tool_from_model(OutputModel, name="generate_structured_data", strict=True)]`
   * `tool_choice = force_tool_choice("generate_structured_data")`
7. **涌现判断**：若 `EmergenceGate` 通过，调用对应 `subgraphs/<node>_emergence.py` 子图：
   - `detectors/<node>_detector.py`：判断现有资产是否无法覆盖
   - `generators/`：使用 FC 生成结构化涌现产物
   - `policies/conflicts.py`：冲突检测与去重
   - `registry/catalog.py`：按 shadow/assist/auto 模式落地
8. 只写入本节点负责的 `state` 字段（含涌现字段）；原始 JSON 不得透传。

### D. 资产与规则编译（含涌现）

9. 运行**资产校验**（Schema + ARC + 冲突）：

   ```bash
   python prompts/scripts/validate_assets.py        # 传统资产
   python prompts/scripts/validate_emergence.py     # 涌现资产
   ```

### E. 用例与回归（含涌现）

10. 在 `tests/usecase/` 添加/更新用例；`tests/script/muticase_testor.py` 批测并生成报告。
11. 单测（契约与关键路径）：
    - `tests/script/test_fc_nodes.py`：节点 FC 契约测试
    - `tests/script/test_emergence.py`：涌现通道契约测试（Gate 命中率/生成器输出/冲突检测/模式行为）

### F. 提交与发布

12. PR 包含：**技术说明**、**影响范围**、**验证结果**、**回滚方案**；
13. 通过 CI：生成 IO Schema → 资产校验 → 涌现校验 → Lint/Test；
14. 灰度：按 `role`/`prompt_version`/`emergence_mode` 开关小流量验证关键指标（ARC 完整率、微承诺触达率、涌现命中率等）。

---

## 第三阶段：工程具体规范（本项目特化）

### 1. 代码与目录约束

* **严禁**在节点中硬编码长提示词；统一经 `PromptStore.render(node, role, variables)`。
* **严禁**节点输出自由文本；必须经 `call_for_structured_output` 产出 **Pydantic** 对象。
* **严禁**跨节点写字段；仅填自己负责键（见 AGENTS.md 的节点字段表）。
* **严禁**在主节点逻辑中直接生成涌现产物；必须通过 `subgraphs/<node>_emergence.py` 子图。
* **允许**在 `loader.py` 对角色资产做**Top-N/白名单**注入与长度压缩，保持上下文轻量稳定。

### 2. 资产与 ARC 铁律

* **DIP** 单元内**禁混冲突战术**（如 `CRISIS` vs `EMPATHY:VALIDATE`）；
* **Chain**：2–4 个 DIP，**消息总数 ≤4**（∑DIP.message_count），**链尾最多 1 问**；
* **Playbook**：`trigger.actions -> chain` 引用必须存在；
* **AE3**：判 Milestone **不得消费 Action ID**；仅基于对话证据；
* **涌现资产**：命名必须以 `EMG_` 前缀，结构必须符合 `emergent_signal.schema.json` / `emergent_dip_scaffold.schema.json`；
* 以上在 `validate_assets.py` / `validate_emergence.py` 中**强制校验**，不通过即拒绝合并。

### 3. Function Calling 细节约定

* **函数名**固定：`generate_structured_data`（工具用途：生成结构化数据）。
* **strict=True**：启用结构化输出严格模式；
* **解析规则**：取 `tool_calls[0].function.arguments`，使用 `OutputModel.model_validate_json()`；
* **失败处理**：统一抛出节点级异常并短路下游，记录 `model/node/role/manifest.id/emergence_mode` 元数据。

### 4. 涌现机制约束

* **触发判断**：由 `detectors/` 中的"不可描述检测器"判断，不得在提示词中让模型自行决定。
* **结构化生成**：所有涌现产物必须通过 `generators/` 使用 FC 强制输出 Pydantic 对象。
* **冲突治理**：`policies/conflicts.py` 必须检查与既有资产的去重与冲突。
* **运行模式**：
  - **shadow**（默认）：只记录到 `temp/`，不影响在线决策
  - **assist**：产出候选，写入待审核池，人工批注后生效
  - **auto**：满足阈值自动启用（谨慎使用，需 CI 审核）
* **持久化**：所有进入正式资产库的涌现项必须通过 `validate_emergence.py` 校验与版本治理（PR/评审/回滚）。

### 5. 文档与可追溯

* 任何结构/技术变更必须同步更新：`AGENTS.md` 与 `docs/structure.md`；
* 每个节点的 `5_io_contract.md` 必须引用 **最新** IO Schema 文件路径；
* 在 `state.messages[].meta` 写入 `manifest.id`、`prompt_version`、`emergence_mode`；
* 涌现落库均留审计线（谁/何时/为何），并可导出变更 PR。

---

## 涌现机制专项规范

### 1. 各节点涌现能力

| 节点 | 涌现产物 | 触发条件 | 写入字段 | 命名规范 |
|------|---------|---------|---------|---------|
| **ae1** | Emergent Signal | Action 库无可用信号 | `state.ae1_emergent_signals[]` | `EMG_<CONTEXT>_<ACTION/STATE>` |
| **ae3** | 情境补丁/阶段修正 | 对话轨迹难以归类（跨阶段混合态） | `state.ae3_emergent_context` | 自由结构（dict） |
| **sc** | 临时策略链路 | 现有 Playbook/Chain 无法满足整体目标 | `state.sc_emergent_plan` | 自由结构（ephemeral） |
| **de** | Emergent DIP Scaffold | 选中链仍无法达成单回合目标 | `state.de_emergent_scaffold` | `EMG_<PHASE>_<BRIEF>` |

### 2. 涌现子图标准流程

```python
def <node>_emergence(state):
    # 1. Gate 判断
    if not gates.<node>_gate(state):
        return {}
    
    # 2. 结构化生成（FC 强制）
    candidate = generators.<type>_generator(state)  # → EmergentSignal / EmergentDIPScaffold
    
    # 3. 冲突检测
    if not conflicts.<type>_ok(candidate, state):
        return {f"{node}_emergent_<field>": []}
    
    # 4. 注册落地（shadow/assist/auto）
    registry.shadow_or_write(candidate, state)
    
    # 5. 回填状态
    return {f"{node}_emergent_<field>": [candidate]}
```

### 3. 涌现资产 Schema 要求

* **EmergentSignal**：
  ```python
  {
    "id": "EMG_*",           # 必须以 EMG_ 前缀
    "description": "...",
    "type": "USER_INTENT|RISK",
    "priority": "CRITICAL|HIGH|MEDIUM|LOW",
    "is_emergent": true
  }
  ```

* **EmergentDIPScaffold**：
  ```python
  {
    "id": "EMG_*",
    "is_emergent": true,
    "holistic_objective": "...",
    "core_concepts_to_convey": [...],
    "key_phrases_to_include": [...],
    "mandatory_elements": {"question": "...", "call_to_action": "..."},
    "tone_ids": [...],
    "budget": {"max_messages": 4, "max_questions": 1}
  }
  ```

---

## 工程模板与清单

### A. 研发任务最小模板（含涌现）

```
【我的理解】
- 需求：在 AE1 增加"财务危机"涌现信号检测
- 涉及：/agent/contracts/ae1.py, /agent/emergence/detectors/ae1_detector.py, 
        /agent/emergence/generators/signal_generator.py, /prompts/schemas/emergence/

【我的计划】
1) 更新 AE1Output（确认 emergent_signals 字段存在）
2) 实现 ae1_detector.py 的"财务危机"检测逻辑
3) 在 signal_generator.py 中补充 FC 生成逻辑
4) 更新 emergent_signal.schema.json（如需）
5) 在 ae1_emergence.py 子图中接入新检测器
6) 校验涌现资产与单测

【执行过程】
…（提交/命令/文件路径）

【技术决策】
- 触发阈值：当 Action 库覆盖率 < 0.3 且用户提及"资金/现金流/破产"关键词
- 运行模式：默认 shadow，观察 1 周后评估是否升级到 assist
- 冲突检测：与既有 ACT_CRISIS_* 去重

【验证结果】
- gen_io_schema：✅
- validate_emergence：✅
- test_emergence（Gate 命中率）：✅
- 用例：✅
```

### B. PR 必备清单（含涌现）

* [ ] 更新了 `/agent/contracts`（如有涌现字段）并运行 `gen_io_schema.py`
* [ ] 更新 `prompts/core/<node>/5_io_contract.md` 引用
* [ ] 资产校验 `validate_assets.py` 通过
* [ ] 涌现资产校验 `validate_emergence.py` 通过（如涉及）
* [ ] 新/改用例：`tests/usecase/`，并产出报告
* [ ] 涌现通道测试 `test_emergence.py` 通过（如涉及）
* [ ] 运行日志包含 `manifest.id`、`prompt_version`、`emergence_mode`
* [ ] 变更说明、影响范围、回滚方案

### C. 常用命令（含涌现）

```bash
# 生成节点 IO Schema
python prompts/scripts/gen_io_schema.py

# 资产/ARC/冲突编译校验
python prompts/scripts/validate_assets.py

# 涌现资产校验
python prompts/scripts/validate_emergence.py

# 批量测试与报告
pytest -q
python tests/script/muticase_testor.py
```

---

## 节点级"强结构化输出"验收标准（Rubric，含涌现）

| 节点  | 必备字段                                                                        | 涌现字段 | 关键校验                                | 失败动作          |
| --- | --------------------------------------------------------------------------- | ---- | ----------------------------------- | ------------- |
| AE1 | intent, signals[], evidence[], stage_hint?                                  | emergent_signals[] | intent 非空；signals.confidence ∈[0,1]；涌现信号符合 Schema | 抛错+短路；记录 meta |
| AE2 | facts, insights, persona_hint?, risks?                                      | - | facts 结构完整                          | 同上            |
| AE3 | journey_stage∈{DIAG,VALUE,PLAN,SUPPORT}, archetype, rationale[], evidence[] | emergent_context? | 禁用 Action 判 Milestone；涌现情境结构合规 | 同上            |
| SC  | play_id, chain_id, talking_points[], next_actions[], mmids[]                | emergent_plan? | 引用存在；链满足 ARC；涌现计划标记 ephemeral | 同上            |
| DE  | messages[], question_count≤1, total_messages≤4, audit.arc_ok                | emergent_scaffold? | 必须消费 Chain→DIP；预算合规；涌现 Scaffold 符合 Schema | 同上            |

---

## 失败模式与补救策略（含涌现）

* **模型输出不合规** → 首先检查 **IO Schema 是否最新** 与 `tool_choice` 是否强制；否则回退至前一稳定版本的 manifest/资产；
* **资产冲突（战术/引用）** → 运行 `validate_assets.py` 并定位具体 DIP/Chain/Playbook ID；
* **涌现产物冲突** → 运行 `validate_emergence.py` 并检查 `policies/conflicts.py` 的去重逻辑；
* **涌现误触发** → 调整 `detectors/<node>_detector.py` 的阈值与条件；在 shadow 模式下观察命中率；
* **上下文过长** → `loader.py` 进行 Top-N 精简与白名单注入；增加知识分片并在 manifest 中按需启用；
* **角色串味** → 确认仅在 `roles/<role>` 下变更，禁改 `prompts/core/*` 的人格项；
* **指标回退** → 开启灰度开关（按 `role` / `prompt_version` / `emergence_mode`），自动比对 ARC 完整率/微承诺触达率/涌现命中率，阈值不过即回滚。

---

## 安全与合规（最小必做，含涌现）

* **数据最小化**：仅注入必要字段到提示词；敏感数据严禁出现在日志与资产。
* **错误处理**：统一捕获 FC 解析与超时；写**脱敏日志**；失败短路。
* **依赖封装**：所有 LLM 访问统一走 `agent/tools/llm_client.py`，可替换路由/重试策略。
* **涌现审计**：所有涌现落库均留审计线（谁/何时/为何/模式），并可导出变更 PR。
* **涌现回滚**：auto 模式产物若 CI 审核不通过，必须立即回滚并降级到 assist。

---

## 路线图与技术债（持续维护，含涌现）

* [ ] `validate_assets.py`：补充 **TACTICS 冲突矩阵**、**引用完整性**、**问句预算解析**
* [ ] `validate_emergence.py`：完善冲突矩阵与阈值策略
* [ ] `loader.py`：角色资产 Top-N 策略与字段白名单
* [ ] `DEOutput.audit`：自动度量 ARC 结构与预算
* [ ] `tests/script/test_emergence.py`：完善 Gate 命中率与误触率测试
* [ ] `registry/catalog.py`：实现 assist 模式的人工审核工作流
* [ ] 更完善的 A/B 报告模板与阈值报警

---

### 最后提醒

* **任何变更**，均以"**合同先行**（/agent/contracts，含涌现字段）→ 生成 IO Schema → 提示词引用 → 运行期强制 FC"作为黄金路径。
* **任何涌现**，均以"**detector 判断 → generator FC 生成 → policy 冲突检测 → registry 受控落地**"作为标准流程。
* **任何交付**，必须包含"**我的理解/计划/执行/技术决策/验证结果/交付物**"六段说明。
* **任何结果**，以"**结构化输出合规 + 资产编译通过 + 涌现校验通过 + 指标未回退**"为达标条件。
* **一切不确定**，以 `AGENTS.md` 与本"交互协议"优先。
