"""
数据库初始化脚本

创建必要的表和索引，用于长期记忆存储。
"""

import asyncio
import sys
from sqlalchemy import text
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

from database import get_database_instance
from database.base import Base


async def init_database():
    """初始化数据库表"""

    print("\n" + "="*60)
    print("  数据库初始化")
    print("="*60 + "\n")

    try:
        # 获取数据库实例
        print("[1/4] 连接数据库...")
        db_instance = await get_database_instance()
        print("✅ 数据库连接成功")

        # 创建所有表
        print("\n[2/4] 创建表结构...")
        async with db_instance.engine.begin() as conn:
            # 删除已有表（开发环境）
            # await conn.run_sync(Base.metadata.drop_all)
            # print("   已删除旧表")

            # 创建新表
            await conn.run_sync(Base.metadata.create_all)
            print("✅ 表结构创建成功")

        # 创建索引
        print("\n[3/4] 创建索引...")
        async with db_instance.engine.connect() as conn:
            # 会话表索引
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_conversation_session_customer
                ON conversation_session_v3(customer_uuid)
                WHERE is_deleted = false AND is_active = true;
            """))

            # 消息表索引
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_conversation_message_session
                ON conversation_message_v3(conversation_session_uuid, created_at);
            """))

            # 客户元数据索引
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_customer_metadata_customer
                ON customer_metadata(customer_uuid);
            """))

            # 阶段信息索引
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_stage_info_customer
                ON stage_info_v2(customer_uuid, created_at DESC)
                WHERE is_deleted = false;
            """))

            await conn.commit()
            print("✅ 索引创建成功")

        # 验证表结构
        print("\n[4/4] 验证表结构...")
        async with db_instance.engine.connect() as conn:
            result = await conn.execute(text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_name IN (
                    'conversation_session_v3',
                    'conversation_message_v3',
                    'customer_v2',
                    'customer_metadata',
                    'stage_info_v2'
                )
                ORDER BY table_name;
            """))

            tables = [row[0] for row in result]
            print(f"✅ 核心表已创建: {len(tables)} 个")
            for table in tables:
                print(f"   - {table}")

        print("\n" + "="*60)
        print("✅ 数据库初始化完成！")
        print("="*60 + "\n")

    except Exception as e:
        print(f"\n❌ 数据库初始化失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


async def check_database_status():
    """检查数据库状态"""

    print("\n" + "="*60)
    print("  数据库状态检查")
    print("="*60 + "\n")

    try:
        db_instance = await get_database_instance()

        async with db_instance.engine.connect() as conn:
            # 检查表数量
            result = await conn.execute(text("""
                SELECT COUNT(*)
                FROM information_schema.tables
                WHERE table_schema = 'public';
            """))
            table_count = result.scalar()
            print(f"📊 表总数: {table_count}")

            # 检查核心表的数据量
            core_tables = [
                'conversation_session_v3',
                'conversation_message_v3',
                'customer_v2',
                'customer_metadata',
                'stage_info_v2'
            ]

            print("\n📈 核心表数据量:")
            for table in core_tables:
                try:
                    result = await conn.execute(text(f"SELECT COUNT(*) FROM {table};"))
                    count = result.scalar()
                    print(f"   - {table}: {count} 条记录")
                except Exception as e:
                    print(f"   - {table}: ⚠️ 表不存在或无法访问")

            # 检查索引
            result = await conn.execute(text("""
                SELECT indexname
                FROM pg_indexes
                WHERE schemaname = 'public'
                AND indexname LIKE 'idx_%'
                ORDER BY indexname;
            """))
            indexes = [row[0] for row in result]
            print(f"\n🔍 自定义索引数量: {len(indexes)}")

        print("\n" + "="*60)
        print("✅ 状态检查完成！")
        print("="*60 + "\n")

    except Exception as e:
        print(f"\n❌ 状态检查失败: {e}")
        import traceback
        traceback.print_exc()


def main():
    """主函数"""

    import argparse

    parser = argparse.ArgumentParser(description="数据库管理工具")
    parser.add_argument(
        "action",
        choices=["init", "status"],
        help="操作：init=初始化表结构, status=检查状态"
    )

    args = parser.parse_args()

    if args.action == "init":
        asyncio.run(init_database())
    elif args.action == "status":
        asyncio.run(check_database_status())


if __name__ == "__main__":
    main()
