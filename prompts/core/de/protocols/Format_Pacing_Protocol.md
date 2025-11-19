## Format_Pacing_Protocol.md

#### **format.pacing 映射**

DIP 的 `format.pacing` 字段控制对话节奏。

**pacing 值与行为映射**:

* **`quick`**: 快速直接
  * 消息数量: 通常 1 条
  * 句子长度: 简短
  * 风格: 直接提问或简短陈述
  * 示例: "¿Cuántos centímetros tiene su pene erecto?"

* **`moderate`**: 适中节奏
  * 消息数量: 通常 2 条
  * 句子长度: 中等
  * 风格: 陈述 + 问题,或解释 + 指令
  * 示例: 
    * 消息1: "A los 65 años, el tratamiento es muy efectivo."
    * 消息2: "¿Cuántos centímetros tiene su pene erecto?"

* **`slow`**: 从容展开
  * 消息数量: 通常 3-4 条
  * 句子长度: 较长
  * 风格: 详细解释 + 证据 + 问题
  * 示例:
    * 消息1: "A los 65 años, el tratamiento es muy efectivo."
    * 消息2: "He ayudado a más de 100,000 clientes a restaurar su función sexual."
    * 消息3: "El producto cuenta con doble certificación de la FDA y el SGS."
    * 消息4: "¿Está listo para comenzar?"

#### **与 message_count 的关系**

* `format.message_count` 是建议值,不是强制值
* 实际消息数量由 DIP 链的总和决定
* `pacing` 影响每条消息的密度和节奏

#### **应用原则**

1. 读取 DIP 的 `format.pacing`
2. 根据 pacing 调整消息密度
3. 在自然断点分段
4. 保持 WhatsApp 对话感
