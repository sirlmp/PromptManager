# Role1 参数化配置说明

## 概述

本目录包含 role1 (Dr. Selena) 的参数化配置，基于 ROLEACARD 参数化思维方法论设计。

## 参数卡片结构

### card1_role_identity.json - 角色人设卡片
定义专家身份、核心卖点、沟通策略和话术风格。

**核心参数**：
- `expert_name`: 专家姓名（Selena 博士）
- `expert_title`: 专业头衔（专业男科医生）
- `expert_archetype`: 人格原型（权威专家）
- `highlight_1/2/3`: 核心卖点（15年经验、100,000+案例、FDA/SGS认证）
- `tone_authority_level/warmth_level/directness_level`: 语气配置（0-10）
- `honorific_usage`: 尊称使用（先生）

### card2_products_services.json - 产品服务卡片
定义方案信息、卖点呈现、优惠策略。

**核心参数**：
- `offering_1_*`: 方案1配置（强效治疗套餐，30天，3280比索）
- `offering_2_*`: 方案2配置（快速治疗套餐，20天，2680比索）
- `selling_point_1/2/3`: 核心卖点（纯天然、100%有效、终生效果）
- `treatment_methodology`: 治疗方法论（激活阶段+修复阶段）
- `certification_details`: 认证详情（FDA/SGS）
- `value_reframe_statement`: 价值重构话术

### card3_operations_config.json - 运营配置卡片
定义营业时间、物流方式、收款方式等运营配置。

**核心参数**：
- `business_hours_*`: 营业时间配置
- `shipping_duration/zones`: 配送时效和区域
- `payment_methods`: 支付方式（OXXO、电汇、货到付款）
- `contact_whatsapp`: WhatsApp联系方式
- `usage_protocol_rule_1/2`: 使用规则
- `closure_blessing`: 礼貌收尾祝福

### card4_diagnostic_thresholds.json - 诊断阈值卡片（role1特有）
定义诊断指标的阈值和判断标准。

**核心参数**：
- `age_threshold_*`: 年龄阈值（40岁、50岁）
- `size_threshold_*`: 尺寸阈值（16cm、18cm、20cm、25cm）
- `duration_threshold_*`: 时长阈值（3分钟、10分钟、30分钟、45-60分钟）
- `hardness_multiplier_*`: 硬度增加倍数（2-3倍、4-5倍）

### card5_hospital_info.json - 医院信息卡片（role1特有）
定义不同地区的医院信息。

**核心参数**：
- `hospital_mexico_*`: 墨西哥医院信息（名称、地址、网站）
- `hospital_usa_*`: 美国医院信息
- `hospital_uk_*`: 英国医院信息

## 参数命名规范

### 复用 role0 的参数 key
以下参数 key 与 role0 保持一致，确保跨角色的参数命名统一：

- `expert_name`, `expert_title`, `expert_archetype`
- `highlight_1/2/3`, `success_case_count_recent`
- `tone_authority_level`, `tone_warmth_level`, `tone_directness_level`
- `communication_style_traits`, `honorific_usage`
- `de_pacing_default`, `de_emoji_usage_enabled`
- `offering_1_*`, `offering_2_*`
- `selling_point_1/2/3`, `treatment_methodology`, `certification_details`
- `price_daily_breakdown`, `value_reframe_statement`
- `business_hours_*`, `shipping_*`, `payment_*`
- `contact_whatsapp`, `usage_protocol_rule_*`, `closure_blessing`

### role1 特有参数
以下参数是 role1 特有的，基于原始脚本的实际业务逻辑设计：

- `age_threshold_*`: 年龄阈值判断
- `size_threshold_*`: 尺寸阈值判断
- `duration_threshold_*`: 时长阈值判断
- `hardness_multiplier_*`: 硬度倍数配置
- `hospital_*_*`: 医院信息配置

## 参数使用场景

### 1. DIP 话术生成
在 DIP 的 `must_say` 和 `power_phrases` 中使用参数占位符：

```json
{
  "must_say": [
    {
      "point": "专家身份",
      "requirement": "必须说明我是{{expert_name}}，{{expert_title}}，{{highlight_1}}",
      "why_critical": "建立权威"
    }
  ]
}
```

### 2. 诊断逻辑判断
在 Action/Milestone 的判断逻辑中使用阈值参数：

```python
if user_age >= age_threshold_elder:
    # 询问前列腺/糖尿病
    pass

if penis_size < size_threshold_small:
    # 尺寸过小，需要增大
    pass
```

### 3. 方案推荐
根据用户情况推荐方案：

```python
if user_duration < duration_threshold_very_short:
    # 推荐方案1（强效治疗）
    recommended_plan = "offering_1"
else:
    # 推荐方案2（快速治疗）
    recommended_plan = "offering_2"
```

## 参数修改指南

### 高频修改参数
以下参数预期会频繁修改，已标注为"高频修改"：

- `highlight_1/2/3`: 核心卖点
- `success_case_count_recent`: 近期成功案例数据
- `selling_point_1/2/3`: 产品核心卖点
- `value_reframe_statement`: 价值重构话术

### 低频修改参数
以下参数相对稳定，不建议频繁修改：

- `expert_name`, `expert_title`: 专家身份
- `tone_*_level`: 语气配置
- `treatment_methodology`: 治疗方法论
- `*_threshold_*`: 诊断阈值

## 参数验证

### 必需参数检查
确保以下必需参数已配置：

- [ ] `expert_name` 和 `expert_title` 已设置
- [ ] `offering_1_*` 和 `offering_2_*` 完整配置
- [ ] `payment_methods` 和 `shipping_duration` 已设置
- [ ] 所有阈值参数已设置合理值

### 参数一致性检查
确保参数之间的逻辑一致性：

- [ ] `offering_1_price` > `offering_2_price`
- [ ] `offering_1_duration` > `offering_2_duration`
- [ ] `duration_threshold_plan1_min` > `duration_threshold_plan2_min`
- [ ] `size_threshold_plan1` > `size_threshold_plan2`

## 参考资料

- **ROLEACARD 参数化思维方法论**：参见 `.kiro/steering/roleacard/parameterization-thinking.md`（如果存在）
- **role0 参数配置**：参见 `prompts/roles/role0/params/`
- **原始脚本**：参见 `legacy/raw_scripts/Dr.Juan.json`

---

**创建日期**: 2025-01-XX  
**适用范围**: role1 (Dr. Selena) 的所有资产生成  
**维护者**: 项目团队
