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

class AdminWebMenu(Base):
    __tablename__ = 'admin_web_menu'

    admin_web_menu_uuid = Column(UUID, primary_key=True, autoincrement=False)
    path = Column(String(255), autoincrement=False, nullable=False)
    name = Column(String(255), autoincrement=False, nullable=False)
    component = Column(String(255), autoincrement=False, nullable=False)
    icon = Column(String(100), autoincrement=False)
    title = Column(String(255), autoincrement=False, nullable=False)
    is_link = Column(Text, autoincrement=False)
    is_hide = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    is_full = Column(Boolean, autoincrement=False, nullable=False, server_default=text("false") )
    is_keep_alive = Column(Boolean, autoincrement=False, nullable=False, server_default=text("true") )
    parent_uuid = Column(UUID, autoincrement=False)
    sort_order = Column(Integer, autoincrement=False, nullable=False, server_default=text("0") )
    created_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )
    updated_at = Column(DateTime(timezone=True), autoincrement=False, server_default=text("now()") )


    def __repr__(self) -> str:
        # column_names = [c.name for c in self.__table__.columns()]
        # fields: Dict[str, Any] = {name: getattr(self, name) for name in column_names}

        fields: Dict[str, Any] = {
            "admin_web_menu_uuid": getattr(self, "admin_web_menu_uuid", None),
            "path": getattr(self, "path", None),
            "name": getattr(self, "name", None),
            "component": getattr(self, "component", None),
            "icon": getattr(self, "icon", None),
            "title": getattr(self, "title", None),
            "is_link": getattr(self, "is_link", None),
            "is_hide": getattr(self, "is_hide", None),
            "is_full": getattr(self, "is_full", None),
            "is_keep_alive": getattr(self, "is_keep_alive", None),
            "parent_uuid": getattr(self, "parent_uuid", None),
            "sort_order": getattr(self, "sort_order", None),
            "created_at": getattr(self, "created_at", None),
            "updated_at": getattr(self, "updated_at", None),
        }
        fields_repr = ", ".join(f"{key}={value!r}" for key, value in fields.items())
        return f"<{self.__class__.__name__}({fields_repr})>"