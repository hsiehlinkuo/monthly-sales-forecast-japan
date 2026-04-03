from datetime import datetime


def transform_report_to_frontend_format(raw_data: dict) -> dict:
    """将后端预测报告格式转换为前端期望格式。"""
    if raw_data.get("status") == "generating":
        return raw_data

    store_id = raw_data.get("shop_id", "")
    store_name = raw_data.get("shop_name", "")
    reflection_metrics = raw_data.get("predict_reflection_metrics", {})
    error_metrics = {
        "mae": reflection_metrics.get("mae", 0.0),
        "mape": reflection_metrics.get("mape", 0.0),
        "wmape": reflection_metrics.get("wmape", 0.0),
    }

    reflection_reasoning_by_month = {}
    for item in raw_data.get("predict_results_with_reflection", []):
        month = item.get("next_month") or item.get("month") or ""
        month = str(month)
        if not month:
            continue
        reasoning = item.get("reasoning") or []
        if reasoning:
            reflection_reasoning_by_month[month] = reasoning

    monthly_data = []
    sales_results = raw_data.get("predict_results_with_sales", [])
    for item in sales_results:
        month = item.get("next_month") or item.get("month") or ""
        month = str(month)
        reasoning = reflection_reasoning_by_month.get(month) or [
            f"Predicted level: {item.get('predicted_level', 0)}"
        ]
        monthly_data.append(
            {
                "month": month,
                "predictionSales": item.get("predicted_sales", 0),
                "actualSales": item.get("actual_sales"),
                "reasoning": reasoning,
            }
        )

    if not monthly_data:
        for item in raw_data.get("predict_results_with_reflection", []):
            month = item.get("next_month") or item.get("month") or ""
            monthly_data.append(
                {
                    "month": str(month),
                    "predictionSales": item.get("predicted_level", 0) * 400000,
                    "actualSales": item.get("actual_level", 0) * 400000
                    if item.get("actual_level")
                    else None,
                    "reasoning": item.get("reasoning", []),
                }
            )

    return {
        "storeId": store_id,
        "storeName": store_name,
        "errorMetrics": error_metrics,
        "monthlyData": monthly_data,
        "generatedAt": datetime.now().isoformat(),
    }


