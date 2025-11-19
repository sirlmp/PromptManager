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

class EntityTypeDefinition(Base):
    __tablename__ = 'entity_type_definition'

    entity_type_code = Column(UUID, primary_key=True, autoincrement=False, server_default=text("uuid_generate_v4()") )
    name = Column(String(255), autoincrement=False, nullable=False)
    description = Column(Text, autoincrement=False)
    created_at = Column(DateTime(timezone=True), autoincrement=False, nullable=False, server_default=text("now()") )

    # --- Relationships ---
    dimension_applicabilities = relationship("DimensionApplicability", back_populates="entity_type_definition")

    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "entity_type_code": getattr(self, "entity_type_code", None),
            "name": getattr(self, "name", None),
            "description": getattr(self, "description", None),
            "created_at": getattr(self, "created_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"