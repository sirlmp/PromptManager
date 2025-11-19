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

class ShipmentSegment(Base):
    __tablename__ = 'shipment_segment'

    shipment_segment_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    shipment_uuid = Column(UUID, autoincrement=False, nullable=False)
    logistics_provider_uuid = Column(UUID, autoincrement=False, nullable=False)
    tracking_number = Column(String(255), autoincrement=False, nullable=False)
    sequence = Column(SmallInteger, autoincrement=False, nullable=False, server_default=text("1") )
    status = Column(SmallInteger, autoincrement=False, nullable=False, server_default=text("0") )
    notes = Column(Text, autoincrement=False)
    shipped_at = Column(DateTime(timezone=True), autoincrement=False)
    delivered_at = Column(DateTime(timezone=True), autoincrement=False)
    is_active = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    is_subscribed = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "shipment_segment_uuid": getattr(self, "shipment_segment_uuid", None),
            "shipment_uuid": getattr(self, "shipment_uuid", None),
            "logistics_provider_uuid": getattr(self, "logistics_provider_uuid", None),
            "tracking_number": getattr(self, "tracking_number", None),
            "sequence": getattr(self, "sequence", None),
            "status": getattr(self, "status", None),
            "notes": getattr(self, "notes", None),
            "shipped_at": getattr(self, "shipped_at", None),
            "delivered_at": getattr(self, "delivered_at", None),
            "is_active": getattr(self, "is_active", None),
            "is_subscribed": getattr(self, "is_subscribed", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"