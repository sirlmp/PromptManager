# Address Validation Heuristics

## 评估协议
- 核心提问: Does the provided address information appear incomplete or ambiguous enough that it requires advanced model intelligence to complete and standardize it for user verification?
- 失败触发信号: `SIGNAL_ADDRESS_REQUIRES_INTELLIGENT_COMPLETION`

## 验证启发式

### COMPLETENESS ｜完整性
- Principle: A deliverable address必须包含完整字段，缺项即视为智能补全候选。
- Critical Components: calle / número / colonia / código postal / ciudad / estado
- Failure Template: 地址缺少关键信息 `{{missing_components}}` → 触发智能完善流程。

### PLAUSIBILITY ｜可信度
- Principle: 各字段必须符合现实逻辑与格式；异常表示需要推断或纠正。
- Postal Code Format (Código Postal): 需为 5 位数字；否则 → 邮政编码格式不正确，需要模型推断。
- State Validity (Estado): 州/省名必须是合法区域名称；若 `{{state_provided}}` 异常 → 需要模型纠正。
- Vague or Evasive Language: 出现 “pregunta por”“la casa azul”“junto al árbol”“cerca de” 等含糊描述 → 地址模糊，需结构化重写并请求确认。

### AMBIGUITY ｜歧义度
- Principle: 地址必须唯一指向真实地点，缺少关键字段会制造歧义。
- Missing Street Number: 仅给街道无门牌 → 补足后再确认。
- Missing Colonia/Barrio: 大城市缺 colonia 信息 → 推断社区并确认。
