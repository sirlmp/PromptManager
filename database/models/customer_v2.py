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

class CustomerV2(Base):
    __tablename__ = 'customer_v2'

    customer_uuid = Column(UUID, primary_key=True, autoincrement=False)
    customer_phone = Column(String(50), autoincrement=False)
    customer_email = Column(String(50), autoincrement=False)
    customer_channel_id = Column(String(70), autoincrement=False, nullable=False)
    channel_uuid = Column(UUID, autoincrement=False)
    is_blacklisted = Column(Boolean, autoincrement=False, server_default=text("false") )
    blacklist_reason = Column(Text, autoincrement=False)
    tags = Column(ARRAY(UUID), autoincrement=False)
    is_deleted = Column(Boolean, autoincrement=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "customer_uuid": getattr(self, "customer_uuid", None),
            "customer_phone": getattr(self, "customer_phone", None),
            "customer_email": getattr(self, "customer_email", None),
            "customer_channel_id": getattr(self, "customer_channel_id", None),
            "channel_uuid": getattr(self, "channel_uuid", None),
            "is_blacklisted": getattr(self, "is_blacklisted", None),
            "blacklist_reason": getattr(self, "blacklist_reason", None),
            "tags": getattr(self, "tags", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"