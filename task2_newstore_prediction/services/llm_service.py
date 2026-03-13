import base64
from pathlib import Path
from typing import List
from openai import OpenAI
from ..models.store import SimilarStore


class LLMPredictionService:
    """LLM预测服务"""

    def __init__(self, api_key: str, base_url: str, model: str):
        """
        初始化LLM客户端

        Args:
            api_key: OpenAI API密钥
            base_url: API基础URL
            model: 使用的模型名称
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def _encode_image(self, image_path: str) -> str:
        """将图片编码为base64"""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def predict_sales(
        self,
        new_store_image: str,
        new_store_attrs: dict,
        similar_stores: List[SimilarStore]
    ) -> dict:
        """
        使用LLM预测新店铺销量 - 对每个Top5相似店铺分别预测（优化版：并发调用）

        Args:
            new_store_image: 新店铺卫星图路径
            new_store_attrs: 新店铺属性
            similar_stores: 相似店铺列表（Top5）

        Returns:
            包含预测结果和推理的字典
        """
        # 预先编码新店铺图片（只编码一次）
        print("编码新店铺卫星图...")
        new_store_image_b64 = self._encode_image(new_store_image)
        
        # 串行调用LLM（逐个预测）
        predictions = []
        
        print(f"开始串行调用LLM预测（{len(similar_stores)}个相似店铺）...")
        
        for i, reference_store in enumerate(similar_stores, 1):
            print(f"  [{i}/{len(similar_stores)}] 预测参考店铺: {reference_store.store_name}...")
            try:
                result = self._predict_single_store(
                    new_store_image_b64,
                    new_store_attrs,
                    reference_store
                )
                predictions.append(result)
                print(f"  ✓ 完成预测: {reference_store.store_name}")
            except Exception as e:
                print(f"  ✗ 预测失败 {reference_store.store_name}: {e}")
                # 添加失败的占位符
                predictions.append({
                    "reference_store": reference_store.store_name,
                    "reference_sales": reference_store.avg_sales,
                    "similarity_score": reference_store.similarity_score,
                    "prediction_text": f"Error: {str(e)}"
                })
        
        print(f"✓ 所有LLM预测完成")
        
        return {
            "predictions": predictions,
            "similar_stores": similar_stores
        }
    
    def _predict_single_store(
        self,
        new_store_image_b64: str,
        new_store_attrs: dict,
        reference_store: SimilarStore
    ) -> dict:
        """
        对单个参考店铺进行预测（内部方法，用于并发调用）
        
        Args:
            new_store_image_b64: 新店铺图片的base64编码（已预先编码）
            new_store_attrs: 新店铺属性
            reference_store: 参考店铺
            
        Returns:
            预测结果字典
        """
        # 编码参考店铺图片
        reference_store_image_b64 = self._encode_image(reference_store.satellite_image_path)

        # 构建prompt
        prompt = self._build_prediction_prompt(new_store_attrs, reference_store)

        # 准备消息内容
        content = [
            {
                "type": "text",
                "text": f"Reference store satellite image ({reference_store.store_name}):"
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{reference_store_image_b64}"
                }
            },
            {
                "type": "text",
                "text": "New store satellite image:"
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{new_store_image_b64}"
                }
            },
            {
                "type": "text",
                "text": f"\n\n{prompt}"
            }
        ]

        # 调用OpenAI API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ],
            max_tokens=2000
        )

        # 解析响应
        result_text = response.choices[0].message.content

        return {
            "reference_store": reference_store.store_name,
            "reference_sales": reference_store.avg_sales,
            "similarity_score": reference_store.similarity_score,
            "prediction_text": result_text
        }

    def _build_prediction_prompt(self, new_store_attrs: dict, reference_store: SimilarStore) -> str:
        """
        构建预测prompt - 使用专业的Hokka Hokka Tei分析师角色

        基于Prompt_2新店铺预测.docx的专业prompt模板

        Args:
            new_store_attrs: 新店铺属性
            reference_store: 单个参考店铺（从Top5中选一个）
        """
        # 处理complex_facilities和parking的显示
        complex_facilities = new_store_attrs.get('complex_facilities', 'No')
        parking = new_store_attrs.get('parking', 'No')

        # 构建POI counts
        poi_counts = new_store_attrs.get('poi_counts', {})

        prompt = f"""<Role>
