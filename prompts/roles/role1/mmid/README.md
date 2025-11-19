# Role1 MMID 资源库

本目录包含 Role1 (Dr. Juan) 在对话中使用的所有多媒体资源 (MMID)。

## 📁 目录结构

```
prompts/roles/role1/mmid/
├── README.md                    # 本文件
├── mmid_library.json           # MMID 完整索引库
├── mmid_descriptions.json      # MMID 简化描述文件
├── stats.json                  # 统计信息
└── images/                     # 图片文件目录
    ├── I_YW_XG_02.jpg         # 性生活场景图
    ├── I_DD_XG_01.png         # 增大增粗效果对比图
    ├── I_YW_FK_01.png         # 阳痿客户反馈
    ├── I_YW_FK_02.png         # 阳痿客户反馈
    ├── I_CP_IMG_02.jpg        # 产品包装图
    ├── I_CP_RZ_02.jpg         # FDA/SGS认证
    ├── I_CP_YC_02.png         # 药材成分特写
    └── I_YS_RZ_03.png         # 医生资质认证
```

## 📊 MMID 统计

- **总 MMID 数量**: 8 个
- **图片文件数量**: 8 个
- **使用的 Chain 数量**: 9 个

## 🎯 MMID 分类

### 1. 客户反馈类（最高转化价值）

| MMID | 名称 | 用途 |
|------|------|------|
| **I_YW_FK_01** | 阳痿客户反馈 | 价值锚定、异议处理（效果担忧） |
| **I_YW_FK_02** | 阳痿客户反馈 | 价值锚定、异议处理（信任问题） |

**特点**: 包含文字+图片，真实性强，是最有力的社会证明

---

### 2. 效果对比类（视觉冲击力强）

| MMID | 名称 | 用途 |
|------|------|------|
| **I_DD_XG_01** | 增大增粗效果对比 | 价值锚定、异议处理（效果担忧） |
| **I_YW_XG_02** | 性生活场景图 | 价值锚定（代入感强） |

**特点**: 视觉化前后对比，冲击力强，增强代入感和渴望

---

### 3. 权威认证类（建立信任）

| MMID | 名称 | 用途 |
|------|------|------|
| **I_YS_RZ_03** | 医生资质认证 | 异议处理（信任问题、效果保证） |
| **I_CP_RZ_02** | FDA/SGS认证 | 产品介绍、异议处理（副作用担忧） |
| **I_CP_YC_02** | 药材成分特写 | 产品介绍、异议处理（副作用担忧） |

**特点**: 建立专业权威性和产品安全性

---

### 4. 产品展示类（必备基础）

| MMID | 名称 | 用途 |
|------|------|------|
| **I_CP_IMG_02** | 产品包装图 | 产品介绍、方案呈现 |

**特点**: 展示产品实物，增强真实感

---

## 🔗 Chain 使用情况

### 价值锚定阶段

#### CHAIN_DIAG_COMPLETE_AND_TRANSITION
- `I_YW_XG_02` - 性生活场景图
- `I_DD_XG_01` - 增大增粗效果对比图

#### CHAIN_VALUE_SHOW_RESULTS
- `I_YW_FK_01` - 阳痿客户反馈
- `I_DD_XG_01` - 增大增粗效果对比图
- `I_YW_XG_02` - 性生活场景图

#### CHAIN_VALUE_INTRODUCE_PRODUCT
- `I_CP_IMG_02` - 产品包装图
- `I_CP_RZ_02` - FDA/SGS认证
- `I_CP_YC_02` - 药材成分特写

---

### 异议处理阶段

#### CHAIN_SUPPORT_OBJECTION_SIDE_EFFECTS
- `I_CP_RZ_02` - FDA/SGS认证
- `I_CP_YC_02` - 药材成分特写
- `I_YW_FK_01` - 阳痿客户反馈

#### CHAIN_SUPPORT_OBJECTION_TRIAL
- `I_YW_FK_01` - 阳痿客户反馈
- `I_DD_XG_01` - 增大增粗效果对比图
- `I_YS_RZ_03` - 医生资质认证

#### CHAIN_SUPPORT_OBJECTION_GUARANTEE
- `I_YS_RZ_03` - 医生资质认证
- `I_CP_RZ_02` - FDA/SGS认证
- `I_YW_FK_01` - 阳痿客户反馈

