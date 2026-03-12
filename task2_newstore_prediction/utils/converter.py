"""
前端数据格式转换工具

前端到后端的完整映射关系：

Basic Information:
- Latitude (地图选点) → lat
- Longitude (地图选点) → lon
- Population (数字输入) → population
- Store Location (下拉选择) → store_location
  * Residential → 住宅
  * Commercial → 商店街
  * Suburban → 郊外
  * Station Front → 駅前
- Store Type (下拉选择) → store_type
  * Building → ビルイン
  * Roadside → ロードサイド
- Complex Facilities (下拉选择) → complex_facilities
  * Yes → Yes
  * No → No
- Parking Availability (下拉选择) → parking
  * Yes → Yes
  * No → No
- Storefront Area (数字输入) → storefront_area
- Rent (数字输入) → rent

POI Counts:
- Office (数字输入) → poi_counts.office
- Industrial & Logistics (数字输入) → poi_counts.industrial_logistics
- Education & Culture (数字输入) → poi_counts.education_culture
- Tourism (数字输入) → poi_counts.tourism
- Retail & Dining (数字输入) → poi_counts.retail_dining
"""


def convert_frontend_to_backend(frontend_data: dict) -> dict:
    """
    将前端格式转换为后端处理格式

    前端格式:
    {
      "latitude": 35.657889,
      "longitude": 139.698721,
      "characteristics": {
        "population": 50000,
        "storeLocation": "Station Front",  # Residential/Commercial/Suburban/Station Front
        "storeType": "Building",           # Building/Roadside
        "complexFacilities": "Yes",        # Yes/No
        "parkingAvailable": "Yes",         # Yes/No
        "storefrontArea": 150.0,
        "rent": 500000
      },
      "poiCounts": {
        "office": 100,
        "industrialLogistics": 20,
        "educationCulture": 50,
        "tourism": 30,
        "retailDining": 150
      }
    }

    后端格式:
    {
      "lat": 35.657889,
      "lon": 139.698721,
      "population": 50000,
      "store_location": "駅前",
      "store_type": "ビルイン",
      "complex_facilities": "Yes",
      "parking": "Yes",
      "storefront_area": 150.0,
      "rent": 500000,
      "poi_counts": {
        "office": 100,
        "industrial_logistics": 20,
        "education_culture": 50,
        "tourism": 30,
        "retail_dining": 150
      }
    }
    """
    chars = frontend_data.get("characteristics", {})
    poi = frontend_data.get("poiCounts", {})

    # ============================================
    # Store Location 映射
    # ============================================
    # 前端: Residential, Commercial, Suburban, Station Front
    # 后端: 住宅, 商店街, 郊外, 駅前
    location_map = {
        # 英文（前端标准格式）
        "Residential": "住宅",
        "Commercial": "商店街",
        "Suburban": "郊外",
        "Station Front": "駅前",
        # 日文（直接传入，向后兼容）
        "住宅": "住宅",
        "商店街": "商店街",
        "郊外": "郊外",
        "駅前": "駅前",
        "オフイス": "オフイス"
    }

    # ============================================
    # Store Type 映射
    # ============================================
    # 前端: Building, Roadside
    # 后端: ビルイン, ロードサイド
    type_map = {
        # 英文（前端标准格式）
        "Building": "ビルイン",
        "Roadside": "ロードサイド",
        # 日文（直接传入，向后兼容）
        "ビルイン": "ビルイン",
        "ロードサイド": "ロードサイド"
    }

    # ============================================
    # Yes/No 映射
    # ============================================
    # 前端: Yes, No
    # 后端: Yes, No（保持一致）
    def parse_yes_no(value):
        """
        将前端的Yes/No转换为后端的Yes/No字符串
        
        支持的输入格式：
        - 字符串: "Yes", "No", "yes", "no", "有", "无", "TRUE", "FALSE"
        - 布尔值: True, False
        - 数字: 1, 0
        """
        if isinstance(value, bool):
            return "Yes" if value else "No"
        
        if isinstance(value, str):
            # 标准格式
            if value in ["Yes", "No"]:
                return value
            # 小写格式
            if value.lower() == "yes":
                return "Yes"
            if value.lower() == "no":
                return "No"
            # 中文格式
            if value in ["有", "TRUE", "true", "1"]:
                return "Yes"
            if value in ["无", "FALSE", "false", "0"]:
                return "No"
        
        if isinstance(value, (int, float)):
            return "Yes" if value else "No"
        
        # 默认返回No
        return "No"

    # ============================================
    # 提取并转换数据
    # ============================================
    store_location = location_map.get(chars.get("storeLocation", ""), "郊外")
    store_type = type_map.get(chars.get("storeType", ""), "ビルイン")

    return {
        # 位置信息
        "lat": frontend_data.get("latitude"),
        "lon": frontend_data.get("longitude"),
        
        # 店铺基本信息
        "population": int(chars.get("population", 0)),
        "store_location": store_location,
        "store_type": store_type,
        "complex_facilities": parse_yes_no(chars.get("complexFacilities", "No")),
        "parking": parse_yes_no(chars.get("parkingAvailable", "No")),
        "storefront_area": float(chars.get("storefrontArea", 0)),
        "rent": float(chars.get("rent", 0)),
        
        # POI统计信息
        "poi_counts": {
            "office": int(poi.get("office", 0)),
            "industrial_logistics": int(poi.get("industrialLogistics", 0)),
            "education_culture": int(poi.get("educationCulture", 0)),
            "tourism": int(poi.get("tourism", 0)),
            "retail_dining": int(poi.get("retailDining", 0))
        }
    }


def validate_frontend_data(frontend_data: dict) -> tuple[bool, str]:
    """
    验证前端数据格式是否正确
    
    Returns:
        (is_valid, error_message)
    """
    # 检查必需字段
    if "latitude" not in frontend_data or "longitude" not in frontend_data:
        return False, "缺少经纬度信息"
    
    if "characteristics" not in frontend_data:
        return False, "缺少店铺特征信息"
    
    chars = frontend_data["characteristics"]
    
    # 检查Store Location
    valid_locations = ["Residential", "Commercial", "Suburban", "Station Front", 
                      "住宅", "商店街", "郊外", "駅前", "オフイス"]
    if chars.get("storeLocation") not in valid_locations:
        return False, f"无效的Store Location: {chars.get('storeLocation')}"
    
    # 检查Store Type
    valid_types = ["Building", "Roadside", "ビルイン", "ロードサイド"]
    if chars.get("storeType") not in valid_types:
        return False, f"无效的Store Type: {chars.get('storeType')}"
    
    # 检查Yes/No字段
    valid_yes_no = ["Yes", "No", "yes", "no", "有", "无", "TRUE", "FALSE", "true", "false"]
    if chars.get("complexFacilities") not in valid_yes_no:
        return False, f"无效的Complex Facilities: {chars.get('complexFacilities')}"
    
    if chars.get("parkingAvailable") not in valid_yes_no:
        return False, f"无效的Parking Availability: {chars.get('parkingAvailable')}"
    
    return True, ""
