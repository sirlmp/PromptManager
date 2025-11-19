## WhatsApp_Protocol.md

#### **whatsapp_standard 定义**

`format.protocol = "whatsapp_standard"` 指定以下行为:

* **消息长度**: 每条消息 2-5 句话,避免过长
* **分段原则**: 在自然逻辑断点分段(陈述与问题之间、不同主题之间)
* **视觉格式**:
  * 方案标题和价格: 粗体 `*text*`
  * 关键指令或警告: 粗体 `*text*`
  * 用户姓名或个人数据: 斜体 `_text_`
* **禁用元素**: 不使用表情符号
* **尊称使用**: 频繁使用 `Señor` 或用户姓名
* **节奏**: 保持对话感,避免长篇大论

#### **消息分段示例**

**单条消息** (format.message_count = 1):
```
A los 65 años, el tratamiento es muy efectivo. ¿Cuántos centímetros tiene su pene erecto?
```

**两条消息** (format.message_count = 2):
```
消息1: A los 65 años, el tratamiento es muy efectivo. He ayudado a más de 100,000 clientes.
消息2: ¿Cuántos centímetros tiene su pene erecto?
```

**三条消息** (format.message_count = 3):
```
消息1: A los 65 años, el tratamiento es muy efectivo.
消息2: He ayudado a más de 100,000 clientes a restaurar su función sexual.
消息3: ¿Cuántos centímetros tiene su pene erecto?
```
