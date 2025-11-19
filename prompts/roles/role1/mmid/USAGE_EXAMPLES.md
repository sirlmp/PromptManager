# MMID 使用示例

本文档提供 Role1 MMID 的实际使用示例和最佳实践。

---

## 📖 基础使用

### 示例 1: 加载 MMID 库

```python
import json
from pathlib import Path

def load_mmid_library():
    """加载 MMID 库"""
    mmid_path = Path("prompts/roles/role1/mmid/mmid_library.json")
    with open(mmid_path, 'r', encoding='utf-8') as f:
        return json.load(f)

# 使用
mmid_library = load_mmid_library()
print(f"加载了 {len(mmid_library)} 个 MMID")
```

---

### 示例 2: 根据 ID 查找 MMID

```python
def get_mmid_by_id(mmid_id: str, library: list) -> dict:
    """根据 ID 查找 MMID"""
    for item in library:
        if item['id'] == mmid_id:
            return item
    return None

# 使用
mmid = get_mmid_by_id('I_YW_FK_01', mmid_library)
if mmid:
    print(f"名称: {mmid['name']}")
    print(f"描述: {mmid['description']}")
    print(f"文件: {mmid['file_path']}")
```

---

### 示例 3: 获取图片文件路径

```python
def get_image_path(mmid_id: str, library: list) -> str:
    """获取图片文件的完整路径"""
    mmid = get_mmid_by_id(mmid_id, library)
    if mmid:
        file_name = Path(mmid['file_path']).name
        return f"prompts/roles/role1/mmid/images/{file_name}"
    return None

# 使用
image_path = get_image_path('I_YW_FK_01', mmid_library)
print(f"图片路径: {image_path}")
```

---

## 🎯 业务场景使用

### 场景 1: 价值锚定 - 展示客户效果

```python
def get_value_anchoring_mmids(library: list) -> list:
    """获取价值锚定阶段使用的 MMID"""
    # CHAIN_VALUE_SHOW_RESULTS 使用的 MMID
    mmid_ids = ['I_YW_FK_01', 'I_DD_XG_01', 'I_YW_XG_02']
    
    mmids = []
    for mmid_id in mmid_ids:
        mmid = get_mmid_by_id(mmid_id, library)
        if mmid:
            mmids.append({
                'id': mmid['id'],
                'name': mmid['name'],
                'path': get_image_path(mmid_id, library),
                'description': mmid['description']
            })
    
    return mmids

# 使用
value_mmids = get_value_anchoring_mmids(mmid_library)
for mmid in value_mmids:
    print(f"- {mmid['name']}: {mmid['path']}")
```

**输出**:
```
- 阳痿客户反馈: prompts/roles/role1/mmid/images/I_YW_FK_01.png
- 增大增粗效果对比: prompts/roles/role1/mmid/images/I_DD_XG_01.png
- 性生活场景图: prompts/roles/role1/mmid/images/I_YW_XG_02.jpg
```

---

### 场景 2: 产品介绍

```python
def get_product_intro_mmids(library: list) -> list:
    """获取产品介绍阶段使用的 MMID"""
    # CHAIN_VALUE_INTRODUCE_PRODUCT 使用的 MMID
    mmid_ids = ['I_CP_IMG_02', 'I_CP_RZ_02', 'I_CP_YC_02']
    
    return [get_mmid_by_id(mid, library) for mid in mmid_ids]

# 使用
product_mmids = get_product_intro_mmids(mmid_library)
for mmid in product_mmids:
    print(f"- {mmid['name']}: {mmid['description'][:50]}...")
```

**输出**:
```
- 产品包装图: 产品外包装展示图，用于方案呈现阶段展示产品实物...
- FDA/SGS认证: FDA官方认证证书，用于价值锚定阶段建立产品权威性...
- 药材成分特写: 产品药材成分的特写图，用于价值锚定阶段，说明产品成分...
```

---

### 场景 3: 异议处理 - 副作用担忧

