import json
import shutil
from pathlib import Path

from fastapi import HTTPException

from api.logger import log_error


def _safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None:
            return None if default is None else float(default)
        return float(value)
    except (TypeError, ValueError):
        return None if default is None else float(default)


def _normalize_location(location: dict) -> dict:
    if not isinstance(location, dict):
        return {"latitude": 0.0, "longitude": 0.0}
    return {
        "latitude": _safe_float(location.get("latitude", location.get("lat"))),
        "longitude": _safe_float(location.get("longitude", location.get("lon"))),
    }


def _reasoning_lines(reasoning) -> list[str]:
    if isinstance(reasoning, list):
        return [str(item).strip() for item in reasoning if str(item).strip()]
    text = str(reasoning or "").strip()
    if not text:
        return []
    chunks = [
        part.strip()
        for part in text.replace("\r\n", "\n").split("\n")
        if part.strip()
    ]
    if chunks:
        return chunks
    return [text]


def _normalize_characteristics(characteristics: dict, selection_inputs: dict | None = None) -> dict:
    characteristics = characteristics if isinstance(characteristics, dict) else {}
    selection_inputs = selection_inputs if isinstance(selection_inputs, dict) else {}
    return {
        "population": characteristics.get("population"),
        "storeLocation": characteristics.get("storeLocation", characteristics.get("store_location")),
        "storeType": characteristics.get("storeType", characteristics.get("store_type")),
        "complexFacilities": characteristics.get(
            "complexFacilities",
            characteristics.get("complex_facilities"),
        ),
        "parkingAvailable": characteristics.get("parkingAvailable", characteristics.get("parking")),
        "storefrontArea": _safe_float(
            characteristics.get("storefrontArea", characteristics.get("storefront_area")),
            None,
        ),
        "rent": _safe_float(characteristics.get("rent"), None),
        "frontageWidth": _safe_float(
            characteristics.get("frontageWidth", characteristics.get("frontage_width")),
            _safe_float(selection_inputs.get("店舗間口幅"), None),
        ),
        "buildingArea1F": _safe_float(
            characteristics.get("buildingArea1F", characteristics.get("building_area_1f")),
            _safe_float(selection_inputs.get("建物面積１Ｆ"), None),
        ),
        "deliveryTime": _safe_float(
            characteristics.get("deliveryTime", characteristics.get("delivery_time")),
            _safe_float(selection_inputs.get("宅配時長"), None),
        ),
        "businessHours": _safe_float(
            characteristics.get("businessHours", characteristics.get("business_hours")),
            _safe_float(selection_inputs.get("営業時長"), None),
        ),
        "laundryAttached": characteristics.get(
            "laundryAttached",
            characteristics.get("laundry_attached", selection_inputs.get("ランドリー併設")),
        ),
        "hotShowcase": characteristics.get(
            "hotShowcase",
            characteristics.get("hot_showcase", selection_inputs.get("ホットショーケース")),
        ),
    }


def _normalize_grouped_poi_counts(poi_counts: dict) -> dict:
    poi_counts = poi_counts if isinstance(poi_counts, dict) else {}
    return {
        "office": _safe_float(poi_counts.get("office"), 0.0),
        "industrialLogistics": _safe_float(
            poi_counts.get("industrialLogistics", poi_counts.get("industrial_logistics")),
            0.0,
        ),
        "educationCulture": _safe_float(
            poi_counts.get("educationCulture", poi_counts.get("education_culture")),
            0.0,
        ),
        "tourism": _safe_float(poi_counts.get("tourism"), 0.0),
        "retailDining": _safe_float(
            poi_counts.get("retailDining", poi_counts.get("retail_dining")),
            0.0,
        ),
    }


