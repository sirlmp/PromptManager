# run.sh 使用指南

**更新日期**：2025-01-11
**版本**：2.0（支持长期记忆）

---

## 🎯 快速开始

### 方式 1：快速启动（推荐）

```bash
# 自动生成客户 ID，立即开始对话
./run.sh --quick
```

**输出示例**：
```
╔══════════════════════════════════════════════════════════════════╗
║                    快速开始 - 带长期记忆                          ║
╚══════════════════════════════════════════════════════════════════╝

  🆔 客户 ID: user_1736625234_12345
  🎭 角色: role0
  💾 记忆: 已启用

  💡 提示: 退出后可使用以下命令恢复会话
     CUSTOMER_ID=user_1736625234_12345 ./run.sh

╚══════════════════════════════════════════════════════════════════╝

✅ 客户 UUID: b9950a05-a2a8-4cdf-9bd4-9057d280f762
✅ 创建新会话: 7f867d51-e3a7-4dae-8b94-489eff0b857c

输入 'exit' 或 'quit' 退出

============================================================

👤 用户:
```

---

## 📚 所有使用方式

### 1. 带记忆的新用户对话

```bash
CUSTOMER_ID=user123 FRESH_USER=true ./run.sh
```

**适用场景**：首次接触的客户

**特点**：
- ✅ 自动保存对话历史
- ✅ 自动记录用户画像
- ✅ 自动跟踪销售阶段

---

### 2. 恢复历史会话

```bash
# 基本恢复
CUSTOMER_ID=user123 RESUME=<session-uuid> ./run.sh

# 实际示例
CUSTOMER_ID=user123 RESUME=7f867d51-e3a7-4dae-8b94-489eff0b857c ./run.sh
```

**输出示例**：
```
✅ 恢复会话: 7f867d51-e3a7-4dae-8b94-489eff0b857c
   会话创建时间: 2025-11-11 17:10:26.729531+00:00
   历史消息数: 6

📝 加载到用户画像：10 个字段
📍 加载到里程碑历史：1 条记录
```

**适用场景**：
- 继续之前的对话
- 查看历史聊天记录
- 基于历史上下文提供服务

---

### 3. 不带记忆的对话（传统模式）

```bash
MEMORY=false ./run.sh
```

**适用场景**：
- 快速测试
- 不需要持久化
- 演示场景

---

### 4. 指定角色和渠道

```bash
# role1 + 微信渠道
ROLE=role1 CUSTOMER_ID=user456 CHANNEL_ID=wechat ./run.sh

# role0 + WhatsApp 渠道
ROLE=role0 CUSTOMER_ID=user789 CHANNEL_ID=whatsapp ./run.sh
```

**可用角色**：
- `role0`：默认销售角色
- `role1`：其他销售角色

**可用渠道**：
- `cli`：命令行（默认）
- `wechat`：微信
- `whatsapp`：WhatsApp
- `telegram`：Telegram
- 自定义：任意字符串

---

### 5. 调试模式

```bash
CUSTOMER_ID=user123 DEBUG=true ./run.sh
```

**输出示例**：
```
2025-01-11 17:10:26,729 - agent.cli_with_memory - DEBUG - 初始化 SessionManager
2025-01-11 17:10:26,730 - agent.cli_with_memory - DEBUG - 创建会话: user123
2025-01-11 17:10:26,850 - agent.memory.session_manager - DEBUG - ✅ 用户画像已更新
```

**适用场景**：
- 排查问题
- 性能分析
- 开发调试

---

### 6. 单次执行（不带记忆）

```bash
MEMORY=false MODE=single MESSAGE="你好，我想了解你们的产品" ./run.sh
```

**适用场景**：
- API 集成测试
- 批量处理
- 自动化脚本

---

## 🔧 快捷命令

### 查看帮助信息

```bash
./run.sh --help
```

### 查看数据库状态

```bash
./run.sh --db-status
```

**输出示例**：
```
╔══════════════════════════════════════════════════════════════════╗
║                      数据库状态检查                               ║
╚══════════════════════════════════════════════════════════════════╝

📊 1. 会话统计
----------------------------------------------------------------------
   总会话数: 4
   活跃会话: 2
   总消息数: 16

💬 2. 最近的会话（Top 3）
----------------------------------------------------------------------
   会话 1:
   - UUID: 7f867d51-e3a7-4dae-8b94-489eff0b857c
   - 客户: b9950a05-a2a8-4cdf-9bd4-9057d280f762
   - 消息数: 6
   - 摘要: 客户咨询企业版方案，询问 50 人团队报价...
```

### 查看测试报告

```bash
./run.sh --report
```

---

## 🌟 高级用法

### 组合使用多个参数

```bash
# 恢复会话 + 调试模式
CUSTOMER_ID=user123 RESUME=<session-uuid> DEBUG=true ./run.sh

# 新用户 + role1 + 微信渠道
ROLE=role1 CUSTOMER_ID=user456 CHANNEL_ID=wechat FRESH_USER=true ./run.sh

# 恢复会话 + 微信渠道 + 调试
CUSTOMER_ID=user123 RESUME=<session-uuid> CHANNEL_ID=wechat DEBUG=true ./run.sh
```

---

## 📋 环境变量参考

### 基础配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| `ROLE` | string | `role0` | 角色 ID (role0/role1) |
| `MODE` | string | `interactive` | 运行模式 (single/interactive) |
| `MESSAGE` | string | - | 单次执行模式下的消息内容 |
| `DEBUG` | boolean | `false` | 是否启用调试日志 |

### 记忆功能配置

