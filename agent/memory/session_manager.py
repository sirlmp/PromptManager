"""
会话管理器和记忆存储

提供会话生命周期管理和长期记忆存储接口。
"""

from typing import Optional, List, Dict, Any
from uuid import UUID
from dataclasses import dataclass
from datetime import datetime

from database import DatabaseContextManager
from agent.memory.repositories import (
    ConversationRepository,
    CustomerRepository,
    StageRepository
)


@dataclass
class SessionContext:
    """会话上下文"""

    session_uuid: UUID
    customer_uuid: UUID
    role: str
    messages: List[Dict[str, Any]]
    created_at: datetime
    is_active: bool


class SessionManager:
    """
    会话管理器

    负责会话的创建、恢复、消息保存、会话关闭等操作。
    """

    async def create_session(
        self,
        customer_uuid: UUID,
        role: str,
        channel_id: Optional[str] = None
    ) -> SessionContext:
        """
        创建新会话

        Args:
            customer_uuid: 客户 UUID
            role: 角色 ID (role0/role1)
            channel_id: 渠道 ID

        Returns:
            会话上下文
        """
        async with DatabaseContextManager() as db:
            conv_repo = ConversationRepository(db)

            # 创建会话
            session = await conv_repo.create_session(
                customer_uuid=customer_uuid,
                role=role,
                channel_id=channel_id
            )

            return SessionContext(
                session_uuid=session.conversation_session_uuid,
                customer_uuid=customer_uuid,
                role=role,
                messages=[],
                created_at=session.created_at,
                is_active=True
            )

    async def load_session(
        self,
        session_uuid: UUID,
        message_limit: int = 50
    ) -> SessionContext:
        """
        加载已有会话

        Args:
            session_uuid: 会话 UUID
            message_limit: 加载的最大消息数

        Returns:
            会话上下文

        Raises:
            ValueError: 会话不存在
        """
        async with DatabaseContextManager() as db:
            conv_repo = ConversationRepository(db)

            # 获取会话
            session = await conv_repo.get_session_by_uuid(session_uuid)
            if not session:
                raise ValueError(f"会话不存在: {session_uuid}")

            # 获取消息历史
            messages_orm = await conv_repo.get_session_messages(
                session_uuid=session_uuid,
                limit=message_limit
            )

            # 转换为字典格式
            messages = [
                {
                    "role": "user" if msg.sender_type == 0 else "assistant",
                    "content": msg.conversation_message_content.get("content", ""),
                    "user_local_timestamp": msg.created_at.isoformat(),
                    "message_uuid": str(msg.message_uuid)
                }
                for msg in messages_orm
            ]

            return SessionContext(
                session_uuid=session.conversation_session_uuid,
                customer_uuid=session.customer_uuid,
                role="role0",  # TODO: 从会话元数据中获取
                messages=messages,
                created_at=session.created_at,
                is_active=session.is_active
            )

    async def save_message(
        self,
        session_uuid: UUID,
        message: Dict[str, Any],
        sender_type: int,  # 0=用户, 1=系统
        max_retries: int = 3
    ) -> UUID:
        """
        保存消息到会话（带重试机制）

        Args:
            session_uuid: 会话 UUID
            message: 消息字典（包含 role, content 等）
            sender_type: 发送方类型（0=用户, 1=系统）
            max_retries: 最大重试次数

        Returns:
            消息 UUID
            
        Raises:
            Exception: 重试耗尽后仍失败
        """
        import asyncio
        from sqlalchemy.exc import OperationalError, DBAPIError
        
        last_error = None
        for attempt in range(max_retries):
            try:
                async with DatabaseContextManager() as db:
                    conv_repo = ConversationRepository(db)

                    message_uuid = await conv_repo.add_message(
                        session_uuid=session_uuid,
                        sender_type=sender_type,
                        content=message,
                        message_type=1,  # 1=文本
                        overview=message.get("content", "")[:200]
                    )

                    return message_uuid
                    
            except (OperationalError, DBAPIError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # 指数退避
                    logging.warning(
                        f"数据库操作失败 (尝试 {attempt + 1}/{max_retries})，"
                        f"{wait_time}秒后重试: {e}"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    logging.error(f"数据库操作失败，已达最大重试次数: {e}")
                    raise
            except Exception as e:
                # 非连接错误，直接抛出
                logging.error(f"保存消息时发生错误: {e}")
                raise
        
        # 理论上不会到这里，但为了类型安全
        raise last_error if last_error else Exception("未知错误")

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
        async with DatabaseContextManager() as db:
            conv_repo = ConversationRepository(db)

            await conv_repo.update_session_metadata(
                session_uuid=session_uuid,
                summary=summary,
                is_active=is_active
            )

    async def close_session(
        self,
        session_uuid: UUID,
        summary: Optional[str] = None
    ) -> None:
        """
        关闭会话

        Args:
            session_uuid: 会话 UUID
            summary: 会话摘要
        """
        await self.update_session_metadata(
            session_uuid=session_uuid,
            summary=summary or "会话已结束",
            is_active=False
        )


class MemoryStore:
    """
    记忆存储

    提供用户画像、里程碑历史、长期记忆检索等功能。
    """

    async def save_user_profile(
        self,
        customer_uuid: UUID,
        profile: Dict[str, Any]
    ) -> None:
        """
        保存或更新用户画像

        Args:
            customer_uuid: 客户 UUID
            profile: 用户画像数据
        """
        async with DatabaseContextManager() as db:
            customer_repo = CustomerRepository(db)

            await customer_repo.update_customer_metadata(
                customer_uuid=customer_uuid,
                metadata=profile
            )

    async def load_user_profile(
        self,
        customer_uuid: UUID
    ) -> Dict[str, Any]:
        """
        加载用户画像

        Args:
            customer_uuid: 客户 UUID

        Returns:
            用户画像数据，不存在则返回空字典
        """
        async with DatabaseContextManager() as db:
            customer_repo = CustomerRepository(db)

            profile = await customer_repo.get_customer_metadata(customer_uuid)
            return profile or {}

    async def save_milestone(
        self,
        customer_uuid: UUID,
        session_uuid: UUID,
        milestone_data: Dict[str, Any],
        message_uuid: Optional[UUID] = None
    ) -> UUID:
        """
        保存里程碑

        Args:
            customer_uuid: 客户 UUID
            session_uuid: 会话 UUID
            milestone_data: 里程碑数据（包含 stage, sub_stage 等）
            message_uuid: 关联的消息 UUID

        Returns:
            阶段信息 UUID
        """
        async with DatabaseContextManager() as db:
            stage_repo = StageRepository(db)

            # 从 context_snapshot 提取阶段信息
            stage_info = {
                "stage": self._map_stage_to_int(
                    milestone_data.get("process_gps", {}).get("stage_id", "DIAG")
                ),
                "sub_stage": self._map_substage_to_int(
                    milestone_data.get("process_gps", {}).get("phase_id", "INITIAL_CONTACT")
                ),
                "stage_detail": milestone_data,
                "key_milestones": []  # TODO: 从 milestone_context 提取
            }

            stage_uuid = await stage_repo.save_stage_info(
                customer_uuid=customer_uuid,
                session_uuid=session_uuid,
                message_uuid=message_uuid,
                stage_data=stage_info
            )

            return stage_uuid

    async def get_milestone_history(
        self,
        customer_uuid: UUID,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取里程碑历史

        Args:
            customer_uuid: 客户 UUID
            limit: 返回数量限制

        Returns:
            里程碑历史列表
        """
        async with DatabaseContextManager() as db:
            stage_repo = StageRepository(db)

            return await stage_repo.get_milestone_history(
                customer_uuid=customer_uuid,
                limit=limit
            )

    async def get_latest_stage(
        self,
        customer_uuid: UUID
    ) -> Optional[Dict[str, Any]]:
        """
        获取最新阶段

        Args:
            customer_uuid: 客户 UUID

        Returns:
            最新阶段数据，不存在则返回 None
        """
        async with DatabaseContextManager() as db:
            stage_repo = StageRepository(db)

            stage = await stage_repo.get_latest_stage(customer_uuid)

            if stage:
                return {
                    "stage": stage.stage,
                    "sub_stage": stage.sub_stage,
                    "stage_detail": stage.stage_detail,
                    "key_milestones": stage.key_milestones,
                    "created_at": stage.created_at.isoformat()
                }

            return None

    async def search_similar_conversations(
        self,
        customer_uuid: UUID,
        query: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        搜索相似对话（基于规则，未来可升级为向量检索）

        Args:
            customer_uuid: 客户 UUID
            query: 查询文本
            limit: 返回数量限制

        Returns:
            相似对话列表
        """
        # TODO: 实现基于向量的相似度检索
        # 目前返回空列表，未来集成 pgvector
        return []

    async def get_user_preferences(
        self,
        customer_uuid: UUID
    ) -> Dict[str, Any]:
        """
        获取用户偏好

        Args:
            customer_uuid: 客户 UUID

        Returns:
            用户偏好数据
        """
        # 从用户画像中提取偏好信息
        profile = await self.load_user_profile(customer_uuid)

        return {
            "language": profile.get("language", "zh"),
            "communication_style": profile.get("custom_metadata", {}).get("communication_style"),
            "preferred_contact_time": profile.get("custom_metadata", {}).get("preferred_contact_time"),
            "interests": profile.get("custom_metadata", {}).get("interests", [])
        }

    # 辅助方法：阶段映射
    def _map_stage_to_int(self, stage_id: str) -> int:
        """将阶段 ID 映射为整数"""
        mapping = {
            "DIAG": 0,
            "CONSULTATION": 1,
            "EXPLORATION": 2,
            "ORDER_CONSOLIDATION": 3,
            "COMPLETION": 4
        }
        return mapping.get(stage_id, 0)

    def _map_substage_to_int(self, phase_id: str) -> int:
        """将子阶段 ID 映射为整数"""
        # TODO: 完整的子阶段映射
        mapping = {
            "INITIAL_CONTACT": 0,
            "LEAD_CAPTURE": 1,
            "DIAGNOSIS": 2,
            "PLAN_PRESENTATION": 3,
            "ORDER_NURTURING": 4
        }
        return mapping.get(phase_id, 0)
