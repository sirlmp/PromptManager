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

class StageInfoV2(Base):
    __tablename__ = 'stage_info_v2'

    stage_info_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    sys_market_uuid = Column(UUID, autoincrement=False)
    chat_robot_uuid = Column(UUID, autoincrement=False)
    customer_uuid = Column(UUID, autoincrement=False, nullable=False)
    conversation_session_uuid = Column(UUID, autoincrement=False, nullable=False)
    message_uuid = Column(UUID, autoincrement=False, nullable=False)
    sale_times = Column(SmallInteger, autoincrement=False, server_default=text("0") )
    stage = Column(SmallInteger, autoincrement=False, server_default=text("0") )
    stage_detail = Column(JSONB, autoincrement=False)
    sub_stage = Column(SmallInteger, autoincrement=False)
    key_milestones = Column(ARRAY(SmallInteger), autoincrement=False)
    is_deleted = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "stage_info_uuid": getattr(self, "stage_info_uuid", None),
            "sys_market_uuid": getattr(self, "sys_market_uuid", None),
            "chat_robot_uuid": getattr(self, "chat_robot_uuid", None),
            "customer_uuid": getattr(self, "customer_uuid", None),
            "conversation_session_uuid": getattr(self, "conversation_session_uuid", None),
            "message_uuid": getattr(self, "message_uuid", None),
            "sale_times": getattr(self, "sale_times", None),
            "stage": getattr(self, "stage", None),
            "stage_detail": getattr(self, "stage_detail", None),
            "sub_stage": getattr(self, "sub_stage", None),
            "key_milestones": getattr(self, "key_milestones", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_at": getattr(self, "created_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"