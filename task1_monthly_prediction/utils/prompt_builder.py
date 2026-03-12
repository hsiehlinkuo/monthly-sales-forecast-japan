# -*- coding: utf-8 -*-
"""
Prompt构建工具
"""
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import sys
sys.path.append(str(Path(__file__).parent.parent))
from config import PROMPT_ROOT


class PromptBuilder:
    """Prompt构建器"""
    
    SYSTEM_PROMPT = """You are a senior analyst focused on store-level sales analysis and short‑term forecasting for a quick-service bento take-out retailer. The target business is HokkaHokkaTei store (Japan), where menus change month by month."""
    
    def __init__(self, prompt_type: str):
        """
        Args:
            prompt_type: Prompt类型（输入11/12/22/32/42/52）
        """
        self.prompt_type = prompt_type
        self.template = self._load_template()
    
    def _load_template(self) -> str:
        """加载Prompt模板"""
        # 提取数字部分
        num = self.prompt_type.replace("输入", "")
        prompt_file = PROMPT_ROOT / f"input_{num}" / f"input_Prompt_{num}.md"
        
        if not prompt_file.exists():
            raise FileNotFoundError(f"Prompt模板不存在: {prompt_file}")
        
        with open(prompt_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 提取<Role>到</Instruction>之间的内容
        lines = content.split("\n")
        template_lines = []
        in_template = False
        
        for line in lines:
            if "<Role>" in line:
                in_template = True
            if in_template:
                template_lines.append(line)
            if "</Instruction>" in line:
                break
        
        return "\n".join(template_lines)
    
    def build_prediction_messages(
        self,
        sales_data: Dict,
        trend: str,
        satellite_base64: Optional[str] = None,
        promotion_data: Optional[Dict] = None
    ) -> List[Dict]:
        """
        构建预测请求的消息列表
        
        Returns:
            OpenAI格式的messages列表
        """
        trend_en = self._translate_trend(trend)
        
        # 构建用户消息内容
        content = []
        
        # 1. Prompt模板
        content.append({"type": "text", "text": self.template})
        
        # 2. 输入数据
        input_text = f"""

<Input Data>
1. Store sales snapshot:
```json
{json.dumps(sales_data, ensure_ascii=False, indent=2)}
```

2. According to historical data, the sales volume next month is on an {trend_en} trend."""
        
        content.append({"type": "text", "text": input_text})
        
        # 3. 卫星图像（如果有且需要）
        if satellite_base64 and self.prompt_type in ["输入22", "输入32", "输入42", "输入52"]:
            content.append({"type": "text", "text": "\n\n3. Store satellite map image:"})
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{satellite_base64}"}
            })
        
        # 4. 促销数据（如果有且需要）
        if promotion_data and self.prompt_type in ["输入32", "输入52"]:
            promo_text = f"""

4. Sales promotion data:
```json
{json.dumps(promotion_data, ensure_ascii=False, indent=2)}
```"""
            content.append({"type": "text", "text": promo_text})
        
        # 5. 结束指令
        content.append({
            "type": "text",
            "text": "\n</Input Data>\n\nPlease analyze and predict the sales level for the next month. Output your answer strictly in the specified JSON template format."
        })
        
        return [{"role": "user", "content": content}]
    
    def _load_reflection_template(self) -> str:
        """加载反思Prompt模板"""
        num = self.prompt_type.replace("输入", "")
        reflection_file = PROMPT_ROOT / f"input_{num}" / "reflection_sample.json"
        
        if not reflection_file.exists():
            return ""
        
        with open(reflection_file, "r", encoding="utf-8") as f:
            return f.read()
    
    def build_reflection_messages(
        self,
        sales_data: Dict,
        trend: str,
        previous_prediction: Dict,
        actual_level: int
    ) -> List[Dict]:
        """构建反思请求的消息列表（预测错误时）- 使用原始模板"""
        trend_en = self._translate_trend(trend)
        
        # 加载原始反思模板
        reflection_template = self._load_reflection_template()
        
        predicted_level = previous_prediction.get("sales level in the next month", 0)
        next_month = previous_prediction.get("next month", "")
        error = predicted_level - actual_level
        
        text = f"""I previously asked you to predict the sales level based on this data:

<Input Data>
Store sales snapshot:
```json
{json.dumps(sales_data, ensure_ascii=False, indent=2)}
```

Historical trend: {trend_en}
</Input Data>

Your previous prediction was:
```json
{json.dumps(previous_prediction, ensure_ascii=False, indent=2)}
```

Now I tell you the actual sales level for the next month is: {actual_level}

Please analyze why your prediction was wrong, and provide a corrected analysis.

{reflection_template}"""
        
        return [{"role": "user", "content": text}]
    
    def build_reflection_true_messages(
        self,
        sales_data: Dict,
        trend: str,
        prediction: Dict,
        actual_level: int
    ) -> List[Dict]:
        """构建正确预测的记录消息 - 使用原始模板"""
        # 加载原始反思模板（true版本格式相同）
        num = self.prompt_type.replace("输入", "")
        reflection_file = PROMPT_ROOT / f"input_{num}" / "reflection_sample_true.json"
        
        reflection_template = ""
        if reflection_file.exists():
            with open(reflection_file, "r", encoding="utf-8") as f:
                reflection_template = f.read()
        
        text = f"""Your prediction was correct!

Input data:
```json
{json.dumps(sales_data, ensure_ascii=False, indent=2)}
```

Your prediction:
```json
{json.dumps(prediction, ensure_ascii=False, indent=2)}
```

Actual sales level: {actual_level}

Please record this successful prediction.

{reflection_template}"""
        
        return [{"role": "user", "content": text}]
    
    def build_prediction_with_reflection_messages(
        self,
        sales_data: Dict,
        trend: str,
        reflections: List[Dict],
        satellite_base64: Optional[str] = None,
        promotion_data: Optional[Dict] = None
    ) -> List[Dict]:
        """构建带反思学习的预测消息"""
        # 先构建基础预测消息
        messages = self.build_prediction_messages(
            sales_data, trend, satellite_base64, promotion_data
        )
        
        # 在最后一条消息前插入反思记录
        reflection_text = """

<Historical Reflection Records for the Same Month>
Please learn from these reflection records of the same calendar month from previous years:

"""
        for i, ref in enumerate(reflections, 1):
            reflection_text += f"Record {i}:\n```json\n{json.dumps(ref, ensure_ascii=False, indent=2)}\n```\n\n"
        
        reflection_text += "Use the insights from these reflections to improve your prediction.\n</Historical Reflection Records>"
        
        # 插入到用户消息内容中
        if isinstance(messages[0]["content"], list):
            messages[0]["content"].insert(-1, {"type": "text", "text": reflection_text})
        else:
            messages[0]["content"] += reflection_text
        
        return messages
    
    def _translate_trend(self, trend: str) -> str:
        """翻译趋势"""
        mapping = {"上涨": "upward", "波动": "fluctuating", "下降": "downward"}
        return mapping.get(trend, trend)
