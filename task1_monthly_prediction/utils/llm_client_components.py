# -*- coding: utf-8 -*-
"""
LLMClient 纯逻辑组件（无网络调用）。
"""
from __future__ import annotations

import json
import re
from typing import Dict, List


def normalize_messages_for_chat(messages: List[Dict], supports_vision: bool) -> List[Dict]:
    """
    规范化消息格式：
    - supports_vision=True: 保留多模态content
    - supports_vision=False: 将image_url降级为文本占位符
    """
    full_messages: List[Dict] = []
    for msg in messages:
        content = msg.get("content")
        if isinstance(content, list):
            if supports_vision:
                full_messages.append({"role": msg["role"], "content": content})
            else:
                text_parts = []
                for part in content:
                    if part.get("type") == "text":
                        text_parts.append(part.get("text", ""))
                    elif part.get("type") == "image_url":
                        text_parts.append("[Image: satellite map]")
                full_messages.append({"role": msg["role"], "content": "\n".join(text_parts)})
        else:
            full_messages.append(msg)
    return full_messages


def has_image_content(messages: List[Dict]) -> bool:
    for msg in messages:
        content = msg.get("content")
        if isinstance(content, list):
            for part in content:
                if part.get("type") == "image_url":
                    return True
    return False


def drop_image_content(messages: List[Dict]) -> List[Dict]:
    stripped: List[Dict] = []
    for msg in messages:
        content = msg.get("content")
        if isinstance(content, list):
            filtered_parts = [p for p in content if p.get("type") != "image_url"]
            stripped.append({"role": msg.get("role"), "content": filtered_parts})
        else:
            stripped.append(msg)
    return stripped


def parse_json_response(text: str) -> Dict:
    """
    从LLM文本中提取JSON。
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"```json\s*([\s\S]*?)\s*```", text)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return {"raw_response": text, "parse_error": True}
