# -*- coding: utf-8 -*-
"""
PromptBuilder 纯逻辑组件（无文件IO）。
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

try:
    from utils.task1_prompt_registry import get_prompt_spec
except ModuleNotFoundError:
    from task1_monthly_prediction.utils.task1_prompt_registry import get_prompt_spec


def should_include_satellite(prompt_type: str, satellite_base64: Optional[str]) -> bool:
    spec = get_prompt_spec(prompt_type)
    return bool(satellite_base64) and spec.requires_satellite


def should_include_promotion(prompt_type: str, promotion_data: Optional[Dict[str, Any]]) -> bool:
    spec = get_prompt_spec(prompt_type)
    return promotion_data is not None and spec.requires_promotion


def build_store_identity(shop_id: Optional[str], shop_name: Optional[str]) -> Dict[str, Optional[str]]:
    return {"shop_id": shop_id, "shop_name": shop_name}


def build_prediction_input_text(
    *,
    shop_id: Optional[str],
    shop_name: Optional[str],
    sales_data: Dict[str, Any],
    trend_en: str,
) -> str:
    return f"""

<Input Data>
0. Store identity:
```json
{json.dumps(build_store_identity(shop_id, shop_name), ensure_ascii=False, indent=2)}
```

1. Store sales snapshot:
```json
{json.dumps(sales_data, ensure_ascii=False, indent=2)}
```

2. According to historical data, the sales volume next month is on an {trend_en} trend."""


def build_promotion_text(promotion_data: Dict[str, Any]) -> str:
    return f"""

4. Sales promotion data:
```json
{json.dumps(promotion_data, ensure_ascii=False, indent=2)}
```"""


def build_prediction_tail_text() -> str:
    return (
        "\n</Input Data>\n\nPlease analyze and predict the sales level for the next month. "
        "Output your answer strictly in the specified JSON template format."
    )


def build_reflection_records_text(reflections: List[Dict[str, Any]]) -> str:
    reflection_text = """

<Historical Reflection Records for the Same Month>
Please learn from these reflection records of the same calendar month from previous years:

"""
    for i, ref in enumerate(reflections, 1):
        reflection_text += f"Record {i}:\n```json\n{json.dumps(ref, ensure_ascii=False, indent=2)}\n```\n\n"

    reflection_text += "Use the insights from these reflections to improve your prediction.\n</Historical Reflection Records>"
    return reflection_text
