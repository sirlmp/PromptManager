"""
Repository 层：数据访问对象

提供对数据库的抽象访问接口，隔离业务逻辑与数据库操作。
"""

from typing import Optional, List, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime
from sqlalchemy import select, update, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.conversation_session_v3 import ConversationSessionV3
from database.models.conversation_message_v3 import ConversationMessageV3
from database.models.customer_v2 import CustomerV2
from database.models.customer_metadata import CustomerMetadata
from database.models.stage_info_v2 import StageInfoV2


class ConversationRepository:
    """对话会话和消息的数据访问对象"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_session(
        self,
        customer_uuid: UUID,
        role: str,
        channel_id: Optional[str] = None,
        platform_id: Optional[str] = None
    ) -> ConversationSessionV3:
        """
        创建新的对话会话

        Args:
            customer_uuid: 客户 UUID
            role: 角色 ID (role0/role1)
            channel_id: 渠道 ID
            platform_id: 平台 ID

        Returns:
            创建的会话对象
        """
        session = ConversationSessionV3(
            conversation_session_uuid=uuid4(),
            customer_uuid=customer_uuid,
            channel_session_id=channel_id or "",
            platform_session_id=platform_id or "",
            total_messages=0,
            session_summary=f"角色 {role} 的新会话",
            is_active=True,
            is_deleted=False,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)

        return session

    async def get_session_by_uuid(
        self,
        session_uuid: UUID
    ) -> Optional[ConversationSessionV3]:
        """
        根据 UUID 获取会话

        Args:
            session_uuid: 会话 UUID

        Returns:
            会话对象，不存在则返回 None
        """
        result = await self.db.execute(
            select(ConversationSessionV3).where(
                and_(
                    ConversationSessionV3.conversation_session_uuid == session_uuid,
                    ConversationSessionV3.is_deleted == False
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_customer_sessions(
        self,
        customer_uuid: UUID,
        limit: int = 10,
        only_active: bool = True
    ) -> List[ConversationSessionV3]:
        """
        列出客户的会话列表

        Args:
            customer_uuid: 客户 UUID
            limit: 返回数量限制
            only_active: 是否只返回活跃会话

        Returns:
            会话列表
        """
        query = select(ConversationSessionV3).where(
            and_(
                ConversationSessionV3.customer_uuid == customer_uuid,
                ConversationSessionV3.is_deleted == False
            )
        )

        if only_active:
            query = query.where(ConversationSessionV3.is_active == True)

        query = query.order_by(
            desc(ConversationSessionV3.updated_at)
        ).limit(limit)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def add_message(
        self,
        session_uuid: UUID,
        sender_type: int,  # 0=用户, 1=系统
        content: Dict[str, Any],
        message_type: int = 1,  # 1=文本
        overview: Optional[str] = None
    ) -> UUID:
        """
        添加消息到会话

        Args:
            session_uuid: 会话 UUID
            sender_type: 发送方类型（0=用户, 1=系统）
            content: 消息内容（JSON）
            message_type: 消息类型
            overview: 消息摘要

        Returns:
            消息 UUID
        """
        message = ConversationMessageV3(
            message_uuid=uuid4(),
            conversation_session_uuid=session_uuid,
            sender_type=sender_type,
            message_type=message_type,
            conversation_message_content=content,
            message_overview=overview or content.get("content", "")[:200],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        self.db.add(message)

        # 更新会话的消息计数和更新时间
        await self.db.execute(
            update(ConversationSessionV3)
            .where(ConversationSessionV3.conversation_session_uuid == session_uuid)
            .values(
                total_messages=ConversationSessionV3.total_messages + 1,
                updated_at=datetime.now()
            )
        )

        await self.db.commit()
        return message.message_uuid

    async def get_session_messages(
        self,
        session_uuid: UUID,
        limit: int = 50,
        offset: int = 0
    ) -> List[ConversationMessageV3]:
        """
        获取会话的消息列表

        Args:
            session_uuid: 会话 UUID
            limit: 返回数量限制
            offset: 偏移量

        Returns:
            消息列表（按时间升序）
        """
        result = await self.db.execute(
            select(ConversationMessageV3)
            .where(ConversationMessageV3.conversation_session_uuid == session_uuid)
            .order_by(ConversationMessageV3.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def update_session_metadata(
        self,
        session_uuid: UUID,
        summary: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> None:
        """
        更新会话元数据

        Args:
            session_uuid: 会话 UUID
            summary: 会话摘要
            is_active: 是否活跃
        """
        values = {"updated_at": datetime.now()}

        if summary is not None:
            values["session_summary"] = summary
        if is_active is not None:
            values["is_active"] = is_active

        await self.db.execute(
            update(ConversationSessionV3)
            .where(ConversationSessionV3.conversation_session_uuid == session_uuid)
            .values(**values)
        )
        await self.db.commit()


class CustomerRepository:
    """客户和用户画像的数据访问对象"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_customer(
        self,
        channel_customer_id: str,
        channel_uuid: Optional[UUID] = None
    ) -> CustomerV2:
        """
        获取或创建客户

        Args:
            channel_customer_id: 渠道客户 ID
            channel_uuid: 渠道 UUID

        Returns:
            客户对象
        """
        # 查询是否存在
        result = await self.db.execute(
            select(CustomerV2).where(
                and_(
                    CustomerV2.customer_channel_id == channel_customer_id,
                    CustomerV2.is_deleted == False
                )
            )
        )
        customer = result.scalar_one_or_none()

        if customer:
            return customer

        # 创建新客户
        customer = CustomerV2(
            customer_uuid=uuid4(),
            customer_channel_id=channel_customer_id,
            channel_uuid=channel_uuid,
            is_blacklisted=False,
            is_deleted=False,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        self.db.add(customer)
        await self.db.commit()
        await self.db.refresh(customer)

        return customer

    async def get_customer_metadata(
        self,
        customer_uuid: UUID
    ) -> Optional[Dict[str, Any]]:
        """
        获取客户元数据（用户画像）

        Args:
            customer_uuid: 客户 UUID

        Returns:
            元数据字典，不存在则返回 None
        """
        result = await self.db.execute(
            select(CustomerMetadata).where(
                CustomerMetadata.customer_uuid == customer_uuid
            )
        )
        metadata = result.scalar_one_or_none()

        if metadata:
            return {
                "name": metadata.customer_name,
                "date_of_birth": metadata.date_of_birth.isoformat() if metadata.date_of_birth else None,
                "gender": metadata.gender,
                "status": metadata.status,
                "language": metadata.language,
                "last_active_at": metadata.last_active_at.isoformat() if metadata.last_active_at else None,
                "custom_metadata": metadata.customer_metadata or {}
            }

        return None

    async def update_customer_metadata(
        self,
        customer_uuid: UUID,
        metadata: Dict[str, Any]
    ) -> None:
        """
        更新客户元数据

        Args:
            customer_uuid: 客户 UUID
            metadata: 元数据字典
        """
        # 查询是否存在
        result = await self.db.execute(
            select(CustomerMetadata).where(
                CustomerMetadata.customer_uuid == customer_uuid
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            # 更新
            update_values = {
                "updated_at": datetime.now(),
                "last_active_at": datetime.now()
            }

            if "name" in metadata:
                update_values["customer_name"] = metadata["name"]
            if "language" in metadata:
                update_values["language"] = metadata["language"]
            if "custom_metadata" in metadata:
                update_values["customer_metadata"] = metadata["custom_metadata"]

            await self.db.execute(
                update(CustomerMetadata)
                .where(CustomerMetadata.customer_uuid == customer_uuid)
                .values(**update_values)
            )
        else:
            # 创建
            new_metadata = CustomerMetadata(
                customer_metadata_uuid=uuid4(),
                customer_uuid=customer_uuid,
                customer_name=metadata.get("name"),
                language=metadata.get("language"),
                customer_metadata=metadata.get("custom_metadata", {}),
                last_active_at=datetime.now(),
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            self.db.add(new_metadata)

        await self.db.commit()


class StageRepository:
    """阶段和里程碑的数据访问对象"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def save_stage_info(
        self,
        customer_uuid: UUID,
        session_uuid: UUID,
        message_uuid: Optional[UUID],
        stage_data: Dict[str, Any]
    ) -> UUID:
        """
        保存阶段信息

        Args:
            customer_uuid: 客户 UUID
            session_uuid: 会话 UUID
            message_uuid: 消息 UUID
            stage_data: 阶段数据（包含 stage, sub_stage, key_milestones 等）

        Returns:
            阶段信息 UUID
        """
        stage_info = StageInfoV2(
            stage_info_uuid=uuid4(),
            customer_uuid=customer_uuid,
            conversation_session_uuid=session_uuid,
            message_uuid=message_uuid,
            stage=stage_data.get("stage", 0),
            sub_stage=stage_data.get("sub_stage"),
            stage_detail=stage_data.get("stage_detail", {}),
            key_milestones=stage_data.get("key_milestones", []),
            is_deleted=False,
            created_at=datetime.now()
        )

        self.db.add(stage_info)
        await self.db.commit()
        await self.db.refresh(stage_info)

        return stage_info.stage_info_uuid

    async def get_latest_stage(
        self,
        customer_uuid: UUID
    ) -> Optional[StageInfoV2]:
        """
        获取客户的最新阶段信息

        Args:
            customer_uuid: 客户 UUID

        Returns:
            最新的阶段信息，不存在则返回 None
        """
        result = await self.db.execute(
            select(StageInfoV2)
            .where(
                and_(
                    StageInfoV2.customer_uuid == customer_uuid,
                    StageInfoV2.is_deleted == False
                )
            )
            .order_by(desc(StageInfoV2.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_stage_history(
        self,
        customer_uuid: UUID,
        limit: int = 10
    ) -> List[StageInfoV2]:
        """
        获取客户的阶段历史

        Args:
            customer_uuid: 客户 UUID
            limit: 返回数量限制

        Returns:
            阶段历史列表（按时间倒序）
        """
        result = await self.db.execute(
            select(StageInfoV2)
            .where(
                and_(
                    StageInfoV2.customer_uuid == customer_uuid,
                    StageInfoV2.is_deleted == False
                )
            )
            .order_by(desc(StageInfoV2.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_milestone_history(
        self,
        customer_uuid: UUID,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        获取客户的里程碑历史（扁平化）

        Args:
            customer_uuid: 客户 UUID
            limit: 返回数量限制

        Returns:
            里程碑历史列表
        """
        stages = await self.get_stage_history(customer_uuid, limit)

        milestones = []
        for stage in stages:
            if stage.key_milestones:
                for milestone in stage.key_milestones:
                    milestones.append({
                        "milestone_id": milestone,
                        "stage": stage.stage,
                        "sub_stage": stage.sub_stage,
                        "achieved_at": stage.created_at.isoformat(),
                        "session_uuid": str(stage.conversation_session_uuid)
                    })

        return milestones
