import json
from pathlib import Path

from fastapi import HTTPException

from api.logger import log_error


def _safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None:
            return float(default)
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _normalize_location(location: dict) -> dict:
    if not isinstance(location, dict):
        return {"latitude": 0.0, "longitude": 0.0}
    return {
        "latitude": _safe_float(location.get("latitude", location.get("lat"))),
        "longitude": _safe_float(location.get("longitude", location.get("lon"))),
    }


def _build_prediction_list_item(data: dict) -> dict:
    prediction_info = data.get("prediction_info", {}) if isinstance(data, dict) else {}
    prediction_results = data.get("prediction_results", {}) if isinstance(data, dict) else {}
    input_data = data.get("input_data", {}) if isinstance(data, dict) else {}

    location = _normalize_location(input_data.get("location", {}))
    characteristics = input_data.get("characteristics", {})

    return {
        "store_id": str(prediction_info["store_id"]),
        "prediction_time": str(prediction_info["prediction_time"]),
        "top1_prediction": _safe_float(prediction_results.get("top1_prediction")),
        "location": location,
        "store_location": (
            characteristics.get("store_location")
            if isinstance(characteristics, dict)
            else None
        ),
    }


def get_prediction_result_payload(store_id: str, *, predictions_root: Path):
    result_file = predictions_root / f"{store_id}.json"
    if not result_file.exists():
        raise HTTPException(status_code=404, detail=f"未找到店铺 {store_id} 的预测结果")
    try:
        with open(result_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取预测结果失败: {exc}") from exc


def list_prediction_results_payload(*, limit: int, offset: int, predictions_root: Path):
    try:
        if not predictions_root.exists():
            return {"total": 0, "limit": limit, "offset": offset, "predictions": []}

        json_files = sorted(
            predictions_root.glob("*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True,
        )
        total = len(json_files)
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

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "predictions": predictions,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"获取预测结果列表失败: {exc}") from exc
