"""
业务逻辑服务层
这里实现了API的核心业务逻辑，需要根据实际数据源进行调整
"""
import json
import os
import subprocess
import threading
import asyncio
from typing import List, Optional, Dict
from datetime import datetime
from pathlib import Path
import pandas as pd

from .models import (
    Store,
    PredictionReport,
    NewStoreRequest,
    NewStoreResponse,
    PredictNewStoreRequest,
    PredictNewStoreResponse,
    SimilarStore,
    Metrics,
    TrainResult,
    PredictResultInitial,
    PredictResultWithReflection,
    PredictResultWithSales
)

# 项目根目录 - 使用绝对路径确保在任何工作目录下都能正确找到
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = PROJECT_ROOT / "data"
RESULTS_ROOT = PROJECT_ROOT / "results"
REFLECTIONS_ROOT = RESULTS_ROOT / "reflections"
PREDICTIONS_ROOT = RESULTS_ROOT / "predictions"

# 确保目录存在
PREDICTIONS_ROOT.mkdir(parents=True, exist_ok=True)
REFLECTIONS_ROOT.mkdir(parents=True, exist_ok=True)

print(f"[INFO] PROJECT_ROOT: {PROJECT_ROOT}")
print(f"[INFO] PREDICTIONS_ROOT: {PREDICTIONS_ROOT}")

# 用于跟踪正在生成的报告
generating_reports = {}
generating_lock = threading.Lock()

# 导入任务1的API适配器
try:
    import sys
    sys.path.insert(0, str(PROJECT_ROOT / "task1_monthly_prediction"))
    from task1_monthly_prediction.api_adapter import run_prediction_async, quick_predict_async
    TASK1_AVAILABLE = True
except ImportError as e:
    print(f"警告: 无法导入任务1模块: {e}")
    TASK1_AVAILABLE = False


# ==================== 数据加载辅助函数 ====================

def load_shop_info() -> dict:
    """从人流数据CSV加载店铺信息"""
    traffic_csv = DATA_ROOT / "raw" / "traffic" / "matched_with_meshdata_results.csv"
    
    if not traffic_csv.exists():
        # 如果文件不存在，返回示例数据
        return {
            "330155": {
                "storeId": "330155",
                "storeName": "山陽下市店",
                "latitude": 35.556538,
                "longitude": 139.651388,
                "address": "东京都大田区蒲田5-XX-XX",
                "prefecture": "东京都",
                "city": "大田区"
            },
            "271122": {
                "storeId": "271122",
                "storeName": "布施駅前店",
                "latitude": 34.6643761,
                "longitude": 135.5593888,
                "address": "大阪府东大阪市XX町X-X-X",
                "prefecture": "大阪府",
                "city": "东大阪市"
            }
        }
    
    try:
        df = pd.read_csv(traffic_csv)
        # 去重，只保留每个店铺的第一条记录
        df = df.drop_duplicates(subset=["store_CD"])
        
        shops = {}
        for _, row in df.iterrows():
            store_id = str(int(row["store_CD"]))
            shops[store_id] = {
                "storeId": store_id,
                "storeName": row["store_name"],
                "latitude": float(row["lat"]),
                "longitude": float(row["lon"]),
                "address": None,  # CSV中没有地址信息
                "prefecture": None,
                "city": None
            }
        
        return shops
    except Exception as e:
        print(f"加载店铺信息失败: {e}")
        return {}


def check_has_reflections(store_id: str) -> bool:
    """
    检查店铺是否已有完整的reflection文件
    
    完整的reflection文件应该覆盖所有训练月份（23个月：202204-202402）
    每个月份应该有以下文件之一：
    - {store_id}_{month}_reflection.json（预测错误，有反思）
    - {store_id}_{month}_true.json（预测正确，无需反思）
    
    如果任何月份缺少这两种文件，说明训练不完整，需要从头开始
    """
    if not REFLECTIONS_ROOT.exists():
        return False
    
    # 训练月份列表（与task1_monthly_prediction/config.py保持一致）
    TRAIN_MONTHS = [
        "202204", "202205", "202206", "202207", "202208", "202209",
        "202210", "202211", "202212", "202301", "202302", "202303",
        "202304", "202305", "202306", "202307", "202308", "202309",
        "202310", "202311", "202312", "202401", "202402"
    ]
    
    missing_months = []
    
    # 检查每个训练月份是否都有对应的reflection或true文件
    for month in TRAIN_MONTHS:
        reflection_file = REFLECTIONS_ROOT / f"{store_id}_{month}_reflection.json"
        true_file = REFLECTIONS_ROOT / f"{store_id}_{month}_true.json"
        
        if not reflection_file.exists() and not true_file.exists():
            missing_months.append(month)
    
    if missing_months:
        print(f"店铺 {store_id} 缺少 {len(missing_months)} 个月的训练记录: {missing_months[:5]}{'...' if len(missing_months) > 5 else ''}")
        print(f"  → 需要完整训练")
        return False
    
    print(f"店铺 {store_id} 有完整的训练记录（{len(TRAIN_MONTHS)}个月），可以跳过训练")
    return True


