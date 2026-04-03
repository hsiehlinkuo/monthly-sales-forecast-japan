from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class InputSelection:
    input_code: str
    prompt_type: str
    use_satellite: bool
    use_traffic: bool
    use_promotion: bool


INPUT_SELECTIONS: Dict[str, InputSelection] = {
    "11": InputSelection(
        input_code="11",
        prompt_type="输入11",
        use_satellite=False,
        use_traffic=False,
        use_promotion=False,
    ),
    "12": InputSelection(
        input_code="12",
        prompt_type="输入12",
        use_satellite=False,
        use_traffic=False,
        use_promotion=False,
    ),
    "22": InputSelection(
        input_code="22",
        prompt_type="输入22",
        use_satellite=True,
        use_traffic=False,
        use_promotion=False,
    ),
    "32": InputSelection(
        input_code="32",
        prompt_type="输入32",
        use_satellite=True,
        use_traffic=True,
        use_promotion=True,
    ),
    "42": InputSelection(
        input_code="42",
        prompt_type="输入42",
        use_satellite=True,
        use_traffic=True,
        use_promotion=False,
    ),
    "52": InputSelection(
        input_code="52",
        prompt_type="输入52",
        use_satellite=True,
        use_traffic=False,
        use_promotion=True,
    ),
}


def normalize_input_code(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.startswith("输入"):
        text = text.replace("输入", "", 1)
    if text not in INPUT_SELECTIONS:
        raise ValueError(f"不支持的 input_code: {value}")
    return text


def get_input_selection(input_code: Optional[str]) -> Optional[InputSelection]:
    normalized = normalize_input_code(input_code)
    if normalized is None:
        return None
    return INPUT_SELECTIONS[normalized]


def selection_cache_key(store_id: str, input_code: Optional[str]) -> str:
    normalized = normalize_input_code(input_code)
    if normalized is None:
        return store_id
    return f"{store_id}_{normalized}"


def apply_selection_to_availability(
    availability: Dict[str, bool],
    input_code: Optional[str],
) -> Dict[str, bool]:
    selection = get_input_selection(input_code)
    if selection is None:
        return dict(availability)
    return {
        "satellite": bool(availability.get("satellite")) and selection.use_satellite,
        "traffic": bool(availability.get("traffic")) and selection.use_traffic,
        "promotion": bool(availability.get("promotion")) and selection.use_promotion,
    }


def trim_sales_payload(
    sales_payload: Optional[Dict[str, Any]],
    *,
    include_traffic: bool,
) -> Optional[Dict[str, Any]]:
    if sales_payload is None:
        return None
    payload = dict(sales_payload)
    if not include_traffic:
        payload.pop("surrounding crowd flow volume in current month", None)
        payload.pop("surrounding crowd flow volume in the next month", None)
    return payload


def trim_promotion_payload(
    promotion_payload: Optional[Dict[str, Any]],
    *,
    include_promotion: bool,
) -> Optional[Dict[str, Any]]:
    if not include_promotion:
        return None
    return promotion_payload
