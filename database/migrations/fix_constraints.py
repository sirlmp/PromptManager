#!/usr/bin/env python3
"""
数据库表结构修复脚本

修复 conversation_session_v3 表的字段约束问题。
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncpg
from config.settings import settings


async def fix_table_constraints():
    """修复表结构约束"""
    print("=" * 60)
    print("数据库表结构修复")
    print("=" * 60)

    # 连接参数
    conn_params = {
        "host": settings.POSTGRESQL_HOST,
        "port": int(settings.POSTGRESQL_PORT),
        "database": settings.POSTGRESQL_DATABASE,
        "user": settings.POSTGRESQL_USER,
        "password": settings.POSTGRESQL_PASSWORD,
    }

    print(f"\n🔗 连接数据库: {conn_params['host']}")

    try:
        conn = await asyncpg.connect(**conn_params)
        print("✅ 连接成功\n")

        # 修复 conversation_session_v3 表
        print("📝 修复 conversation_session_v3 表...")

        fixes = [
            # 将 platform_uuid 改为可空
            "ALTER TABLE conversation_session_v3 ALTER COLUMN platform_uuid DROP NOT NULL",

            # 将 channel_uuid 改为可空
            "ALTER TABLE conversation_session_v3 ALTER COLUMN channel_uuid DROP NOT NULL",
        ]

        for i, sql in enumerate(fixes, 1):
            try:
                await conn.execute(sql)
                print(f"✅ [{i}/{len(fixes)}] {sql[:60]}...")
            except asyncpg.exceptions.PostgresError as e:
                print(f"⚠️  [{i}/{len(fixes)}] 已执行或跳过: {e}")

        # 验证修改
        print("\n🔍 验证表结构...")
        columns = await conn.fetch("""
            SELECT column_name, is_nullable, data_type
            FROM information_schema.columns
            WHERE table_name = 'conversation_session_v3'
            AND column_name IN ('platform_uuid', 'channel_uuid')
        """)

        print("\n📋 字段约束:")
        for col in columns:
            nullable = "✅ 可空" if col['is_nullable'] == 'YES' else "❌ 非空"
            print(f"   - {col['column_name']} ({col['data_type']}): {nullable}")

        await conn.close()
        print("\n✅ 修复完成！")

        return True

    except Exception as e:
        print(f"\n❌ 修复失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(fix_table_constraints())
    sys.exit(0 if success else 1)