```python
def get_side_effects_objection_mmids(library: list) -> dict:
    """获取处理副作用异议的 MMID"""
    # CHAIN_SUPPORT_OBJECTION_SIDE_EFFECTS 使用的 MMID
    mmid_ids = ['I_CP_RZ_02', 'I_CP_YC_02', 'I_YW_FK_01']
    
    return {
        'certification': get_mmid_by_id('I_CP_RZ_02', library),
        'ingredients': get_mmid_by_id('I_CP_YC_02', library),
        'feedback': get_mmid_by_id('I_YW_FK_01', library)
    }

# 使用
objection_mmids = get_side_effects_objection_mmids(mmid_library)
print("三重保障:")
print(f"1. 认证: {objection_mmids['certification']['name']}")
print(f"2. 成分: {objection_mmids['ingredients']['name']}")
print(f"3. 反馈: {objection_mmids['feedback']['name']}")
```

**输出**:
```
三重保障:
1. 认证: FDA/SGS认证
2. 成分: 药材成分特写
3. 反馈: 阳痿客户反馈
```

---

## 🔍 高级查询

### 示例 4: 按分类查询

```python
def get_mmids_by_category(category: str, library: list) -> list:
    """按分类查询 MMID"""
    return [item for item in library if item['category'] == category]

# 使用
yw_mmids = get_mmids_by_category('YW', mmid_library)
print(f"阳痿相关 MMID: {len(yw_mmids)} 个")
for mmid in yw_mmids:
    print(f"- {mmid['id']}: {mmid['name']}")
```

---

### 示例 5: 按类型查询

```python
def get_mmids_by_type(mmid_type: str, library: list) -> list:
    """按类型查询 MMID"""
    return [item for item in library if item['type'] == mmid_type]

# 使用
feedback_mmids = get_mmids_by_type('FK', mmid_library)
print(f"客户反馈类 MMID: {len(feedback_mmids)} 个")

effect_mmids = get_mmids_by_type('XG', mmid_library)
print(f"效果展示类 MMID: {len(effect_mmids)} 个")
```

---

### 示例 6: 搜索描述

```python
def search_mmids_by_description(keyword: str, library: list) -> list:
    """在描述中搜索关键词"""
    return [
        item for item in library 
        if keyword in item['description'] or keyword in item['name']
    ]

# 使用
trust_mmids = search_mmids_by_description('信任', mmid_library)
print(f"包含'信任'的 MMID: {len(trust_mmids)} 个")

effect_mmids = search_mmids_by_description('效果', mmid_library)
print(f"包含'效果'的 MMID: {len(effect_mmids)} 个")
```

---

## 🎨 实际应用场景

### 场景 A: 动态选择 MMID

```python
def select_mmids_for_user(user_problem: str, library: list) -> list:
    """根据用户问题类型动态选择 MMID"""
    
    if '早泄' in user_problem or '时间短' in user_problem:
        # 早泄问题：展示时长改善案例
        return ['I_YW_FK_01', 'I_YW_FK_02']
    
    elif '短小' in user_problem or '尺寸' in user_problem:
        # 短小问题：展示增大增粗效果
        return ['I_DD_XG_01', 'I_YW_FK_01']
    
    elif '勃起' in user_problem or '硬度' in user_problem:
        # 勃起问题：展示硬度改善案例
        return ['I_YW_FK_01', 'I_YW_XG_02']
    
    else:
        # 通用：展示综合效果
        return ['I_YW_FK_01', 'I_DD_XG_01', 'I_YW_XG_02']

# 使用
user_problem = "我有早泄问题"
selected_mmids = select_mmids_for_user(user_problem, mmid_library)
print(f"为用户选择的 MMID: {selected_mmids}")
```

---

### 场景 B: 构建完整的消息

```python
def build_message_with_mmids(text: str, mmid_ids: list, library: list) -> dict:
    """构建包含文字和图片的完整消息"""
    
    images = []
    for mmid_id in mmid_ids:
        mmid = get_mmid_by_id(mmid_id, library)
        if mmid:
            images.append({
                'id': mmid['id'],
                'path': get_image_path(mmid_id, library),
                'caption': mmid['name']
            })
    
    return {
        'text': text,
        'images': images,
        'image_count': len(images)
    }

# 使用
message = build_message_with_mmids(
    text="这些是我们客户的真实反馈，您可以看到治疗效果非常显著。",
    mmid_ids=['I_YW_FK_01', 'I_DD_XG_01'],
    library=mmid_library
)

print(f"消息文本: {message['text']}")
print(f"图片数量: {message['image_count']}")
for img in message['images']:
    print(f"- {img['caption']}: {img['path']}")
```