#### CHAIN_SUPPORT_OBJECTION_OTHERS_FAILED
- `I_YW_FK_01` - 阳痿客户反馈
- `I_CP_YC_02` - 药材成分特写
- `I_DD_XG_01` - 增大增粗效果对比图

#### CHAIN_SUPPORT_OBJECTION_EFFECT
- `I_YW_FK_01` - 阳痿客户反馈
- `I_DD_XG_01` - 增大增粗效果对比图
- `I_YW_FK_02` - 阳痿客户反馈

---

### 稳单阶段

#### CHAIN_NURTURE_SHOW_TRUST_EVIDENCE
- `I_YS_RZ_03` - 医生资质认证
- `I_CP_RZ_02` - FDA/SGS认证
- `I_YW_FK_01` - 阳痿客户反馈

---

## 📖 使用指南

### 1. 在代码中引用 MMID

```python
import json

# 加载 MMID 库
with open('prompts/roles/role1/mmid/mmid_library.json', 'r', encoding='utf-8') as f:
    mmid_library = json.load(f)

# 根据 ID 查找
mmid = next(item for item in mmid_library if item['id'] == 'I_YW_FK_01')
print(f"名称: {mmid['name']}")
print(f"描述: {mmid['description']}")
print(f"文件路径: {mmid['file_path']}")
```

### 2. 获取图片文件路径

```python
# 方法 1: 从 mmid_library.json
image_path = f"prompts/roles/role1/mmid/images/{mmid['file_name']}"

# 方法 2: 从 mmid_descriptions.json
with open('prompts/roles/role1/mmid/mmid_descriptions.json', 'r') as f:
    descriptions = json.load(f)
    
file_name = descriptions['I_YW_FK_01']['file_name']
image_path = f"prompts/roles/role1/mmid/images/{file_name}"
```

### 3. 在 Chain 中使用

```json
{
  "id": "CHAIN_VALUE_SHOW_RESULTS",
  "mmids": [
    "I_YW_FK_01",
    "I_DD_XG_01",
    "I_YW_XG_02"
  ]
}
```

---

## 🎯 优化策略

### 策略 1: 客户反馈优先
- 客户反馈是最有力的社会证明
- 优先选择包含文字描述的反馈图
- 根据用户问题类型匹配对应案例

### 策略 2: 视觉化说服
- 效果对比图比文字描述更有说服力
- 性生活场景图增强代入感和渴望
- 视觉+文字，双重说服

### 策略 3: 三重保障体系
- 医生资质+产品认证+客户反馈
- 认证+成分+真实使用反馈
- 案例+效果+资质

### 策略 4: 精准匹配
- 根据业务场景选择最合适的图片
- 避免使用过于敏感或不相关的图片
- 优先使用"真实案例+效果对比"类图片

---

## 📝 维护说明

### 添加新 MMID

1. 将图片文件复制到 `images/` 目录
2. 更新 `mmid_library.json`
3. 更新 `mmid_descriptions.json`
4. 更新 `stats.json`
5. 更新本 README

### 更新现有 MMID

1. 替换 `images/` 目录中的图片文件
2. 更新 `mmid_library.json` 中的描述信息
3. 更新 `mmid_descriptions.json`

### 删除 MMID

1. 从 `images/` 目录删除图片文件
2. 从 `mmid_library.json` 删除对应条目
3. 从 `mmid_descriptions.json` 删除对应条目
4. 更新 `stats.json`
5. 检查并更新所有引用该 MMID 的 Chain

---

## 🔍 质量标准

### 图片质量要求
- ✅ 清晰可见，分辨率适中
- ✅ 文件大小合理（< 2MB）
- ✅ 格式支持：JPG, PNG
- ✅ 内容真实，无过度修图

### 描述质量要求
- ✅ 描述准确，≤100 字符
- ✅ 包含业务用途说明
- ✅ 说明核心内容
- ✅ 列出关键信息

### 使用规范
- ✅ 避免过于敏感或色情的图片
- ✅ 避免过于医学化、缺少情感连接的图片
- ✅ 优先使用"真实案例+效果对比"类图片
- ✅ 根据业务场景精准匹配

---

**最后更新**: 2025-01-13  
**维护者**: RIKA Team  
**版本**: v1.0
