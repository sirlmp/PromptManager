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

class CustomerMetadata(Base):
    __tablename__ = 'customer_metadata'

    customer_metadata_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    customer_uuid = Column(UUID, autoincrement=False, nullable=False)
    customer_name = Column(String(255), autoincrement=False)
    date_of_birth = Column(DateTime(timezone=True), autoincrement=False)
    gender = Column(SmallInteger, autoincrement=False)
    status = Column(SmallInteger, autoincrement=False)
    language = Column(String(50), autoincrement=False)
    customer_metadata = Column(JSONB, autoincrement=False)
    last_active_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "customer_metadata_uuid": getattr(self, "customer_metadata_uuid", None),
            "customer_uuid": getattr(self, "customer_uuid", None),
            "customer_name": getattr(self, "customer_name", None),
            "date_of_birth": getattr(self, "date_of_birth", None),
            "gender": getattr(self, "gender", None),
            "status": getattr(self, "status", None),
            "language": getattr(self, "language", None),
            "customer_metadata": getattr(self, "customer_metadata", None),
            "last_active_at": getattr(self, "last_active_at", None),
            "updated_at": getattr(self, "updated_at", None),
            "created_at": getattr(self, "created_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"