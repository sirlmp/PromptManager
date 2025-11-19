"""
IO Schema 生成器

从 Pydantic 模型生成 JSON Schema 文件，用于提示词引用和校验。
"""

import sys
import json
from pathlib import Path
from typing import Type
from pydantic import BaseModel

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from agent.contracts.ae1 import AE1Output
from agent.contracts.ae2 import AE2Output
from agent.contracts.ae3 import AE3Output
from agent.contracts.sc import SCOutput
from agent.contracts.de import DEOutput
from agent.contracts.emergence import EmergentSignal, EmergentDIPScaffold


def generate_schema(model: Type[BaseModel], output_path: Path) -> None:
    """
    生成 JSON Schema 并写入文件
    
    Args:
        model: Pydantic 模型类
        output_path: 输出文件路径
    """
    # 生成 JSON Schema
    schema = model.model_json_schema()
    
    # 确保输出目录存在
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 写入文件（格式化输出）
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)
    
    print(f"✅ 生成: {output_path}")


def main():
    """主函数"""
    # 定义输出目录
    schemas_dir = project_root / "prompts" / "schemas"
    io_dir = schemas_dir / "io"
    emergence_dir = schemas_dir / "emergence"
    
    # 生成节点 IO Schema
    node_schemas = [
        (AE1Output, io_dir / "ae1.output.schema.json"),
        (AE2Output, io_dir / "ae2.output.schema.json"),
        (AE3Output, io_dir / "ae3.output.schema.json"),
        (SCOutput, io_dir / "sc.output.schema.json"),
        (DEOutput, io_dir / "de.output.schema.json"),
    ]
    
    print("=== 生成节点 IO Schema ===")
    for model, output_path in node_schemas:
        generate_schema(model, output_path)
    
    # 生成涌现 Schema
    emergence_schemas = [
        (EmergentSignal, emergence_dir / "emergent_signal.schema.json"),
        (EmergentDIPScaffold, emergence_dir / "emergent_dip_scaffold.schema.json"),
    ]
    
    print("\n=== 生成涌现 Schema ===")
    for model, output_path in emergence_schemas:
        generate_schema(model, output_path)
    
    print("\n✅ 所有 Schema 生成完成！")
    print(f"   - 节点 IO Schema: {io_dir}")
    print(f"   - 涌现 Schema: {emergence_dir}")


if __name__ == "__main__":
    main()
