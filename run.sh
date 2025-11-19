#!/bin/bash

# 启动脚本：销售对话系统（带长期记忆支持）
# 支持单次执行、交互式对话、会话恢复

set -e

# 默认参数
ROLE="${ROLE:-role1}"
MODE="${MODE:-interactive}"
CUSTOMER_ID="${CUSTOMER_ID:-}"
CHANNEL_ID="${CHANNEL_ID:-cli}"
RESUME="${RESUME:-}"
FRESH_USER="${FRESH_USER:-false}"
DEBUG="${DEBUG:-false}"
MEMORY="${MEMORY:-true}"

# 打印使用说明
print_usage() {
    cat << EOF
╔══════════════════════════════════════════════════════════════════╗
║              销售对话系统启动脚本（带长期记忆）                    ║
╚══════════════════════════════════════════════════════════════════╝

用法:
    ./run.sh [选项]

环境变量:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  基础配置:
    ROLE=<role>              指定角色 (role0/role1)，默认: role0
    MODE=<mode>              运行模式 (single/interactive)，默认: interactive
    MESSAGE=<message>        单次执行模式下的消息内容
    DEBUG=<true/false>       是否启用调试日志，默认: false

  记忆功能（需要 MEMORY=true）:
    MEMORY=<true/false>      是否启用长期记忆，默认: true
    CUSTOMER_ID=<id>         客户标识（必填，用于记忆持久化）
    CHANNEL_ID=<id>          渠道 ID，默认: cli
    RESUME=<session-uuid>    恢复历史会话的 UUID
    FRESH_USER=<true/false>  是否为新用户（首次对话），默认: false

示例:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  1. 交互式对话（不带记忆）
     MEMORY=false ./run.sh

  2. 交互式对话（带记忆，新用户）
     CUSTOMER_ID=user123 FRESH_USER=true ./run.sh

  3. 恢复历史会话
     CUSTOMER_ID=user123 RESUME=7f867d51-e3a7-4dae-8b94-489eff0b857c ./run.sh

  4. 指定角色和渠道
     ROLE=role1 CUSTOMER_ID=user456 CHANNEL_ID=wechat ./run.sh

  5. 调试模式
     CUSTOMER_ID=user123 DEBUG=true ./run.sh

  6. 单次执行（不带记忆）
     MEMORY=false MODE=single MESSAGE="你好，我想了解你们的产品" ./run.sh

快捷命令:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  # 快速开始（自动生成客户 ID）
  ./run.sh --quick

  # 查看测试报告
  ./run.sh --report

  # 查看数据库状态
  ./run.sh --db-status

  # 帮助信息
  ./run.sh --help
EOF
}

# 快速开始（自动生成客户 ID）
quick_start() {
    # 生成随机客户 ID
    CUSTOMER_ID="user_$(date +%s)_$RANDOM"

    echo "╔══════════════════════════════════════════════════════════════════╗"
    echo "║                    快速开始 - 带长期记忆                          ║"
    echo "╚══════════════════════════════════════════════════════════════════╝"
    echo ""
    echo "  🆔 客户 ID: $CUSTOMER_ID"
    echo "  🎭 角色: $ROLE"
    echo "  💾 记忆: 已启用"
    echo ""
    echo "  💡 提示: 退出后可使用以下命令恢复会话"
    echo "     CUSTOMER_ID=$CUSTOMER_ID ./run.sh"
    echo ""
    echo "╚══════════════════════════════════════════════════════════════════╝"
    echo ""

    export CUSTOMER_ID
    export MEMORY=true
    export FRESH_USER=true
}

# 查看测试报告
show_report() {
    if [[ -f "docs/MEMORY_TEST_REPORT.md" ]]; then
        less docs/MEMORY_TEST_REPORT.md
    else
        echo "❌ 测试报告不存在: docs/MEMORY_TEST_REPORT.md"
        exit 1
    fi
}

# 查看数据库状态
show_db_status() {
    echo "╔══════════════════════════════════════════════════════════════════╗"
    echo "║                      数据库状态检查                               ║"
    echo "╚══════════════════════════════════════════════════════════════════╝"
    echo ""

    export PYTHONPATH="${PYTHONPATH}:$(pwd)"

    if [[ -f "tests/show_memory_report.py" ]]; then
        python tests/show_memory_report.py
    else
        echo "❌ 报告脚本不存在: tests/show_memory_report.py"
        exit 1
    fi
}