def generate_prediction_report(store_id: str) -> bool:
    """
    调用预测代码生成报告 (通过subprocess,保持向后兼容)
    
    Args:
        store_id: 店铺ID
    
    Returns:
        是否成功生成
    """
    try:
        # 检查是否有reflection文件
        has_reflections = check_has_reflections(store_id)
        
        # 构建命令
        cmd = [
            "python3",
            "task1_monthly_prediction/run.py",
            "--shop-id", store_id
        ]
        
        # 如果有reflection文件，跳过训练
        if has_reflections:
            cmd.append("--skip-train")
            print(f"店铺 {store_id} 已有reflection文件，跳过训练阶段")
        else:
            print(f"店铺 {store_id} 没有reflection文件，执行完整训练")
        
        print(f"执行命令: {' '.join(cmd)}")
        
        # 执行预测脚本（不设置超时，因为预测可能需要很长时间）
        result = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print(f"店铺 {store_id} 预测报告生成成功")
            return True
        else:
            print(f"店铺 {store_id} 预测报告生成失败:")
            print(f"STDOUT: {result.stdout}")
            print(f"STDERR: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"店铺 {store_id} 预测报告生成异常: {e}")
        return False


async def generate_prediction_report_async(store_id: str) -> bool:
    """
    异步调用预测代码生成报告 (直接调用API适配器)
    
    Args:
        store_id: 店铺ID
    
    Returns:
        是否成功生成
    """
    if not TASK1_AVAILABLE:
        print(f"任务1模块不可用，回退到subprocess方式")
        # 在线程池中运行subprocess版本
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, generate_prediction_report, store_id)
    
    try:
        # 检查是否有reflection文件
        has_reflections = check_has_reflections(store_id)
        
        print(f"开始异步预测: 店铺 {store_id}")
        if has_reflections:
            print(f"店铺 {store_id} 已有reflection文件，跳过训练阶段")
        else:
            print(f"店铺 {store_id} 没有reflection文件，执行完整训练")
        
        # 直接调用API适配器
        evaluation = await quick_predict_async(
            shop_id=store_id,
            skip_train=has_reflections
        )
        
        if evaluation:
            print(f"店铺 {store_id} 预测报告生成成功")
            
            # 保存evaluation文件
            PREDICTIONS_ROOT.mkdir(parents=True, exist_ok=True)
            eval_path = PREDICTIONS_ROOT / f"{store_id}_evaluation.json"
            
            with open(eval_path, "w", encoding="utf-8") as f:
                json.dump(evaluation, f, ensure_ascii=False, indent=2, default=str)
            
            return True
        else:
            print(f"店铺 {store_id} 预测报告生成失败")
            return False
            
    except Exception as e:
        print(f"店铺 {store_id} 预测报告生成异常: {e}")
        import traceback
        traceback.print_exc()
        return False


