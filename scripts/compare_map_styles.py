#!/usr/bin/env python3
"""
对比不同地图样式的效果
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import requests

# 加载环境变量
load_dotenv()

def download_with_style(lat, lon, zoom, style, filename):
    """下载指定样式的地图"""
    mapbox_token = os.getenv("MAPBOX_TOKEN")
    
    url = (
        f"https://api.mapbox.com/styles/v1/{style}/static/"
        f"{lon},{lat},{zoom}/512x512"
        f"?access_token={mapbox_token}"
    )
    
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    
    # 保存图片
    image_dir = Path("images/style_comparison")
    image_dir.mkdir(parents=True, exist_ok=True)
    
    image_path = image_dir / filename
    with open(image_path, "wb") as f:
        f.write(response.content)
    
    file_size = image_path.stat().st_size
    return str(image_path), file_size

def main():
    print("=" * 60)
    print("对比不同地图样式")
    print("=" * 60)
    
    # 测试位置：东京站
    test_lat = 35.6812
    test_lon = 139.7671
    zoom = 15
    
    print(f"\n测试位置: 东京站 ({test_lat}, {test_lon})")
    print(f"Zoom级别: {zoom}")
    
    styles = [
        {
            "name": "satellite-v9",
            "style": "mapbox/satellite-v9",
            "description": "纯卫星图（无标注）"
        },
        {
            "name": "satellite-streets-v12",
            "style": "mapbox/satellite-streets-v12",
            "description": "卫星图 + 路网 + 地名标注"
        },
        {
            "name": "streets-v12",
            "style": "mapbox/streets-v12",
            "description": "标准街道地图"
        }
    ]
    
    print("\n" + "-" * 60)
    print("开始下载...")
    print("-" * 60)
    
    for style_info in styles:
        filename = f"tokyo_station_{style_info['name']}.png"
        try:
            path, size = download_with_style(
                test_lat, test_lon, zoom, 
                style_info['style'], filename
            )
            print(f"\n{style_info['name']}:")
            print(f"  说明: {style_info['description']}")
            print(f"  ✓ 下载成功")
            print(f"  文件: {path}")
            print(f"  大小: {size / 1024:.2f} KB")
        except Exception as e:
            print(f"\n{style_info['name']}:")
            print(f"  ✗ 下载失败: {e}")
    
    print("\n" + "=" * 60)
    print("下载完成！请查看 images/style_comparison/ 目录")
    print("=" * 60)
    print("\n推荐:")
    print("  - satellite-streets-v12: 最适合店铺分析")
    print("    包含卫星图像 + 路网 + 地名，便于LLM理解位置")

if __name__ == "__main__":
    main()
