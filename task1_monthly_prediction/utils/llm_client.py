# -*- coding: utf-8 -*-
"""
LLM客户端
"""
from typing import Dict, List, Optional
from openai import OpenAI

try:
    from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_TEMPERATURE, LLM_SUPPORTS_VISION
    from utils.run_governance import emit_active_event
    from utils.llm_client_components import (
        drop_image_content,
        has_image_content,
        normalize_messages_for_chat,
        parse_json_response,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.config import (
        LLM_API_KEY,
        LLM_BASE_URL,
        LLM_MODEL,
        LLM_TEMPERATURE,
        LLM_SUPPORTS_VISION,
    )
    from task1_monthly_prediction.utils.run_governance import emit_active_event
    from task1_monthly_prediction.utils.llm_client_components import (
        drop_image_content,
        has_image_content,
        normalize_messages_for_chat,
        parse_json_response,
    )


class LLMClient:
    """LLM API客户端（兼容OpenAI接口）"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.client = OpenAI(
            api_key=api_key or LLM_API_KEY,
            base_url=base_url or LLM_BASE_URL
        )
        self.model = LLM_MODEL
        self.supports_vision = LLM_SUPPORTS_VISION
    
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
        full_messages.extend(normalize_messages_for_chat(messages, self.supports_vision))
        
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
        active_messages = messages
        image_dropped = False

        emit_active_event(
            "llm_request_started",
            model=self.model,
            max_retries=max_retries,
            message_count=len(messages),
            supports_vision=self.supports_vision,
        )
        for attempt in range(max_retries + 1):
            try:
                response = self.chat(active_messages, system_prompt)
                result = self._parse_json(response)
                
                # 检查是否解析成功
                if result.get("parse_error"):
                    emit_active_event(
                        "llm_parse_error",
                        attempt=attempt,
                        retrying=attempt < max_retries,
                    )
                    if attempt < max_retries:
                        print(f"[LLM] JSON解析失败，重试 ({attempt + 1}/{max_retries})...")
                        emit_active_event("llm_retry", attempt=attempt + 1, reason="parse_error")
                        continue
                    else:
                        print(f"[LLM] JSON解析失败，已达最大重试次数")
                        print(f"[LLM] 原始响应: {response[:200]}...")
                
                emit_active_event(
                    "llm_request_succeeded",
                    attempt=attempt,
                    parse_error=bool(result.get("parse_error")),
                )
                return result
                
            except Exception as e:
                err = str(e)
                rate_limited = ("429" in err) or ("rate limit" in err.lower())
                emit_active_event(
                    "llm_request_exception",
                    attempt=attempt,
                    rate_limited=rate_limited,
                    error=err,
                    retrying=attempt < max_retries,
                )

                # 视觉路径失败时，直接放弃发送卫星图像，后续重试走纯文本
                if self.supports_vision and not image_dropped and self._has_image_content(active_messages):
                    active_messages = self._drop_image_content(active_messages)
                    image_dropped = True
                    emit_active_event("llm_image_dropped_after_failure", attempt=attempt, error=err)
                    print("[LLM] 图像发送失败，已自动切换为无卫星图像模式重试...")
                    if attempt < max_retries:
                        continue

                if attempt < max_retries:
                    print(f"[LLM] API调用失败: {e}，重试 ({attempt + 1}/{max_retries})...")
                    emit_active_event("llm_retry", attempt=attempt + 1, reason="api_exception")
                    continue
                else:
                    print(f"[LLM] API调用失败: {e}")
                    emit_active_event("llm_request_failed", error=err)
                    return {"parse_error": True, "error": str(e)}

    def _has_image_content(self, messages: List[Dict]) -> bool:
        return has_image_content(messages)

    def _drop_image_content(self, messages: List[Dict]) -> List[Dict]:
        return drop_image_content(messages)
    
    def _parse_json(self, text: str) -> Dict:
        """从响应中提取JSON"""
        return parse_json_response(text)
