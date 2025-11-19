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

class BucketResourceV2(Base):
    __tablename__ = 'bucket_resource_v2'

    resource_uuid = Column(UUID, primary_key=True, autoincrement=False)
    bucket_name = Column(String(50), autoincrement=False, nullable=False)
    platform = Column(String(50), autoincrement=False, nullable=False)
    name = Column(String(70), autoincrement=False, nullable=False)
    file_type = Column(String(15), autoincrement=False, nullable=False)
    mime_type = Column(String(30), autoincrement=False, nullable=False)
    description = Column(Text, autoincrement=False, server_default=text("''::text") )
    description_cn = Column(Text, autoincrement=False, server_default=text("''::text") )
    tags = Column(ARRAY(String), autoincrement=False, nullable=False)
    is_delete = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "resource_uuid": getattr(self, "resource_uuid", None),
            "bucket_name": getattr(self, "bucket_name", None),
            "platform": getattr(self, "platform", None),
            "name": getattr(self, "name", None),
            "file_type": getattr(self, "file_type", None),
            "mime_type": getattr(self, "mime_type", None),
            "description": getattr(self, "description", None),
            "description_cn": getattr(self, "description_cn", None),
            "tags": getattr(self, "tags", None),
            "is_delete": getattr(self, "is_delete", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"