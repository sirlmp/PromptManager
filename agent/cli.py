"""
命令行交互工具

支持单次执行和交互式对话模式
"""

import argparse
import logging
import sys
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

from agent.graph.agent import agent
from agent.state.types import init_state
from agent.utils.logging import setup_logging


def run_single_message(role: str, message: str, is_fresh_user: bool = False) -> str:
    """
    执行单条消息
    
    Args:
        role: 角色 ID (role0/role1)
        message: 用户消息
        is_fresh_user: 是否为新用户
    
    Returns:
        系统回复
    """
    # 初始化状态
    initial_messages = [
        {
            "role": "user",
            "content": message,
            "user_local_timestamp": datetime.now().isoformat()
        }
    ]
    
    state = init_state(
        role=role,
        messages=initial_messages,
        is_fresh_user=is_fresh_user
    )
    
    # 调用主图
    logging.info(f"执行主图，角色: {role}, 新用户: {is_fresh_user}")
    result = agent.invoke(state)
    
    # 提取回复
    reply = result.get("reply", "")
    content_foreign = result.get("content_foreign", [])
    
    if content_foreign:
        return "\n\n".join(content_foreign)
    return reply


def run_interactive(role: str, is_fresh_user: bool = False):
    """
    交互式对话模式
    
    Args:
        role: 角色 ID (role0/role1)
        is_fresh_user: 是否为新用户
    """
    print(f"\n{'='*60}")
    print(f"  销售对话系统 - 交互模式")
    print(f"  角色: {role}")
    print(f"  新用户: {'是' if is_fresh_user else '否'}")
    print(f"{'='*60}\n")
    print("输入 'exit' 或 'quit' 退出\n")
    
    # 初始化状态
    state = init_state(
        role=role,
        messages=[],
        is_fresh_user=is_fresh_user
    )
    
    turn_count = 0
    
    while True:
        try:
            # 获取用户输入
            user_input = input("👤 用户: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ['exit', 'quit']:
                print("\n👋 再见！")
                break
            
            # 添加用户消息到状态
            user_message = {
                "role": "user",
                "content": user_input,
                "user_local_timestamp": datetime.now().isoformat()
            }
            state["messages"].append(user_message)
            
            # 更新时间戳
            state["current_timestamp"] = datetime.now().isoformat()
            
            # 第一轮后，不再是新用户
            if turn_count > 0:
                state["is_fresh_user"] = False
            
            # 调用主图
            logging.info(f"执行第 {turn_count + 1} 轮对话")
            result = agent.invoke(state)
            
            # 更新状态
            state = result
            
            # 提取并显示回复
            content_foreign = result.get("content_foreign", [])
            if content_foreign:
                print("\n🤖 系统:")
                for msg in content_foreign:
                    print(f"  {msg}")
                print()
                
                # 添加系统消息到历史
                for msg in content_foreign:
                    state["messages"].append({
                        "role": "assistant",
                        "content": msg,
                        "user_local_timestamp": datetime.now().isoformat()
                    })
            else:
                print("\n🤖 系统: [静默响应]\n")
            
            turn_count += 1
            
        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except Exception as e:
            logging.error(f"执行出错: {e}", exc_info=True)
            print(f"\n❌ 错误: {e}\n")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="销售对话系统 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 交互模式（新用户）
  python -m agent.cli --role role0 --interactive --fresh-user
  
  # 单次执行
  python -m agent.cli --role role0 --message "Hola"
  
  # 调试模式
  python -m agent.cli --role role0 --interactive --debug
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
        "--message",
        type=str,
        help="单次执行的用户消息"
    )
    
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="启动交互式对话模式"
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
    
    # 执行模式
    if args.interactive:
        run_interactive(role=args.role, is_fresh_user=args.fresh_user)
    elif args.message:
        reply = run_single_message(
            role=args.role,
            message=args.message,
            is_fresh_user=args.fresh_user
        )
        print(f"\n🤖 系统回复:\n{reply}\n")
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
