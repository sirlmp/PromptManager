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

class ShipmentItem(Base):
    __tablename__ = 'shipment_item'

    shipment_item_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    shipment_uuid = Column(UUID, autoincrement=False, nullable=False)
    product_sku_uuid = Column(UUID, autoincrement=False, nullable=False)
    quantity = Column(Integer, autoincrement=False, nullable=False)
    price_at_shipment = Column(Numeric(10, 2), autoincrement=False, nullable=False)
    currency_at_shipment = Column(String(4), autoincrement=False, nullable=False)
    product_name_snapshot = Column(String(255), autoincrement=False, nullable=False)
    sku_code_snapshot = Column(String(100), autoincrement=False, nullable=False)
    specifications_snapshot = Column(JSONB, autoincrement=False)


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "shipment_item_uuid": getattr(self, "shipment_item_uuid", None),
            "shipment_uuid": getattr(self, "shipment_uuid", None),
            "product_sku_uuid": getattr(self, "product_sku_uuid", None),
            "quantity": getattr(self, "quantity", None),
            "price_at_shipment": getattr(self, "price_at_shipment", None),
            "currency_at_shipment": getattr(self, "currency_at_shipment", None),
            "product_name_snapshot": getattr(self, "product_name_snapshot", None),
            "sku_code_snapshot": getattr(self, "sku_code_snapshot", None),
            "specifications_snapshot": getattr(self, "specifications_snapshot", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"