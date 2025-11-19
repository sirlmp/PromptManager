# 事件触达映射规则

## 概述

本文档定义了 RIKA 系统中，外部事件（USER_SILENCE, EXTERNAL_STATE_UPDATE, SCHEDULED_TASK_TRIGGER）如何映射到 Card 5（主动触达卡片）的参数，以及如何触发对应的 Playbook 和 Chain。

**设计原则**：
1. **不修改事件格式** - 严格遵循 `docs/事件注入测试规范.md` 的事件结构
2. **仅修改 payload** - 通过 Card 5 参数控制注入到 payload 的数据
3. **关联 Card 0 策略** - 所有 playbook 引用必须在 Card 0 的旅程树中存在
4. **Function 参数为主** - 触发条件和阈值使用 Function 参数（系统实时计算）

---

## 事件类型 1: USER_SILENCE（用户沉默）

### 事件结构（来自事件注入规范）

```json
{
  "source": "SYSTEM_EVENT",
  "content": {
    "event_id": "USER_SILENCE",
    "event_description": "User has been inactive for the configured duration.",
    "payload": {
      "silence_duration_seconds": 7200,
      "last_user_activity_timestamp": "2025-07-19T12:30:00Z"
    }
  }
}
```

### Card 5 参数映射

| Card 5 参数 | 类型 | 作用 | 映射逻辑 |
|------------|------|------|---------|
| `silence_threshold_minutes` | number | 沉默阈值（分钟） | 系统判断 `silence_duration_seconds > (silence_threshold_minutes * 60)` 时触发 |
| `silence_reengagement_playbook` | text | 关联的 Playbook | 触发后，SC 选择此 Playbook 执行对应 Chain |

### 触发流程

```
1. 全局会话定时器服务检测到用户沉默超过 silence_threshold_minutes
   ↓
2. 注入 USER_SILENCE 事件到 latest_message
   ↓
3. AE1 识别事件，结合 lifecycle_stage 映射为具体 ACTION_ID
   （如 ACTION_SYSTEM_EVENT_SILENCE_POST_QUOTE_MID）
   ↓
4. SC 根据 ACTION_ID 和 silence_reengagement_playbook 选择 Playbook
   （如 PLAY_PAYMENT_REMINDER_LONG）
   ↓
5. SC 执行对应 Chain（如 CHAIN_PAYMENT_REMINDER_LONG）
   ↓
6. DE 渲染 DIP 并发送沉默重激活话术
```

### 业务场景示例

- **报价后沉默（2小时）**：`silence_threshold_minutes=120` → 触发 `PLAY_PAYMENT_REMINDER_LONG` → 道德锚定话术
- **支付后沉默（12小时）**：`silence_threshold_minutes=720` → 触发 `PLAY_LOGI_ADDRESS_REMINDER` → 催促提供地址
- **发货后沉默（48小时）**：`silence_threshold_minutes=2880` → 触发 `PLAY_RETENTION_PROGRESS_CHECK` → 询问使用体验

---

## 事件类型 2: EXTERNAL_STATE_UPDATE（外部状态更新）

### 2.1 支付网关更新（PAYMENT_GATEWAY）

#### 事件结构（来自事件注入规范）

```json
{
  "source": "SYSTEM_EVENT",
  "content": {
    "event_id": "EXTERNAL_STATE_UPDATE",
    "event_description": "An update was received from an external system.",
    "payload": {
      "source_system": "PAYMENT_GATEWAY",
      "status": "COMPLETED",  // 或 "FAILED", "REFUNDED"
      "details": {
        "transaction_id": "txn_123abc456",
        "amount": 3280.00,
        "currency": "MXN",
        "payment_method": "OXXO",
        "timestamp": "2025-07-19T18:00:00Z"
      }
    }
  }
}
```

#### Card 5 参数映射

