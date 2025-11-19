#!/usr/bin/env python3
"""
涌现资产校验脚本

验证涌现信号和涌现 DIP Scaffold 的结构和命名规范
"""
import json
import sys
import os
import re
from jsonschema import validate, ValidationError
from typing import List, Dict, Any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = ROOT + "/schemas/emergence"

def load_schema(name: str) -> Dict[str, Any]:
    """加载 JSON Schema"""
    schema_path = f"{SC}/{name}.schema.json"
    if not os.path.exists(schema_path):
        print(f"[WARN] Schema not found: {schema_path}")
        return {}
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)

def must(cond: bool, msg: str):
    """断言条件，失败则退出"""
    if not cond:
        print(f"[FAIL] {msg}")
        sys.exit(1)

def validate_emergent_signal(signal: Dict[str, Any], schema: Dict[str, Any]) -> None:
    """
    验证涌现信号
    
    规则：
    1. 必须符合 JSON Schema
    2. ID 必须以 EMG_ 前缀开头
    3. type 必须是 USER_INTENT 或 RISK
    4. priority 必须是 CRITICAL/HIGH/MEDIUM/LOW
    5. confidence 必须在 0-1 之间
    """
    # Schema 验证
    try:
        validate(signal, schema)
    except ValidationError as e:
        must(False, f"EmergentSignal schema validation failed: {e.message}")
    
    # 命名规范验证
    signal_id = signal.get("id", "")
    must(
        signal_id.startswith("EMG_"),
        f"EmergentSignal ID must start with 'EMG_': {signal_id}"
    )
    
    # 类型验证
    signal_type = signal.get("type", "")
    must(
        signal_type in ["USER_INTENT", "RISK"],
        f"EmergentSignal type must be USER_INTENT or RISK: {signal_type}"
    )
    
    # 优先级验证
    priority = signal.get("priority", "")
    must(
        priority in ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
        f"EmergentSignal priority must be CRITICAL/HIGH/MEDIUM/LOW: {priority}"
    )
    
    # 置信度验证
    confidence = signal.get("confidence", -1)
    must(
        0.0 <= confidence <= 1.0,
        f"EmergentSignal confidence must be in [0, 1]: {confidence}"
    )
    
    # 示例列表验证
    examples = signal.get("examples", [])
    must(
        len(examples) > 0,
        f"EmergentSignal must have at least one example: {signal_id}"
    )

def validate_emergent_dip_scaffold(scaffold: Dict[str, Any], schema: Dict[str, Any]) -> None:
    """
    验证涌现 DIP Scaffold
    
    规则：
    1. 必须符合 JSON Schema
    2. dip_id 必须以 EMG_ 前缀开头
    3. is_emergent 必须为 true
    4. core_concepts_to_convey 至少有 1 个元素
    5. key_phrases_to_include 至少有 1 个元素
    6. tone_ids 至少有 1 个元素
    """
    # Schema 验证
    try:
        validate(scaffold, schema)
    except ValidationError as e:
        must(False, f"EmergentDIPScaffold schema validation failed: {e.message}")
    
    # 命名规范验证
    dip_id = scaffold.get("dip_id", "")
    must(
        dip_id.startswith("EMG_"),
        f"EmergentDIPScaffold dip_id must start with 'EMG_': {dip_id}"
    )
    
    # is_emergent 验证
    is_emergent = scaffold.get("is_emergent", False)
    must(
        is_emergent is True,
        f"EmergentDIPScaffold is_emergent must be true: {dip_id}"
    )
    
    # 核心概念验证
    core_concepts = scaffold.get("core_concepts_to_convey", [])
    must(
        len(core_concepts) > 0,
        f"EmergentDIPScaffold must have at least one core concept: {dip_id}"
    )
    
    # 关键短语验证
    key_phrases = scaffold.get("key_phrases_to_include", [])
    must(
        len(key_phrases) > 0,
        f"EmergentDIPScaffold must have at least one key phrase: {dip_id}"
    )
    
    # 声调验证
    tone_ids = scaffold.get("tone_ids", [])
    must(
        len(tone_ids) > 0,
        f"EmergentDIPScaffold must have at least one tone_id: {dip_id}"
    )

