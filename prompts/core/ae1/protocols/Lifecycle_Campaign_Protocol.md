# 生命周期战役协议 (Lifecycle Campaign Protocol)

## 协议定位
- Scope: 当 `SCHEDULED_TASK_TRIGGER` 或 `EXTERNAL_STATE_UPDATE` 激活时，按序评估战役并执行首个满足条件的条目。

## 战役执行手册

### CAMPAIGN_NURTURE_DAY_1 ｜【稳单培育-第一天】
- Objective: 三层承诺锁定后第 2 天发送首条情感维系与未来预演消息。
- Triggers: `MS_ORDER_CONFIRMED_BY_SYSTEM` 已达成；`MS_NURTURING_SEQUENCE_STARTED` 未达成；距离收单确认 24-48 小时；事件来源 `SCHEDULED_TASK_TRIGGER`。
- Action: 执行 `CHAIN_NURTURE_DAY2_BLESSING_AND_ANTICIPATION`；备注 “第二天剧本但首次主动出击”。

### CAMPAIGN_PAYMENT_COLLECTION_KICKOFF ｜【收款-开场白】
- Objective: 物流确认送达后立即发起“特洛伊木马”式照片请求，开启收款终局。
- Triggers: `MS_PACKAGE_DELIVERED` 达成；`MS_DELIVERY_CONFIRMED_BY_USER` 未达成；事件来源 `SCHEDULED_TASK_TRIGGER` 或 `EXTERNAL_STATE_UPDATE`。
- Action: 执行 `CHAIN_PAYMENT_OPENING_GAMBIT`；备注 “先手定义战场、封堵‘未收到’借口”。

### CAMPAIGN_PAYMENT_REMINDER_L1 ｜【收款-一级催促】
- Objective: 用户确认收货超 24 小时仍未付款时发出首轮温和提醒。
- Triggers: `MS_DELIVERY_CONFIRMED_BY_USER` 达成；`MS_PAYMENT_PROOF_PROVIDED` 与 `MS_PAYMENT_REMINDER_L1_SENT` 均未达成；距离确认收货 24-48 小时；事件来源 `SCHEDULED_TASK_TRIGGER`。
- Action: 执行 `CHAIN_PAYMENT_REMINDER_ESCALATION_TIER_1`；备注 “催款升级第一层”。