# 检查环境
check_env() {
    echo "🔍 检查环境..."

    # 检查 .env 文件
    if [ ! -f .env ]; then
        echo "❌ 错误：.env 文件不存在"
        echo "请复制 .env.example 并配置必要的环境变量："
        echo "  cp .env.example .env"
        exit 1
    fi

    # 检查依赖
    if ! python -c "import langgraph" 2>/dev/null; then
        echo "❌ 错误：依赖未安装"
        echo "请先安装依赖："
        echo "  pip install -e ."
        exit 1
    fi

    # 检查数据库配置（如果启用记忆）
    if [[ "$MEMORY" == "true" ]]; then
        if ! python -c "from config.settings import settings; assert settings.SUPABASE" 2>/dev/null; then
            echo "❌ 错误：SUPABASE 配置缺失"
            echo "请在 .env 文件中配置 SUPABASE 连接 URL"
            echo "  SUPABASE=postgresql://user:password@host:5432/database"
            exit 1
        fi
    fi

    echo "✅ 环境检查通过"
}

# 检查参数
case "$1" in
    -h|--help)
        print_usage
        exit 0
        ;;
    --quick)
        check_env
        quick_start
        ;;
    --report)
        show_report
        exit 0
        ;;
    --db-status)
        check_env
        show_db_status
        exit 0
        ;;
esac

# 检查环境
check_env

# 设置 PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# 构建命令
if [[ "$MEMORY" == "true" ]]; then
    # 使用带记忆的 CLI

    # 检查是否提供了客户 ID
    if [[ -z "$CUSTOMER_ID" ]]; then
        echo "╔══════════════════════════════════════════════════════════════════╗"
        echo "║                          ⚠️  注意                                 ║"
        echo "╚══════════════════════════════════════════════════════════════════╝"
        echo ""
        echo "  启用记忆功能需要提供客户 ID。"
        echo ""
        echo "  选项 1: 手动指定客户 ID"
        echo "     CUSTOMER_ID=your_id ./run.sh"
        echo ""
        echo "  选项 2: 使用快速开始（自动生成）"
        echo "     ./run.sh --quick"
        echo ""
        exit 1
    fi

    CMD="python -m agent.cli_with_memory --role $ROLE --customer-id $CUSTOMER_ID --channel-id $CHANNEL_ID"

    # 添加会话恢复选项
    if [[ -n "$RESUME" ]]; then
        CMD="$CMD --resume $RESUME"
    fi

    # 添加新用户标记
    if [[ "$FRESH_USER" == "true" ]]; then
        CMD="$CMD --fresh-user"
    fi
else
    # 使用不带记忆的 CLI（原有功能）
    if [[ "$MODE" == "single" ]]; then
        if [[ -z "$MESSAGE" ]]; then
            echo "错误: 单次执行模式需要设置 MESSAGE 环境变量"
            echo "示例: MODE=single MESSAGE=\"你好\" ./run.sh"
            exit 1
        fi

        CMD="python -m agent.cli --role $ROLE --message \"$MESSAGE\""
    else
        CMD="python -m agent.cli --role $ROLE --interactive"
    fi
fi

# 添加调试选项
if [[ "$DEBUG" == "true" ]]; then
    CMD="$CMD --debug"
fi

# 打印启动信息
echo ""
echo "╔══════════════════════════════════════════════════════════════════╗"
echo "║                      销售对话系统                                 ║"
echo "╚══════════════════════════════════════════════════════════════════╝"
echo ""
echo "  🎭 角色: $ROLE"
echo "  📋 模式: $MODE"

if [[ "$MEMORY" == "true" ]]; then
    echo "  💾 记忆: 已启用"
    echo "  🆔 客户: $CUSTOMER_ID"
    echo "  📡 渠道: $CHANNEL_ID"

    if [[ -n "$RESUME" ]]; then
        echo "  🔄 恢复: $RESUME"
    fi

    if [[ "$FRESH_USER" == "true" ]]; then
        echo "  👤 状态: 新用户"
    fi
else
    echo "  💾 记忆: 未启用"
fi

if [[ "$DEBUG" == "true" ]]; then
    echo "  🐛 调试: 已启用"
fi

echo ""
echo "╚══════════════════════════════════════════════════════════════════╝"
echo ""

# 执行命令
eval $CMD
