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

class UserOrganizationRoleMapping(Base):
    __tablename__ = 'user_organization_role_mapping'

    user_organization_role_mapping_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    rika_user_uuid = Column(UUID, autoincrement=False, nullable=False)
    rika_organization_uuid = Column(UUID, autoincrement=False, nullable=False)
    admin_role_uuid = Column(UUID, autoincrement=False, nullable=False)
    is_deleted = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("CURRENT_TIMESTAMP") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("CURRENT_TIMESTAMP") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "user_organization_role_mapping_uuid": getattr(self, "user_organization_role_mapping_uuid", None),
            "rika_user_uuid": getattr(self, "rika_user_uuid", None),
            "rika_organization_uuid": getattr(self, "rika_organization_uuid", None),
            "admin_role_uuid": getattr(self, "admin_role_uuid", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"