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

class TaskLog(Base):
    __tablename__ = 'task_log'

    task_log_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    task_uuid = Column(UUID, autoincrement=False, nullable=False)
    task_type = Column(String(100), autoincrement=False, nullable=False)
    business_uuid = Column(UUID, autoincrement=False, nullable=False)
    business_name = Column(String(100), autoincrement=False, nullable=False)
    business_group = Column(String(100), autoincrement=False)
    status = Column(String(20), autoincrement=False, nullable=False)
    payload = Column(JSONB, autoincrement=False)
    result_details = Column(JSONB, autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    processed_at = Column(DateTime(timezone=True), autoincrement=False)


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "task_log_uuid": getattr(self, "task_log_uuid", None),
            "task_uuid": getattr(self, "task_uuid", None),
            "task_type": getattr(self, "task_type", None),
            "business_uuid": getattr(self, "business_uuid", None),
            "business_name": getattr(self, "business_name", None),
            "business_group": getattr(self, "business_group", None),
            "status": getattr(self, "status", None),
            "payload": getattr(self, "payload", None),
            "result_details": getattr(self, "result_details", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
            "processed_at": getattr(self, "processed_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"