---

### 场景 C: 验证 MMID 可用性

```python
def validate_mmids(mmid_ids: list, library: list) -> dict:
    """验证 MMID 列表的可用性"""
    
    results = {
        'valid': [],
        'invalid': [],
        'missing_files': []
    }
    
    for mmid_id in mmid_ids:
        mmid = get_mmid_by_id(mmid_id, library)
        
        if not mmid:
            results['invalid'].append(mmid_id)
            continue
        
        # 检查文件是否存在
        image_path = get_image_path(mmid_id, library)
        if not Path(image_path).exists():
            results['missing_files'].append(mmid_id)
        else:
            results['valid'].append(mmid_id)
    
    return results

# 使用
chain_mmids = ['I_YW_FK_01', 'I_DD_XG_01', 'I_INVALID_ID']
validation = validate_mmids(chain_mmids, mmid_library)

print(f"✅ 有效: {len(validation['valid'])} 个")
print(f"❌ 无效: {len(validation['invalid'])} 个")
print(f"⚠️  文件缺失: {len(validation['missing_files'])} 个")
```

---

## 📊 统计分析

### 示例 7: 生成使用统计

```python
def generate_usage_stats(chains_file: str, library: list) -> dict:
    """生成 MMID 使用统计"""
    
    with open(chains_file, 'r', encoding='utf-8') as f:
        chains = json.load(f)
    
    # 统计每个 MMID 的使用次数
    usage_count = {}
    for chain in chains:
        for mmid_id in chain.get('mmids', []):
            usage_count[mmid_id] = usage_count.get(mmid_id, 0) + 1
    
    # 按使用次数排序
    sorted_usage = sorted(
        usage_count.items(), 
        key=lambda x: x[1], 
        reverse=True
    )
    
    return {
        'total_mmids': len(library),
        'used_mmids': len(usage_count),
        'unused_mmids': len(library) - len(usage_count),
        'usage_ranking': sorted_usage
    }

# 使用
stats = generate_usage_stats(
    'prompts/roles/role1/asset/chains.json',
    mmid_library
)

print(f"总 MMID: {stats['total_mmids']}")
print(f"已使用: {stats['used_mmids']}")
print(f"未使用: {stats['unused_mmids']}")
print("\n使用频率排名:")
for mmid_id, count in stats['usage_ranking'][:5]:
    mmid = get_mmid_by_id(mmid_id, mmid_library)
    print(f"- {mmid['name']}: {count} 次")
```

---

## 🛠️ 工具函数

### 完整的 MMID 管理类

```python
class MMIDManager:
    """MMID 管理器"""
    
    def __init__(self, library_path: str):
        self.library_path = Path(library_path)
        self.library = self._load_library()
    
    def _load_library(self) -> list:
        """加载 MMID 库"""
        with open(self.library_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get(self, mmid_id: str) -> dict:
        """获取 MMID"""
        return next(
            (item for item in self.library if item['id'] == mmid_id),
            None
        )
    
    def get_image_path(self, mmid_id: str) -> str:
        """获取图片路径"""
        mmid = self.get(mmid_id)
        if mmid:
            file_name = Path(mmid['file_path']).name
            return f"prompts/roles/role1/mmid/images/{file_name}"
        return None
    
    def search(self, keyword: str) -> list:
        """搜索 MMID"""
        return [
            item for item in self.library
            if keyword in item['description'] or keyword in item['name']
        ]
    
    def filter_by_category(self, category: str) -> list:
        """按分类筛选"""
        return [item for item in self.library if item['category'] == category]
    
    def filter_by_type(self, mmid_type: str) -> list:
        """按类型筛选"""
        return [item for item in self.library if item['type'] == mmid_type]

# 使用
manager = MMIDManager('prompts/roles/role1/mmid/mmid_library.json')

# 获取单个 MMID
mmid = manager.get('I_YW_FK_01')
print(f"名称: {mmid['name']}")

# 搜索
results = manager.search('效果')
print(f"搜索结果: {len(results)} 个")

# 筛选
feedback_mmids = manager.filter_by_type('FK')
print(f"客户反馈类: {len(feedback_mmids)} 个")
```

---

**最后更新**: 2025-01-13  
**维护者**: RIKA Team
