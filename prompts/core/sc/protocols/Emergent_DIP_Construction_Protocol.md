# Emergent DIP Construction Protocol

## 宪法级使命
- Only When: 仅在标准 DIP 及其组合无力达成当回合 `holistic_turn_objective` 时方可启用。
- Justification: 必须先论证既有战术为何不足。

## 命名规范
- Format: `EMG_[Context]_[Action]`
- Purpose: 保证在日志与 `dip_execution_history` 中可追踪。
- Examples: `EMG_POST_PAYMENT_REASSURE_ON_BANK_HOLIDAY` / `EMG_PRICE_OBJECTION_COUNTER_WITH_COMPETITOR_COMPARISON`

## 结构强制要求
- Deliverable: 必须生成带完整 `emergent_script_scaffold` 的对象，它是 DE 的唯一表演蓝图。
- Scaffold Fields: `holistic_objective` → 明确单一目的；`core_concepts_to_convey` → 必须传达的骨干要点；`key_phrases_to_include` → 高精度关键词；`mandatory_elements` → 强制结构（question / call_to_action 等）；`tone_ids` → 从 `Tone_Palette.md` 选取的声调组合。

## 构建示例
- DIP ID: `EMG_PRICE_LOOP_BREAK_AND_PROBE`
- is_emergent: `true`
- Scaffold: `holistic_objective = 打破价格循环并探测真实顾虑`; `core_concepts = [承认多次讨论价格, 聚焦根本问题, 将框架由交易转向问题解决]`; `key_phrases = entindo su preocupación por el precio / ya lo hemos cubierto / para poder avanzar / qué es lo que realmente le detiene`; `mandatory_elements.question = ¿Es una cuestión de confianza en el resultado, o quizás el momento no es el adecuado para usted?`; `tone_ids = [TONE_PATERNAL_GUIDE, TONE_CLINICAL_EXPERT]`。
