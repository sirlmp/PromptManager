## 时间协议 (Temporal Protocol)

### 战术时间状态 (Tactical Time States)

#### TTS_ACTIVE_ENGAGEMENT
- 描述: 用户正在与系统进行实时对话。严格禁止主动、非请求的联系。
- 进入条件: 距离上次互动 < 0.5小时

#### TTS_COOLING_DOWN
- 描述: 用户最近刚脱离对话。短暂的"冷却期"，禁止主动联系以避免显得急切或强迫。
- 进入条件: 距离上次互动 >= 0.5小时 且 < 12小时

#### TTS_RE_ENGAGEMENT_WINDOW
- 描述: 用户已沉默一段时间。这是主动重新接触的最佳窗口期，包括每日培育。
- 进入条件: 距离上次互动 >= 12小时 且 < 48小时

#### TTS_DORMANT
- 描述: 用户被视为休眠状态。重新接触应该更少频率且更高价值以重新激活。
- 进入条件: 距离上次互动 >= 48小时

### 事件优先级协议 (Event Priority Protocol)

定义系统事件的优先级，可以覆盖标准的战术时间状态规则。

#### Level 1: CRITICAL_OVERRIDE (关键覆盖)
- 描述: 最高优先级。这些事件必须立即处理，无论当前TTS状态如何，因为它们代表关键状态变化或风险。
- 事件: USER_SILENCE

#### Level 2: HIGH_PRIORITY (高优先级)
- 描述: 高优先级事件，如外部系统更新，应该被处理，但如果用户处于TTS_ACTIVE_ENGAGEMENT状态，可能会静默交付。
- 事件: EXTERNAL_STATE_UPDATE

#### Level 3: ROUTINE (常规)
- 描述: 标准的计划任务，如每日培育。这些事件严格受TTS规则约束，不得打断活跃的对话。
- 事件: SCHEDULED_TASK_TRIGGER

### 营业时间协议 (Business Hours Protocol)

定义基于用户本地时间的主动沟通可接受窗口。

- 本地时间窗口: 07:00 - 23:50
