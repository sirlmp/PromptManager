# @Project: rika_ai
# @Author: tanjuntao
# @Description: init
# @Date: Created in 15:28 2025/9/13 
# @Modified By:
from .admin_permission import AdminPermission
from .admin_role import AdminRole
from .admin_web_menu import AdminWebMenu
from .bucket_resource import BucketResource
from .bucket_resource_v2 import BucketResourceV2
from .chat_robot import ChatRobot
from .conversation_message_v2 import ConversationMessageV2
from .conversation_message_v3 import ConversationMessageV3
from .conversation_session_relation_chat_robot import ConversationSessionRelationChatRobot
from .conversation_session_v2 import ConversationSessionV2
from .conversation_session_v3 import ConversationSessionV3
from .customer_address import CustomerAddress
from .customer_metadata import CustomerMetadata
from .customer_order import CustomerOrder
from .customer_order_item import CustomerOrderItem
from .customer_service import CustomerService
from .customer_service_relation_conversation_session import CustomerServiceRelationConversationSession
from .customer_v2 import CustomerV2
from .dimension_applicability import DimensionApplicability
from .entity_tag import EntityTag
from .entity_type_definition import EntityTypeDefinition
from .key_check_history import KeyCheckHistory
from .llm_api_key import LlmApiKey
from .llm_prompts_store import LlmPromptsStore
from .logistics_provider import LogisticsProvider
from .message_analyse_v2 import MessageAnalyseV2
from .message_analyse_v3 import MessageAnalyseV3
from .notification_log import NotificationLog
from .payment_img import PaymentImg
from .payment_verification import PaymentVerification
from .proactive_event import ProactiveEvent
from .product import Product
from .product_sku import ProductSku
from .prompt_store import PromptStore
from .prompt_template_variable import PromptTemplateVariable
from .read_progress import ReadProgress
from .read_progress_v2 import ReadProgressV2
from .rika_organization import RikaOrganization
from .rika_user import RikaUser
from .role_relation_permission import RoleRelationPermission
from .shipment import Shipment
from .shipment_item import ShipmentItem
from .shipment_segment import ShipmentSegment
from .shipment_tracking_event import ShipmentTrackingEvent
from .stage_controller_v2 import StageControllerV2
from .stage_controller_v3 import StageControllerV3
from .stage_info import StageInfo
from .stage_info_v2 import StageInfoV2
from .sys_address_catalog import SysAddressCatalog
from .sys_channel import SysChannel
from .sys_currency import SysCurrency
from .sys_invitation import SysInvitation
from .sys_language import SysLanguage
from .sys_market import SysMarket
from .sys_platform import SysPlatform
from .sys_platform_relation_channel import SysPlatformRelationChannel
from .sys_timezone import SysTimezone
from .tag import Tag
from .tag_dimension import TagDimension
from .target_market import TargetMarket
from .task_log import TaskLog
from .user_organization_role_mapping import UserOrganizationRoleMapping

__all__ = [
    "TagDimension",
    "SysLanguage",
    "DimensionApplicability",
    "EntityTypeDefinition",
    "Tag",
    "AdminPermission",
    "AdminRole",
    "AdminWebMenu",
    "BucketResource",
    "ChatRobot",
    "ConversationMessageV2",
    "ConversationMessageV3",
    "ConversationSessionRelationChatRobot",
    "ConversationSessionV2",
    "ConversationSessionV3",
    "CustomerAddress",
    "CustomerMetadata",
    "CustomerOrder",
    "CustomerOrderItem",
    "CustomerService",
    "CustomerServiceRelationConversationSession",
    "CustomerV2",
    "EntityTag",
    "KeyCheckHistory",
    "LlmApiKey",
    "LlmPromptsStore",
    "LogisticsProvider",
    "MessageAnalyseV2",
    "MessageAnalyseV3",
    "NotificationLog",
    "PaymentImg",
    "PaymentVerification",
    "ProactiveEvent",
    "Product",
    "ProductSku",
    "PromptStore",
    "PromptTemplateVariable",
    "ReadProgress",
    "ReadProgressV2",
    "RikaOrganization",
    "RikaUser",
    "RoleRelationPermission",
    "Shipment",
    "ShipmentItem",
    "ShipmentSegment",
    "ShipmentTrackingEvent",
    "StageControllerV2",
    "StageControllerV3",
    "StageInfo",
    "StageInfoV2",
    "SysAddressCatalog",
    "SysChannel",
    "SysCurrency",
    "SysInvitation",
    "SysMarket",
    ""
    "SysPlatform",
    "SysPlatformRelationChannel",
    "SysTimezone",
    "TargetMarket",
    "TaskLog",
    "UserOrganizationRoleMapping",
    # "AnotherModel",
]
