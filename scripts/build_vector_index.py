#!/usr/bin/env python3
"""
构建FAISS向量索引

此脚本用于预计算所有历史店铺的向量并构建FAISS索引
使用data/raw/satellite中的卫星图像
运行此脚本后，预测时只需计算新店铺的向量，速度提升100x
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
from tqdm import tqdm

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from task2_newstore_prediction.services.clip_service import CLIPEmbeddingService
from task2_newstore_prediction.services.faiss_service import FAISSVectorService
from dotenv import load_dotenv

load_dotenv()


def load_store_data(excel_path: str) -> pd.DataFrame:
    """加载店铺数据"""
    df = pd.read_excel(excel_path)
    print(f"加载了 {len(df)} 个店铺数据")
    return df


def map_satellite_images(df: pd.DataFrame, satellite_dir: str) -> pd.DataFrame:
    """
    映射卫星图路径

    从data/raw/satellite目录中找到对应的卫星图
    """
    print("\n映射卫星图路径...")

    satellite_path = Path(satellite_dir)
    if not satellite_path.exists():
        print(f"错误: 卫星图目录不存在: {satellite_dir}")
        return df

    available_images = {img.stem: str(img) for img in satellite_path.glob("*.png")}

    print(f"找到 {len(available_images)} 张卫星图")

    image_paths = []
    missing_count = 0

    for idx, row in df.iterrows():
        store_id = str(row['store_id'])

        if store_id in available_images:
            image_paths.append(available_images[store_id])
        else:
            print(f"警告: 店铺 {store_id} 没有对应的卫星图")
            image_paths.append(None)
            missing_count += 1

    df['satellite_image_path'] = image_paths

    print(f"成功映射: {len(df) - missing_count} 个")
    print(f"缺失图片: {missing_count} 个")

    return df


def generate_embeddings(df: pd.DataFrame, clip_service: CLIPEmbeddingService) -> np.ndarray:
    """生成所有店铺的CLIP embeddings"""
    print("\n生成CLIP embeddings...")

    embeddings = []
    for idx, row in tqdm(df.iterrows(), total=len(df)):
        image_path = row['satellite_image_path']

        if image_path and Path(image_path).exists():
            try:
                embedding = clip_service.get_image_embedding(image_path)
                embeddings.append(embedding)
            except Exception as e:
                print(f"生成embedding失败 {image_path}: {e}")
                embeddings.append(np.zeros(512))
        else:
            embeddings.append(np.zeros(512))

    return np.array(embeddings)


def extract_poi_features(df: pd.DataFrame) -> np.ndarray:
    """提取POI特征（10维）"""
    print("\n提取POI特征...")

    # Excel中的POI列: 办公、工业物流、教育、商业餐饮、商务游客
    poi_columns = ['办公', '工业物流', '教育', '商业餐饮', '商务游客']
    poi_features = []

    for idx, row in df.iterrows():
        features = []
        for col in poi_columns:
            if col in df.columns:
                val = row[col]
                # 处理可能的NaN值
                features.append(float(val) if pd.notna(val) else 0.0)
            else:
                features.append(0.0)

        # 补齐到10维（添加5个占位符）
        while len(features) < 10:
            features.append(0.0)

        poi_features.append(features[:10])

    return np.array(poi_features)


def extract_store_attributes(df: pd.DataFrame) -> np.ndarray:
    """提取店铺属性（4维）+ 位置类型One-Hot（5维）= 9维"""
    print("\n提取店铺属性...")

    attributes = []
    for idx, row in df.iterrows():
        # 处理布尔值和可能的NaN
        complex_facilities = row.get('複合施設', False)
        parking = row.get('駐車場有無', False)
        storefront_area = row.get('店頭売り場面積', 0)
        rent = row.get('家賃（税抜）', 0)
        location = row.get('店舗立地', 'other')

        # 複合施設: 将字符串转换为布尔值
        if isinstance(complex_facilities, str):
            complex_facilities = complex_facilities in ['有', 'Yes', 'TRUE', '1']
        
        # 駐車場有無: 将字符串转换为布尔值
        if isinstance(parking, str):
            parking = parking in ['有', 'Yes', 'TRUE', '1']

        # 店铺属性（4维）
        attr = [
            1.0 if complex_facilities else 0.0,
            1.0 if parking else 0.0,
            float(storefront_area) / 1000.0 if pd.notna(storefront_area) else 0.0,
            float(rent) / 10000.0 if pd.notna(rent) else 0.0,
        ]
        
        # 位置类型One-Hot编码（5维）
        location_onehot = encode_location_type_onehot(str(location) if pd.notna(location) else 'other')
        
        # 合并：4维 + 5维 = 9维
        attributes.append(attr + location_onehot)

    return np.array(attributes)


def encode_location_type_onehot(location: str) -> list:
    """
    One-Hot编码位置类型（5维）
    
    位置类型顺序: [駅前, 商店街, オフイス, 郊外, 住宅]
    """
    location_types = ["駅前", "商店街", "オフイス", "郊外", "住宅"]
    
    # One-Hot编码
    encoding = [0.0] * 5
    if location in location_types:
        idx = location_types.index(location)
        encoding[idx] = 1.0
    
    return encoding


def build_full_vectors(image_embeddings: np.ndarray, poi_features: np.ndarray,
                       store_attributes: np.ndarray) -> np.ndarray:
    """构建完整的531维向量 (512 CLIP + 10 POI + 9 店铺属性)"""
    print("\n构建完整向量...")
    print(f"  CLIP embeddings维度: {image_embeddings.shape}")
    print(f"  POI features维度: {poi_features.shape}")
    print(f"  Store attributes维度: {store_attributes.shape}")

    full_vectors = np.concatenate([
        image_embeddings,   # 512维
        poi_features,       # 10维
        store_attributes    # 9维 (4维属性 + 5维位置One-Hot)
    ], axis=1)

    print(f"\n  完整向量维度: {full_vectors.shape}")
    print(f"  = CLIP ({image_embeddings.shape[1]}) + POI ({poi_features.shape[1]}) + 店铺属性 ({store_attributes.shape[1]})")
    print(f"  = {image_embeddings.shape[1]} + {poi_features.shape[1]} + {store_attributes.shape[1]} = {full_vectors.shape[1]}")
    print(f"  店铺属性包含: 4维属性 + 5维位置One-Hot")
    return full_vectors


def main():
    """主函数"""
    print("=" * 60)
    print("构建FAISS向量索引")
    print("使用data/raw/satellite中的卫星图像")
    print("=" * 60)

    # 配置
    excel_path = "data/TotalStoreDataTable.xlsx"
    satellite_dir = "data/raw/satellite"
    output_index_path = "vector_db/faiss_index.faiss"
    output_metadata_path = "vector_db/store_metadata.csv"

    # 初始化服务
    print("\n初始化CLIP服务...")
    clip_service = CLIPEmbeddingService()
    faiss_service = FAISSVectorService()

    # 1. 加载店铺数据
    df = load_store_data(excel_path)

    # 2. 映射卫星图路径
    df = map_satellite_images(df, satellite_dir)

    # 3. 生成CLIP embeddings
    image_embeddings = generate_embeddings(df, clip_service)

    # 4. 提取POI特征
    poi_features = extract_poi_features(df)

    # 5. 提取店铺属性
    store_attributes = extract_store_attributes(df)

    # 6. 构建完整向量
    full_vectors = build_full_vectors(image_embeddings, poi_features, store_attributes)

    # 7. 准备完整的元数据（包含所有店铺信息）
    print("\n准备元数据...")
    metadata = pd.DataFrame({
        'store_id': df['store_id'],
        'store_name': df['店铺名'],
        'avg_sales': df['平均销售额'],
        'satellite_image_path': df['satellite_image_path'],
        'store_location': df['店舗立地'] if '店舗立地' in df.columns else None,
        'store_type': df['店舗タイプ'] if '店舗タイプ' in df.columns else None,
        'complex_facilities': df['複合施設'] if '複合施設' in df.columns else None,
        'parking': df['駐車場有無'] if '駐車場有無' in df.columns else None,
        'storefront_area': df['店頭売り場面積'] if '店頭売り場面積' in df.columns else None,
        'rent': df['家賃（税抜）'] if '家賃（税抜）' in df.columns else None,
        'population': df['population'] if 'population' in df.columns else None,
        'poi_office': df['办公'] if '办公' in df.columns else None,
        'poi_industrial': df['工业物流'] if '工业物流' in df.columns else None,
        'poi_education': df['教育'] if '教育' in df.columns else None,
        'poi_commercial': df['商业餐饮'] if '商业餐饮' in df.columns else None,
        'poi_tourism': df['商务游客'] if '商务游客' in df.columns else None
    })
    
    print(f"✓ 元数据包含 {len(metadata.columns)} 列信息")
    print(f"  - 基础信息: store_id, store_name, avg_sales, satellite_image_path")
    print(f"  - 店铺属性: store_location, store_type, complex_facilities, parking, storefront_area, rent")
    print(f"  - POI特征: office, industrial, education, commercial, tourism")
    print(f"  - 人口信息: population")

    # 8. 构建FAISS索引
    print("\n构建FAISS索引...")
    faiss_service.build_index(full_vectors, metadata)

    print(f"\n✓ 索引已保存到: {output_index_path}")
    print(f"✓ 元数据已保存到: {output_metadata_path}")
    print(f"✓ 总共索引了 {len(df)} 个店铺")
    print(f"✓ 使用了 {(image_embeddings != 0).any(axis=1).sum()} 个真实卫星图embedding")
    print("\n索引构建完成！现在可以使用预测API了。")


if __name__ == "__main__":
    main()
