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

class StageControllerV2(Base):
    __tablename__ = 'stage_controller_v2'

    stage_controller_uuid = Column(UUID, primary_key=True, autoincrement=False)
    conversation_session_uuid = Column(UUID, autoincrement=False, nullable=False)
    message_id = Column(BigInteger, nullable=False, server_default=text("nextval('stage_controller_v2_message_id_seq'::regclass)") )
    stage_controller_result = Column(JSONB, autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    update_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "stage_controller_uuid": getattr(self, "stage_controller_uuid", None),
            "conversation_session_uuid": getattr(self, "conversation_session_uuid", None),
            "message_id": getattr(self, "message_id", None),
            "stage_controller_result": getattr(self, "stage_controller_result", None),
            "created_at": getattr(self, "created_at", None),
            "update_at": getattr(self, "update_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"