| Card 5 参数 | 事件 status | 触发的 Playbook | 业务目标 |
|------------|------------|----------------|---------|
| `payment_success_playbook` | `COMPLETED` | `PLAY_PAYMENT_ACKNOWLEDGE_CLAIM` | 感谢支付，启动物流流程 |
| `payment_failed_playbook` | `FAILED` | `PLAY_PAYMENT_RETRY_OR_SWITCH` | 引导重试或切换支付方式 |
| `payment_refunded_playbook` | `REFUNDED` | `PLAY_SUPPORT_REFUND_HANDLING` | 了解原因，尝试挽回 |

#### 触发流程

```
1. 支付网关 Webhook 通知支付状态变更
   ↓
2. 中间件注入 EXTERNAL_STATE_UPDATE 事件到 latest_message
   ↓
3. AE1 根据 payload.source_system="PAYMENT_GATEWAY" 和 payload.status
   映射为具体 ACTION_ID（如 ACTION_SYSTEM_EVENT_PAYMENT_COMPLETED）
   ↓
4. SC 根据 ACTION_ID 和对应的 Card 5 参数选择 Playbook
   （如 status="COMPLETED" → payment_success_playbook）
   ↓
5. SC 执行对应 Chain
   ↓
6. DE 渲染 DIP 并发送支付确认话术
```

### 2.2 物流系统更新（LOGISTICS_PROVIDER）

#### 事件结构（来自事件注入规范）

```json
{
  "source": "SYSTEM_EVENT",
  "content": {
    "event_id": "EXTERNAL_STATE_UPDATE",
    "event_description": "An update was received from an external system.",
    "payload": {
      "source_system": "LOGISTICS_PROVIDER",
      "status": "SHIPPED",  // 或 "IN_TRANSIT", "DELIVERED", "FAILED_ATTEMPT"
      "details": {
        "order_id": "<ORDER_ID>",
        "tracking_number": "FX123456789",
        "carrier": "FedEx",
        "timestamp": "2025-07-19T20:00:00Z"
      }
    }
  }
}
```

#### Card 5 参数映射

| Card 5 参数 | 事件 status | 触发的 Playbook | 业务目标 |
|------------|------------|----------------|---------|
| `package_shipped_playbook` | `SHIPPED` | `PLAY_NURTURE_SHIPPING_NOTIFICATION` | 通知发货，提供追踪信息 |
| `package_in_transit_playbook` | `IN_TRANSIT` | `PLAY_NURTURE_IN_TRANSIT_UPDATE` | 同步物流状态，建立期待感 |
| `package_delivered_playbook` | `DELIVERED` | `PLAY_RETENTION_DELIVERY_CONFIRM` | 确认收货，提供使用指导 |
| `package_failed_attempt_playbook` | `FAILED_ATTEMPT` | `PLAY_LOGI_DELIVERY_RETRY` | 协助重新安排配送 |

#### 触发流程

```
1. 物流系统 API 轮询或 Webhook 通知物流状态变更
   ↓
2. 中间件注入 EXTERNAL_STATE_UPDATE 事件到 latest_message
   ↓
3. AE1 根据 payload.source_system="LOGISTICS_PROVIDER" 和 payload.status
   映射为具体 ACTION_ID（如 ACTION_SYSTEM_EVENT_PACKAGE_SHIPPED）
   ↓
4. SC 根据 ACTION_ID 和对应的 Card 5 参数选择 Playbook
   （如 status="SHIPPED" → package_shipped_playbook）
   ↓
5. SC 执行对应 Chain
   ↓
6. DE 渲染 DIP 并发送物流通知话术
```

---

## 事件类型 3: SCHEDULED_TASK_TRIGGER（预定任务触发）

### 事件结构（来自事件注入规范）

```json
{
  "source": "SYSTEM_EVENT",
  "content": {
    "event_id": "SCHEDULED_TASK_TRIGGER",
    "event_description": "A scheduled task has been triggered.",
    "payload": {
      "task_type": "USER_FOLLOW_UP",  // 或 "NURTURE_CYCLE", "CAMPAIGN_ACTIVATION"
      "task_id": "followup_123xyz",
      "context": {
        // USER_FOLLOW_UP 示例:
        "original_request_expression": "en 15 minutos",
        "lifecycle_stage_at_scheduling": "PLAN_PRESENTED",
        // NURTURE_CYCLE 示例:
        "day_since_conversion": 1,
        // CAMPAIGN_ACTIVATION 示例:
        "campaign_id": "DAILY_5PM_PROMO_20250719"
      }
    }
  }
}
```

