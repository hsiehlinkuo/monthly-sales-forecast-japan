from __future__ import annotations

from ...models.store import SimilarStore


def build_prediction_prompt(new_store_attrs: dict, reference_store: SimilarStore) -> str:
    """
    基于 Prompt_2新店铺预测 模板构建预测提示词。
    """
    complex_facilities = new_store_attrs.get("complex_facilities", "No")
    parking = new_store_attrs.get("parking", "No")
    poi_counts = new_store_attrs.get("poi_counts", {})

    prompt = f"""<Role>
You are a senior store development and data analyst for Hokka Hokka Tei, a major bento take-out chain in Japan. You have over 10 years of experience in site selection, store performance analysis, and sales forecasting, and you understand how store location, surrounding POI structure, and physical store attributes combine to drive monthly average sales revenue at the store level.
</Role>

<Inputs>
1. Analog baseline — context-similar store's monthly average sales revenue:
¥{reference_store.avg_sales:,.0f} JPY/month, representing the monthly average sales revenue (in Japanese Yen) of an existing Hokka Hokka Tei store ({reference_store.store_name}) whose location context and physical attributes are broadly similar to the new store.

2. Context-similar store feature profile (JSON object):
{{
  "population around the store (demand proxy)": {reference_store.population or 0},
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
  "population around the store (demand proxy)": {new_store_attrs.get('population', 0)},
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
