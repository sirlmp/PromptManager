# @Project: rika_ai
# @Author: tanjuntao
# @Description: base
# @Date: Created in 10:05 2025/6/12 
# @Modified By:
from typing import Type, TypeVar

from pydantic import BaseModel
from sqlalchemy import inspect
from sqlalchemy.orm import DeclarativeBase

T = TypeVar("T", bound="Base")
Y = TypeVar("Y", bound=BaseModel)


class Base(DeclarativeBase):
    """
    所有 ORM 模型的基类，内置了通用的辅助方法。
    """

    @classmethod
    def from_pydantic(cls: Type[T], pydantic_model: Y) -> T:
        """
        通用的类方法，用于从 Pydantic 模型实例创建 ORM 模型实例。
        它会自动忽略 Pydantic 模型中多余的字段，只填充 ORM 模型中存在的字段。
        :param cls: 调用该方法的 ORM 模型类
        :param pydantic_model: Pydantic 模型的一个实例
        :return: 一个新的 ORM 模型实例
        """
        orm_fields = inspect(cls).c.keys()
        model_data = pydantic_model.model_dump()

        filtered_data = {
            key: value
            for key, value in model_data.items()
            if key in orm_fields
        }

        return cls(**filtered_data)