### Card 5 参数映射

| Card 5 参数 | 事件 task_type | 触发条件 | 触发的 Playbook | 业务目标 |
|------------|---------------|---------|----------------|---------|
| `user_follow_up_playbook` | `USER_FOLLOW_UP` | 用户请求的定时跟进 | `PLAY_SCHEDULED_REENGAGEMENT` | 使用 original_request_expression 构建个性化唤醒语 |
| `nurture_cycle_day_1_playbook` | `NURTURE_CYCLE` | `day_since_conversion=1` | `PLAY_NURTURE_DAY_1` | 转化后第1天，发送每日祝福建立情感连接 |
| `nurture_cycle_day_3_playbook` | `NURTURE_CYCLE` | `day_since_conversion=3` | `PLAY_NURTURE_DAY_3` | 转化后第3天，询问使用体验并提供指导 |
| `nurture_cycle_day_7_playbook` | `NURTURE_CYCLE` | `day_since_conversion=7` | `PLAY_NURTURE_DAY_7` | 转化后第7天，收集反馈并探查二卖痛点 |
| `campaign_activation_playbook` | `CAMPAIGN_ACTIVATION` | 定时营销活动 | `PLAY_CAMPAIGN_PROMO` | 使用 campaign_id 识别具体活动 |

### 触发流程

```
1. SC 通过 command_for_system 中的 schedule_event 指令创建定时任务
   ↓
2. 后台统一调度器在预设时间点触发任务
   ↓
3. 注入 SCHEDULED_TASK_TRIGGER 事件到 latest_message
   ↓
4. AE1 根据 payload.task_type 和 payload.context 映射为具体 ACTION_ID
   （如 task_type="USER_FOLLOW_UP" → ACTION_SYSTEM_EVENT_SCHEDULED_REENGAGEMENT）
   ↓
5. SC 根据 ACTION_ID 和对应的 Card 5 参数选择 Playbook
   （如 task_type="NURTURE_CYCLE" + day_since_conversion=1 → nurture_cycle_day_1_playbook）
   ↓
6. SC 执行对应 Chain
   ↓
7. DE 渲染 DIP 并发送定时触达话术
```

### 业务场景示例

#### USER_FOLLOW_UP（用户请求的跟进）

**场景**：用户说"en 15 minutos"（15分钟后联系我）

```
1. SC 创建定时任务：
   {
     "task_type": "USER_FOLLOW_UP",
     "context": {
       "original_request_expression": "en 15 minutos",
       "lifecycle_stage_at_scheduling": "PLAN_PRESENTED"
     }
   }
   ↓
2. 15分钟后触发 SCHEDULED_TASK_TRIGGER 事件
   ↓
3. SC 选择 user_follow_up_playbook（PLAY_SCHEDULED_REENGAGEMENT）
   ↓
4. DE 渲染话术："Como me pidió, aquí estoy en 15 minutos. ¿Listo para continuar?"
```

#### NURTURE_CYCLE（培育周期）

**场景**：用户完成支付后，启动7天培育周期

```
Day 1: nurture_cycle_day_1_playbook → PLAY_NURTURE_DAY_1
       → DIP_NURTURE_DAILY_BLESSING（每日祝福）

Day 3: nurture_cycle_day_3_playbook → PLAY_NURTURE_DAY_3
       → CHAIN_RETENTION_USAGE_GUIDANCE（使用指导）

Day 7: nurture_cycle_day_7_playbook → PLAY_NURTURE_DAY_7
       → CHAIN_RETENTION_PAIN_POINT_DISCOVERY（探查二卖痛点）
```

#### CAMPAIGN_ACTIVATION（营销活动）