def _normalize_detailed_poi_counts(poi_counts: dict, selection_inputs: dict | None = None) -> dict:
    poi_counts = poi_counts if isinstance(poi_counts, dict) else {}
    selection_inputs = selection_inputs if isinstance(selection_inputs, dict) else {}
    return {
        "other": _safe_float(poi_counts.get("other", poi_counts.get("others")), _safe_float(selection_inputs.get("その他"), 0.0)),
        "sportsLeisure": _safe_float(poi_counts.get("sportsLeisure"), _safe_float(selection_inputs.get("スポーツ・レジャー"), 0.0)),
        "medicalWelfare": _safe_float(poi_counts.get("medicalWelfare"), _safe_float(selection_inputs.get("医療・福祉"), 0.0)),
        "entertainmentServices": _safe_float(poi_counts.get("entertainmentServices"), _safe_float(selection_inputs.get("娯楽・サービス"), 0.0)),
        "religionFuneral": _safe_float(poi_counts.get("religionFuneral"), _safe_float(selection_inputs.get("宗教・葬祭"), 0.0)),
        "hotelTourism": _safe_float(poi_counts.get("hotelTourism"), _safe_float(selection_inputs.get("宿泊・観光業"), 0.0)),
        "retailSales": _safe_float(poi_counts.get("retailSales"), _safe_float(selection_inputs.get("小売・販売業"), 0.0)),
        "craftArt": _safe_float(poi_counts.get("craftArt"), _safe_float(selection_inputs.get("工芸・美術"), 0.0)),
        "constructionArchitecture": _safe_float(poi_counts.get("constructionArchitecture"), _safe_float(selection_inputs.get("建設・建築業"), 0.0)),
        "informationTechnology": _safe_float(poi_counts.get("informationTechnology"), _safe_float(selection_inputs.get("情報通信・IT"), 0.0)),
        "educationCultureResearch": _safe_float(poi_counts.get("educationCultureResearch"), _safe_float(selection_inputs.get("教育・文化・研究"), 0.0)),
        "environmentEnergy": _safe_float(poi_counts.get("environmentEnergy"), _safe_float(selection_inputs.get("環境・エネルギー"), 0.0)),
        "beautyFashion": _safe_float(poi_counts.get("beautyFashion"), _safe_float(selection_inputs.get("美容・ファッション"), 0.0)),
        "governmentPublic": _safe_float(poi_counts.get("governmentPublic"), _safe_float(selection_inputs.get("行政・公共機関"), 0.0)),
        "manufacturingProcessing": _safe_float(poi_counts.get("manufacturingProcessing"), _safe_float(selection_inputs.get("製造・加工業"), 0.0)),
        "agricultureForestryFisheries": _safe_float(poi_counts.get("agricultureForestryFisheries"), _safe_float(selection_inputs.get("農林水産業"), 0.0)),
        "transportLogistics": _safe_float(poi_counts.get("transportLogistics"), _safe_float(selection_inputs.get("運輸・物流業"), 0.0)),
        "financeRealEstate": _safe_float(poi_counts.get("financeRealEstate"), _safe_float(selection_inputs.get("金融・保険・不動産"), 0.0)),
        "foodService": _safe_float(poi_counts.get("foodService"), _safe_float(selection_inputs.get("飲食・外食業"), 0.0)),
    }


def _build_monthly_data(final_prediction_sales: float, reasoning_lines: list[str]) -> list[dict]:
    if final_prediction_sales is None:
        return []
    return [
        {
            "month": "FINAL",
            "predictionSales": float(final_prediction_sales),
            "actualSales": None,
            "reasoning": reasoning_lines,
        }
    ]


def _build_similar_store_detail(item: dict) -> dict:
    item = item if isinstance(item, dict) else {}
    item_location = item.get("location", {}) if isinstance(item.get("location"), dict) else {}
    item_attributes = item.get("attributes", {}) if isinstance(item.get("attributes"), dict) else {}
    item_poi_counts = item.get("poi_counts", {}) if isinstance(item.get("poi_counts"), dict) else {}
    baseline = _safe_float(item.get("actual_avg_sales", item.get("avg_sales")), None)
    prediction = _safe_float(item.get("predicted_sales"), None)
    return {
        "storeId": str(item.get("store_id", "")),
        "storeName": str(item.get("store_name", "")),
        "rank": int(item.get("rank") or 0) or None,
        "similarityScore": _safe_float(item.get("similarity_score"), 0.0),
        "avgSales": baseline,
        "actualAvgSales": baseline,
        "predictedSales": prediction,
        "mlReferencePrediction": _safe_float(item.get("ml_reference_prediction"), None),
        "baseline": _round_money(baseline),
        "prediction": _round_money(prediction, _round_money(baseline)),
        "latitude": _safe_float(item.get("latitude"), 0.0),
        "longitude": _safe_float(item.get("longitude"), 0.0),
        "satelliteImagePath": item.get("satellite_image_path"),
        "storeLocation": item_location.get("store_location"),
        "storeType": item_location.get("store_type"),
        "population": item_location.get("population"),
        "complexFacilities": item_attributes.get("complex_facilities"),
        "parkingAvailable": item_attributes.get("parking"),
        "storefrontArea": _safe_float(item_attributes.get("storefront_area"), None),
        "rent": _safe_float(item_attributes.get("rent"), None),
        "poiCounts": {
            "office": _safe_float(item_poi_counts.get("office"), 0.0),
            "industrialLogistics": _safe_float(item_poi_counts.get("industrialLogistics", item_poi_counts.get("industrial")), 0.0),
            "educationCulture": _safe_float(item_poi_counts.get("educationCulture", item_poi_counts.get("education")), 0.0),
            "retailDining": _safe_float(item_poi_counts.get("retailDining", item_poi_counts.get("retail")), 0.0),
            "tourism": _safe_float(item_poi_counts.get("tourism"), 0.0),
        },
    }


