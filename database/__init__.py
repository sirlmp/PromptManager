# @Project: rika_ai
# @Author: tanjuntao
# @Description: database package
# @Date: Created in 10:05 2025/6/12 
# @Modified By:

import asyncio
import logging
from typing import AsyncGenerator, TypeVar

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from config.settings import settings

logger = logging.getLogger(__name__)

_database_instance = None
_database_instance_lock = asyncio.Lock()


class DatabaseConnection:
    def __init__(self, username: str, password: str, db_host: str, database_name: str, db_port: str):
        self.username = username
        self.password = password
        self.database_name = database_name
        self.db_host = db_host
        self.db_port = db_port

        self.engine = create_async_engine(
            f"postgresql+asyncpg://{self.username}:{self.password}@{self.db_host}:{self.db_port}/{self.database_name}",
            max_overflow=10,
            pool_size=10,
            pool_timeout=30,
            pool_recycle=3600,
            pool_pre_ping=True,  # 启用连接健康检查
            echo=False
        )
        self.SessionLocal = async_sessionmaker(
            class_=AsyncSession,
            autocommit=False,
            autoflush=False,
            bind=self.engine,
            expire_on_commit=False  # 避免异步操作中的常见问题
        )
        logger.info("database instance created..........")
        logger.info(
            f"database url is postgresql+asyncpg://{self.username}:unreadable@{self.db_host}:{self.db_port}/{self.database_name}")


async def get_database_instance():
    global _database_instance
    if _database_instance is None:
        async with _database_instance_lock:
            if _database_instance is None:
                logger.info("init database_instance ........")
                logger.info(
                    f"database_instance info is {settings.POSTGRESQL_USER} {settings.POSTGRESQL_HOST}........")
                _database_instance = DatabaseConnection(
                    username=settings.POSTGRESQL_USER,
                    password=settings.POSTGRESQL_PASSWORD,
                    database_name=settings.POSTGRESQL_DATABASE,
                    db_host=settings.POSTGRESQL_HOST,
                    db_port=settings.POSTGRESQL_PORT,
                )

    return _database_instance


class DatabaseContextManager:
    def __init__(self):
        self.db_connection = None

    async def __aenter__(self) -> AsyncSession:
        self.db_connection = await get_database_instance()
        self.session = self.db_connection.SessionLocal()
        return self.session

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is None:
                await self.session.commit()
            else:
                await self.session.rollback()
                logger.error("Exception occurred. Transaction rolled back.", exc_info=True)
        finally:
            await self.session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """异步获取数据库会话"""
    _instance = await get_database_instance()
    async_session = _instance.SessionLocal()
    try:
        yield async_session
    finally:
        await async_session.close()


# ORMModelType 可以是任何类型，它将捕获传入的ORM对象的具体类型。
ORMModelType = TypeVar("ORMModelType")
# PydanticModelType 必须是 pydantic.BaseModel 的子类。
PydanticModelType = TypeVar("PydanticModelType", bound=BaseModel)


def update_orm_from_pydantic(orm_model: ORMModelType, pydantic_model: PydanticModelType) -> ORMModelType:
    """
    通过pydantic 对象从orm 对象进行更新
    :param orm_model: orm 对象
    :param pydantic_model: pydantic 模型
    :return: 返回orm对象
    """
    update_data = pydantic_model.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(orm_model, key, value)

    return orm_model
