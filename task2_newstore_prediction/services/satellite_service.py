from pathlib import Path

import requests

from api.logger import log_info


class SatelliteImageService:
    """卫星图下载服务"""

    def __init__(self, mapbox_token: str):
        self.mapbox_token = mapbox_token
        self.zoom = 16  # zoom级别16（覆盖约600米范围）
        self.size = "1280x1280"  # 增加图片尺寸（Mapbox最大支持1280x1280）
        # 使用带标注的卫星图样式（显示路网、地名等）
        # satellite-v9: 纯卫星图，无标注
        # satellite-streets-v12: 卫星图 + 路网 + 地名标注
        self.style = "mapbox/satellite-streets-v12"

    def download_satellite_image(self, lat: float, lon: float, store_id: str) -> str:
        """
        下载卫星图

        Args:
            lat: 纬度
            lon: 经度
            store_id: 店铺ID

        Returns:
            图片保存路径
        """
        log_info(f"    → 构建Mapbox API请求...")
        url = (
            f"https://api.mapbox.com/styles/v1/{self.style}/static/"
            f"{lon},{lat},{self.zoom}/{self.size}"
            f"?access_token={self.mapbox_token}"
        )

        log_info(f"    → 发送HTTP请求到Mapbox...")
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        log_info(f"    → 收到响应，图片大小: {len(response.content) / 1024:.1f} KB")

        # 保存图片
        image_dir = Path("images/new_store")
        image_dir.mkdir(parents=True, exist_ok=True)

        image_path = image_dir / f"{store_id}.png"
        log_info(f"    → 保存图片到: {image_path}")
        with open(image_path, "wb") as f:
            f.write(response.content)

        return str(image_path)
