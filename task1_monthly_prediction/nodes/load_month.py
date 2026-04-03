# -*- coding: utf-8 -*-
"""
月份数据加载节点

职责：
1. 根据当前阶段和索引确定要处理的月份
2. 加载该月份的销量JSON、促销JSON
3. 获取趋势信息
4. 获取真实销售等级（训练阶段）
"""
try:
    from state import GraphState, MonthData
    from utils.data_loader import DataLoader
    from utils.input_selection import get_input_selection, trim_promotion_payload, trim_sales_payload
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState, MonthData
    from task1_monthly_prediction.utils.data_loader import DataLoader
    from task1_monthly_prediction.utils.input_selection import (
        get_input_selection,
        trim_promotion_payload,
        trim_sales_payload,
    )


def load_month_data(state: GraphState) -> dict:
    """
    加载当前月份数据
    
    输入：current_phase, current_month_index, train_months/predict_months
    输出：current_month_data
    """
    phase = state["current_phase"]
    index = state["current_month_index"]
    
    # 确定月份列表
    months = state["train_months"] if phase == "train" else state["predict_months"]
    
    if index >= len(months):
        print(f"[load_month] 所有{phase}月份已处理完毕")
        return {"current_month_data": None}
    
    month = months[index]
    print(f"\n[load_month] 加载月份数据: {month} (阶段: {phase}, 索引: {index})")
    
    try:
        loader = DataLoader(state["shop_name"])
        shop_data = state["shop_data"]
        selection = get_input_selection(shop_data.get("input_code"))
        
        # 加载销量JSON
        sales_json = loader.load_sales_json(month)
        if not sales_json:
            print(f"[load_month] 警告: 找不到月份 {month} 的销量数据")
            return {"current_month_data": None}
        sales_json = trim_sales_payload(
            sales_json,
            include_traffic=shop_data["has_traffic"],
        )
        
        # 加载促销JSON（按月份检查）
        promotion_json = loader.load_promotion_json(month)
        promotion_json = trim_promotion_payload(
            promotion_json,
            include_promotion=shop_data["has_promotion"],
        )

        # 按月份动态选择Prompt类型
        prompt_type = selection.prompt_type if selection else loader.select_prompt_type_for_month(
            month=month,
            has_satellite=shop_data["has_satellite"],
            has_traffic=shop_data["has_traffic"]
        )
        print(f"[load_month] 该月Prompt类型: {prompt_type}")
        
        # 获取趋势
        trend = loader.get_trend(month)
        
        # 获取真实等级（下一个月的等级）
        # 计算下一个月
        year = int(month[:4])
        mon = int(month[4:])
        if mon == 12:
            next_month = f"{year+1}01"
        else:
            next_month = f"{year}{mon+1:02d}"
        
        # 从真实数据中获取
        ground_truth = loader.load_ground_truth()
        actual_level = ground_truth.get(next_month)
        
        print(f"[load_month] 当月等级: {sales_json.get('sales level in current month')}")
        print(f"[load_month] 下月({next_month})真实等级: {actual_level}")
        print(f"[load_month] 趋势: {trend}")
        
        month_data = MonthData(
            month=month,
            sales_json=sales_json,
            promotion_json=promotion_json,
            trend=trend,
            actual_level=actual_level,
            prompt_type=prompt_type,
            input_code=shop_data.get("input_code"),
        )
        
        return {"current_month_data": month_data}
        
    except Exception as e:
        print(f"[load_month] 错误: {e}")
        return {"error": str(e)}
