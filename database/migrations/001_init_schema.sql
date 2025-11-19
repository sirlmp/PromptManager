-- ============================================
-- Supabase 数据库初始化脚本
-- 自动生成于: 2025-01-11
-- ============================================

-- ============================================
-- 启用必需的 PostgreSQL 扩展
-- ============================================

-- UUID 生成扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 向量存储扩展（用于相似对话检索）
-- CREATE EXTENSION IF NOT EXISTS vector;  -- 需要时取消注释

-- ============================================
-- 核心表结构（长期记忆系统）
-- ============================================

-- 表: sys_platform
-- 用途: 平台定义

CREATE TABLE sys_platform (
	platform_uuid UUID NOT NULL, 
	platform_name VARCHAR(50) NOT NULL, 
	description TEXT DEFAULT ''::text, 
	tags VARCHAR[] NOT NULL, 
	is_delete BOOLEAN DEFAULT false NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_active BOOLEAN DEFAULT true NOT NULL, 
	PRIMARY KEY (platform_uuid)
)

;


-- 表: sys_channel
-- 用途: 渠道定义

CREATE TABLE sys_channel (
	channel_uuid UUID NOT NULL, 
	channel_name VARCHAR(50) NOT NULL, 
	description TEXT DEFAULT ''::text, 
	tags VARCHAR[] NOT NULL, 
	is_deleted BOOLEAN DEFAULT false NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_active BOOLEAN DEFAULT true NOT NULL, 
	PRIMARY KEY (channel_uuid)
)

;


-- 表: customer_v2
-- 用途: 客户基础信息

CREATE TABLE customer_v2 (
	customer_uuid UUID NOT NULL, 
	customer_phone VARCHAR(50), 
	customer_email VARCHAR(50), 
	customer_channel_id VARCHAR(70) NOT NULL, 
	channel_uuid UUID, 
	is_blacklisted BOOLEAN DEFAULT false, 
	blacklist_reason TEXT, 
	tags UUID[], 
	is_deleted BOOLEAN DEFAULT false, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now(), 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(), 
	PRIMARY KEY (customer_uuid)
)

;


-- 表: customer_metadata
-- 用途: 客户元数据（用户画像）

CREATE TABLE customer_metadata (
	customer_metadata_uuid UUID DEFAULT uuid_generate_v4() NOT NULL, 
	customer_uuid UUID NOT NULL, 
	customer_name VARCHAR(255), 
	date_of_birth TIMESTAMP WITH TIME ZONE, 
	gender SMALLINT, 
	status SMALLINT, 
	language VARCHAR(50), 
	customer_metadata JSONB, 
	last_active_at TIMESTAMP WITH TIME ZONE DEFAULT now(), 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(), 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (customer_metadata_uuid)
)

;


-- 表: conversation_session_v3
-- 用途: 对话会话

CREATE TABLE conversation_session_v3 (
	conversation_session_uuid UUID DEFAULT uuid_generate_v4() NOT NULL, 
	customer_uuid UUID NOT NULL, 
	platform_uuid UUID NOT NULL, 
	channel_uuid UUID NOT NULL, 
	channel_from_id VARCHAR(64), 
	channel_to_id VARCHAR(64), 
	channel_session_id VARCHAR(64), 
	platform_from_id VARCHAR(64), 
	platform_to_id VARCHAR(64), 
	platform_session_id VARCHAR(64), 
	belonging_robot_uuid UUID, 
	total_messages INTEGER DEFAULT 0, 
	session_summary TEXT, 
	is_active BOOLEAN DEFAULT true, 
	is_deleted BOOLEAN DEFAULT false, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now(), 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now(), 
	PRIMARY KEY (conversation_session_uuid)
)

;


-- 表: conversation_message_v3
-- 用途: 对话消息

CREATE TABLE conversation_message_v3 (
	message_uuid UUID DEFAULT uuid_generate_v4() NOT NULL, 
	conversation_session_uuid UUID NOT NULL, 
	sender_type SMALLINT NOT NULL, 
	message_type SMALLINT NOT NULL, 
	conversation_message_content JSONB NOT NULL, 
	message_overview TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (message_uuid)
)

;


-- 表: stage_info_v2
-- 用途: 销售阶段和里程碑

CREATE TABLE stage_info_v2 (
	stage_info_uuid UUID DEFAULT uuid_generate_v4() NOT NULL, 
	sys_market_uuid UUID, 
	chat_robot_uuid UUID, 
	customer_uuid UUID NOT NULL, 
	conversation_session_uuid UUID NOT NULL, 
	message_uuid UUID NOT NULL, 
	sale_times SMALLINT DEFAULT 0, 
	stage SMALLINT DEFAULT 0, 
	stage_detail JSONB, 
	sub_stage SMALLINT, 
	key_milestones SMALLINT[], 
	is_deleted BOOLEAN DEFAULT false NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (stage_info_uuid)
)

;


-- 表: tag
-- 用途: 标签定义

CREATE TABLE tag (
	tag_uuid UUID DEFAULT uuid_generate_v4() NOT NULL, 
	code VARCHAR(50) NOT NULL, 
	description TEXT, 
	dimension_code UUID NOT NULL, 
	is_active BOOLEAN DEFAULT true NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (tag_uuid), 
	FOREIGN KEY(dimension_code) REFERENCES tag_dimension (dimension_code)
)

;


-- 表: entity_tag
-- 用途: 实体标签关联

CREATE TABLE entity_tag (
	entity_uuid UUID NOT NULL, 
	entity_type VARCHAR(50) NOT NULL, 
	tag_uuid UUID NOT NULL, 
	dimension_code UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (entity_uuid, entity_type, tag_uuid), 
	FOREIGN KEY(tag_uuid) REFERENCES tag (tag_uuid)
)

;


-- ============================================
-- 扩展表（高级功能）
-- ============================================

-- 表: conversation_memory_summary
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

-- 表: conversation_embeddings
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

-- 表: audit_log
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

-- ============================================
-- 性能优化索引
-- ============================================

-- 对话会话相关索引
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

-- ============================================
-- 触发器（自动更新时间戳）
-- ============================================

-- 创建触发器函数：自动更新 updated_at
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

-- ============================================
-- 迁移完成
-- ============================================

-- 验证表是否创建成功
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
