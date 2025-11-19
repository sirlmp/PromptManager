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

class TargetMarket(Base):
    __tablename__ = 'target_market'

    sys_market_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    name_zh = Column(String(255), autoincrement=False, nullable=False)
    name_en = Column(String(255), autoincrement=False, nullable=False)
    target_region = Column(String(255), autoincrement=False, nullable=False)
    language_code = Column(UUID, autoincrement=False, nullable=False)
    currency_code = Column(UUID, autoincrement=False)
    timezone = Column(UUID, autoincrement=False, nullable=False)
    description = Column(Text, autoincrement=False)
    logo_base64 = Column(Text, autoincrement=False)
    logo_mime = Column(String(15), autoincrement=False)
    status = Column(SmallInteger, autoincrement=False, nullable=False)
    is_delete = Column(Boolean, autoincrement=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "sys_market_uuid": getattr(self, "sys_market_uuid", None),
            "name_zh": getattr(self, "name_zh", None),
            "name_en": getattr(self, "name_en", None),
            "target_region": getattr(self, "target_region", None),
            "language_code": getattr(self, "language_code", None),
            "currency_code": getattr(self, "currency_code", None),
            "timezone": getattr(self, "timezone", None),
            "description": getattr(self, "description", None),
            "logo_base64": getattr(self, "logo_base64", None),
            "logo_mime": getattr(self, "logo_mime", None),
            "status": getattr(self, "status", None),
            "is_delete": getattr(self, "is_delete", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"