def load_prediction_report(store_id: str, auto_generate: bool = True) -> Optional[dict]:
    """
    加载预测报告，如果不存在则自动生成
    
    Args:
        store_id: 店铺ID
        auto_generate: 是否自动生成报告（默认True）
    
    Returns:
        预测报告数据，如果失败返回None
    """
    try:
        evaluation_path = PREDICTIONS_ROOT / f"{store_id}_evaluation.json"
        annual_report_path = PREDICTIONS_ROOT / f"{store_id}_annual_report.json"
        
        # 优先使用evaluation文件
        report_path = evaluation_path if evaluation_path.exists() else annual_report_path
        
        # 如果报告存在，直接加载
        if report_path.exists():
            try:
                with open(report_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return transform_report_format(data)
            except Exception as e:
                print(f"加载预测报告失败 {store_id}: {e}")
                import traceback
                traceback.print_exc()
                # 如果加载失败，尝试重新生成
                if auto_generate:
                    print(f"尝试重新生成报告...")
                else:
                    return None
        
        # 如果报告不存在且允许自动生成
        if auto_generate:
            # 检查是否正在生成
            with generating_lock:
                if store_id in generating_reports:
                    # 正在生成中，返回状态信息
                    return {
                        "shop_id": store_id,
                        "shop_name": "生成中...",
                        "status": "generating",
                        "message": "预测报告正在生成中，请稍后再试"
                    }
                
                # 标记为正在生成
                generating_reports[store_id] = datetime.now()
            
            try:
                # 生成报告
                print(f"店铺 {store_id} 的预测报告不存在，开始生成...")
                success = generate_prediction_report(store_id)
                
                if success:
                    # 重新加载生成的报告
                    if report_path.exists():
                        with open(report_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            return transform_report_format(data)
                    else:
                        print(f"报告生成成功但文件不存在: {report_path}")
                        return None
                else:
                    print(f"店铺 {store_id} 预测报告生成失败")
                    return None
                    
            finally:
                # 移除生成标记
                with generating_lock:
                    generating_reports.pop(store_id, None)
        
        return None
        
    except Exception as e:
        print(f"load_prediction_report异常 {store_id}: {e}")
        import traceback
        traceback.print_exc()
        return None


def transform_report_format(raw_data: dict) -> dict:
    """将原始报告格式转换为API格式"""
    # 如果是生成中的状态，直接返回
    if raw_data.get("status") == "generating":
        return raw_data
    
    # 辅助函数：确保字段为字符串类型
    def ensure_str(value):
        if value is None:
            return None
        return str(value)
    
    # 辅助函数：确保字段为整数类型
    def ensure_int(value):
        if value is None:
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None
    
    # 辅助函数：确保字段为浮点数类型
    def ensure_float(value):
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
    
    # 辅助函数：转换训练结果
    def convert_train_result(item):
        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "actual_level": ensure_int(item.get("actual_level")),
            "error": ensure_int(item.get("error")),
            "is_correct": item.get("is_correct")
        }
    
    # 辅助函数：转换初始预测结果
    def convert_predict_initial(item):
        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "reasoning": item.get("reasoning", []),
            "actual_level": ensure_int(item.get("actual_level"))
        }
    
    # 辅助函数：转换反思预测结果
    def convert_predict_reflection(item):
        raw_resp = item.get("raw_response", {})
        
        # 处理raw_response
        if isinstance(raw_resp, dict):
            if raw_resp.get("parse_error"):
                # 解析错误的情况
                converted_raw = {
                    "next_month": None,
                    "sales_level_in_the_next_month": None,
                    "reasoning_of_the_sales_in_the_next_month": [],
                    "raw_response": raw_resp.get("raw_response", ""),
                    "parse_error": True
                }
            else:
                converted_raw = {
                    "next_month": ensure_str(raw_resp.get("next month") or raw_resp.get("next_month")),
                    "sales_level_in_the_next_month": ensure_int(raw_resp.get("sales level in the next month") or raw_resp.get("sales_level_in_the_next_month")),
                    "reasoning_of_the_sales_in_the_next_month": raw_resp.get("reasoning of the sales in the next month", []) or raw_resp.get("reasoning_of_the_sales_in_the_next_month", []),
                    "raw_response": raw_resp.get("raw_response"),
                    "parse_error": raw_resp.get("parse_error", False)
                }
        else:
            converted_raw = None
        
        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "reasoning": item.get("reasoning", []),
            "actual_level": ensure_int(item.get("actual_level")),
            "raw_response": converted_raw
        }
    
    # 辅助函数：转换销量预测结果
    def convert_predict_sales(item):
        return {
            "month": ensure_str(item.get("month")),
            "next_month": ensure_str(item.get("next_month")),
            "predicted_level": ensure_int(item.get("predicted_level")),
            "actual_level": ensure_int(item.get("actual_level")),
            "predicted_sales": ensure_float(item.get("predicted_sales")),
            "actual_sales": ensure_float(item.get("actual_sales")),
            "actual_sales_from_level": ensure_float(item.get("actual_sales_from_level"))
        }
    
    # 辅助函数：填充空的metrics
    def fill_empty_metrics(metrics_dict):
        """如果metrics是空字典，填充默认值"""
        if not metrics_dict or not isinstance(metrics_dict, dict) or len(metrics_dict) == 0:
            return {
                "count": 0,
                "qwk": 0.0,
                "accuracy": 0.0,
                "mae": 0.0,
                "mape": 0.0,
                "wmape": 0.0
            }
        # 确保所有必需字段都存在
        return {
            "count": metrics_dict.get("count", 0),
            "qwk": metrics_dict.get("qwk", 0.0),
            "accuracy": metrics_dict.get("accuracy", 0.0),
            "mae": metrics_dict.get("mae", 0.0),
            "mape": metrics_dict.get("mape", 0.0),
            "wmape": metrics_dict.get("wmape", 0.0)
        }
    
    # 检查是evaluation格式还是annual_report格式
    if "train_metrics" in raw_data and isinstance(raw_data["train_metrics"], dict):
        # evaluation格式，转换数据类型
        train_results = [convert_train_result(item) for item in raw_data.get("train_results", [])]
        predict_results_initial = [convert_predict_initial(item) for item in raw_data.get("predict_results_initial", [])]
        predict_results_with_reflection = [convert_predict_reflection(item) for item in raw_data.get("predict_results_with_reflection", [])]
        predict_results_with_sales = [convert_predict_sales(item) for item in raw_data.get("predict_results_with_sales", [])]
        
        return {
            "shop_id": raw_data.get("shop_id", ""),
            "shop_name": raw_data.get("shop_name", ""),
            "train_metrics": fill_empty_metrics(raw_data.get("train_metrics", {})),
            "predict_initial_metrics": fill_empty_metrics(raw_data.get("predict_initial_metrics", {})),
            "predict_reflection_metrics": fill_empty_metrics(raw_data.get("predict_reflection_metrics", {})),
            "train_results": train_results,
            "predict_results_initial": predict_results_initial,
            "predict_results_with_reflection": predict_results_with_reflection,
            "predict_results_with_sales": predict_results_with_sales
        }
    
    # annual_report格式，需要转换
    summary = raw_data.get("summary", {})
    metrics = raw_data.get("metrics", {})
    
    # 优先使用metrics中的详细数据
    train_metrics_data = metrics.get("train", {})
    predict_initial_metrics_data = metrics.get("predict_initial", {})
    predict_reflection_metrics_data = metrics.get("predict_with_reflection", {})
    
    train_metrics = {
        "count": summary.get("train_samples", 0),
        "qwk": train_metrics_data.get("qwk", summary.get("train_qwk", 0.0)),
        "accuracy": train_metrics_data.get("accuracy", summary.get("train_accuracy", 0.0)),
        "mae": train_metrics_data.get("mae", 0.0),
        "mape": train_metrics_data.get("mape", 0.0),
        "wmape": train_metrics_data.get("wmape", 0.0)
    }
    
    predict_initial_metrics = {
        "count": summary.get("predict_samples", 0),
        "qwk": predict_initial_metrics_data.get("qwk", summary.get("predict_initial_qwk", 0.0)),
        "accuracy": predict_initial_metrics_data.get("accuracy", 0.0),
        "mae": predict_initial_metrics_data.get("mae", 0.0),
        "mape": predict_initial_metrics_data.get("mape", 0.0),
        "wmape": predict_initial_metrics_data.get("wmape", 0.0)
    }
    
    predict_reflection_metrics = {
        "count": summary.get("predict_samples", 0),
        "qwk": predict_reflection_metrics_data.get("qwk", summary.get("predict_reflection_qwk", 0.0)),
        "accuracy": predict_reflection_metrics_data.get("accuracy", 0.0),
        "mae": predict_reflection_metrics_data.get("mae", 0.0),
        "mape": predict_reflection_metrics_data.get("mape", 0.0),
        "wmape": predict_reflection_metrics_data.get("wmape", 0.0)
    }
    
    # 转换训练结果
    train_results = [convert_train_result(item) for item in raw_data.get("train_results", [])]
    
    # 转换预测结果
    predict_results = raw_data.get("predict_results", {})
    predict_results_initial = [convert_predict_initial(item) for item in predict_results.get("initial", [])]
    predict_results_with_reflection = [convert_predict_reflection(item) for item in predict_results.get("with_reflection", [])]
    
    # 生成销量预测结果（如果有的话）
    predict_results_with_sales = []
    
    return {
        "shop_id": raw_data.get("shop_id", ""),
        "shop_name": raw_data.get("shop_name", ""),
        "train_metrics": train_metrics,
        "predict_initial_metrics": predict_initial_metrics,
        "predict_reflection_metrics": predict_reflection_metrics,
        "train_results": train_results,
        "predict_results_initial": predict_results_initial,
        "predict_results_with_reflection": predict_results_with_reflection,
        "predict_results_with_sales": predict_results_with_sales
    }


