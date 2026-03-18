# -*- coding: utf-8 -*-
"""
数据准备节点

职责：
1. 使用data_check节点传递的shop_id和shop_name
2. 检测各类数据可用性
3. 选择对应的Prompt类型
4. 加载卫星图像
"""
try:
    from state import GraphState, ShopData
    from utils.data_loader import DataLoader
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState, ShopData
    from task1_monthly_prediction.utils.data_loader import DataLoader


def prepare_data(state: GraphState) -> dict:
    """
    数据准备节点
    
    职责：
    1. 使用data_check节点传递的shop_id和shop_name
    2. 检测数据可用性（卫星图像、人流、促销）
    3. 选择对应的Prompt类型
    4. 加载卫星图像
    
    注意：数据检查和生成已在data_check节点完成
    """
    # 从state获取shop信息（由data_check节点设置）
    shop_name = state.get("shop_name")
    shop_id = state.get("shop_id")
    data_report = state.get("data_report")
    
    print(f"\n{'='*50}")
    print(f"[prepare_data] 开始准备店铺数据: {shop_name} ({shop_id})")
    print(f"{'='*50}")
    
    try:
        # 1. 初始化数据加载器
        loader = DataLoader(shop_name)
        
        # 2. 从data_report获取数据可用性（如果有）
        if data_report:
            raw_data = data_report.get("raw", {})
            availability = {
                "satellite": raw_data.get("satellite", {}).get("available", False),
                "traffic": raw_data.get("traffic", {}).get("available", False),
                "promotion": raw_data.get("promotion", {}).get("available", False),
            }
        else:
            # 如果没有data_report，重新检测
            availability = loader.check_availability()
        
        print(f"[prepare_data] 数据可用性: {availability}")
        
        # 3. 检测已有的JSON文件
        # 优先复用data_check阶段的统计，避免重复遍历目录。
        processed_report = data_report.get("processed", {}) if data_report else {}
        sales_json_count = processed_report.get("sales_json", {}).get("count")
        promo_json_count = processed_report.get("promotion_json", {}).get("count")
        sales_parquet_exists = processed_report.get("sales_json", {}).get("parquet", False)
        promo_parquet_exists = processed_report.get("promotion_json", {}).get("parquet", False)

        if sales_json_count is None:
            sales_json_count = len(list(loader.sales_dir.glob("*.json"))) if loader.sales_dir.exists() else 0
        if promo_json_count is None:
            promo_json_count = len(list(loader.promotion_dir.glob("*.json"))) if loader.promotion_dir.exists() else 0
        if not sales_parquet_exists:
            sales_parquet_exists = loader.sales_parquet_path.exists()
        if not promo_parquet_exists:
            promo_parquet_exists = loader.promotion_parquet_path.exists()
        print(f"[prepare_data] 已有销量JSON文件: {sales_json_count}个")
        print(f"[prepare_data] 已有促销JSON文件: {promo_json_count}个")
        print(f"[prepare_data] 销量Parquet: {'✓' if sales_parquet_exists else '✗'}")
        print(f"[prepare_data] 促销Parquet: {'✓' if promo_parquet_exists else '✗'}")
        
        if sales_json_count == 0 and not sales_parquet_exists:
            print(f"[prepare_data] 警告: 未找到销量JSON文件")
            return {"error": f"未找到店铺 {shop_name} 的销量JSON文件"}
        
        # 4. 选择Prompt类型
        prompt_type = loader.select_prompt_type(availability)
        print(f"[prepare_data] 选择Prompt类型: {prompt_type}")
        
        # 5. 加载卫星图像
        satellite_base64 = None
        if availability["satellite"]:
            print(f"[prepare_data] 加载卫星图像...")
            satellite_base64 = loader.load_satellite_base64()
        
        # 6. 构建ShopData
        shop_data = ShopData(
            shop_id=shop_id,
            shop_name=shop_name,
            has_satellite=availability["satellite"],
            has_traffic=availability["traffic"],
            has_promotion=availability["promotion"] and promo_json_count > 0,
            prompt_type=prompt_type,
        )
        
        print(f"[prepare_data] 数据准备完成")
        
        return {
            "shop_data": shop_data,
            "satellite_image_base64": satellite_base64,
        }
        
    except Exception as e:
        print(f"[prepare_data] 错误: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}
