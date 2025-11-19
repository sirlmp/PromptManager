"""
项目配置管理

从环境变量加载配置，支持 Supabase PostgreSQL URL 解析。
"""

import os
import re
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


class Settings(BaseSettings):
    """项目配置"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # ============================================
    # LLM 配置
    # ============================================
    BAILIAN_API_KEY: str
    BAILIAN_API_URL: str = "https://bailian.dev/v1"
    BAILIAN_MODEL_ID: str = "gemini-2.5-flash-nothinking"

    # ============================================
    # 日志配置
    # ============================================
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "temp/logs"

    # ============================================
    # 性能配置
    # ============================================
    LLM_TIMEOUT: int = 60
    LLM_MAX_RETRIES: int = 3
    CACHE_ENABLED: bool = True

    # ============================================
    # 涌现机制配置
    # ============================================
    EMERGENCE_MODE: str = "shadow"
    EMERGENCE_THRESHOLD: float = 0.7

    # ============================================
    # 开发配置
    # ============================================
    DEBUG: bool = False
    PROMPT_HOT_RELOAD: bool = True

    # ============================================
    # 数据库配置（从 SUPABASE URL 解析）
    # ============================================
    SUPABASE: Optional[str] = None

    # PostgreSQL 连接参数（自动解析）
    POSTGRESQL_USER: str = "postgres"
    POSTGRESQL_PASSWORD: str = ""
    POSTGRESQL_HOST: str = "localhost"
    POSTGRESQL_PORT: str = "5432"
    POSTGRESQL_DATABASE: str = "postgres"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 如果提供了 SUPABASE URL，解析为 PostgreSQL 连接参数
        if self.SUPABASE:
            self._parse_supabase_url(self.SUPABASE)

    def _parse_supabase_url(self, url: str) -> None:
        """
        解析 Supabase PostgreSQL URL

        格式: postgresql://username:password@host:port/database
        示例: postgresql://postgres:password@db.xxx.supabase.co:5432/postgres

        Args:
            url: Supabase 连接 URL
        """
        pattern = r"postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)"
        match = re.match(pattern, url)

        if match:
            self.POSTGRESQL_USER = match.group(1)
            self.POSTGRESQL_PASSWORD = match.group(2)
            self.POSTGRESQL_HOST = match.group(3)
            self.POSTGRESQL_PORT = match.group(4)
            self.POSTGRESQL_DATABASE = match.group(5)
        else:
            raise ValueError(
                f"无法解析 SUPABASE URL: {url}\n"
                f"期望格式: postgresql://username:password@host:port/database"
            )

    def get_database_url(self, async_driver: bool = True) -> str:
        """
        获取数据库连接 URL

        Args:
            async_driver: 是否使用异步驱动（asyncpg）

        Returns:
            数据库连接 URL
        """
        driver = "postgresql+asyncpg" if async_driver else "postgresql"
        return (
            f"{driver}://{self.POSTGRESQL_USER}:{self.POSTGRESQL_PASSWORD}"
            f"@{self.POSTGRESQL_HOST}:{self.POSTGRESQL_PORT}/{self.POSTGRESQL_DATABASE}"
        )

    def model_dump_safe(self) -> dict:
        """
        安全导出配置（隐藏敏感信息）

        Returns:
            配置字典
        """
        data = self.model_dump()

        # 隐藏敏感字段
        sensitive_fields = [
            "BAILIAN_API_KEY",
            "POSTGRESQL_PASSWORD",
            "SUPABASE"
        ]

        for field in sensitive_fields:
            if field in data and data[field]:
                data[field] = "***HIDDEN***"

        return data


# 全局配置实例
settings = Settings()


if __name__ == "__main__":
    """测试配置加载"""
    print("=" * 60)
    print("配置加载测试")
    print("=" * 60)

    print("\n【LLM 配置】")
    print(f"  API URL: {settings.BAILIAN_API_URL}")
    print(f"  Model ID: {settings.BAILIAN_MODEL_ID}")
    print(f"  API Key: {'已配置' if settings.BAILIAN_API_KEY else '未配置'}")

    print("\n【数据库配置】")
    print(f"  Host: {settings.POSTGRESQL_HOST}")
    print(f"  Port: {settings.POSTGRESQL_PORT}")
    print(f"  Database: {settings.POSTGRESQL_DATABASE}")
    print(f"  User: {settings.POSTGRESQL_USER}")
    print(f"  Password: {'已配置' if settings.POSTGRESQL_PASSWORD else '未配置'}")

    print("\n【数据库连接 URL】")
    print(f"  Async: {settings.get_database_url(async_driver=True)}")

    print("\n【日志配置】")
    print(f"  Level: {settings.LOG_LEVEL}")
    print(f"  Dir: {settings.LOG_DIR}")

    print("\n【完整配置（安全模式）】")
    import json
    print(json.dumps(settings.model_dump_safe(), indent=2, ensure_ascii=False))

    print("\n" + "=" * 60)
