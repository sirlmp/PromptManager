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

class ConversationSessionRelationChatRobot(Base):
    __tablename__ = 'conversation_session_relation_chat_robot'

    conversation_session_uuid = Column(UUID, primary_key=True, autoincrement=False)
    chat_robot_uuid = Column(BigInteger, primary_key=True, autoincrement=False)
    assigned_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    status = Column(Integer, autoincrement=False, nullable=False, server_default=text("1") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "conversation_session_uuid": getattr(self, "conversation_session_uuid", None),
            "chat_robot_uuid": getattr(self, "chat_robot_uuid", None),
            "assigned_at": getattr(self, "assigned_at", None),
            "status": getattr(self, "status", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"