You are a senior store development and data analyst for Hokka Hokka Tei, a major bento take-out chain in Japan. You have over 10 years of experience in site selection, store performance analysis, and sales forecasting, and you understand how store location, surrounding POI structure, and physical store attributes combine to drive monthly average sales revenue at the store level.
</Role>

<Inputs>
1. Analog baseline — context-similar store's monthly average sales revenue:
¥{reference_store.avg_sales:,.0f} JPY/month, representing the monthly average sales revenue (in Japanese Yen) of an existing Hokka Hokka Tei store ({reference_store.store_name}) whose location context and physical attributes are broadly similar to the new store.

2. Context-similar store feature profile (JSON object):
{{
  "crowd flow around the store": {reference_store.population or 0},
  "store location category": "{reference_store.store_location or 'unknown'}",
  "store type / building form": "{reference_store.store_type or 'unknown'}",
  "located in complex facility": "{reference_store.complex_facilities or 'No'}",
  "parking availability": "{reference_store.parking or 'No'}",
  "sales floor area": {reference_store.storefront_area or 0},
  "rent before tax": {reference_store.rent or 0},
  "nearby POI counts by functional cluster": {{
    "office-related POI count": {reference_store.poi_office or 0},
    "industrial and logistics POI count": {reference_store.poi_industrial or 0},
    "education and culture POI count": {reference_store.poi_education or 0},
    "retail and dining POI count": {reference_store.poi_retail or 0},
    "tourism and accommodation POI count": {reference_store.poi_tourism or 0}
  }}
}}

3. New store feature profile (JSON object):
{{
  "crowd flow around the store": {new_store_attrs.get('population', 0)},
  "store location category": "{new_store_attrs.get('store_location', 'unknown')}",
  "store type / building form": "{new_store_attrs.get('store_type', 'unknown')}",
  "located in complex facility": "{complex_facilities}",
  "parking availability": "{parking}",
  "sales floor area": {new_store_attrs.get('storefront_area', 0)},
  "rent before tax": {new_store_attrs.get('rent', 0)},
  "nearby POI counts by functional cluster": {{
    "office-related POI count": {poi_counts.get('office', 0)},
    "industrial and logistics POI count": {poi_counts.get('industrial_logistics', 0)},
    "education and culture POI count": {poi_counts.get('education_culture', 0)},
    "retail and dining POI count": {poi_counts.get('retail_dining', 0)},
    "tourism and accommodation POI count": {poi_counts.get('tourism', 0)}
  }}
}}

4. Satellite image around the context-similar store:
[Image of reference store {reference_store.store_name} is provided above]

5. Satellite image around the new store:
[Image of new store location is provided above]
</Inputs>

<Tasks>
Your task is to predict the new store's monthly average sales revenue (in Japanese Yen), assuming it is a newly opened store with no historical sales.

Use only the inputs above (analog baseline, JSON feature profile of two stores, and satellite images of two stores). Do not use any new-store historical sales or equivalent outcome variables as features, and do not use any external data, chain-wide averages, or web information.

You may treat the analog baseline as contextual information for a broadly similar store and form your own judgment on whether the new store's expected performance is higher, lower, or similar, based on your overall interpretation of the location, surrounding environment, store attributes, and rent level.

Combine the information in a way that is consistent with your professional experience, and arrive at a single forecast value in Japanese Yen. Avoid implausibly extreme changes that are not supported by the given evidence. Be explicit, in your reasoning, about why your forecast ends up above, below, or close to the analog baseline.
</Tasks>

Your answer should strictly follow the provided template:

<Template>
{{
  "reasoning for the monthly average sales of the new store": [
    "<sentence 1: one analytical perspective discussing a specific aspect of the store or environment>",
    "<sentence 2: another analytical perspective>",
    "..."
  ],
  "predicted monthly average sales of the new store": <integer>
}}
</Template>

<Instruction>
- Use only the Inputs; do not use external data, prices, or the web.
- If one or both satellite images are missing, unreadable, or too ambiguous, you must explicitly treat them as "satellite evidence insufficient".
- Provide reasoning in English, analyzing from multiple perspectives (location, POI structure, physical attributes, rent level, satellite imagery).
- Each sentence in reasoning should focus on one specific analytical perspective.
- The predicted value should be a single integer in Japanese Yen (JPY), representing monthly average sales revenue.
</Instruction>
"""

        return prompt