# ==================== 店铺管理服务 ====================

def get_all_stores() -> List[Store]:
    """获取所有店铺列表"""
    shop_info = load_shop_info()
    return [Store(**store) for store in shop_info.values()]


def get_store_by_id(store_id: str) -> Optional[Store]:
    """根据店铺ID获取店铺信息"""
    shop_info = load_shop_info()
    store_data = shop_info.get(store_id)
    
    if store_data:
        return Store(**store_data)
    
    return None


def search_stores(keyword: str) -> List[Store]:
    """搜索店铺"""
    shop_info = load_shop_info()
    results = []
    
    keyword_lower = keyword.lower()
    
    for store_data in shop_info.values():
        # 搜索店铺ID、名称、地址、城市（处理None值）
        store_id = str(store_data.get("storeId") or "")
        store_name = str(store_data.get("storeName") or "")
        address = str(store_data.get("address") or "")
        city = str(store_data.get("city") or "")
        
        if (keyword_lower in store_id.lower() or
            keyword_lower in store_name.lower() or
            keyword_lower in address.lower() or
            keyword_lower in city.lower()):
            results.append(Store(**store_data))
    
    return results


# ==================== 预测报告服务 ====================

def get_prediction_report(store_id: str) -> Optional[PredictionReport]:
    """获取店铺预测报告"""
    report_data = load_prediction_report(store_id)
    
    if report_data:
        return PredictionReport(**report_data)
    
    return None


