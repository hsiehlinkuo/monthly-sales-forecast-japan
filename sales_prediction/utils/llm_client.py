# -*- coding: utf-8 -*-
"""
LLM客户端
"""
import json
import re
from typing import Dict, List, Optional
from openai import OpenAI

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_TEMPERATURE


class LLMClient:
    """LLM API客户端（兼容OpenAI接口）"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.client = OpenAI(
            api_key=api_key or LLM_API_KEY,
            base_url=base_url or LLM_BASE_URL
        )
        self.model = LLM_MODEL
    
    def chat(
        self,
        messages: List[Dict],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None
    ) -> str:
        """发送聊天请求"""
        full_messages = []
        
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        
        # 处理消息格式（小米API可能不支持复杂的content格式）
        for msg in messages:
            if isinstance(msg.get("content"), list):
                # 将复杂content转换为纯文本（小米API可能不支持图像）
                text_parts = []
                for part in msg["content"]:
                    if part.get("type") == "text":
                        text_parts.append(part.get("text", ""))
                    elif part.get("type") == "image_url":
                        text_parts.append("[Image: satellite map]")
                full_messages.append({
                    "role": msg["role"],
                    "content": "\n".join(text_parts)
                })
            else:
                full_messages.append(msg)
        
        # 调用API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            temperature=temperature or LLM_TEMPERATURE,
            max_completion_tokens=4096,
            top_p=0.95,
            stream=False
        )
        
        return response.choices[0].message.content
    
    def predict(self, messages: List[Dict], system_prompt: str, max_retries: int = 2) -> Dict:
        """执行预测并解析JSON，失败时重试"""
        for attempt in range(max_retries + 1):
            try:
                response = self.chat(messages, system_prompt)
                result = self._parse_json(response)
                
                # 检查是否解析成功
                if result.get("parse_error"):
                    if attempt < max_retries:
                        print(f"[LLM] JSON解析失败，重试 ({attempt + 1}/{max_retries})...")
                        continue
                    else:
                        print(f"[LLM] JSON解析失败，已达最大重试次数")
                        print(f"[LLM] 原始响应: {response[:200]}...")
                
                return result
                
            except Exception as e:
                if attempt < max_retries:
                    print(f"[LLM] API调用失败: {e}，重试 ({attempt + 1}/{max_retries})...")
                    continue
                else:
                    print(f"[LLM] API调用失败: {e}")
                    return {"parse_error": True, "error": str(e)}
    
    def _parse_json(self, text: str) -> Dict:
        """从响应中提取JSON"""
        # 尝试直接解析
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # 尝试提取```json```块
        match = re.search(r'```json\s*([\s\S]*?)\s*```', text)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 尝试提取{}块
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        
        return {"raw_response": text, "parse_error": True}
