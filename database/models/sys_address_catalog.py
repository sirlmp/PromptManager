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

class SysAddressCatalog(Base):
    __tablename__ = 'sys_address_catalog'

    sys_address_catalog_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    country_code = Column(String(10), autoincrement=False)
    postal_code = Column(String(20), autoincrement=False)
    administrative_area_level_1 = Column(String(100), autoincrement=False)
    administrative_area_level_2 = Column(String(100), autoincrement=False)
    administrative_area_level_3 = Column(String(100), autoincrement=False)
    locality = Column(String(100), autoincrement=False)
    sublocality = Column(String(100), autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )

    customer_addresses = relationship("CustomerAddress", back_populates="sys_address_catalog")

    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "sys_address_catalog_uuid": getattr(self, "sys_address_catalog_uuid", None),
            "country_code": getattr(self, "country_code", None),
            "postal_code": getattr(self, "postal_code", None),
            "administrative_area_level_1": getattr(self, "administrative_area_level_1", None),
            "administrative_area_level_2": getattr(self, "administrative_area_level_2", None),
            "administrative_area_level_3": getattr(self, "administrative_area_level_3", None),
            "locality": getattr(self, "locality", None),
            "sublocality": getattr(self, "sublocality", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"