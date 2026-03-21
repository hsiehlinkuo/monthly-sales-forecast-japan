import math
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

from api.logger import log_info


class SatelliteImageService:
    """Carto底图下载服务（兼容保留历史类名）"""

    def __init__(self, mapbox_token: str = ""):
        # 保留 mapbox_token 入参，避免历史初始化代码断裂；当前实现不再依赖它。
        self.mapbox_token = mapbox_token or ""
        self.zoom = 16
        self.base_url = "https://tile.basemaps.cartocdn.com/light_nolabels/{z}/{x}/{y}.png"
        self.headers = {"User-Agent": "Mozilla/5.0 (compatible; task2-carto-fetcher)"}

    @staticmethod
    def _deg2num(lat: float, lon: float, zoom: int) -> tuple[int, int]:
        lat_rad = math.radians(lat)
        n = 2 ** zoom
        xtile = int((lon + 180.0) / 360.0 * n)
        ytile = int(
            (1 - math.log(math.tan(lat_rad) + 1 / math.cos(lat_rad)) / math.pi) / 2 * n
        )
        return xtile, ytile

    def download_satellite_image(self, lat: float, lon: float, store_id: str) -> str:
        """
        下载任务2用于筛选店铺的 Carto 3x3 拼图。
        """
        log_info("    → 构建Carto瓦片请求...")
        xtile, ytile = self._deg2num(lat, lon, self.zoom)
        canvas = Image.new("RGB", (256 * 3, 256 * 3))

        for i in range(3):
            for j in range(3):
                url = self.base_url.format(z=self.zoom, x=xtile + (j - 1), y=ytile + (i - 1))
                log_info(f"    → 下载瓦片: z={self.zoom}, x={xtile + (j - 1)}, y={ytile + (i - 1)}")
                response = requests.get(url, headers=self.headers, timeout=30)
                response.raise_for_status()
                tile = Image.open(BytesIO(response.content)).convert("RGB")
                canvas.paste(tile, (j * 256, i * 256))

        image_dir = Path("images/new_store")
        image_dir.mkdir(parents=True, exist_ok=True)

        image_path = image_dir / f"{store_id}.png"
        log_info(f"    → 保存Carto图像到: {image_path}")
        canvas.save(image_path)
        return str(image_path)
