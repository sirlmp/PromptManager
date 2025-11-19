"""
DE 节点输出契约

DE（对话演绎引擎）负责将战术指令演绎为自然的西班牙语对话。
"""

from pydantic import BaseModel, Field
from typing import Annotated, List


class DEOutput(BaseModel):
    """DE 节点输出契约"""
    
    model_config = {"strict": True}

    content_foreign: Annotated[
        List[str],
        Field(
            description="1-4 条西班牙语消息，纯对话内容，无内部思考或标记，可直接发送给用户"
        )
    ]
