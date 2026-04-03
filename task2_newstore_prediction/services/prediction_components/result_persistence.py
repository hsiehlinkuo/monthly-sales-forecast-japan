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
    result: PredictionResult, request_data: dict, satellite_image_path: Optional[str]
) -> dict:
    """
    构建预测结果保存结构。
    """
    selection_inputs = request_data.get("selection_inputs", {})
    characteristics = {
        "population": request_data.get("population"),
        "store_location": request_data.get("store_location"),
        "store_type": request_data.get("store_type"),
        "complex_facilities": request_data.get("complex_facilities"),
        "parking": request_data.get("parking"),
        "storefront_area": request_data.get("storefront_area"),
        "rent": request_data.get("rent"),
        "frontage_width": selection_inputs.get("店舗間口幅"),
        "building_area_1f": selection_inputs.get("建物面積１Ｆ"),
        "delivery_time": selection_inputs.get("宅配時長"),
        "business_hours": selection_inputs.get("営業時長"),
        "laundry_attached": selection_inputs.get("ランドリー併設"),
        "hot_showcase": selection_inputs.get("ホットショーケース"),
    }

    poi_counts_raw = request_data.get("poi_counts", {})
    poi_counts = {
        "office": poi_counts_raw.get("office", 0),
        "industrial_logistics": poi_counts_raw.get("industrial_logistics", 0),
        "education_culture": poi_counts_raw.get("education_culture", 0),
        "tourism": poi_counts_raw.get("tourism", 0),
        "retail_dining": poi_counts_raw.get("retail_dining", 0),
    }
    poi_counts_detailed = {
        "other": selection_inputs.get("その他"),
        "sports_leisure": selection_inputs.get("スポーツ・レジャー"),
        "medical_welfare": selection_inputs.get("医療・福祉"),
        "entertainment_services": selection_inputs.get("娯楽・サービス"),
        "religion_funeral": selection_inputs.get("宗教・葬祭"),
        "hotel_tourism": selection_inputs.get("宿泊・観光業"),
        "retail_sales": selection_inputs.get("小売・販売業"),
        "craft_art": selection_inputs.get("工芸・美術"),
        "construction_architecture": selection_inputs.get("建設・建築業"),
        "information_technology": selection_inputs.get("情報通信・IT"),
        "education_culture_research": selection_inputs.get("教育・文化・研究"),
        "environment_energy": selection_inputs.get("環境・エネルギー"),
        "beauty_fashion": selection_inputs.get("美容・ファッション"),
        "government_public": selection_inputs.get("行政・公共機関"),
        "manufacturing_processing": selection_inputs.get("製造・加工業"),
        "agriculture_forestry_fisheries": selection_inputs.get("農林水産業"),
        "transport_logistics": selection_inputs.get("運輸・物流業"),
        "finance_real_estate": selection_inputs.get("金融・保険・不動産"),
        "food_service": selection_inputs.get("飲食・外食業"),
    }

    return {
        "prediction_info": {
            "store_id": result.new_store_id,
            "prediction_time": result.prediction_time or datetime.now().isoformat(),
            "satellite_image": satellite_image_path,
        },
        "input_data": {
            "location": {
                "latitude": request_data.get("lat"),
                "longitude": request_data.get("lon"),
            },
            "characteristics": characteristics,
            "poi_counts": poi_counts,
            "poi_counts_detailed": poi_counts_detailed,
            "selection_inputs": selection_inputs,
        },
        "prediction_results": {
            "top1_prediction": _round_money(result.top1_prediction),
            "top2_avg": _round_money(result.top2_avg),
            "top3_avg": _round_money(result.top3_avg),
            "top4_avg": _round_money(result.top4_avg),
            "top5_avg": _round_money(result.top5_avg),
            "final_prediction_sales": _round_money(result.top2_avg),
            "selection_target_prediction": _round_money(
                getattr(result, "selection_target_prediction", None)
            ),
        },
        "selection_artifacts": getattr(result, "selection_artifacts", None) or {},
        "similar_stores": [
            {
                "rank": i + 1,
                "store_id": store.store_id,
                "store_name": store.store_name,
                "similarity_score": float(getattr(store, "similarity_score", 0.0) or 0.0),
                "actual_avg_sales": _round_money(getattr(store, "avg_sales", None)),
                "predicted_sales": _round_money(getattr(store, "predicted_sales", None)),
                "ml_reference_prediction": _round_money(
                    getattr(store, "ml_reference_prediction", None)
                ),
                "latitude": float(store.latitude) if getattr(store, "latitude", None) is not None else None,
                "longitude": float(store.longitude) if getattr(store, "longitude", None) is not None else None,
                "satellite_image_path": getattr(store, "satellite_image_path", None),
                "location": {
                    "store_location": getattr(store, "store_location", None),
                    "store_type": getattr(store, "store_type", None),
                    "population": getattr(store, "population", None),
                },
                "attributes": {
                    "complex_facilities": getattr(store, "complex_facilities", None),
                    "parking": getattr(store, "parking", None),
                    "storefront_area": float(getattr(store, "storefront_area", None))
                    if getattr(store, "storefront_area", None)
                    else None,
                    "rent": float(getattr(store, "rent", None)) if getattr(store, "rent", None) else None,
                },
                "poi_counts": {
                    "office": getattr(store, "poi_office", None),
                    "industrial": getattr(store, "poi_industrial", None),
                    "education": getattr(store, "poi_education", None),
                    "retail": getattr(store, "poi_retail", None),
                    "tourism": getattr(store, "poi_tourism", None),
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
