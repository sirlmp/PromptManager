# 项目结构说明

本文档简明说明项目目录结构与核心模块职责，与 `AGENTS.md` 保持一致。

---

## 核心理念

* **三层多代理**：AE（并行分析）→ SC（策略选链）→ DE（对话演绎）
* **Prompts-as-Code**：提示词与角色资产分离，核心骨架与角色人格解耦
* **Function Calling 强制输出**：所有节点使用 `generate_structured_data` 工具返回 Pydantic 校验对象
* **涌现机制工程化**：不依赖"提示词幻觉"，而是以 LangGraph 子图 + 策略治理 + 运行期注册的方式，让系统在现有资产无法覆盖时生成结构化的临时信号/情境/链路/DIP

---

## 目录结构

```
.
├── agent/                    # 代码域：节点/图/工具/合同/涌现引擎
│   ├── graph/                # LangGraph 装配（主图 + 涌现分支）
│   ├── nodes/                # 各节点实现（ae1/ae2/ae3/sc/de）
│   ├── promptkit/            # PromptStore：渲染提示词骨架 + 角色资产注入
│   ├── contracts/            # ★ Pydantic 输出模型（SSOT，含涌现字段）
│   ├── emergence/            # ★ 涌现引擎
│   │   ├── policies/         # 触发门槛/冲突检测/得分阈值（代码策略）
│   │   ├── detectors/        # 各节点的"不可描述"检测器
│   │   ├── generators/       # FC 强制输出涌现产物
│   │   ├── registry/         # 运行期注册（shadow/assist/auto 模式）
│   │   └── subgraphs/        # LangGraph 子图（ae1/ae3/sc/de 涌现通道）
│   ├── tools/                # LLM 客户端 + Function Calling 封装
│   ├── runtime/              # 强制工具调用与 Pydantic 解析
│   ├── state/                # 强类型状态定义
│   └── utils/                # 公共工具
│
├── prompts/                  # 提示词域：核心骨架/角色资产/Schema
│   ├── _shared_protocols/    # 全局协议（系统/时间）
│   ├── core/                 # 核心提示词（与角色无关，7 片段 + manifest）
│   │   ├── ae1/ ae2/ ae3/ sc/ de/
│   ├── policies/             # ★ 涌现协议文本（提示性规则，非执行载体）
│   │   ├── Emergent_Signal_Construction_Protocol.md
│   │   └── Emergent_DIP_Construction_Protocol.md
│   ├── roles/                # 角色包（params/asset/overlays）
│   │   ├── role0/
│   │   │   ├── params/       # card1..card5（identity/products/ops/perception/engagement）
│   │   │   ├── asset/        # dips/chains/playbooks/actions/milestones/lifecycleMap
│   │   │   └── overlays/     # 对核心 manifest 的轻量覆盖
│   │   └── role1/            # 同构
│   ├── schemas/              # JSONSchema（资产 + 节点 IO + 涌现）
│   │   ├── action.schema.json  chain.schema.json  dip.schema.json
│   │   ├── milestone.schema.json  playbook.schema.json
│   │   ├── io/               # ★ 由 Pydantic 自动生成
│   │   │   ├── ae1.output.schema.json ... de.output.schema.json
│   │   └── emergence/        # ★ 涌现资产 Schema
│   │       ├── emergent_signal.schema.json
│   │       └── emergent_dip_scaffold.schema.json
│   └── scripts/
│       ├── gen_io_schema.py          # 从 /agent/contracts 生成 IO Schema
│       ├── validate_assets.py        # 资产/ARC/冲突校验
│       └── validate_emergence.py     # ★ 涌现资产校验
│
├── tests/                    # 测试域：用例/契约测试/批测报告
│   ├── script/
│   │   ├── case_generator.py
│   │   ├── muticase_testor.py
│   │   ├── test_fc_nodes.py          # 节点 FC 契约测试
│   │   └── test_emergence.py         # ★ 涌现通道契约测试
│   ├── usecase/              # 真实/合成样本
│   └── result/               # 批测原始数据与报告
│
├── docs/                     # 文档
│   └── structure.md          # 本文件
│
├── temp/                     # 临时文件/日志/涌现 catalog
│
├── langgraph.json            # LangGraph 配置
├── pyproject.toml            # Python 依赖
├── README.md                 # 项目说明
└── run.sh                    # 启动脚本
```

---

## 核心模块说明

### 1. 涌现引擎（`/agent/emergence`）

**目标**：将"涌现"从"提示词幻觉"升级为可编排、可治理、可复用的工程能力。

