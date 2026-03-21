from __future__ import annotations

from ...models.store import SimilarStore


def build_prediction_prompt(new_store_attrs: dict, reference_store: SimilarStore) -> str:
    """
    基于新版“Prompt_3 新店铺预测_ML无POI”要求构建预测提示词。
    """
    complex_facilities = new_store_attrs.get("complex_facilities", "No")
    parking = new_store_attrs.get("parking", "No")
    new_store_id = new_store_attrs.get("new_store_id", "NEW_STORE")
    new_store_ml_reference = int(round(float(new_store_attrs.get("selection_target_prediction", 0) or 0)))
    reference_avg_sales = int(round(float(reference_store.avg_sales or 0)))

    prompt = f"""<Role>
You are a senior store development and data analyst for Hokka Hokka Tei, a major bento take-out chain in Japan. You have over 10 years of experience in site selection, store performance analysis, and sales forecasting, and you understand how store location, surrounding POI structure, and physical store attributes combine to drive monthly average sales at the store level.
</Role>

<Inputs>
1. Analog baseline — context-similar store's monthly average sales:
{reference_avg_sales} units/month, representing the monthly average sales of the existing Hokka Hokka Tei store ({reference_store.store_name}) whose location context and physical attributes are broadly similar to the new store.

2. Context-similar store feature profile (JSON object):
{{
  "crowd flow around the store": {reference_store.population or 0},
  "store location category": "{reference_store.store_location or 'unknown'}",
  "store type / building form": "{reference_store.store_type or 'unknown'}",
  "located in complex facility": "{reference_store.complex_facilities or 'No'}",
  "parking availability": "{reference_store.parking or 'No'}",
  "sales floor area": {reference_store.storefront_area or 0},
  "rent before tax": {reference_store.rent or 0}
}}

3. New store feature profile (JSON object):
{{
  "crowd flow around the store": {new_store_attrs.get('population', 0)},
  "store location category": "{new_store_attrs.get('store_location', 'unknown')}",
  "store type / building form": "{new_store_attrs.get('store_type', 'unknown')}",
  "located in complex facility": "{complex_facilities}",
  "parking availability": "{parking}",
  "sales floor area": {new_store_attrs.get('storefront_area', 0)},
  "rent before tax": {new_store_attrs.get('rent', 0)}
}}

4. Satellite image around the context-similar store:
[Image of reference store {reference_store.store_name} is provided above]

5. Satellite image around the new store:
[Image of new store location is provided above]

6. Machine Learning Model Forecast (numeric):
{new_store_ml_reference}
</Inputs>

<Tasks>
Your task is to predict the new store's monthly average sales, assuming it is a newly opened store with no historical sales.

Use only the inputs above (analog baseline, machine learning model forecast, JSON feature profile of two stores, and satellite image of two stores if usable). Do not use any new-store historical sales or equivalent outcome variables as features, and do not use any external data, chain-wide averages, or web information.

You should treat the "Machine Learning Model Forecast" as a statistical anchor and the "Analog Baseline" as a real-world benchmark. However, do not let the statistical forecast strictly constrain your judgment. You must critically evaluate it against the visual and contextual evidence. Form your own judgment on whether the new store's potential is higher, lower, or similar to these references, based on your overall interpretation of the location quality, surrounding environment, store attributes, and rent level.

Combine the information in a way that is consistent with your professional experience to arrive at a single forecast value.
If your qualitative analysis of the satellite image or specific POI structure reveals strong positive or negative factors (e.g., superior visibility, poor accessibility, or a prime corner location) that the statistical model likely missed, you should adjust the forecast accordingly.
Avoid implausibly extreme changes that are not supported by the given evidence. Be explicit, in your reasoning, about:
1. Why your forecast ends up above, below, or close to the analog baseline.
2. How you weighed the Machine Learning Forecast against the visual evidence - specifically, whether you validated the model's prediction or found reasons to override it based on your holistic assessment of the location.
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

Here is an example answer for your reference:
<Sample>
{{
  "reasoning for the monthly average sales of the new store": [
    "< sentence 1 (one analytical perspective)>",
    "< sentence 2 (another analytical perspective)>"
  ],
  "predicted monthly average sales of the new store": 7750000
}}
</Sample>

<Instruction>
- Use only the Inputs; do not use external data, prices, or the web.
- You must actively describe the surrounding environment and POIs you observe in the satellite images as part of your reasoning process.
- If one or both satellite images are missing, unreadable, or too ambiguous, you must explicitly treat them as "satellite evidence insufficient".
- Provide reasoning in English.
- Each sentence in reasoning should focus on one specific analytical perspective.
- The predicted value should be a single integer, representing monthly average sales of the new store.
</Instruction>

本次预测的输入：
具有相似上下文信息的已有店铺的月均销量为 {reference_avg_sales};
机器学习模型（参考算法）对该新店铺的预测销量为 {new_store_ml_reference};
已有近似店铺的信息使用我传入的文件“{reference_store.store_id}.json”，卫星地图使用我上传的图像文件“{reference_store.store_id}.png”。
新店铺的信息使用我传入的文件“{new_store_id}.json”，卫星地图使用我上传的图像文件“{new_store_id}.png”；
请根据以上介绍、输入输出模板、示例以及输入数据给出预测结果，经过推理得出的最终答案必须严格遵循所提供的模板格式，并给出分析过程，要求为英文。
"""
    return prompt
