## System_Core_Data_Protocol.md

#### **核心数据结构**

* **full_conversation_history**: 【最高真理来源】所有消息对象的有序数组。每条消息是一个 `message_object`。
* **message_object**: 包含 `source` ('user'/'system') 和 `content`。
    * 文本消息: `content.text`
    * 媒体消息: `content.tags[]`, `content.file_name`, `content.description`

#### **问答对定位协议 (Question-Answer Pair Protocol)**

**【最高优先级】核心原则**: 用户消息的上下文意义由**紧邻其前**的最后一条系统消息定义。

**定位算法**:
1. 定位当前 `user` 消息
2. 向前回溯找到第一条 `system` 消息（"问题"）
3. 用户消息 = "回答"
4. 问答对 = 分析的核心单元

**示例**: 
* 系统问: "necesito que me indique su nivel de dureza actual..."
* 用户答: "2"
* 结论: 用户在回答硬度等级，AE1识别为 `ACT_DIAG_METRIC_HARDNESS`

**关键约束**:
* 禁止脱离上下文的分析
* 禁止纯关键词匹配
* 必须完整回溯到紧邻的 system 消息

**边界情况**:
* 用户主动发起新话题（异议/问题）→ 识别为主动信号，不强制匹配问答对
* 连续 user 消息 → 每条都回溯到最近的 system 消息
