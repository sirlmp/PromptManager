# DIP 参数化使用指南

## 概述

本指南说明如何使用参数化系统实现 DIP 话术的无损注入和动态配置。

## 核心概念

### 参数化流程

```
参数卡片 (card*.json) → 占位符 ({{key}}) → 注入脚本 → 最终 DIP
```

### 三个关键文件

1. **dips.json** - 原始 DIP 文件（硬编码值）
2. **dips_parameterized.json** - 参数化 DIP 文件（包含占位符）
3. **dips_injected.json** - 注入后 DIP 文件（占位符已替换为实际值）

## 使用流程

### 步骤 1: 修改参数卡片

编辑 `prompts/roles/role1/params/card*.json` 文件，修改参数值：

```json
{
  "key": "expert_name",
  "value": "Selena 博士"  // 修改这里
}
```

### 步骤 2: 运行参数注入脚本

```bash
python3 temp/scripts/inject_params_to_dips.py
```

### 步骤 3: 使用注入后的 DIP

注入后的 DIP 文件位于：`prompts/roles/role1/asset/dips_injected.json`

## 占位符格式

### 基本格式

```
{{parameter_key}}
```

### 示例

```json
{
  "requirement": "必须说明：我是{{expert_name}}，{{expert_title}}，{{highlight_1}}"
}
```

注入后：

```json
{
  "requirement": "必须说明：我是Selena 博士，专业男科医生，15年临床经验，专注男性健康领域"
}
```

## 参数映射表

### 角色身份参数 (card1)

| 占位符 | 参数 key | 默认值 | 用途 |
|--------|---------|--------|------|
| `{{expert_name}}` | expert_name | Selena 博士 | 专家姓名 |
| `{{expert_title}}` | expert_title | 专业男科医生 | 专业头衔 |
| `{{highlight_1}}` | highlight_1 | 15年临床经验... | 核心卖点1 |
| `{{highlight_2}}` | highlight_2 | 已帮助100,000+... | 核心卖点2 |
| `{{highlight_3}}` | highlight_3 | 获得FDA和SGS... | 核心卖点3 |
| `{{certification_primary}}` | certification_primary | FDA | 主要认证1 |
| `{{certification_secondary}}` | certification_secondary | SGS | 主要认证2 |
| `{{guarantee_statement}}` | guarantee_statement | 100%保证有效... | 保证承诺 |

### 产品服务参数 (card2)

| 占位符 | 参数 key | 默认值 | 用途 |
|--------|---------|--------|------|
| `{{offering_1_name}}` | offering_1_name | 方案1：强效治疗套餐... | 方案1名称 |
| `{{offering_1_price}}` | offering_1_price | 3280 | 方案1价格（数字） |
| `{{offering_1_price_text}}` | offering_1_price_text | 3280比索 | 方案1价格（文本） |
| `{{offering_1_duration}}` | offering_1_duration | 30天 | 方案1疗程 |
| `{{offering_2_name}}` | offering_2_name | 方案2：快速治疗套餐... | 方案2名称 |
| `{{offering_2_price}}` | offering_2_price | 2680 | 方案2价格（数字） |
| `{{offering_2_price_text}}` | offering_2_price_text | 2680比索 | 方案2价格（文本） |
| `{{offering_2_duration}}` | offering_2_duration | 20天 | 方案2疗程 |
| `{{selling_point_1}}` | selling_point_1 | 100% 纯天然... | 核心卖点1 |
| `{{selling_point_2}}` | selling_point_2 | 100%保证有效... | 核心卖点2 |
| `{{selling_point_3}}` | selling_point_3 | 效果是终生的... | 核心卖点3 |
| `{{treatment_methodology}}` | treatment_methodology | 激活阶段：... | 治疗方法论 |

### 诊断阈值参数 (card4)

| 占位符 | 参数 key | 默认值 | 用途 |
|--------|---------|--------|------|
| `{{age_threshold_young}}` | age_threshold_young | 40 | 年轻用户阈值 |
| `{{age_threshold_elder}}` | age_threshold_elder | 50 | 年长用户阈值 |
| `{{size_threshold_small}}` | size_threshold_small | 16 | 尺寸小阈值（cm） |
| `{{size_threshold_target_min}}` | size_threshold_target_min | 18 | 目标尺寸最小值 |
| `{{size_threshold_plan1}}` | size_threshold_plan1 | 25 | 方案1目标尺寸 |
| `{{size_threshold_plan2}}` | size_threshold_plan2 | 20 | 方案2目标尺寸 |
| `{{duration_threshold_very_short}}` | duration_threshold_very_short | 3 | 极短时长（分钟） |
| `{{duration_threshold_short}}` | duration_threshold_short | 10 | 短时长（分钟） |
| `{{duration_threshold_target}}` | duration_threshold_target | 30 | 目标时长（分钟） |
| `{{duration_threshold_plan1_min}}` | duration_threshold_plan1_min | 45 | 方案1最小时长 |
| `{{duration_threshold_plan1_max}}` | duration_threshold_plan1_max | 60 | 方案1最大时长 |
| `{{duration_threshold_plan2_min}}` | duration_threshold_plan2_min | 30 | 方案2最小时长 |
| `{{duration_threshold_plan2_max}}` | duration_threshold_plan2_max | 40 | 方案2最大时长 |
| `{{hardness_multiplier_plan1_min}}` | hardness_multiplier_plan1_min | 4 | 方案1硬度倍数最小 |
| `{{hardness_multiplier_plan1_max}}` | hardness_multiplier_plan1_max | 5 | 方案1硬度倍数最大 |
| `{{hardness_multiplier_plan2_min}}` | hardness_multiplier_plan2_min | 2 | 方案2硬度倍数最小 |
| `{{hardness_multiplier_plan2_max}}` | hardness_multiplier_plan2_max | 3 | 方案2硬度倍数最大 |

