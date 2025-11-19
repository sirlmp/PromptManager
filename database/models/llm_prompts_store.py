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

class LlmPromptsStore(Base):
    __tablename__ = 'llm_prompts_store'

    llm_prompts_store_uuid = Column(UUID, primary_key=True, autoincrement=False)
    prompt_title = Column(String(255), autoincrement=False, nullable=False)
    version_tag = Column(String(100), autoincrement=False, server_default=text("'v1.0'::character varying") )
    prompt_text = Column(Text, autoincrement=False, nullable=False)
    phase = Column(String(50), autoincrement=False, nullable=False)
    subphase = Column(String(50), autoincrement=False, nullable=False)
    description = Column(Text, autoincrement=False)
    use_case = Column(String(255), autoincrement=False)
    tags = Column(ARRAY(Text), autoincrement=False)
    target_llm_model = Column(String(255), autoincrement=False)
    model_parameters = Column(JSONB, autoincrement=False)
    status = Column(String(50), autoincrement=False, server_default=text("'draft'::character varying") )
    notes = Column(Text, autoincrement=False)
    created_by = Column(String(100), autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    is_delete = Column(Integer, autoincrement=False, nullable=False, server_default=text("0") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "llm_prompts_store_uuid": getattr(self, "llm_prompts_store_uuid", None),
            "prompt_title": getattr(self, "prompt_title", None),
            "version_tag": getattr(self, "version_tag", None),
            "prompt_text": getattr(self, "prompt_text", None),
            "phase": getattr(self, "phase", None),
            "subphase": getattr(self, "subphase", None),
            "description": getattr(self, "description", None),
            "use_case": getattr(self, "use_case", None),
            "tags": getattr(self, "tags", None),
            "target_llm_model": getattr(self, "target_llm_model", None),
            "model_parameters": getattr(self, "model_parameters", None),
            "status": getattr(self, "status", None),
            "notes": getattr(self, "notes", None),
            "created_by": getattr(self, "created_by", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
            "is_delete": getattr(self, "is_delete", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"