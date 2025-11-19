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

class LlmApiKey(Base):
    __tablename__ = 'llm_api_key'

    llm_api_key_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("gen_random_uuid()") )
    provider = Column(String(50), autoincrement=False, nullable=False)
    platform = Column(String(50), autoincrement=False, nullable=False)
    key = Column(Text, autoincrement=False, nullable=False)
    name = Column(String(100), autoincrement=False, nullable=False)
    base_url = Column(String(255), autoincrement=False, nullable=False)
    is_active = Column(Boolean, autoincrement=False, nullable=False, server_default=text("true") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    model_name_list = Column(ARRAY(String), autoincrement=False)
    last_check_at = Column(DateTime(timezone=True), autoincrement=False)
    status = Column(SmallInteger, autoincrement=False, nullable=False, server_default=text("1") )
    failure_count = Column(Integer, autoincrement=False, nullable=False, server_default=text("0") )
    config = Column(JSONB, autoincrement=False)


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "llm_api_key_uuid": getattr(self, "llm_api_key_uuid", None),
            "provider": getattr(self, "provider", None),
            "platform": getattr(self, "platform", None),
            "key": getattr(self, "key", None),
            "name": getattr(self, "name", None),
            "base_url": getattr(self, "base_url", None),
            "is_active": getattr(self, "is_active", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
            "model_name_list": getattr(self, "model_name_list", None),
            "last_check_at": getattr(self, "last_check_at", None),
            "status": getattr(self, "status", None),
            "failure_count": getattr(self, "failure_count", None),
            "config": getattr(self, "config", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"