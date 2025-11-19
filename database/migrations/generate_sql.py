#!/usr/bin/env python3
"""
数据库迁移脚本生成器

自动从 SQLAlchemy 模型生成 Supabase 数据库迁移 SQL。
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import MetaData, create_engine
from sqlalchemy.schema import CreateTable, CreateIndex
from database.base import Base

# 导入所有模型以注册到 metadata
from database.models.conversation_session_v3 import ConversationSessionV3
from database.models.conversation_message_v3 import ConversationMessageV3
from database.models.customer_v2 import CustomerV2
from database.models.customer_metadata import CustomerMetadata
from database.models.stage_info_v2 import StageInfoV2
from database.models.entity_tag import EntityTag
from database.models.tag import Tag
from database.models.sys_channel import SysChannel
from database.models.sys_platform import SysPlatform


def generate_migration_sql(output_file: str = "database/migrations/001_init_schema.sql"):
    """
    生成数据库迁移 SQL

    Args:
        output_file: 输出文件路径
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        # SQL 文件头
        f.write("-- ============================================\n")
        f.write("-- Supabase 数据库初始化脚本\n")
        f.write("-- 自动生成于: 2025-01-11\n")
        f.write("-- ============================================\n\n")

        # 启用扩展
        f.write("-- ============================================\n")
        f.write("-- 启用必需的 PostgreSQL 扩展\n")
        f.write("-- ============================================\n\n")
        f.write("-- UUID 生成扩展\n")
        f.write('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";\n\n')
        f.write("-- 向量存储扩展（用于相似对话检索）\n")
        f.write("-- CREATE EXTENSION IF NOT EXISTS vector;  -- 需要时取消注释\n\n")

        # 生成核心表
        f.write("-- ============================================\n")
        f.write("-- 核心表结构（长期记忆系统）\n")
        f.write("-- ============================================\n\n")

        # 优先创建的核心表（按依赖顺序）
        core_tables = [
            "sys_platform",
            "sys_channel",
            "customer_v2",
            "customer_metadata",
            "conversation_session_v3",
            "conversation_message_v3",
            "stage_info_v2",
            "tag",
            "entity_tag",
        ]

        # 创建伪引擎用于 SQL 编译
        engine = create_engine("postgresql://", strategy='mock', executor=lambda sql, *_: None)

        # 生成核心表 SQL
        for table_name in core_tables:
            if table_name in Base.metadata.tables:
                table = Base.metadata.tables[table_name]

                f.write(f"-- 表: {table_name}\n")
                f.write(f"-- 用途: {_get_table_description(table_name)}\n")

                # 生成 CREATE TABLE 语句
                create_table_sql = str(CreateTable(table).compile(engine))
                f.write(create_table_sql)
                f.write(";\n\n")

                # 生成索引
                for index in table.indexes:
                    create_index_sql = str(CreateIndex(index).compile(engine))
                    f.write(create_index_sql)
                    f.write(";\n")

                f.write("\n")

        # 扩展表
        f.write("-- ============================================\n")
        f.write("-- 扩展表（高级功能）\n")
        f.write("-- ============================================\n\n")

        # 长期记忆摘要表
        f.write("""-- 表: conversation_memory_summary
-- 用途: 长期记忆摘要（偏好、关注点、目标）
CREATE TABLE IF NOT EXISTS conversation_memory_summary (
    memory_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_uuid UUID NOT NULL,
    conversation_session_uuid UUID NOT NULL,
    memory_type VARCHAR(50) NOT NULL,  -- 'preference', 'concern', 'goal'
    memory_content JSONB NOT NULL,
    confidence_score FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,  -- 记忆过期时间

    FOREIGN KEY (customer_uuid) REFERENCES customer_v2(customer_uuid),
    FOREIGN KEY (conversation_session_uuid) REFERENCES conversation_session_v3(conversation_session_uuid)
);

CREATE INDEX idx_memory_customer ON conversation_memory_summary(customer_uuid);
CREATE INDEX idx_memory_type ON conversation_memory_summary(memory_type);
CREATE INDEX idx_memory_expires ON conversation_memory_summary(expires_at) WHERE expires_at IS NOT NULL;

""")

        # 向量嵌入表（可选）
        f.write("""-- 表: conversation_embeddings
-- 用途: 向量嵌入（相似对话检索）
-- 注意: 需要先启用 pgvector 扩展
/*
CREATE TABLE IF NOT EXISTS conversation_embeddings (
    embedding_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_session_uuid UUID NOT NULL,
    message_uuid UUID,
    embedding vector(1536),  -- OpenAI text-embedding-ada-002
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    FOREIGN KEY (conversation_session_uuid) REFERENCES conversation_session_v3(conversation_session_uuid)
);

CREATE INDEX idx_embedding_vector ON conversation_embeddings
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
*/

""")

        # 审计日志表
        f.write("""-- 表: audit_log
-- 用途: 数据库操作审计
CREATE TABLE IF NOT EXISTS audit_log (
    audit_uuid UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(100) NOT NULL,
    operation VARCHAR(20) NOT NULL,  -- 'INSERT', 'UPDATE', 'DELETE'
    record_uuid UUID,
    old_data JSONB,
    new_data JSONB,
    user_uuid UUID,
    ip_address VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_audit_table ON audit_log(table_name);
CREATE INDEX idx_audit_created ON audit_log(created_at);

""")

        # 索引优化
        f.write("-- ============================================\n")
        f.write("-- 性能优化索引\n")
        f.write("-- ============================================\n\n")

        optimization_indexes = """-- 对话会话相关索引
CREATE INDEX IF NOT EXISTS idx_session_customer ON conversation_session_v3(customer_uuid, is_active, is_deleted);
CREATE INDEX IF NOT EXISTS idx_session_updated ON conversation_session_v3(updated_at DESC);

-- 消息相关索引
CREATE INDEX IF NOT EXISTS idx_message_session ON conversation_message_v3(conversation_session_uuid, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_message_created ON conversation_message_v3(created_at DESC);

-- 客户相关索引
CREATE INDEX IF NOT EXISTS idx_customer_channel ON customer_v2(customer_channel_id, is_deleted);
CREATE INDEX IF NOT EXISTS idx_customer_metadata ON customer_metadata(customer_uuid);

-- 阶段相关索引
CREATE INDEX IF NOT EXISTS idx_stage_customer ON stage_info_v2(customer_uuid, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_stage_session ON stage_info_v2(conversation_session_uuid);

"""
        f.write(optimization_indexes)

        # 触发器（自动更新 updated_at）
        f.write("-- ============================================\n")
        f.write("-- 触发器（自动更新时间戳）\n")
        f.write("-- ============================================\n\n")

        trigger_function = """-- 创建触发器函数：自动更新 updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 应用触发器到相关表
CREATE TRIGGER update_conversation_session_v3_updated_at
    BEFORE UPDATE ON conversation_session_v3
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_conversation_message_v3_updated_at
    BEFORE UPDATE ON conversation_message_v3
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_customer_v2_updated_at
    BEFORE UPDATE ON customer_v2
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_customer_metadata_updated_at
    BEFORE UPDATE ON customer_metadata
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

"""
        f.write(trigger_function)

        # 完成
        f.write("-- ============================================\n")
        f.write("-- 迁移完成\n")
        f.write("-- ============================================\n\n")
        f.write("-- 验证表是否创建成功\n")
        f.write("SELECT table_name FROM information_schema.tables\n")
        f.write("WHERE table_schema = 'public'\n")
        f.write("ORDER BY table_name;\n")

    print(f"✅ 迁移 SQL 已生成: {output_path}")
    print(f"📝 文件大小: {output_path.stat().st_size / 1024:.2f} KB")


def _get_table_description(table_name: str) -> str:
    """获取表的用途描述"""
    descriptions = {
        "sys_platform": "平台定义",
        "sys_channel": "渠道定义",
        "customer_v2": "客户基础信息",
        "customer_metadata": "客户元数据（用户画像）",
        "conversation_session_v3": "对话会话",
        "conversation_message_v3": "对话消息",
        "stage_info_v2": "销售阶段和里程碑",
        "tag": "标签定义",
        "entity_tag": "实体标签关联",
    }
    return descriptions.get(table_name, "未知")


if __name__ == "__main__":
    generate_migration_sql()
