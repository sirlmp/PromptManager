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

class ConversationMessageV2(Base):
    __tablename__ = 'conversation_message_v2'

    message_id = Column(BigInteger, primary_key=True, server_default=text("nextval('conversation_message_v2_message_id_seq'::regclass)") )
    conversation_session_uuid = Column(UUID, autoincrement=False, nullable=False)
    sender_type = Column(SmallInteger, autoincrement=False, nullable=False)
    message_type = Column(SmallInteger, autoincrement=False, nullable=False)
    conversation_message_content = Column(JSONB, autoincrement=False, nullable=False)
    message_overview = Column(Text, autoincrement=False, nullable=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "message_id": getattr(self, "message_id", None),
            "conversation_session_uuid": getattr(self, "conversation_session_uuid", None),
            "sender_type": getattr(self, "sender_type", None),
            "message_type": getattr(self, "message_type", None),
            "conversation_message_content": getattr(self, "conversation_message_content", None),
            "message_overview": getattr(self, "message_overview", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"