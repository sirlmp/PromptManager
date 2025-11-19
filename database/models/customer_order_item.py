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

class CustomerOrderItem(Base):
    __tablename__ = 'customer_order_item'

    customer_order_item_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    customer_order_uuid = Column(UUID, autoincrement=False, nullable=False)
    product_sku_uuid = Column(UUID, autoincrement=False, nullable=False)
    quantity = Column(Integer, autoincrement=False, nullable=False)
    price_at_purchase = Column(Numeric(10, 2), autoincrement=False, nullable=False)


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "customer_order_item_uuid": getattr(self, "customer_order_item_uuid", None),
            "customer_order_uuid": getattr(self, "customer_order_uuid", None),
            "product_sku_uuid": getattr(self, "product_sku_uuid", None),
            "quantity": getattr(self, "quantity", None),
            "price_at_purchase": getattr(self, "price_at_purchase", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"