**组成**：
- **detectors/**：判断现有资产是否无法覆盖当前上下文（"不可描述"检测）
- **generators/**：使用 Function Calling 生成结构化涌现产物（EmergentSignal / EmergentDIPScaffold）
- **policies/**：触发门槛（gates.py）、冲突检测（conflicts.py）、得分阈值（scoring.py）
- **registry/**：运行期注册与持久化（catalog.py 提供 shadow/assist/auto 模式，sinks.py 实现存储）
- **subgraphs/**：LangGraph 子图，供主图在涌现分支调用

**各节点涌现能力**：
- **ae1**：生成 Emergent Signal（`EMG_*`），当 Action 库无可用信号时
- **ae3**：生成情境补丁/阶段修正，当对话轨迹难以归类时
- **sc**：生成临时策略链路（ephemeral），当现有 Playbook/Chain 无法满足整体目标时
- **de**：生成 Emergent DIP Scaffold，当选中链仍无法达成单回合目标时

**运行模式**：
- **shadow**（默认）：只记录，不影响在线决策
- **assist**：产出候选，待人工批注后生效
- **auto**：满足阈值自动启用（谨慎使用）

### 2. 合同（`/agent/contracts`）

**SSOT**：所有节点输出的 Pydantic 模型统一在此定义。

**涌现字段扩展**：
- `ae1.py`：`AE1Output.emergent_signals: List[EmergentSignal]`
- `ae3.py`：`AE3Output.emergent_context: Optional[dict]`
- `sc.py`：`SCOutput.emergent_plan: Optional[dict]`
- `de.py`：`DEOutput.emergent_scaffold: Optional[EmergentDIPScaffold]`
- `emergence.py`：`EmergentSignal` / `EmergentDIPScaffold` 定义

**一致化流程**：
1. 在 `/agent/contracts` 定义/修改输出模型
2. 运行 `python prompts/scripts/gen_io_schema.py` 生成 IO Schema
3. 在各节点的 `5_io_contract.md` 中引用最新 Schema
4. 运行期 `runtime/structured_call.py` 强制 Function Calling 并校验

### 3. 提示词与角色（`/prompts`）

**核心骨架**（`core/<node>/`）：
- 7 片段：`1_identity.md` ... `7_activation.md`
- `<node>.manifest.yaml`：声明拼接顺序、协议、变量、推理参数

**涌现协议文本**（`policies/`）：
- 仅作"提示性规则"，不是执行载体
- 可通过 `PromptStore.render()` 注入到生成器的系统提示中
- 真正执行权在 `/agent/emergence/` 的策略代码与子图

**角色包**（`roles/<role>/`）：
- `params/`：5 张卡片（identity/products/ops/perception/engagement）
- `asset/`：DIP/Chain/Playbook/Action/Milestone/lifecycleMap
- `overlays/`：对核心 manifest 的轻量覆盖（仅该角色生效）

### 4. 测试与校验

**资产校验**：
```bash
python prompts/scripts/validate_assets.py        # 传统资产
python prompts/scripts/validate_emergence.py     # 涌现资产
```

**契约测试**：
- `tests/script/test_fc_nodes.py`：节点 Function Calling 契约测试
- `tests/script/test_emergence.py`：涌现通道契约测试（Gate 命中率/生成器输出/冲突检测/模式行为）

**批测**：
- `tests/script/muticase_testor.py`：批量测试并生成报告到 `tests/result/`

---

## 研发工作流

1. **合同先行**：在 `/agent/contracts` 定义/修改输出（含涌现字段）
2. **生成 IO Schema**：`python prompts/scripts/gen_io_schema.py`
3. **更新提示词合同**：在 `5_io_contract.md` 中引用最新 Schema
4. **调整提示词骨架或角色资产**（若需要）
5. **实现/改造涌现通道**：detector + subgraph + generator（若涉及涌现）
6. **运行校验**：`validate_assets.py` / `validate_emergence.py`
7. **新增/更新用例与契约测试**
8. **提交 PR**：附"理解/计划/执行/技术决策/验证/交付物"六段说明
9. **CI 全绿**：Schema → 资产 → 涌现 → Lint → Test
10. **发布策略**：默认 shadow → 局部 assist → 评估后再 auto（如需）

---

## 技术债与路线图

* [ ] `validate_assets.py`：TACTICS 冲突矩阵 & 引用完整性
* [ ] `validate_emergence.py`：完善冲突矩阵与阈值策略
* [ ] `loader.py`：基于角色资产的 Top-N/白名单注入策略
* [ ] `DEOutput.audit`：运行期对"问句 ≤1 / 消息 ≤4"自动打标
* [ ] `tests/script/test_emergence.py`：完善 Gate 命中率与误触率测试
* [ ] `registry/catalog.py`：实现 assist 模式的人工审核工作流
* [ ] `tests/script/`：完善 A/B 报告模版与阈值预警
* [ ] 添加 `LICENSE` 与对外开源规范（如需开放）

---

**本文档与 `AGENTS.md` 保持同步更新。如有冲突，以 `AGENTS.md` 为准。**