def transform_report_format(raw_data: dict) -> dict:
    """将原始报告格式转换为API格式。"""
    if raw_data.get("status") == "generating":
        return raw_data

    def ensure_str(value):
        if value is None:
            return None
        return str(value)

    def ensure_int(value):
        if value is None:
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None

    def ensure_float(value):
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    def convert_train_result(item):
        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "actual_level": ensure_int(item.get("actual_level")),
            "error": ensure_int(item.get("error")),
            "is_correct": item.get("is_correct"),
        }

    def convert_predict_initial(item):
        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "reasoning": item.get("reasoning", []),
            "actual_level": ensure_int(item.get("actual_level")),
        }

    def convert_predict_reflection(item):
        raw_resp = item.get("raw_response", {})
        if isinstance(raw_resp, dict):
            if raw_resp.get("parse_error"):
                converted_raw = {
                    "next_month": None,
                    "sales_level_in_the_next_month": None,
                    "reasoning_of_the_sales_in_the_next_month": [],
                    "raw_response": raw_resp.get("raw_response", ""),
                    "parse_error": True,
                }
            else:
                converted_raw = {
                    "next_month": ensure_str(
                        raw_resp.get("next month") or raw_resp.get("next_month")
                    ),
                    "sales_level_in_the_next_month": ensure_int(
                        raw_resp.get("sales level in the next month")
                        or raw_resp.get("sales_level_in_the_next_month")
                    ),
                    "reasoning_of_the_sales_in_the_next_month": raw_resp.get(
                        "reasoning of the sales in the next month", []
                    )
                    or raw_resp.get("reasoning_of_the_sales_in_the_next_month", []),
                    "raw_response": raw_resp.get("raw_response"),
                    "parse_error": raw_resp.get("parse_error", False),
                }
        else:
            converted_raw = None

        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "reasoning": item.get("reasoning", []),
            "actual_level": ensure_int(item.get("actual_level")),
            "raw_response": converted_raw,
        }

    def convert_predict_sales(item):
        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "actual_level": ensure_int(item.get("actual_level")),
            "predicted_sales": ensure_float(item.get("predicted_sales")),
            "actual_sales": ensure_float(item.get("actual_sales")),
            "actual_sales_from_level": ensure_float(item.get("actual_sales_from_level")),
        }

    def fill_empty_metrics(metrics_dict):
        if not metrics_dict or not isinstance(metrics_dict, dict) or len(metrics_dict) == 0:
            return {
                "count": 0,
                "qwk": 0.0,
                "accuracy": 0.0,
                "mae": 0.0,
                "mape": 0.0,
                "wmape": 0.0,
            }
        return {
            "count": metrics_dict.get("count", 0),
            "qwk": metrics_dict.get("qwk", 0.0),
            "accuracy": metrics_dict.get("accuracy", 0.0),
            "mae": metrics_dict.get("mae", 0.0),
            "mape": metrics_dict.get("mape", 0.0),
            "wmape": metrics_dict.get("wmape", 0.0),
        }

    if "train_metrics" in raw_data and isinstance(raw_data["train_metrics"], dict):
        train_results = [convert_train_result(item) for item in raw_data.get("train_results", [])]
        predict_results_initial = [
            convert_predict_initial(item) for item in raw_data.get("predict_results_initial", [])
        ]
        predict_results_with_reflection = [
            convert_predict_reflection(item)
            for item in raw_data.get("predict_results_with_reflection", [])
        ]
        predict_results_with_sales = [
            convert_predict_sales(item) for item in raw_data.get("predict_results_with_sales", [])
        ]

        return {
            "shop_id": raw_data.get("shop_id", ""),
            "shop_name": raw_data.get("shop_name", ""),
            "train_metrics": fill_empty_metrics(raw_data.get("train_metrics", {})),
            "predict_initial_metrics": fill_empty_metrics(
                raw_data.get("predict_initial_metrics", {})
            ),
            "predict_reflection_metrics": fill_empty_metrics(
                raw_data.get("predict_reflection_metrics", {})
            ),
            "train_results": train_results,
            "predict_results_initial": predict_results_initial,
            "predict_results_with_reflection": predict_results_with_reflection,
            "predict_results_with_sales": predict_results_with_sales,
        }

    summary = raw_data.get("summary", {})
    metrics = raw_data.get("metrics", {})
    train_metrics_data = metrics.get("train", {})
    predict_initial_metrics_data = metrics.get("predict_initial", {})
    predict_reflection_metrics_data = metrics.get("predict_with_reflection", {})

    train_metrics = {
        "count": summary.get("train_samples", 0),
        "qwk": train_metrics_data.get("qwk", summary.get("train_qwk", 0.0)),
        "accuracy": train_metrics_data.get("accuracy", summary.get("train_accuracy", 0.0)),
        "mae": train_metrics_data.get("mae", 0.0),
        "mape": train_metrics_data.get("mape", 0.0),
        "wmape": train_metrics_data.get("wmape", 0.0),
    }
    predict_initial_metrics = {
        "count": summary.get("predict_samples", 0),
        "qwk": predict_initial_metrics_data.get(
            "qwk", summary.get("predict_initial_qwk", 0.0)
        ),
        "accuracy": predict_initial_metrics_data.get("accuracy", 0.0),
        "mae": predict_initial_metrics_data.get("mae", 0.0),
        "mape": predict_initial_metrics_data.get("mape", 0.0),
        "wmape": predict_initial_metrics_data.get("wmape", 0.0),
    }
    predict_reflection_metrics = {
        "count": summary.get("predict_samples", 0),
        "qwk": predict_reflection_metrics_data.get(
            "qwk", summary.get("predict_reflection_qwk", 0.0)
        ),
        "accuracy": predict_reflection_metrics_data.get("accuracy", 0.0),
        "mae": predict_reflection_metrics_data.get("mae", 0.0),
        "mape": predict_reflection_metrics_data.get("mape", 0.0),
        "wmape": predict_reflection_metrics_data.get("wmape", 0.0),
    }

    train_results = [convert_train_result(item) for item in raw_data.get("train_results", [])]
    predict_results = raw_data.get("predict_results", {})
    predict_results_initial = [
        convert_predict_initial(item) for item in predict_results.get("initial", [])
    ]
    predict_results_with_reflection = [
        convert_predict_reflection(item) for item in predict_results.get("with_reflection", [])
    ]

    return {
        "shop_id": raw_data.get("shop_id", ""),
        "shop_name": raw_data.get("shop_name", ""),
        "train_metrics": train_metrics,
        "predict_initial_metrics": predict_initial_metrics,
        "predict_reflection_metrics": predict_reflection_metrics,
        "train_results": train_results,
        "predict_results_initial": predict_results_initial,
        "predict_results_with_reflection": predict_results_with_reflection,
        "predict_results_with_sales": [],
    }