def build_task2_frontend_payload(data: dict) -> dict:
    prediction_info = data.get("prediction_info", {}) if isinstance(data, dict) else {}
    prediction_results = data.get("prediction_results", {}) if isinstance(data, dict) else {}
    input_data = data.get("input_data", {}) if isinstance(data, dict) else {}
    selection_inputs = input_data.get("selection_inputs", {}) if isinstance(input_data, dict) else {}

    store_id = str(prediction_info.get("store_id", ""))
    prediction_time = str(prediction_info.get("prediction_time", ""))
    location = _normalize_location(input_data.get("location", {}))
    characteristics = _normalize_characteristics(input_data.get("characteristics", {}), selection_inputs)
    poi_counts = _normalize_grouped_poi_counts(input_data.get("poi_counts", {}))
    poi_counts_detailed = _normalize_detailed_poi_counts(
        input_data.get("poi_counts_detailed", {}),
        selection_inputs,
    )
    reasoning = str(data.get("reasoning", "") or "")
    reasoning_lines = _reasoning_lines(reasoning)

    top1 = _safe_float(prediction_results.get("top1_prediction"), 0.0)
    top2 = _safe_float(prediction_results.get("top2_avg"), top1)
    top3 = _safe_float(prediction_results.get("top3_avg"), top2)
    top4 = _safe_float(prediction_results.get("top4_avg"), top3)
    top5 = _safe_float(prediction_results.get("top5_avg"), top4)
    final_prediction_sales = _safe_float(
        prediction_results.get("final_prediction_sales"),
        top2,
    )

    similar_stores_legacy = []
    similar_stores = []
    for item in data.get("similar_stores", []) if isinstance(data, dict) else []:
        item_location = item.get("location", {}) if isinstance(item, dict) else {}
        avg_sales = _safe_float(item.get("actual_avg_sales", item.get("avg_sales")), None)
        predicted_sales = _safe_float(item.get("predicted_sales"), None)
        similar_stores_legacy.append(
            {
                "store_id": str(item.get("store_id", "")),
                "store_name": str(item.get("store_name", "")),
                "latitude": _safe_float(item.get("latitude")),
                "longitude": _safe_float(item.get("longitude")),
                "avg_sales": avg_sales,
                "predicted_sales": predicted_sales,
                "store_location": item_location.get("store_location"),
                "store_type": item_location.get("store_type"),
                "population": item_location.get("population"),
            }
        )
        similar_stores.append(_build_similar_store_detail(item))

    similar_stores_legacy = _enrich_similar_store_rows(similar_stores_legacy)

    prediction_summary = {
        "top1Prediction": top1,
        "top2Avg": top2,
        "top3Avg": top3,
        "top4Avg": top4,
        "top5Avg": top5,
    }

    input_data_frontend = {
        "location": location,
        "characteristics": characteristics,
        "poiCounts": poi_counts,
        "poiCountsDetailed": poi_counts_detailed,
        "selectionInputs": selection_inputs if isinstance(selection_inputs, dict) else {},
    }

    return {
        **data,
        "storeId": store_id,
        "storeName": store_id,
        "errorMetrics": {"mae": 0.0, "mape": 0.0, "wmape": 0.0},
        "monthlyData": _build_monthly_data(final_prediction_sales, reasoning_lines),
        "generatedAt": prediction_time,
        "predictionTime": prediction_time,
        "finalPredictionSales": final_prediction_sales,
        "top1Prediction": top1,
        "top2Avg": top2,
        "top3Avg": top3,
        "top4Avg": top4,
        "top5Avg": top5,
        "predictionSummary": prediction_summary,
        "similarStores": similar_stores,
        "location": location,
        "characteristics": characteristics,
        "poiCounts": poi_counts,
        "poiCountsDetailed": poi_counts_detailed,
        "reasoning": reasoning,
        "reasoningLines": reasoning_lines,
        "inputData": input_data_frontend,
        "predictionInfo": prediction_info,
        "predictionResults": {
            **prediction_results,
            "top1Prediction": top1,
            "top2Avg": top2,
            "top3Avg": top3,
            "top4Avg": top4,
            "top5Avg": top5,
            "finalPredictionSales": final_prediction_sales,
        },
        "selectionArtifacts": data.get("selection_artifacts", {}) if isinstance(data, dict) else {},
        # 兼容字段
        "store_id": store_id,
        "prediction_time": prediction_time,
        "similar_stores": similar_stores_legacy,
        "store_location": characteristics.get("storeLocation"),
        "top1_prediction": top1,
        "top2_avg": top2,
        "top3_avg": top3,
        "top4_avg": top4,
        "top5_avg": top5,
        "store_id_legacy": store_id,
    }


