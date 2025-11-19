# 收单准备度审计协议 (Consolidation Readiness Audit Protocol)

## 协议宗旨
- Trigger: 当用户达成 `MS_LOGISTICS_INFO_PROVIDED` 时即刻执行，优先级高于常规阶段判断。
- Flow: 按顺序评估各 `status_id`，满足条件即返回；若未提供地址则输出 `NOT_APPLICABLE`。

## 状态判定手册

### READY_FOR_SHIPPING ｜1. 已收单可发货
- Definition: 全部承诺已锁定且成功转入私域，可安全发货。
- Conditions: `MS_LOGISTICS_INFO_PROVIDED` 达成；`MS_ADDRESS_VERIFIED` 达成；`MS_PAYMENT_COMMITMENT_SECURED` 达成；`MS_ATTENTION_COMMITMENT_SECURED` 达成；`MS_PERSONAL_WHATSAPP_CONTACT_ESTABLISHED` 达成。

### PENDING_VERIFICATION ｜2. 已收单待核实
- Definition: 核心承诺已完成但出现延迟或外部阻碍，暂缓发货。
- Conditions: `MS_ATTENTION_COMMITMENT_SECURED` 达成；AE1 上报 `INTENT_STALLING_EXCUSE` 或 `OBJECTION_TIMING_RAISED`。

### HIGH_RISK ｜3. 已收单但高风险
- Definition: 仅提供地址但缺乏付款承诺，严禁发货。
- Conditions: `MS_LOGISTICS_INFO_PROVIDED` 达成；`MS_PAYMENT_COMMITMENT_SECURED` 未达成。

## 默认状态
- 若以上状态均未命中 → 返回 `NOT_APPLICABLE`。
