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

class CustomerAddress(Base):
    __tablename__ = 'customer_address'

    customer_address_uuid = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    customer_uuid = Column(UUID, autoincrement=False, nullable=False)
    sys_address_catalog_uuid = Column(UUID, ForeignKey('sys_address_catalog.sys_address_catalog_uuid'), autoincrement=False, nullable=False)
    recipient_name = Column(String(100), autoincrement=False, nullable=False)
    phone_number = Column(String(30), autoincrement=False, nullable=False)
    address_line_1 = Column(String(255), autoincrement=False, nullable=False)
    address_line_2 = Column(String(255), autoincrement=False)
    additional_instructions = Column(Text, autoincrement=False)
    is_default = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    is_deleted = Column(Boolean, autoincrement=False, server_default=text("false") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )

    sys_address_catalog = relationship("SysAddressCatalog", uselist=False,back_populates="customer_addresses")
    entity_tags = relationship(
        "EntityTag",
        # 使用 primaryjoin 来处理复合外键或更复杂的连接条件
        # 这里我们指定，只关联 entity_uuid 是本订单uuid 且 entity_type 是 'CustomerOrder' 的记录
        primaryjoin="and_(foreign(EntityTag.entity_uuid) == CustomerAddress.customer_address_uuid, EntityTag.entity_type == 'address')",
        cascade="all, delete-orphan",
        uselist=True,
        overlaps="entity_tags"
    )
    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "customer_address_uuid": getattr(self, "customer_address_uuid", None),
            "customer_uuid": getattr(self, "customer_uuid", None),
            "sys_address_catalog_uuid": getattr(self, "sys_address_catalog_uuid", None),
            "recipient_name": getattr(self, "recipient_name", None),
            "phone_number": getattr(self, "phone_number", None),
            "address_line_1": getattr(self, "address_line_1", None),
            "address_line_2": getattr(self, "address_line_2", None),
            "additional_instructions": getattr(self, "additional_instructions", None),
            "is_default": getattr(self, "is_default", None),
            "is_deleted": getattr(self, "is_deleted", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"