#!/usr/bin/env python3
"""
对比不同zoom级别的卫星图效果
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import requests

# 加载环境变量
load_dotenv()

def download_with_zoom(lat, lon, zoom, filename):
    """下载指定zoom级别的卫星图"""
    mapbox_token = os.getenv("MAPBOX_TOKEN")
    
    url = (
        f"https://api.mapbox.com/styles/v1/mapbox/satellite-v9/static/"
        f"{lon},{lat},{zoom}/512x512"
        f"?access_token={mapbox_token}"
    )
    
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    
    # 保存图片
    image_dir = Path("images/zoom_comparison")
    image_dir.mkdir(parents=True, exist_ok=True)
    
    image_path = image_dir / filename
    with open(image_path, "wb") as f:
        f.write(response.content)
    
    file_size = image_path.stat().st_size
    return str(image_path), file_size

def main():
    print("=" * 60)
    print("对比不同Zoom级别的卫星图")
    print("=" * 60)
    
    # 测试位置：东京站
    test_lat = 35.6812
    test_lon = 139.7671
    
    print(f"\n测试位置: 东京站 ({test_lat}, {test_lon})")
    print("\nZoom级别说明:")
    print("  - Zoom 18: 最详细，范围最小（约150米）")
    print("  - Zoom 17: 详细，范围中等（约300米）")
    print("  - Zoom 16: 中等，范围较大（约600米）")
    print("  - Zoom 15: 较粗，范围大（约1200米）")
    
    zoom_levels = [15, 16, 17, 18]
    
    print("\n" + "-" * 60)
    print("开始下载...")
    print("-" * 60)
    
    for zoom in zoom_levels:
        filename = f"tokyo_station_zoom{zoom}.png"
        try:
            path, size = download_with_zoom(test_lat, test_lon, zoom, filename)
            print(f"\nZoom {zoom}:")
            print(f"  ✓ 下载成功")
            print(f"  文件: {path}")
            print(f"  大小: {size / 1024:.2f} KB")
        except Exception as e:
            print(f"\nZoom {zoom}:")
            print(f"  ✗ 下载失败: {e}")
    
    print("\n" + "=" * 60)
    print("下载完成！请查看 images/zoom_comparison/ 目录")
    print("=" * 60)
    print("\n推荐:")
    print("  - Zoom 17: 适合店铺周边环境分析（约300米范围）")
    print("  - Zoom 18: 适合店铺建筑细节分析（约150米范围）")

if __name__ == "__main__":
    main()
