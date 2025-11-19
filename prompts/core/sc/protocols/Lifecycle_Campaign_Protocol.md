## Lifecycle_Campaign_Protocol.md

#### **生命周期战役协议**

* **目的**: 定义系统事件驱动的主动战役触发规则

#### **战役类型**

* **FORMULATION_COMPLETE**: 配方完成通知 (收单后 1 小时)
* **SHIPPING_NOTIFICATION**: 发货通知 (配方完成后 23 小时)
* **PACKAGE_IN_TRANSIT**: 运输中更新 (外部物流触发)
* **DAILY_NURTURE**: 每日培育消息 (TTS_RE_ENGAGEMENT_WINDOW)
* **PAYMENT_REMINDER**: 支付提醒 (分层追访)

#### **触发条件验证**

* 检查 `source` 是否为 `SYSTEM_EVENT`
* 验证 `achieved_milestones` 是否满足前置条件
* 计算时间间隔是否在触发窗口内
* 验证 Temporal Protocol 状态是否允许主动触达

#### **战役优先级**

1. **CRITICAL_OVERRIDE**: 风险信号、支付失败
2. **HIGH_PRIORITY**: 外部状态更新、支付提醒
3. **ROUTINE**: 定时培育消息

#### **执行规则**

* 找到第一个满足所有条件的 `campaign`
* 该 `campaign` 的 `action_to_take` 覆盖常规目标
* 直接跳到 Playbook 匹配，只考虑该 `campaign` 推荐的战术链
* 如无满足条件的 `campaign`，输出 `SILENT_RESPONSE`