def get_batch_predictions(store_ids: List[str]) -> List[PredictionReport]:
    """批量获取预测报告"""
    reports = []
    
    for store_id in store_ids:
        report = get_prediction_report(store_id)
        if report:
            reports.append(report)
    
    return reports


# ==================== 新店铺预测服务 ====================

# 内存存储（实际应用中应使用数据库）
new_stores_db = {}


def create_new_store(request: NewStoreRequest) -> NewStoreResponse:
    """创建新的店铺位置"""
    # 生成位置ID
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    position_id = f"pos_{timestamp}"
    
    # 计算相似店铺（这里使用简单的示例逻辑）
    similar_stores = find_similar_stores(request.latitude, request.longitude)
    
    # 创建响应
    response = NewStoreResponse(
        positionId=position_id,
        latitude=request.latitude,
        longitude=request.longitude,
        characteristics=request.characteristics,
        poiCounts=request.poiCounts,
        similarStores=similar_stores,
        createdAt=datetime.now().isoformat() + "Z"
    )
    
    # 保存到内存
    new_stores_db[position_id] = response
    
    return response


def find_similar_stores(latitude: float, longitude: float) -> List[SimilarStore]:
    """查找相似店铺（简化版本）"""
    # 实际应用中应该使用更复杂的相似度计算
    # 这里返回示例数据
    return [
        SimilarStore(storeId="330155", similarity=0.85),
        SimilarStore(storeId="271122", similarity=0.78)
    ]


def predict_new_store(position_id: str, request: PredictNewStoreRequest) -> Optional[PredictNewStoreResponse]:
    """为新店铺位置生成销量预测"""
    # 检查位置是否存在
    if position_id not in new_stores_db:
        return None
    
    # 生成预测（这里使用示例数据）
    # 实际应用中应该调用预测模型
    predicted_sales = [
        18000, 17500, 19000, 18500, 20000, 19500,
        21000, 20500, 19000, 18500, 20000, 19500
    ]
    
    monthly_data = []
    for i, sales in enumerate(predicted_sales, 1):
        month = f"2024{i:02d}"
        monthly_data.append({
            "month": month,
            "predictionSales": sales,
            "actualSales": None,
            "reasoning": [f"基于相似店铺的历史数据预测第{i}个月"]
        })
    
    response = PredictNewStoreResponse(
        positionId=position_id,
        predictedSales=predicted_sales,
        confidence=0.82,
        similarStoreIds=["330155", "271122"],
        errorMetrics={
            "mae": 1623.45,
            "mape": 0.0856,
            "wmape": 0.0812
        },
        monthlyData=monthly_data,
        finalPredictionSales=19250.0,
        generatedAt=datetime.now().isoformat() + "Z"
    )
    
    return response