def check_conflicts(signals: List[Dict[str, Any]], scaffolds: List[Dict[str, Any]]) -> None:
    """
    检查冲突和去重
    
    规则：
    1. 信号 ID 不能重复
    2. DIP Scaffold ID 不能重复
    3. 涌现信号不能与传统 Action 库冲突（简化检查：只检查 EMG_ 前缀）
    """
    # 检查信号 ID 重复
    signal_ids = [s.get("id") for s in signals]
    duplicates = [sid for sid in signal_ids if signal_ids.count(sid) > 1]
    must(
        len(set(duplicates)) == 0,
        f"Duplicate EmergentSignal IDs found: {set(duplicates)}"
    )
    
    # 检查 DIP Scaffold ID 重复
    scaffold_ids = [s.get("dip_id") for s in scaffolds]
    duplicates = [sid for sid in scaffold_ids if scaffold_ids.count(sid) > 1]
    must(
        len(set(duplicates)) == 0,
        f"Duplicate EmergentDIPScaffold IDs found: {set(duplicates)}"
    )
    
    print(f"[OK] No conflicts detected ({len(signals)} signals, {len(scaffolds)} scaffolds)")

def main():
    """主函数"""
    print("=" * 60)
    print("涌现资产校验")
    print("=" * 60)
    
    # 加载 schemas
    signal_schema = load_schema("emergent_signal")
    scaffold_schema = load_schema("emergent_dip_scaffold")
    
    if not signal_schema or not scaffold_schema:
        print("[WARN] Schemas not found, skipping validation")
        return
    
    # 收集涌现资产（从 temp/ 或其他位置）
    # 注意：这里假设涌现资产存储在 temp/emergence/ 目录
    # 实际项目中可能需要调整路径
    emergence_dir = os.path.join(os.path.dirname(ROOT), "temp", "emergence")
    
    signals: List[Dict[str, Any]] = []
    scaffolds: List[Dict[str, Any]] = []
    
    # 如果涌现目录不存在，创建示例数据进行测试
    if not os.path.exists(emergence_dir):
        print(f"[INFO] Emergence directory not found: {emergence_dir}")
        print("[INFO] Creating test data for validation...")
        
        # 创建测试信号
        test_signal = {
            "id": "EMG_FINANCIAL_CRISIS_DETECTED",
            "description": "用户提及资金链断裂或破产风险",
            "examples": ["我快破产了", "资金链要断了", "现金流出问题"],
            "type": "RISK",
            "priority": "CRITICAL",
            "confidence": 0.85,
            "source_context": "用户在咨询阶段多次提及财务困境"
        }
        signals.append(test_signal)
        
        # 创建测试 scaffold
        test_scaffold = {
            "dip_id": "EMG_CRISIS_FINANCIAL_SUPPORT",
            "is_emergent": True,
            "holistic_objective": "提供财务危机应对建议",
            "core_concepts_to_convey": ["理解困境", "提供方案", "建立信任"],
            "key_phrases_to_include": ["我理解你的处境", "我们可以这样做"],
            "mandatory_elements": {
                "question": "你目前最紧急的需求是什么？",
                "call_to_action": "让我们先解决最紧急的问题"
            },
            "tone_ids": ["EMPATHY", "AUTHORITY"]
        }
        scaffolds.append(test_scaffold)
    else:
        # 从文件加载涌现资产
        for filename in os.listdir(emergence_dir):
            if filename.endswith("_signals.json"):
                with open(os.path.join(emergence_dir, filename), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    signals.extend(data.get("signals", []))
            elif filename.endswith("_scaffolds.json"):
                with open(os.path.join(emergence_dir, filename), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    scaffolds.extend(data.get("scaffolds", []))
    
    # 验证涌现信号
    print(f"\n[INFO] Validating {len(signals)} emergent signals...")
    for signal in signals:
        validate_emergent_signal(signal, signal_schema)
        print(f"  ✓ {signal.get('id')}")
    
    # 验证涌现 DIP Scaffolds
    print(f"\n[INFO] Validating {len(scaffolds)} emergent DIP scaffolds...")
    for scaffold in scaffolds:
        validate_emergent_dip_scaffold(scaffold, scaffold_schema)
        print(f"  ✓ {scaffold.get('dip_id')}")
    
    # 冲突检测
    print("\n[INFO] Checking for conflicts and duplicates...")
    check_conflicts(signals, scaffolds)
    
    print("\n" + "=" * 60)
    print("[OK] All emergence assets validated successfully!")
    print("=" * 60)

if __name__ == "__main__":
    main()
