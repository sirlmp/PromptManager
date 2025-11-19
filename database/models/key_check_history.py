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

class KeyCheckHistory(Base):
    __tablename__ = 'key_check_history'

    key_check_history_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("gen_random_uuid()") )
    llm_api_key_uuid = Column(UUID, autoincrement=False, nullable=False)
    check_time = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    status = Column(SmallInteger, autoincrement=False, nullable=False)
    response_time_ms = Column(Integer, autoincrement=False)
    status_code = Column(Integer, autoincrement=False)
    message = Column(Text, autoincrement=False)


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "key_check_history_uuid": getattr(self, "key_check_history_uuid", None),
            "llm_api_key_uuid": getattr(self, "llm_api_key_uuid", None),
            "check_time": getattr(self, "check_time", None),
            "status": getattr(self, "status", None),
            "response_time_ms": getattr(self, "response_time_ms", None),
            "status_code": getattr(self, "status_code", None),
            "message": getattr(self, "message", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"