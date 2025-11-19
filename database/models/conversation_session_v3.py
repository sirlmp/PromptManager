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

class ConversationSessionV3(Base):
    __tablename__ = 'conversation_session_v3'

    conversation_session_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    customer_uuid = Column(UUID, autoincrement=False, nullable=False)
    platform_uuid = Column(UUID, autoincrement=False, nullable=False)
    channel_uuid = Column(UUID, autoincrement=False, nullable=False)
    channel_from_id = Column(String(64), autoincrement=False)
    channel_to_id = Column(String(64), autoincrement=False)
    channel_session_id = Column(String(64), autoincrement=False)
    platform_from_id = Column(String(64), autoincrement=False)
    platform_to_id = Column(String(64), autoincrement=False)
    platform_session_id = Column(String(64), autoincrement=False)
    belonging_robot_uuid = Column(UUID, autoincrement=False)
    total_messages = Column(Integer, autoincrement=False, server_default=text("0") )
    session_summary = Column(Text, autoincrement=False)
    is_active = Column(Boolean, autoincrement=False, server_default=text("true") )
    is_deleted = Column(Boolean, autoincrement=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "conversation_session_uuid": getattr(self, "conversation_session_uuid", None),
            "customer_uuid": getattr(self, "customer_uuid", None),
            "platform_uuid": getattr(self, "platform_uuid", None),
            "channel_uuid": getattr(self, "channel_uuid", None),
            "channel_from_id": getattr(self, "channel_from_id", None),
            "channel_to_id": getattr(self, "channel_to_id", None),
            "channel_session_id": getattr(self, "channel_session_id", None),
            "platform_from_id": getattr(self, "platform_from_id", None),
            "platform_to_id": getattr(self, "platform_to_id", None),
            "platform_session_id": getattr(self, "platform_session_id", None),
            "belonging_robot_uuid": getattr(self, "belonging_robot_uuid", None),
            "total_messages": getattr(self, "total_messages", None),
            "session_summary": getattr(self, "session_summary", None),
            "is_active": getattr(self, "is_active", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"