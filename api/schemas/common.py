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
            }
        }

