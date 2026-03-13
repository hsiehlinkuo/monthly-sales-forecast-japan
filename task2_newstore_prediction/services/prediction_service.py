import numpy as np
from datetime import datetime
from typing import List
import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from ..models.store import NewStoreRequest, StoreVector, PredictionResult
from .satellite_service import SatelliteImageService
from .clip_service import CLIPEmbeddingService
from .faiss_service import FAISSVectorService
from .llm_service import LLMPredictionService
import json


# 创建线程池用于CPU密集型任务
_executor = ThreadPoolExecutor(max_workers=4)


class NewStorePredictionService:
    """新店铺预测服务"""

    def __init__(
        self,
        mapbox_token: str,
        openai_api_key: str,
        openai_base_url: str,
        openai_model: str,
        faiss_index_path: str = "vector_db/faiss_index.faiss",
        metadata_path: str = "vector_db/store_metadata.csv"
    ):
        """初始化所有服务"""
        self.satellite_service = SatelliteImageService(mapbox_token)
        self.clip_service = CLIPEmbeddingService()
        self.faiss_service = FAISSVectorService(faiss_index_path, metadata_path)
        self.llm_service = LLMPredictionService(openai_api_key, openai_base_url, openai_model)
        """初始化所有服务"""
        self.satellite_service = SatelliteImageService(mapbox_token)
        self.clip_service = CLIPEmbeddingService()
        self.faiss_service = FAISSVectorService(faiss_index_path, metadata_path)
        self.llm_service = LLMPredictionService(openai_api_key, openai_base_url, openai_model)

    def generate_store_id(self) -> str:
        """生成新店铺ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"NS_{timestamp}"

    def extract_poi_features(self, poi_counts: dict) -> List[float]:
        """
        提取POI特征（10维）

        从前端传入的POI数据中提取特征
        """
        # 前端提供的5个POI维度
        features = [
            float(poi_counts.get("office", 0)),
            float(poi_counts.get("industrial_logistics", 0)),
            float(poi_counts.get("education_culture", 0)),
            float(poi_counts.get("tourism", 0)),
            float(poi_counts.get("retail_dining", 0))
        ]

        # 补齐到10维（添加5个占位符）
        while len(features) < 10:
            features.append(0.0)

        return features[:10]

    def extract_store_attributes(self, characteristics: dict) -> List[float]:
        """
        提取店铺属性特征（4维）+ 位置类型One-Hot（5维）= 9维

        店铺属性（4维）:
        - complex_facilities (複合施設)
        - parking (駐車場)
        - storefront_area (店面面积)
        - rent (租金)
        
        位置类型One-Hot（5维）:
        - 駅前, 商店街, オフイス, 郊外, 住宅
        """
        complex_facilities = characteristics.get("complex_facilities", "No")
        parking = characteristics.get("parking", "No")
        storefront_area = characteristics.get("storefront_area", 0)
        rent = characteristics.get("rent", 0)
        store_location = characteristics.get("store_location", "other")

        # 将Yes/No字符串转换为1.0/0.0
        complex_value = 1.0 if complex_facilities == "Yes" else 0.0
        parking_value = 1.0 if parking == "Yes" else 0.0

        # 店铺属性（4维）
        attributes = [
            complex_value,
            parking_value,
            float(storefront_area) / 1000.0,  # 归一化
            float(rent) / 10000.0,  # 归一化
        ]
        
        # 位置类型One-Hot编码（5维）
        location_onehot = self._encode_location_type_onehot(store_location)
        
        # 合并：4维属性 + 5维位置 = 9维
        return attributes + location_onehot

    def _encode_location_type_onehot(self, location: str) -> List[float]:
        """
        One-Hot编码位置类型（5维）
        
        位置类型顺序: [駅前, 商店街, オフイス, 郊外, 住宅]
        
        Args:
            location: 位置类型（日文或英文）
            
        Returns:
            5维One-Hot向量，例如：
            - "駅前" → [1, 0, 0, 0, 0]
            - "商店街" → [0, 1, 0, 0, 0]
            - "other" → [0, 0, 0, 0, 0]（全0表示未知类型）
        """
        # 定义位置类型顺序
        location_types = ["駅前", "商店街", "オフイス", "郊外", "住宅"]
        
        # 前端英文到日文的映射
        location_map = {
            "Station Front": "駅前",
            "station": "駅前",
            "Shopping Street": "商店街",
            "shopping_street": "商店街",
            "Office": "オフイス",
            "office": "オフイス",
            "Suburban": "郊外",
            "suburban": "郊外",
            "Residential": "住宅",
            "residential": "住宅",
            # 日文直接映射
            "駅前": "駅前",
            "商店街": "商店街",
            "オフイス": "オフイス",
            "郊外": "郊外",
            "住宅": "住宅"
        }
        
        # 转换为日文
        location_jp = location_map.get(location, None)
        
        # One-Hot编码
        encoding = [0.0] * 5
        if location_jp and location_jp in location_types:
            idx = location_types.index(location_jp)
            encoding[idx] = 1.0
        
        return encoding

    async def predict(self, request_data: dict) -> PredictionResult:
        """
        完整的预测流程（异步优化版本）

        Args:
            request_data: 前端请求数据（已转换格式）

        Returns:
            预测结果
        """
        loop = asyncio.get_event_loop()
        
        print("\n" + "=" * 70)
        print("开始新店铺预测流程")
        print("=" * 70)
        
        # 1. 生成店铺ID
        print("\n[1/7] 生成新店铺ID...")
        store_id = self.generate_store_id()
        print(f"  ✓ 店铺ID: {store_id}")

        # 2. 下载卫星图（IO密集型，在线程池中执行）
        print(f"\n[2/7] 下载卫星图像...")
        print(f"  位置: ({request_data['lat']:.4f}, {request_data['lon']:.4f})")
        print(f"  配置: zoom=16, size=1280x1280, style=satellite-streets-v12")
        satellite_image_path = await loop.run_in_executor(
            _executor,
            self.satellite_service.download_satellite_image,
            request_data["lat"],
            request_data["lon"],
            store_id
        )
        print(f"  ✓ 卫星图已保存: {satellite_image_path}")

        # 3. 生成图像embedding（CPU密集型，在线程池中执行）
        print(f"\n[3/7] 使用CLIP模型生成图像embedding...")
        print(f"  模型: openai/clip-vit-base-patch32")
        image_embedding = await loop.run_in_executor(
            _executor,
            self.clip_service.get_image_embedding,
            satellite_image_path
        )
        print(f"  ✓ 生成512维图像向量")

        # 4. 提取POI特征和店铺属性（轻量级，直接执行）
        print(f"\n[4/7] 提取店铺特征...")
        poi_features = self.extract_poi_features(request_data.get("poi_counts", {}))
        store_attributes = self.extract_store_attributes(request_data)
        print(f"  ✓ POI特征: 10维")
        print(f"  ✓ 店铺属性: 9维 (4维属性 + 5维位置One-Hot)")

        # 5. 构建完整向量 (531维)
        print(f"\n[5/7] 构建完整特征向量...")
        full_vector = np.concatenate([
            image_embedding,  # 512维
            poi_features,     # 10维
            store_attributes  # 9维 (4+5)
        ])
        print(f"  ✓ 完整向量: {len(full_vector)}维 (512+10+9)")

        # 6. FAISS搜索相似店铺（CPU密集型，在线程池中执行）
        print(f"\n[6/7] FAISS向量搜索相似店铺...")
        store_location = request_data.get("store_location")
        print(f"  筛选条件: store_location={store_location}")
        print(f"  搜索Top 5相似店铺...")
        similar_stores = await loop.run_in_executor(
            _executor,
            self.faiss_service.search_similar_stores,
            full_vector,
            store_location,
            5
        )
        print(f"  ✓ 找到{len(similar_stores)}个相似店铺:")
        for i, store in enumerate(similar_stores, 1):
            print(f"    [{i}] {store.store_name} (相似度: {store.similarity_score:.3f}, 销售额: ¥{store.avg_sales:,.0f})")

        # 7. LLM预测（IO密集型，在线程池中执行）
        print(f"\n[7/7] LLM预测销售额...")
        print(f"  模型: gpt-4o")
        print(f"  策略: 串行调用，逐个预测Top5相似店铺")
        llm_result = await loop.run_in_executor(
            _executor,
            self.llm_service.predict_sales,
            satellite_image_path,
            request_data,
            similar_stores
        )

        # 8. 解析所有LLM输出并更新similar_stores
        print(f"\n[8/8] 解析LLM预测结果...")
        all_predictions = []
        all_reasoning = []

        for i, pred in enumerate(llm_result["predictions"]):
            parsed = self._parse_llm_output(pred["prediction_text"])
            if parsed.get("top1_prediction"):
                # 更新对应的similar_store的predicted_sales
                similar_stores[i].predicted_sales = parsed["top1_prediction"]

                all_predictions.append({
                    "rank": i + 1,
                    "reference_store": pred["reference_store"],
                    "reference_sales": pred["reference_sales"],
                    "similarity_score": pred["similarity_score"],
                    "predicted_sales": parsed["top1_prediction"],
                    "reasoning": parsed.get("reasoning", "")
                })
                all_reasoning.append(f"[Rank {i+1}] Based on {pred['reference_store']}: {parsed.get('reasoning', '')}")
                print(f"  ✓ [{i+1}] {pred['reference_store']}: 预测销售额 ¥{parsed['top1_prediction']:,.0f}")

        # 计算累积平均值（Cumulative Average）
        print(f"\n计算Top-K累积平均预测...")
        if all_predictions:
            # 按rank排序（已经是排序的）
            cumulative_predictions = []
            for i in range(len(all_predictions)):
                # 计算前i+1个预测的平均值
                cumulative_avg = np.mean([p["predicted_sales"] for p in all_predictions[:i+1]])
                cumulative_predictions.append(cumulative_avg)

            # Top-K平均值就是累积平均值
            top1_pred = cumulative_predictions[0] if len(cumulative_predictions) >= 1 else similar_stores[0].avg_sales
            top2_avg = cumulative_predictions[1] if len(cumulative_predictions) >= 2 else top1_pred
            top3_avg = cumulative_predictions[2] if len(cumulative_predictions) >= 3 else top2_avg
            top4_avg = cumulative_predictions[3] if len(cumulative_predictions) >= 4 else top3_avg
            top5_avg = cumulative_predictions[4] if len(cumulative_predictions) >= 5 else top4_avg

            combined_reasoning = "\n\n".join(all_reasoning)
            
            print(f"  ✓ Top1预测: ¥{top1_pred:,.0f}")
            print(f"  ✓ Top2平均: ¥{top2_avg:,.0f}")
            print(f"  ✓ Top3平均: ¥{top3_avg:,.0f}")
            print(f"  ✓ Top4平均: ¥{top4_avg:,.0f}")
            print(f"  ✓ Top5平均: ¥{top5_avg:,.0f}")
        else:
            # 回退到相似店铺的平均销量
            weighted_prediction = similar_stores[0].avg_sales
            top1_pred = similar_stores[0].avg_sales
            top2_avg = np.mean([s.avg_sales for s in similar_stores[:2]])
            top3_avg = np.mean([s.avg_sales for s in similar_stores[:3]])
            top4_avg = np.mean([s.avg_sales for s in similar_stores[:4]])
            top5_avg = np.mean([s.avg_sales for s in similar_stores[:5]])
            combined_reasoning = "LLM prediction failed, using similarity-based baseline."
            
            print(f"  ⚠ LLM预测失败，使用相似店铺平均值作为基准")
            print(f"  ✓ Top1预测: ¥{top1_pred:,.0f}")
            print(f"  ✓ Top2平均: ¥{top2_avg:,.0f}")
            print(f"  ✓ Top3平均: ¥{top3_avg:,.0f}")
            print(f"  ✓ Top4平均: ¥{top4_avg:,.0f}")
            print(f"  ✓ Top5平均: ¥{top5_avg:,.0f}")

        # 9. 构建最终结果
        print(f"\n" + "=" * 70)
        print(f"预测完成！新店铺ID: {store_id}")
        print(f"=" * 70)
        
        result = PredictionResult(
            new_store_id=store_id,
            top1_prediction=top1_pred,
            top2_avg=top2_avg,
            top3_avg=top3_avg,
            top4_avg=top4_avg,
            top5_avg=top5_avg,
            similar_stores=similar_stores,  # 包含predicted_sales字段
            reasoning=combined_reasoning
        )

        # 10. 保存预测结果到文件
        self._save_prediction_result(result, request_data, satellite_image_path)

        return result

    def _parse_llm_output(self, llm_text: str) -> dict:
        """
        解析LLM输出的JSON

        新格式:
        {
          "reasoning for the monthly average sales of the new store": [...],
          "predicted monthly average sales of the new store": 7750000
        }
        """
        try:
            # 尝试提取JSON部分
            start = llm_text.find("{")
            end = llm_text.rfind("}") + 1
            if start != -1 and end > start:
                json_str = llm_text[start:end]
                parsed = json.loads(json_str)

                # 转换新格式到内部格式
                result = {}

                # 提取预测值
                predicted_sales = parsed.get("predicted monthly average sales of the new store")
                if predicted_sales:
                    result["top1_prediction"] = float(predicted_sales)

                # 提取推理过程
                reasoning = parsed.get("reasoning for the monthly average sales of the new store", [])
                if isinstance(reasoning, list):
                    result["reasoning"] = " ".join(reasoning)
                elif isinstance(reasoning, str):
                    result["reasoning"] = reasoning
                else:
                    result["reasoning"] = ""

                return result

        except Exception as e:
            print(f"解析LLM输出失败: {e}")
            print(f"原始输出: {llm_text[:500]}")

        return {}

    def _save_prediction_result(self, result: PredictionResult, request_data: dict, satellite_image_path: str):
        """
        保存预测结果到JSON文件
        
        Args:
            result: 预测结果对象
            request_data: 转换后的请求数据（扁平化格式）
            satellite_image_path: 卫星图路径
        """
        try:
            # 创建results目录
            results_dir = Path("results/task2_predictions")
            results_dir.mkdir(parents=True, exist_ok=True)
            
            # 从扁平化数据重建结构化数据（直接使用request_data中的值）
            characteristics = {
                "population": request_data.get("population"),
                "store_location": request_data.get("store_location"),
                "store_type": request_data.get("store_type"),
                "complex_facilities": request_data.get("complex_facilities"),
                "parking": request_data.get("parking"),
                "storefront_area": request_data.get("storefront_area"),
                "rent": request_data.get("rent")
            }
            
            # POI数据：request_data中的键是转换后的格式（带下划线）
            poi_counts_raw = request_data.get("poi_counts", {})
            poi_counts = {
                "office": poi_counts_raw.get("office", 0),
                "industrial_logistics": poi_counts_raw.get("industrial_logistics", 0),
                "education_culture": poi_counts_raw.get("education_culture", 0),
                "tourism": poi_counts_raw.get("tourism", 0),
                "retail_dining": poi_counts_raw.get("retail_dining", 0)
            }
            
            # 构建保存数据
            save_data = {
                "prediction_info": {
                    "store_id": result.new_store_id,
                    "prediction_time": datetime.now().isoformat(),
                    "satellite_image": satellite_image_path
                },
                "input_data": {
                    "location": {
                        "latitude": request_data.get("lat"),
                        "longitude": request_data.get("lon")
                    },
                    "characteristics": characteristics,
                    "poi_counts": poi_counts
                },
                "prediction_results": {
                    "top1_prediction": float(result.top1_prediction),
                    "top2_avg": float(result.top2_avg),
                    "top3_avg": float(result.top3_avg),
                    "top4_avg": float(result.top4_avg),
                    "top5_avg": float(result.top5_avg)
                },
                "similar_stores": [
                    {
                        "rank": i + 1,
                        "store_id": store.store_id,
                        "store_name": store.store_name,
                        "similarity_score": float(store.similarity_score),
                        "actual_avg_sales": float(store.avg_sales),
                        "predicted_sales": float(store.predicted_sales) if store.predicted_sales else None,
                        "location": {
                            "store_location": store.store_location,
                            "store_type": store.store_type,
                            "population": store.population
                        },
                        "attributes": {
                            "complex_facilities": store.complex_facilities,
                            "parking": store.parking,
                            "storefront_area": float(store.storefront_area) if store.storefront_area else None,
                            "rent": float(store.rent) if store.rent else None
                        },
                        "poi_counts": {
                            "office": store.poi_office,
                            "industrial": store.poi_industrial,
                            "education": store.poi_education,
                            "retail": store.poi_retail,
                            "tourism": store.poi_tourism
                        }
                    }
                    for i, store in enumerate(result.similar_stores)
                ],
                "reasoning": result.reasoning
            }
            
            # 保存到文件
            output_file = results_dir / f"{result.new_store_id}.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
            
            print(f"\n✓ 预测结果已保存: {output_file}")
            
        except Exception as e:
            print(f"\n⚠️  保存预测结果失败: {e}")
            import traceback
            traceback.print_exc()
            # 不抛出异常，避免影响主流程

