from pydantic import BaseModel, Field
from typing import Optional


class Store(BaseModel):
    """店铺信息模型"""

    storeId: str = Field(..., description="店铺ID")
    storeName: str = Field(..., description="店铺名称")
    latitude: float = Field(..., description="纬度")
    longitude: float = Field(..., description="经度")
    address: Optional[str] = Field(None, description="地址（可能为空）")
    prefecture: Optional[str] = Field(None, description="都道府县（可能为空）")
    city: Optional[str] = Field(None, description="城市（可能为空）")
    hasSatellite: bool = Field(False, description="是否有地图/卫星图数据")
    hasTraffic: bool = Field(False, description="是否有人流数据")
    hasPromotion: bool = Field(False, description="是否有促销数据")
    availableInputCodes: list[str] = Field(
        default_factory=lambda: ["11", "12"],
        description="当前店铺可选的任务1预测方案编码",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "storeId": "271122",
                "storeName": "島之内店",
                "latitude": 34.6717565,
                "longitude": 135.5092977,
                "address": None,
                "prefecture": None,
                "city": None,
                "hasSatellite": True,
                "hasTraffic": True,
                "hasPromotion": False,
                "availableInputCodes": ["11", "12", "22", "42"],
            }
        }
