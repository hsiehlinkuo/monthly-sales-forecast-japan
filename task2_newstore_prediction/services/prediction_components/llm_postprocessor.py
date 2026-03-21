import json
from dataclasses import dataclass
from typing import Dict, List

import numpy as np

from ...models.store import SimilarStore


@dataclass
class AggregatedPredictionSummary:
    top1_prediction: float
    top2_avg: float
    top3_avg: float
    top4_avg: float
    top5_avg: float
    combined_reasoning: str
    parsed_predictions: List[Dict]


def parse_llm_output(llm_text: str) -> dict:
    """
    解析LLM输出的JSON。
    期望格式:
    {
      "reasoning for the monthly average sales of the new store": [...],
      "predicted monthly average sales of the new store": 7750000
    }
    """
    try:
        start = llm_text.find("{")
        end = llm_text.rfind("}") + 1
        if start != -1 and end > start:
            parsed = json.loads(llm_text[start:end])
            result = {}
            predicted_sales = parsed.get("predicted monthly average sales of the new store")
            if predicted_sales:
                result["top1_prediction"] = float(round(float(predicted_sales)))

            reasoning = parsed.get("reasoning for the monthly average sales of the new store", [])
            if isinstance(reasoning, list):
                result["reasoning"] = " ".join(reasoning)
            elif isinstance(reasoning, str):
                result["reasoning"] = reasoning
            else:
                result["reasoning"] = ""

            return result
    except Exception:
        return {}

    return {}


def _safe_mean(values: List[float], fallback: float) -> float:
    if not values:
        return float(fallback)
    return float(np.mean(values))


def aggregate_llm_predictions(
    similar_stores: List[SimilarStore],
    llm_predictions: List[Dict],
) -> AggregatedPredictionSummary:
    """
    应用LLM预测结果并计算Top-K累积平均。
    """
    parsed_predictions = []
    reasoning_parts = []

    for i, pred in enumerate(llm_predictions):
        parsed = parse_llm_output(pred.get("prediction_text", ""))
        predicted = parsed.get("top1_prediction")
        if not predicted:
            continue

        if i < len(similar_stores):
            similar_stores[i].predicted_sales = float(round(float(predicted)))

        parsed_predictions.append(
            {
                "rank": i + 1,
                "reference_store": pred.get("reference_store"),
                "reference_sales": pred.get("reference_sales"),
                "similarity_score": pred.get("similarity_score"),
                "predicted_sales": float(round(float(predicted))),
                "reasoning": parsed.get("reasoning", ""),
            }
        )
        reasoning_parts.append(
            f"[Rank {i+1}] Based on {pred.get('reference_store')}: {parsed.get('reasoning', '')}"
        )

    if parsed_predictions:
        predicted_values = [p["predicted_sales"] for p in parsed_predictions]
        cumulative = [
            float(np.mean(predicted_values[: i + 1])) for i in range(len(predicted_values))
        ]
        top1 = cumulative[0]
        top2 = cumulative[1] if len(cumulative) >= 2 else top1
        top3 = cumulative[2] if len(cumulative) >= 3 else top2
        top4 = cumulative[3] if len(cumulative) >= 4 else top3
        top5 = cumulative[4] if len(cumulative) >= 5 else top4
        return AggregatedPredictionSummary(
            top1_prediction=top1,
            top2_avg=top2,
            top3_avg=top3,
            top4_avg=top4,
            top5_avg=top5,
            combined_reasoning="\n\n".join(reasoning_parts),
            parsed_predictions=parsed_predictions,
        )

    baseline_values = [
        float(s.ml_reference_prediction)
        if getattr(s, "ml_reference_prediction", None) is not None
        else float(s.avg_sales)
        for s in similar_stores
    ]
    top1 = baseline_values[0] if baseline_values else 0.0
    top2 = _safe_mean(baseline_values[:2], top1)
    top3 = _safe_mean(baseline_values[:3], top2)
    top4 = _safe_mean(baseline_values[:4], top3)
    top5 = _safe_mean(baseline_values[:5], top4)
    return AggregatedPredictionSummary(
        top1_prediction=top1,
        top2_avg=top2,
        top3_avg=top3,
        top4_avg=top4,
        top5_avg=top5,
        combined_reasoning="LLM prediction failed, using RF selection baseline.",
        parsed_predictions=[],
    )
