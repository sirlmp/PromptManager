"""
带长期记忆的命令行交互工具

支持会话持久化、恢复、用户画像存储等功能。
"""

import argparse
import asyncio
import logging
import sys
from datetime import datetime
from uuid import UUID
from typing import Optional
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

from agent.graph.agent import agent
from agent.state.types import init_state
from agent.memory import SessionManager, MemoryStore
from agent.memory.repositories import CustomerRepository
from agent.utils.logging import setup_logging
from database import DatabaseContextManager


async def run_interactive_with_memory(
    role: str,
    customer_id: str,
    channel_id: str = "cli",
    resume_session_id: Optional[str] = None,
    is_fresh_user: bool = False
):
    """
    交互式对话模式（带长期记忆）

    Args:
        role: 角色 ID (role0/role1)
        customer_id: 客户标识（渠道客户 ID）
        channel_id: 渠道 ID
        resume_session_id: 要恢复的会话 UUID
        is_fresh_user: 是否为新用户
    """
    print(f"\n{'='*60}")
    print(f"  销售对话系统 - 带长期记忆的交互模式")
    print(f"  角色: {role}")
    print(f"  客户ID: {customer_id}")
    print(f"{'='*60}\n")

    # 1. 初始化管理器
    session_manager = SessionManager()
    memory_store = MemoryStore()

    # 2. 获取或创建客户
    async with DatabaseContextManager() as db:
        customer_repo = CustomerRepository(db)
        customer = await customer_repo.get_or_create_customer(
            channel_customer_id=customer_id,
            channel_uuid=None
        )
        customer_uuid = customer.customer_uuid

    print(f"✅ 客户 UUID: {customer_uuid}\n")

    # 3. 恢复或创建会话
    if resume_session_id:
        try:
            session_ctx = await session_manager.load_session(UUID(resume_session_id))
            print(f"✅ 恢复会话: {session_ctx.session_uuid}")
            print(f"   会话创建时间: {session_ctx.created_at}")
            print(f"   历史消息数: {len(session_ctx.messages)}\n")
        except ValueError as e:
            print(f"❌ 恢复会话失败: {e}")
            return
    else:
        session_ctx = await session_manager.create_session(
            customer_uuid=customer_uuid,
            role=role,
            channel_id=channel_id
        )
        print(f"✅ 创建新会话: {session_ctx.session_uuid}\n")

    # 4. 加载长期记忆
    user_profile = await memory_store.load_user_profile(customer_uuid)
    milestone_history = await memory_store.get_milestone_history(customer_uuid)

    if user_profile:
        print(f"📝 加载到用户画像：{len(user_profile)} 个字段")
    if milestone_history:
        print(f"📍 加载到里程碑历史：{len(milestone_history)} 条记录")
    print()

    # 5. 构建初始状态
    state = init_state(
        role=role,
        messages=session_ctx.messages,
        is_fresh_user=is_fresh_user or (len(session_ctx.messages) == 0),
        external_objective_facts={
            "user_profile": user_profile,
            "milestone_history": milestone_history
        }
    )

    print("输入 'exit' 或 'quit' 退出\n")
    print(f"{'='*60}\n")

    # 6. 对话循环
    turn_count = 0

    while True:
        try:
            # 6.1 获取用户输入
            user_input = input("👤 用户: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ['exit', 'quit']:
                print("\n👋 正在保存会话...")
                break

            # 6.2 保存用户消息到数据库
            user_message = {
                "role": "user",
                "content": user_input,
                "user_local_timestamp": datetime.now().isoformat()
            }

            message_uuid = await session_manager.save_message(
                session_uuid=session_ctx.session_uuid,
                message=user_message,
                sender_type=0  # 0=用户
            )

            # 6.3 添加到内存状态
            state["messages"].append(user_message)
            state["current_timestamp"] = datetime.now().isoformat()

            # 第一轮后，不再是新用户
            if turn_count > 0:
                state["is_fresh_user"] = False

            # 6.4 执行图（使用同步接口，因为 agent.invoke 是同步的）
            logging.info(f"执行第 {turn_count + 1} 轮对话")
            result = agent.invoke(state)

            # 6.5 更新状态
            state = result

            # 6.6 保存系统回复到数据库
            content_foreign = result.get("content_foreign", [])
            for msg in content_foreign:
                await session_manager.save_message(
                    session_uuid=session_ctx.session_uuid,
                    message={"role": "assistant", "content": msg},
                    sender_type=1  # 1=系统
                )

                # 添加到内存状态
                state["messages"].append({
                    "role": "assistant",
                    "content": msg,
                    "user_local_timestamp": datetime.now().isoformat()
                })

            # 6.7 更新用户画像
            if result.get("user_profile"):
                await memory_store.save_user_profile(
                    customer_uuid=customer_uuid,
                    profile=result["user_profile"]
                )
                logging.debug("✅ 用户画像已更新")

            # 6.8 更新里程碑
            if result.get("context_snapshot"):
                await memory_store.save_milestone(
                    customer_uuid=customer_uuid,
                    session_uuid=session_ctx.session_uuid,
                    milestone_data=result["context_snapshot"],
                    message_uuid=message_uuid
                )
                logging.debug("✅ 里程碑已记录")

            # 6.9 显示回复
            print("\n🤖 系统:")
            for msg in content_foreign:
                print(f"  {msg}")
            print()

            turn_count += 1

        except KeyboardInterrupt:
            print("\n\n👋 会话中断...")
            break
        except Exception as e:
            logging.error(f"执行出错: {e}", exc_info=True)
            print(f"\n❌ 错误: {e}\n")

    # 7. 关闭会话
    await session_manager.close_session(
        session_uuid=session_ctx.session_uuid,
        summary=f"会话结束，共 {turn_count} 轮对话"
    )

    print(f"\n✅ 会话已保存: {session_ctx.session_uuid}")
    print("👋 再见！\n")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="销售对话系统 CLI（带长期记忆）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 新用户交互模式
  python -m agent.cli_with_memory --role role0 --customer-id user123 --fresh-user

  # 恢复会话
  python -m agent.cli_with_memory --role role0 --customer-id user123 --resume <session-uuid>

  # 调试模式
  python -m agent.cli_with_memory --role role0 --customer-id user123 --debug
        """
    )

    parser.add_argument(
        "--role",
        type=str,
        required=True,
        choices=["role0", "role1"],
        help="角色 ID"
    )

    parser.add_argument(
        "--customer-id",
        type=str,
        required=True,
        help="客户标识（渠道客户 ID）"
    )

    parser.add_argument(
        "--channel-id",
        type=str,
        default="cli",
        help="渠道 ID（默认: cli）"
    )

    parser.add_argument(
        "--resume",
        type=str,
        help="恢复会话的 UUID"
    )

    parser.add_argument(
        "--fresh-user",
        action="store_true",
        help="标记为新用户（首次对话）"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试日志"
    )

    args = parser.parse_args()

    # 配置日志
    log_level = "DEBUG" if args.debug else "INFO"
    setup_logging(log_level=log_level)

    # 运行异步主函数
    try:
        asyncio.run(
            run_interactive_with_memory(
                role=args.role,
                customer_id=args.customer_id,
                channel_id=args.channel_id,
                resume_session_id=args.resume,
                is_fresh_user=args.fresh_user
            )
        )
    except Exception as e:
        logging.error(f"程序异常退出: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
