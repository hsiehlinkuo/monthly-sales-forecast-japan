# -*- coding: utf-8 -*-
"""
Task1 Prompt 注册表。

集中管理各 Prompt 类型对应的模板路径与能力要求，
避免规则分散在 README / builder / 组件函数中。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

try:
    from config import PROMPT_ROOT
except ModuleNotFoundError:
    from task1_monthly_prediction.config import PROMPT_ROOT


@dataclass(frozen=True)
class PromptSpec:
    prompt_type: str
    template_path: str
    requires_satellite: bool
    requires_traffic: bool
    requires_promotion: bool
    reasoning_style: str
    reasoning_sections: List[str]


PROMPT_SPECS: Dict[str, PromptSpec] = {
    "输入11": PromptSpec(
        prompt_type="输入11",
        template_path=str(PROMPT_ROOT / "input_11" / "input_Prompt_11.md"),
        requires_satellite=False,
        requires_traffic=False,
        requires_promotion=False,
        reasoning_style="dominant_driver",
        reasoning_sections=["baseline", "trend", "time", "menu"],
    ),
    "输入12": PromptSpec(
        prompt_type="输入12",
        template_path=str(PROMPT_ROOT / "input_12" / "input_Prompt_12.md"),
        requires_satellite=False,
        requires_traffic=False,
        requires_promotion=False,
        reasoning_style="multi_aspect",
        reasoning_sections=["baseline", "trend", "time", "menu"],
    ),
    "输入22": PromptSpec(
        prompt_type="输入22",
        template_path=str(PROMPT_ROOT / "input_22" / "input_Prompt_22.md"),
        requires_satellite=True,
        requires_traffic=False,
        requires_promotion=False,
        reasoning_style="multi_aspect",
        reasoning_sections=["baseline", "trend", "geography", "consumer", "time", "menu"],
    ),
    "输入32": PromptSpec(
        prompt_type="输入32",
        template_path=str(PROMPT_ROOT / "input_32" / "input_Prompt_32.md"),
        requires_satellite=True,
        requires_traffic=True,
        requires_promotion=True,
        reasoning_style="multi_aspect",
        reasoning_sections=["baseline", "trend", "geography", "consumer", "time", "menu", "promotion"],
    ),
    "输入42": PromptSpec(
        prompt_type="输入42",
        template_path=str(PROMPT_ROOT / "input_42" / "input_Prompt_42.md"),
        requires_satellite=True,
        requires_traffic=True,
        requires_promotion=False,
        reasoning_style="multi_aspect",
        reasoning_sections=["baseline", "trend", "geography", "consumer", "time", "menu"],
    ),
    "输入52": PromptSpec(
        prompt_type="输入52",
        template_path=str(PROMPT_ROOT / "input_52" / "input_Prompt_52.md"),
        requires_satellite=True,
        requires_traffic=False,
        requires_promotion=True,
        reasoning_style="multi_aspect",
        reasoning_sections=["baseline", "trend", "geography", "consumer", "time", "menu", "promotion"],
    ),
}


def get_prompt_spec(prompt_type: str) -> PromptSpec:
    try:
        return PROMPT_SPECS[prompt_type]
    except KeyError as exc:
        raise ValueError(f"未注册的Prompt类型: {prompt_type}") from exc


def select_prompt_type_by_capabilities(
    *,
    has_satellite: bool,
    has_traffic: bool,
    has_promotion: bool,
    no_satellite_prompt: str = "输入11",
) -> str:
    """
    根据能力组合选择 Prompt 类型。

    当前规则：
    - 有卫星 + 人流 + 促销 -> 输入32
    - 有卫星 + 人流 -> 输入42
    - 有卫星 + 促销 -> 输入52
    - 只有卫星 -> 输入22
    - 无卫星 -> 输入11（或调用方指定）
    """
    if not has_satellite:
        return no_satellite_prompt

    preferred_order = ["输入32", "输入42", "输入52", "输入22"]
    for prompt_type in preferred_order:
        spec = get_prompt_spec(prompt_type)
        if spec.requires_satellite != has_satellite:
            continue
        if spec.requires_traffic != has_traffic:
            continue
        if spec.requires_promotion != has_promotion:
            continue
        return prompt_type

    return no_satellite_prompt
