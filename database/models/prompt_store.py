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

class PromptStore(Base):
    __tablename__ = 'prompt_store'

    prompt_store_uuid = Column(UUID, primary_key=True, autoincrement=False)
    name = Column(String(255), autoincrement=False, nullable=False)
    prompt_text = Column(Text, autoincrement=False, nullable=False)
    description = Column(Text, autoincrement=False)
    usage_scenario = Column(Text, autoincrement=False)
    tags_uuid = Column(ARRAY(UUID), autoincrement=False)
    version = Column(String(50), autoincrement=False, server_default=text("'1.0'::character varying") )
    status = Column(String(20), autoincrement=False, nullable=False, server_default=text("'active'::character varying") )
    is_deleted = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_by = Column(String(100), autoincrement=False)
    updated_by = Column(String(100), autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "prompt_store_uuid": getattr(self, "prompt_store_uuid", None),
            "name": getattr(self, "name", None),
            "prompt_text": getattr(self, "prompt_text", None),
            "description": getattr(self, "description", None),
            "usage_scenario": getattr(self, "usage_scenario", None),
            "tags_uuid": getattr(self, "tags_uuid", None),
            "version": getattr(self, "version", None),
            "status": getattr(self, "status", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_by": getattr(self, "created_by", None),
            "updated_by": getattr(self, "updated_by", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"