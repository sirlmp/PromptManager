# templates/model_template.jinja2
# -*- coding: utf-8 -*-
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Date, Numeric, Text, BigInteger, SmallInteger, Float, VARCHAR, text, ForeignKey # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)
from sqlalchemy.dialects.postgresql.base import UUID, BYTEA # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)
from sqlalchemy.dialects.postgresql import TIMESTAMP # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)
from sqlalchemy.dialects.postgresql.json import JSONB, JSON # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)
from sqlalchemy.dialects.postgresql.array import ARRAY # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)
from typing import Dict, Any # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)
from database.base import Base # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)
from sqlalchemy.orm import relationship # noqa: F401  (F401 是 flake8 linter 对 unused import 的错误码)

class ProductSku(Base):
    __tablename__ = 'product_sku'

    product_sku_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    product_uuid = Column(UUID, autoincrement=False, nullable=False)
    name = Column(String(100), autoincrement=False)
    sku_code = Column(String(100), autoincrement=False, nullable=False)
    specifications = Column(JSONB, autoincrement=False)
    price = Column(Numeric(10, 2), autoincrement=False, nullable=False)
    currency = Column(String(4), autoincrement=False, nullable=False, server_default=text("'CNY'::character varying") )
    stock = Column(Integer, autoincrement=False, nullable=False, server_default=text("0") )
    image_url = Column(ARRAY(Text), autoincrement=False)
    is_active = Column(Boolean, autoincrement=False, nullable=False, server_default=text("true") )
    is_deleted = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "product_sku_uuid": getattr(self, "product_sku_uuid", None),
            "product_uuid": getattr(self, "product_uuid", None),
            "name": getattr(self, "name", None),
            "sku_code": getattr(self, "sku_code", None),
            "specifications": getattr(self, "specifications", None),
            "price": getattr(self, "price", None),
            "currency": getattr(self, "currency", None),
            "stock": getattr(self, "stock", None),
            "image_url": getattr(self, "image_url", None),
            "is_active": getattr(self, "is_active", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"