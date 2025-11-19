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

class SysInvitation(Base):
    __tablename__ = 'sys_invitation'

    sys_invitation_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    rika_organization_uuid = Column(UUID, autoincrement=False, nullable=False)
    email = Column(String(255), autoincrement=False, nullable=False)
    admin_role_uuid = Column(UUID, autoincrement=False, nullable=False)
    invited_by_user_uuid = Column(UUID, autoincrement=False, nullable=False)
    token = Column(String(255), autoincrement=False, nullable=False)
    status = Column(Integer, autoincrement=False, nullable=False, server_default=text("1") )
    expires_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("CURRENT_TIMESTAMP") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "sys_invitation_uuid": getattr(self, "sys_invitation_uuid", None),
            "rika_organization_uuid": getattr(self, "rika_organization_uuid", None),
            "email": getattr(self, "email", None),
            "admin_role_uuid": getattr(self, "admin_role_uuid", None),
            "invited_by_user_uuid": getattr(self, "invited_by_user_uuid", None),
            "token": getattr(self, "token", None),
            "status": getattr(self, "status", None),
            "expires_at": getattr(self, "expires_at", None),
            "created_at": getattr(self, "created_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"