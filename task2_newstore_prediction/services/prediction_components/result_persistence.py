import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from ...models.store import PredictionResult


def _round_money(value):
    if value is None:
        return None
    return int(round(float(value)))


def build_prediction_result_payload(
    result: PredictionResult, request_data: dict, satellite_image_path: str
) -> dict:
    """
    构建预测结果保存结构。
    """
    characteristics = {
        "population": request_data.get("population"),
        "store_location": request_data.get("store_location"),
        "store_type": request_data.get("store_type"),
        "complex_facilities": request_data.get("complex_facilities"),
        "parking": request_data.get("parking"),
        "storefront_area": request_data.get("storefront_area"),
        "rent": request_data.get("rent"),
    }

    poi_counts_raw = request_data.get("poi_counts", {})
    poi_counts = {
        "office": poi_counts_raw.get("office", 0),
        "industrial_logistics": poi_counts_raw.get("industrial_logistics", 0),
        "education_culture": poi_counts_raw.get("education_culture", 0),
        "tourism": poi_counts_raw.get("tourism", 0),
        "retail_dining": poi_counts_raw.get("retail_dining", 0),
    }

    return {
        "prediction_info": {
            "store_id": result.new_store_id,
            "prediction_time": datetime.now().isoformat(),
            "satellite_image": satellite_image_path,
        },
        "input_data": {
            "location": {
                "latitude": request_data.get("lat"),
                "longitude": request_data.get("lon"),
            },
            "characteristics": characteristics,
            "poi_counts": poi_counts,
        },
        "prediction_results": {
            "top1_prediction": _round_money(result.top1_prediction),
            "top2_avg": _round_money(result.top2_avg),
            "top3_avg": _round_money(result.top3_avg),
            "top4_avg": _round_money(result.top4_avg),
            "top5_avg": _round_money(result.top5_avg),
            "selection_target_prediction": _round_money(result.selection_target_prediction),
        },
        "selection_artifacts": result.selection_artifacts or {},
        "similar_stores": [
            {
                "rank": i + 1,
                "store_id": store.store_id,
                "store_name": store.store_name,
                "similarity_score": float(store.similarity_score),
                "actual_avg_sales": _round_money(store.avg_sales),
                "predicted_sales": _round_money(store.predicted_sales),
                "ml_reference_prediction": _round_money(store.ml_reference_prediction),
                "location": {
                    "store_location": store.store_location,
                    "store_type": store.store_type,
                    "population": store.population,
                },
                "attributes": {
                    "complex_facilities": store.complex_facilities,
                    "parking": store.parking,
                    "storefront_area": float(store.storefront_area)
                    if store.storefront_area
                    else None,
                    "rent": float(store.rent) if store.rent else None,
                },
                "poi_counts": {
                    "office": store.poi_office,
                    "industrial": store.poi_industrial,
                    "education": store.poi_education,
                    "retail": store.poi_retail,
                    "tourism": store.poi_tourism,
                },
            }
            for i, store in enumerate(result.similar_stores)
        ],
        "reasoning": result.reasoning,
    }


def save_prediction_result(
    result: PredictionResult,
    request_data: dict,
    satellite_image_path: str,
    results_dir: Optional[Path] = None,
) -> Path:
    """
    保存预测结果到JSON文件。
    """
    if results_dir is None:
        results_dir = Path("results/task2_predictions")
    results_dir.mkdir(parents=True, exist_ok=True)

    payload = build_prediction_result_payload(result, request_data, satellite_image_path)
    output_file = results_dir / f"{result.new_store_id}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return output_file
