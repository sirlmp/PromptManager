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

class RikaUser(Base):
    __tablename__ = 'rika_user'

    rika_user_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    external_auth_id = Column(String(255), autoincrement=False, nullable=False)
    auth_provider = Column(String(50), autoincrement=False, nullable=False)
    email = Column(String(255), autoincrement=False)
    first_name = Column(String(100), autoincrement=False)
    last_name = Column(String(100), autoincrement=False)
    profile_image_url = Column(String(512), autoincrement=False)
    phone = Column(String(30), autoincrement=False)
    is_active = Column(Boolean, autoincrement=False, nullable=False, server_default=text("true") )
    status = Column(Integer, autoincrement=False, nullable=False, server_default=text("1") )
    is_deleted = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("CURRENT_TIMESTAMP") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("CURRENT_TIMESTAMP") )
    nike_name = Column(String(30), autoincrement=False)


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "rika_user_uuid": getattr(self, "rika_user_uuid", None),
            "external_auth_id": getattr(self, "external_auth_id", None),
            "auth_provider": getattr(self, "auth_provider", None),
            "email": getattr(self, "email", None),
            "first_name": getattr(self, "first_name", None),
            "last_name": getattr(self, "last_name", None),
            "profile_image_url": getattr(self, "profile_image_url", None),
            "phone": getattr(self, "phone", None),
            "is_active": getattr(self, "is_active", None),
            "status": getattr(self, "status", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
            "nike_name": getattr(self, "nike_name", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"