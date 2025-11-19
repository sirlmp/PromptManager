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

class SysPlatform(Base):
    __tablename__ = 'sys_platform'

    platform_uuid = Column(UUID, primary_key=True, autoincrement=False)
    platform_name = Column(String(50), autoincrement=False, nullable=False)
    description = Column(Text, autoincrement=False, server_default=text("''::text") )
    tags = Column(ARRAY(String), autoincrement=False, nullable=False)
    is_delete = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    is_active = Column(Boolean, autoincrement=False, nullable=False, server_default=text("true") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "platform_uuid": getattr(self, "platform_uuid", None),
            "platform_name": getattr(self, "platform_name", None),
            "description": getattr(self, "description", None),
            "tags": getattr(self, "tags", None),
            "is_delete": getattr(self, "is_delete", None),
            "created_at": getattr(self, "created_at", None),
            "is_active": getattr(self, "is_active", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"