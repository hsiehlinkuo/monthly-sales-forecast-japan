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
    from utils.input_selection import apply_selection_to_availability, get_input_selection
    from utils.monthly_feature_store import MonthlyFeatureStore
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState, ShopData
    from task1_monthly_prediction.utils.data_loader import DataLoader
    from task1_monthly_prediction.utils.input_selection import (
        apply_selection_to_availability,
        get_input_selection,
    )
    from task1_monthly_prediction.utils.monthly_feature_store import MonthlyFeatureStore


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
    input_code = state.get("input_code")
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
        
        print(f"[prepare_data] 原始数据可用性: {availability}")
        
        # 3. 检测已有的JSON文件
        # 优先复用data_check阶段的统计，避免重复遍历目录。
        feature_rows = MonthlyFeatureStore.get_shop_rows(shop_id)
        feature_row_count = len(feature_rows)
        traffic_month_count = int(feature_rows["has_traffic"].fillna(False).sum()) if feature_row_count else 0
        promo_month_count = int(feature_rows["has_promotion"].fillna(False).sum()) if feature_row_count else 0
        print(f"[prepare_data] 标准化月度特征行数: {feature_row_count}")
        print(f"[prepare_data] 含人流月份数: {traffic_month_count}")
        print(f"[prepare_data] 含促销月份数: {promo_month_count}")
        
        if feature_row_count == 0:
            print(f"[prepare_data] 警告: 未找到标准化月度特征")
            return {"error": f"未找到店铺 {shop_name} 的标准化月度特征"}
        
        # 4. 根据前端选择裁剪可用性，并锁定Prompt类型
        effective_availability = apply_selection_to_availability(availability, input_code)
        selection = get_input_selection(input_code)
        prompt_type = selection.prompt_type if selection else loader.select_prompt_type(effective_availability)
        print(f"[prepare_data] input_code: {input_code or 'auto'}")
        print(f"[prepare_data] 生效数据可用性: {effective_availability}")
        print(f"[prepare_data] 选择Prompt类型: {prompt_type}")
        
        # 5. 加载卫星图像
        satellite_base64 = None
        if effective_availability["satellite"]:
            print(f"[prepare_data] 加载卫星图像...")
            satellite_base64 = loader.load_satellite_base64()
        
        # 6. 构建ShopData
        shop_data = ShopData(
            shop_id=shop_id,
            shop_name=shop_name,
            has_satellite=effective_availability["satellite"],
            has_traffic=effective_availability["traffic"],
            has_promotion=effective_availability["promotion"],
            prompt_type=prompt_type,
            input_code=input_code,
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
