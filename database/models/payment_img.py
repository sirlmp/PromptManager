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

class PaymentImg(Base):
    __tablename__ = 'payment_img'

    payment_img_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    storage_bucket_name = Column(String(255), autoincrement=False, nullable=False)
    platform_name = Column(String(255), autoincrement=False, nullable=False)
    file_full_name = Column(Text, autoincrement=False, nullable=False)
    file_type = Column(String(50), autoincrement=False)
    mime_type = Column(String(50), autoincrement=False)
    identification = Column(String(50), autoincrement=False)
    image_identifier = Column(String(100), autoincrement=False)
    market_uuid = Column(UUID, autoincrement=False)
    status = Column(SmallInteger, autoincrement=False, server_default=text("0") )
    description = Column(Text, autoincrement=False, server_default=text("''::text") )
    description_cn = Column(Text, autoincrement=False, server_default=text("''::text") )
    tags = Column(ARRAY(String), autoincrement=False)
    is_deleted = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    expires_at = Column(DateTime(timezone=True), autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "payment_img_uuid": getattr(self, "payment_img_uuid", None),
            "storage_bucket_name": getattr(self, "storage_bucket_name", None),
            "platform_name": getattr(self, "platform_name", None),
            "file_full_name": getattr(self, "file_full_name", None),
            "file_type": getattr(self, "file_type", None),
            "mime_type": getattr(self, "mime_type", None),
            "identification": getattr(self, "identification", None),
            "image_identifier": getattr(self, "image_identifier", None),
            "market_uuid": getattr(self, "market_uuid", None),
            "status": getattr(self, "status", None),
            "description": getattr(self, "description", None),
            "description_cn": getattr(self, "description_cn", None),
            "tags": getattr(self, "tags", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "expires_at": getattr(self, "expires_at", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"