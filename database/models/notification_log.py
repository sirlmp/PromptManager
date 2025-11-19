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

class NotificationLog(Base):
    __tablename__ = 'notification_log'

    notification_log_uuid = Column(UUID, primary_key=True, autoincrement=False)
    customer_phone = Column(String(30), autoincrement=False, nullable=False)
    reason = Column(Text, autoincrement=False, nullable=False)
    channel = Column(String(50), autoincrement=False, nullable=False)
    platform = Column(String(50), autoincrement=False, nullable=False)
    status = Column(String(20), autoincrement=False, nullable=False)
    sent_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False)
    response_status_code = Column(Integer, autoincrement=False)
    response_body = Column(Text, autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "notification_log_uuid": getattr(self, "notification_log_uuid", None),
            "customer_phone": getattr(self, "customer_phone", None),
            "reason": getattr(self, "reason", None),
            "channel": getattr(self, "channel", None),
            "platform": getattr(self, "platform", None),
            "status": getattr(self, "status", None),
            "sent_at": getattr(self, "sent_at", None),
            "response_status_code": getattr(self, "response_status_code", None),
            "response_body": getattr(self, "response_body", None),
            "created_at": getattr(self, "created_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"