def _build_prediction_list_item(data: dict) -> dict:
    report = build_task2_frontend_payload(data)
    location = report.get("location", {})
    characteristics = report.get("characteristics", {})
    return {
        "storeId": report.get("storeId", ""),
        "storeName": report.get("storeName", ""),
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "address": None,
        "prefecture": None,
        "city": None,
        "predictionTime": str(report.get("predictionTime", "")),
        "generatedAt": str(report.get("generatedAt", "")),
        "top1Prediction": _safe_float(report.get("top1Prediction", report.get("top1_prediction"))),
        "finalPredictionSales": _safe_float(report.get("finalPredictionSales"), None),
        "storeLocation": characteristics.get("storeLocation"),
        "reasoning": str(report.get("reasoning", "") or ""),
    }


def _round_money(value, default: int = 0) -> int:
    try:
        if value is None:
            return default
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def _enrich_similar_store_rows(stores: list[dict]) -> list[dict]:
    running_sum = 0.0
    enriched = []
    for idx, item in enumerate(stores, start=1):
        baseline = _safe_float(item.get("avg_sales"), 0.0)
        prediction_raw = item.get("predicted_sales")
        prediction = _safe_float(prediction_raw, baseline) if prediction_raw is not None else baseline
        running_sum += prediction
        cumulative_avg = running_sum / idx
        if cumulative_avg == 0:
            cumulative_error = 0.0
        else:
            cumulative_error = min(abs((prediction - cumulative_avg) / cumulative_avg) * 100.0, 35.0)
        item = dict(item)
        item.update(
            {
                "rank": idx,
                "baseline": _round_money(baseline),
                "prediction": _round_money(prediction),
                "cumulative_avg": _round_money(cumulative_avg),
                "cumulative_error": cumulative_error,
                "cumulative_error_pct": cumulative_error,
                "baseline_sales": _round_money(baseline),
                "prediction_sales": _round_money(prediction),
                "cumulative_average": _round_money(cumulative_avg),
            }
        )
        enriched.append(item)
    return enriched


def _build_prediction_detail_payload(data: dict) -> dict:
    return build_task2_frontend_payload(data)


def get_prediction_result_payload(store_id: str, *, predictions_root: Path):
    result_file = predictions_root / f"{store_id}.json"
    if not result_file.exists():
        raise HTTPException(status_code=404, detail=f"未找到店铺 {store_id} 的预测结果")
    try:
        with open(result_file, "r", encoding="utf-8") as f:
            return _build_prediction_detail_payload(json.load(f))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取预测结果失败: {exc}") from exc


def list_prediction_results_payload(*, limit: int, offset: int, predictions_root: Path):
    try:
        if not predictions_root.exists():
            return []

        json_files = sorted(
            predictions_root.glob("*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True,
        )
        paginated_files = json_files[offset : offset + limit]

        predictions = []
        for file_path in paginated_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                predictions.append(_build_prediction_list_item(data))
            except Exception as exc:
                log_error(f"读取文件 {file_path} 失败: {exc}")
                continue

        return predictions
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"获取预测结果列表失败: {exc}") from exc


def delete_prediction_result_payload(store_id: str, *, predictions_root: Path):
    result_file = predictions_root / f"{store_id}.json"
    if not result_file.exists():
        raise HTTPException(status_code=404, detail=f"未找到店铺 {store_id} 的预测结果")

    try:
        with open(result_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取预测结果失败: {exc}") from exc

    def _unlink_file(path_str: str | None):
        if not path_str:
            return
        path = Path(path_str)
        if path.exists() and path.is_file():
            path.unlink()

    def _remove_dir(path_str: str | None):
        if not path_str:
            return
        path = Path(path_str)
        if path.exists() and path.is_dir():
            shutil.rmtree(path)

    prediction_info = data.get("prediction_info", {}) if isinstance(data, dict) else {}
    selection_artifacts = data.get("selection_artifacts", {}) if isinstance(data, dict) else {}
    satellite_image = prediction_info.get("satellite_image") if isinstance(prediction_info, dict) else None

    _unlink_file(satellite_image)
    _unlink_file(selection_artifacts.get("target_store_json"))
    _unlink_file(selection_artifacts.get("similar_stores_json"))
    _remove_dir(str(predictions_root / "artifacts" / store_id))

    result_file.unlink()

    return {
        "store_id": store_id,
        "deleted": True,
    }