**场景**：每日下午5点触发促销活动

```
1. 系统创建定时任务：
   {
     "task_type": "CAMPAIGN_ACTIVATION",
     "context": {
       "campaign_id": "DAILY_5PM_PROMO_20250719"
     }
   }
   ↓
2. 每日17:00触发 SCHEDULED_TASK_TRIGGER 事件
   ↓
3. SC 选择 campaign_activation_playbook（PLAY_CAMPAIGN_PROMO）
   ↓
4. DE 渲染话术："Hoy tenemos una oferta especial: 20% de descuento en el plan B. ¿Le interesa?"
```

---

## 参数优化建议

### 高频优化参数

1. **silence_threshold_minutes**（沉默阈值）
   - **影响指标**：唤醒率、用户体验
   - **优化方向**：根据不同阶段调整（报价后2小时 vs 发货后48小时）
   - **A/B测试**：120分钟 vs 180分钟 vs 240分钟

2. **nurture_cycle_day_1_playbook**（培育第1天）
   - **影响指标**：参与度、情感连接
   - **优化方向**：测试不同话术风格（祝福 vs 关怀 vs 指导）
   - **A/B测试**：纯祝福 vs 祝福+使用提示

### 可精简参数

1. **合并相似事件的 playbook**
   - `package_shipped_playbook` 和 `package_in_transit_playbook` 可共用一个 playbook
   - `payment_failed_playbook` 和 `payment_refunded_playbook` 可共用一个 playbook

2. **使用通配符 playbook**
   - 为所有 EXTERNAL_STATE_UPDATE 事件创建一个通用 playbook
   - 在 Chain 中根据 payload.status 动态选择 DIP

### 可扩展字段

为每个事件类型添加 `inject_*` 配置，控制注入到 payload 的数据：

```json
{
  "inject_silence_duration": true,      // 是否注入沉默时长到 payload
  "inject_order_amount": true,          // 是否注入订单金额到 payload
  "inject_tracking_number": true,       // 是否注入物流追踪号到 payload
  "inject_campaign_details": true       // 是否注入活动详情到 payload
}
```

---

## 验证清单

### Card 5 参数完整性

- ✅ USER_SILENCE: 1个阈值参数 + 1个 playbook 参数
- ✅ EXTERNAL_STATE_UPDATE (PAYMENT_GATEWAY): 3个 playbook 参数（success/failed/refunded）
- ✅ EXTERNAL_STATE_UPDATE (LOGISTICS_PROVIDER): 4个 playbook 参数（shipped/in_transit/delivered/failed_attempt）
- ✅ SCHEDULED_TASK_TRIGGER: 5个 playbook 参数（user_follow_up + nurture_day_1/3/7 + campaign）

### 事件映射规则完整性

- ✅ 所有事件类型都有对应的 Card 5 参数
- ✅ 所有 playbook 引用都在 Card 0 的旅程树中存在
- ✅ 所有触发条件都有明确的判断逻辑
- ✅ 所有业务场景都有示例说明

### 设计原则遵循性

- ✅ 不修改事件格式 - 严格遵循事件注入规范
- ✅ 仅修改 payload - 通过参数控制注入数据
- ✅ 关联 Card 0 策略 - 所有 playbook 引用有效
- ✅ Function 参数为主 - 触发条件使用系统实时计算

---

## 总结

本文档定义了 RIKA 系统中，外部事件如何通过 Card 5 参数映射到具体的 Playbook 和 Chain，实现主动触达功能。

**核心设计理念**：
1. **事件驱动** - 基于事件注入规范的3种事件类型
2. **参数化配置** - B端可调整触发阈值和关联策略
3. **策略关联** - 触发后关联到 Card 0 中的具体 Playbook
4. **灵活扩展** - 支持新增事件类型和自定义触发条件

**业务价值**：
- 提升唤醒率和参与度（沉默触达）
- 优化用户体验（支付和物流事件通知）
- 增加复购率（培育周期和二卖触发）
- 支持营销活动（定时促销和活动激活）
