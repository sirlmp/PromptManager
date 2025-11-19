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

class PromptTemplateVariable(Base):
    __tablename__ = 'prompt_template_variable'

    prompt_template_variable_uuid = Column(UUID, primary_key=True, autoincrement=False)
    prompt_store_uuid = Column(UUID, autoincrement=False, nullable=False)
    variable_name = Column(String(100), autoincrement=False, nullable=False)
    variable_display_name = Column(String(150), autoincrement=False)
    description = Column(Text, autoincrement=False)
    tooltip_description = Column(String(255), autoincrement=False)
    is_required = Column(Boolean, autoincrement=False, nullable=False, server_default=text("true") )
    value_source_type = Column(String(50), autoincrement=False, nullable=False)
    resolver_key = Column(String(255), autoincrement=False)
    resolver_config_json = Column(JSONB, autoincrement=False)
    default_value = Column(Text, autoincrement=False)
    example_value = Column(Text, autoincrement=False)
    validation_rules_json = Column(JSONB, autoincrement=False)
    sort_order = Column(Integer, autoincrement=False, server_default=text("0") )
    is_deleted = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_by = Column(String(100), autoincrement=False)
    updated_by = Column(String(100), autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "prompt_template_variable_uuid": getattr(self, "prompt_template_variable_uuid", None),
            "prompt_store_uuid": getattr(self, "prompt_store_uuid", None),
            "variable_name": getattr(self, "variable_name", None),
            "variable_display_name": getattr(self, "variable_display_name", None),
            "description": getattr(self, "description", None),
            "tooltip_description": getattr(self, "tooltip_description", None),
            "is_required": getattr(self, "is_required", None),
            "value_source_type": getattr(self, "value_source_type", None),
            "resolver_key": getattr(self, "resolver_key", None),
            "resolver_config_json": getattr(self, "resolver_config_json", None),
            "default_value": getattr(self, "default_value", None),
            "example_value": getattr(self, "example_value", None),
            "validation_rules_json": getattr(self, "validation_rules_json", None),
            "sort_order": getattr(self, "sort_order", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_by": getattr(self, "created_by", None),
            "updated_by": getattr(self, "updated_by", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"