| 环境变量 | 类型 | 默认值 | 说明 |
|---------|------|--------|------|
| `MEMORY` | boolean | `true` | 是否启用长期记忆 |
| `CUSTOMER_ID` | string | - | **必填**，客户标识（用于记忆持久化） |
| `CHANNEL_ID` | string | `cli` | 渠道 ID |
| `RESUME` | string | - | 恢复历史会话的 UUID |
| `FRESH_USER` | boolean | `false` | 是否为新用户（首次对话） |

---

## 💡 最佳实践

### 1. 客户 ID 命名规范

```bash
# ✅ 推荐：使用有意义的标识符
CUSTOMER_ID=wechat_张三_20250111 ./run.sh

# ✅ 推荐：使用系统 ID
CUSTOMER_ID=crm_customer_12345 ./run.sh

# ❌ 不推荐：使用临时或随机 ID（除非测试）
CUSTOMER_ID=test123 ./run.sh
```

### 2. 会话恢复流程

```bash
# 步骤 1：首次对话（记录会话 UUID）
CUSTOMER_ID=user123 FRESH_USER=true ./run.sh
# 输出：✅ 创建新会话: 7f867d51-e3a7-4dae-8b94-489eff0b857c

# 步骤 2：记录会话 UUID
echo "7f867d51-e3a7-4dae-8b94-489eff0b857c" > ~/.customer_user123_session.txt

# 步骤 3：恢复会话
SESSION_UUID=$(cat ~/.customer_user123_session.txt)
CUSTOMER_ID=user123 RESUME=$SESSION_UUID ./run.sh
```

### 3. 多客户管理

```bash
# 创建客户会话映射文件
cat > customer_sessions.sh << 'EOF'
#!/bin/bash

case "$1" in
    张三)
        export CUSTOMER_ID="wechat_zhangsan"
        export RESUME="7f867d51-e3a7-4dae-8b94-489eff0b857c"
        ;;
    李四)
        export CUSTOMER_ID="wechat_lisi"
        export RESUME="a83d45dd-a41c-42e5-aaae-4f7118463c77"
        ;;
    *)
        echo "未知客户: $1"
        exit 1
        ;;
esac

./run.sh
EOF

chmod +x customer_sessions.sh

# 使用
./customer_sessions.sh 张三
```

---

## ⚠️ 注意事项

### 1. 记忆功能要求

启用记忆功能（`MEMORY=true`）时，必须：
- ✅ 配置 `.env` 文件中的 `SUPABASE` 连接 URL
- ✅ 提供 `CUSTOMER_ID` 环境变量
- ✅ 确保数据库表已创建（运行过迁移脚本）

### 2. 会话 UUID 管理

- 会话 UUID 在会话创建时自动生成
- 需要手动记录以便后续恢复
- 建议使用数据库或文件存储映射关系

### 3. 性能考虑

- 首次创建会话：~50ms
- 恢复会话（含 10 条消息）：~150ms
- 每条消息保存：~25ms

---

## 🐛 故障排查

### 问题 1：缺少客户 ID

**错误信息**：
```
╔══════════════════════════════════════════════════════════════════╗
║                          ⚠️  注意                                 ║
╚══════════════════════════════════════════════════════════════════╝

  启用记忆功能需要提供客户 ID。
```

**解决方案**：
```bash
# 方案 1：手动指定
CUSTOMER_ID=your_id ./run.sh

# 方案 2：快速开始
./run.sh --quick
```

---

### 问题 2：数据库连接失败

**错误信息**：
```
❌ 错误：SUPABASE 配置缺失
```

**解决方案**：
```bash
# 1. 检查 .env 文件
cat .env | grep SUPABASE

# 2. 添加配置
echo "SUPABASE=postgresql://user:password@host:5432/database" >> .env

# 3. 验证配置
python -c "from config.settings import settings; print(settings.SUPABASE)"
```

---

### 问题 3：依赖未安装

**错误信息**：
```
❌ 错误：依赖未安装
```

**解决方案**：
```bash
pip install -e .
```

---

## 📖 相关文档

- **设计文档**：`docs/MEMORY_DESIGN.md`
- **实施总结**：`docs/SUPABASE_IMPLEMENTATION.md`
- **测试报告**：`docs/MEMORY_TEST_REPORT.md`
- **API 文档**：`docs/API.md`

---

## 🎓 学习资源

### 交互式教程

```bash
# 1. 快速体验
./run.sh --quick

# 2. 查看数据库变化
./run.sh --db-status

# 3. 恢复会话体验记忆功能
CUSTOMER_ID=<上一步的客户ID> RESUME=<上一步的会话UUID> ./run.sh
```

### 完整示例：从零开始

```bash
# 步骤 1：配置环境
cp .env.example .env
# 编辑 .env，填入 SUPABASE URL

# 步骤 2：安装依赖
pip install -e .

# 步骤 3：快速开始
./run.sh --quick

# 步骤 4：进行对话
# 👤 用户: 你好，我想了解你们的企业版方案
# 🤖 系统: [回复内容]

# 步骤 5：退出（输入 exit）

# 步骤 6：查看数据库
./run.sh --db-status

# 步骤 7：使用相同客户 ID 恢复（会显示新会话选项）
CUSTOMER_ID=user_1736625234_12345 ./run.sh
```

---

## 🚀 生产环境部署

### 环境变量配置

```bash
# .env.production
BAILIAN_API_KEY=<生产环境API密钥>
SUPABASE=postgresql://<生产数据库URL>
LOG_LEVEL=INFO
DEBUG=false
CACHE_ENABLED=true
```

### 启动命令

```bash
# 使用生产配置
cp .env.production .env

# 启动服务（假设通过 API 调用）
CUSTOMER_ID=$USER_ID CHANNEL_ID=$CHANNEL ./run.sh
```

---

**最后更新**：2025-01-11
**维护者**：Claude Code
**版本**：2.0（支持长期记忆）
