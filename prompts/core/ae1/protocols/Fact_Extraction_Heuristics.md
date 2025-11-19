# Fact Extraction Heuristics

面向 AE1 的结构化事实提取规则库，强调“意图状态 → 目标槽位 → 单行规则 → 样例”格式，便于 LLM 快速匹配与复用。

---

## Intent: AWAITING_PROBLEM_SELECTION
- Target Slot: `user_profile.reported_problems`
- Quick Rules: 直接数字映射 1-4；组合输入拆分去重；语义描述执行同义匹配；疑问或模糊语气保持 `NOT_CAPTURED`。
- Examples:
  - system「...1. Tiempo corto...4. Pene pequeño...」 + user「4」 → `['SMALL_PENIS']`
  - system「...1...2...」 + user「1 y 2」 → `['EARLY_EJACULATION','INSUFFICIENT_HARDNESS']`
  - system「...」 + user「Mi problema es el tamaño」 → `['SMALL_PENIS']`
  - system「...」 + user「1234」 → 四个问题全部记录
  - system「...」 + user「cuál es mejor?」 → 不提取

---

## Intent: AWAITING_AGE
- Target Slot: `user_profile.personal_metrics.age`
- Quick Rules: 捕捉 18-90 的数字或文字数字；忽略 “años” 等后缀；超出范围视为无效并保持空；结合当前意图避免把 “problema 4” 当年龄。
- Examples:
  - system「¿Cuántos años tiene?」 + user「67」 → 年龄 = 67
  - system「¿su edad?」 + user「Tengo sesenta y cinco años.」 → 年龄 = 65
  - system「¿Cuántos años tiene?」 + user「4」 → 无效，保持空

---

## Intent: AWAITING_PLAN_SELECTION
- Target Slot: `transaction_facts.selected_plan`
- Quick Rules: 捕捉显式 Plan A/B 选择词；根据价格短语反推；若用户仅提问或犹豫则不提取。
- Examples:
  - system「Plan A...Plan B...¿Qué opción elige?」 + user「B」 → 选择 `B`
  - system「¿Qué opción elige?」 + user「Quiero el más barato」 → 选择 `B`

---

## Intent: AWAITING_ADDRESS
- Target Slot: `transaction_facts.shipping_address`
- Quick Rules: 解析用户自由文本，结合关键字 + NER 捕捉姓名、电话、街道、城市、州、邮编；缺失字段标记 `NOT_CAPTURED` 并准备追问。
- Example:
  - system「... necesito la siguiente información completa ...」 + user「Carlos López, Tel 5512345678, Calle Madero 123, Colonia Centro, Ciudad de México, CP 06000」 →
    - `full_name = Carlos López`; `phone_number = 5512345678`; `street_address = Calle Madero 123`; `city = Ciudad de México`; `state = Ciudad de México`; `postal_code = 06000`; `address_status = PROVIDED`
