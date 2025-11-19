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

class LogisticsProvider(Base):
    __tablename__ = 'logistics_provider'

    logistics_provider_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    name = Column(String(100), autoincrement=False, nullable=False)
    code = Column(String(50), autoincrement=False, nullable=False)
    provider_type = Column(SmallInteger, autoincrement=False, nullable=False, server_default=text("1") )
    platform = Column(SmallInteger, autoincrement=False, nullable=False, server_default=text("1") )
    logo_url = Column(Text, autoincrement=False)
    website_url = Column(Text, autoincrement=False)
    description = Column(Text, autoincrement=False)
    api_endpoint = Column(Text, autoincrement=False)
    tracking_url_template = Column(Text, autoincrement=False)
    tracking_number_regex = Column(String(255), autoincrement=False)
    auth_config = Column(JSONB, autoincrement=False)
    logistics_provider_metadata = Column(JSONB, autoincrement=False)
    is_active = Column(Boolean, autoincrement=False, nullable=False, server_default=text("true") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "logistics_provider_uuid": getattr(self, "logistics_provider_uuid", None),
            "name": getattr(self, "name", None),
            "code": getattr(self, "code", None),
            "provider_type": getattr(self, "provider_type", None),
            "platform": getattr(self, "platform", None),
            "logo_url": getattr(self, "logo_url", None),
            "website_url": getattr(self, "website_url", None),
            "description": getattr(self, "description", None),
            "api_endpoint": getattr(self, "api_endpoint", None),
            "tracking_url_template": getattr(self, "tracking_url_template", None),
            "tracking_number_regex": getattr(self, "tracking_number_regex", None),
            "auth_config": getattr(self, "auth_config", None),
            "logistics_provider_metadata": getattr(self, "logistics_provider_metadata", None),
            "is_active": getattr(self, "is_active", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"