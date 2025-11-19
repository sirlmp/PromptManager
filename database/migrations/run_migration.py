#!/usr/bin/env python3
"""
执行数据库迁移脚本

使用 asyncpg 连接 Supabase 并执行迁移 SQL。
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncpg
from config.settings import settings


async def run_migration(sql_file: str = "database/migrations/001_init_schema.sql"):
    """
    执行数据库迁移

    Args:
        sql_file: SQL 文件路径
    """
    sql_path = Path(sql_file)

    if not sql_path.exists():
        print(f"❌ SQL 文件不存在: {sql_path}")
        return False

    print(f"📖 读取 SQL 文件: {sql_path}")
    sql_content = sql_path.read_text(encoding="utf-8")

    # 解析连接参数
    conn_params = {
        "host": settings.POSTGRESQL_HOST,
        "port": int(settings.POSTGRESQL_PORT),
        "database": settings.POSTGRESQL_DATABASE,
        "user": settings.POSTGRESQL_USER,
        "password": settings.POSTGRESQL_PASSWORD,
    }

    print(f"\n🔗 连接 Supabase 数据库...")
    print(f"   Host: {conn_params['host']}")
    print(f"   Database: {conn_params['database']}")
    print(f"   User: {conn_params['user']}")

    try:
        # 建立连接
        conn = await asyncpg.connect(**conn_params)
        print("✅ 连接成功！\n")

        # 执行迁移
        print("🚀 开始执行迁移...")
        print("-" * 60)

        # 分割 SQL 语句（按分号分隔，跳过注释）
        statements = []
        current_statement = []

        for line in sql_content.split("\n"):
            line = line.strip()

            # 跳过空行和注释
            if not line or line.startswith("--"):
                continue

            current_statement.append(line)

            # 如果行以分号结尾，表示语句结束
            if line.endswith(";"):
                statement = " ".join(current_statement)
                if statement.strip():
                    statements.append(statement)
                current_statement = []

        # 执行每条语句
        success_count = 0
        error_count = 0

        for i, statement in enumerate(statements, 1):
            try:
                # 显示前50个字符
                preview = statement[:50].replace("\n", " ")
                if len(statement) > 50:
                    preview += "..."

                await conn.execute(statement)
                print(f"✅ [{i}/{len(statements)}] {preview}")
                success_count += 1

            except asyncpg.exceptions.DuplicateTableError as e:
                print(f"⚠️  [{i}/{len(statements)}] 表已存在，跳过: {e}")
            except asyncpg.exceptions.DuplicateObjectError as e:
                print(f"⚠️  [{i}/{len(statements)}] 对象已存在，跳过: {e}")
            except Exception as e:
                print(f"❌ [{i}/{len(statements)}] 执行失败: {e}")
                print(f"   SQL: {statement[:100]}...")
                error_count += 1

        print("-" * 60)
        print(f"\n📊 迁移完成统计:")
        print(f"   总语句数: {len(statements)}")
        print(f"   成功: {success_count}")
        print(f"   失败: {error_count}")

        # 验证表创建
        print(f"\n🔍 验证表结构...")
        tables = await conn.fetch("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """)

        print(f"\n📋 已创建的表 ({len(tables)} 个):")
        for table in tables:
            print(f"   - {table['table_name']}")

        # 关闭连接
        await conn.close()
        print(f"\n✅ 迁移成功完成！")

        return True

    except asyncpg.exceptions.InvalidPasswordError:
        print("❌ 数据库认证失败：密码错误")
        return False
    except asyncpg.exceptions.InvalidCatalogNameError:
        print(f"❌ 数据库不存在：{conn_params['database']}")
        return False
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Supabase 数据库迁移工具")
    print("=" * 60)
    print()

    success = asyncio.run(run_migration())

    if success:
        print("\n🎉 所有操作完成！")
        sys.exit(0)
    else:
        print("\n⚠️  迁移过程中遇到错误，请检查日志。")
        sys.exit(1)