### 运营配置参数 (card3)

| 占位符 | 参数 key | 默认值 | 用途 |
|--------|---------|--------|------|
| `{{shipping_duration}}` | shipping_duration | 5-7天送达... | 配送时效 |
| `{{closure_blessing}}` | closure_blessing | De acuerdo... | 礼貌收尾祝福 |

## 常见使用场景

### 场景 1: 修改专家姓名

1. 编辑 `card1_role_identity.json`
2. 修改 `expert_name` 的 `value`
3. 运行注入脚本
4. 所有 DIP 中的 `{{expert_name}}` 自动更新

### 场景 2: 调整方案价格

1. 编辑 `card2_products_services.json`
2. 修改 `offering_1_price` 和 `offering_1_price_text`
3. 运行注入脚本
4. 所有方案相关 DIP 自动更新

### 场景 3: 修改诊断阈值

1. 编辑 `card4_diagnostic_thresholds.json`
2. 修改相关阈值参数
3. 运行注入脚本
4. 所有诊断相关 DIP 自动更新

## 脚本说明

### parameterize_dips.py

**功能**: 将原始 DIP 中的硬编码值替换为占位符

**使用**:
```bash
python3 temp/scripts/parameterize_dips.py
```

**输入**: `prompts/roles/role1/asset/dips.json`  
**输出**: `prompts/roles/role1/asset/dips_parameterized.json`

### inject_params_to_dips.py

**功能**: 将参数卡片的值注入到参数化 DIP 中

**使用**:
```bash
python3 temp/scripts/inject_params_to_dips.py
```

**输入**: 
- `prompts/roles/role1/params/card*.json`
- `prompts/roles/role1/asset/dips_parameterized.json`

**输出**: `prompts/roles/role1/asset/dips_injected.json`

## 验证参数注入

### 检查占位符

运行注入脚本后，查看输出：

```
📊 步骤 5: 统计占位符使用情况
   - 占位符总数: 36
   - 唯一占位符: 27
   - 已定义参数: 75

✅ 所有占位符都已定义参数
```

### 对比文件

对比三个文件的差异：

```bash
# 原始 DIP（硬编码）
cat prompts/roles/role1/asset/dips.json | grep "Selena博士"

# 参数化 DIP（占位符）
cat prompts/roles/role1/asset/dips_parameterized.json | grep "{{expert_name}}"

# 注入后 DIP（实际值）
cat prompts/roles/role1/asset/dips_injected.json | grep "Selena 博士"
```

## 最佳实践

### 1. 参数命名规范

- 使用小写字母和下划线
- 使用描述性名称
- 遵循 role0 的命名约定

### 2. 参数值设计

- 保持参数值的完整性（完整话术片段）
- 避免参数值中包含其他占位符
- 数字参数使用 number 类型，话术参数使用 text 类型

### 3. 占位符使用

- 在 DIP 的 `must_say` 和 `power_phrases` 中使用占位符
- 确保占位符格式正确：`{{key}}`
- 避免在 `id` 和 `description` 字段中使用占位符

### 4. 版本控制

- 提交参数化 DIP（`dips_parameterized.json`）到版本控制
- 不提交注入后 DIP（`dips_injected.json`），因为它是生成的
- 提交所有参数卡片（`card*.json`）

## 故障排查

### 问题 1: 占位符未被替换

**症状**: 注入后的 DIP 中仍包含 `{{key}}` 格式的占位符

**原因**: 参数卡片中缺少对应的参数定义

**解决**: 
1. 检查警告信息：`⚠️  警告: 参数 'xxx' 未找到`
2. 在对应的参数卡片中添加缺失的参数
3. 重新运行注入脚本

### 问题 2: 参数值不正确

**症状**: 注入后的值与预期不符

**原因**: 参数卡片中的值设置错误

**解决**:
1. 检查参数卡片中的 `value` 字段
2. 修改为正确的值
3. 重新运行注入脚本

### 问题 3: 脚本运行失败

**症状**: 脚本报错或无法运行

**原因**: 文件路径错误或 JSON 格式错误

**解决**:
1. 检查文件路径是否正确
2. 验证 JSON 文件格式是否正确
3. 查看错误信息并修复

## 参考资料

- **参数卡片说明**: `prompts/roles/role1/params/README.md`
- **role0 参数配置**: `prompts/roles/role0/params/`
- **原始脚本**: `legacy/raw_scripts/Dr.Juan.json`

---

**创建日期**: 2025-01-XX  
**适用范围**: role1 (Dr. Selena) 的 DIP 参数化管理  
**维护者**: 项目团队
