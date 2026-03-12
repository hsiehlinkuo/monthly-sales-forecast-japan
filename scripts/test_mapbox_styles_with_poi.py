#!/usr/bin/env python3
"""
测试不同Mapbox样式的POI显示效果
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import requests

# 加载环境变量
load_dotenv()

def download_style(lat, lon, zoom, style, filename, description):
    """下载指定样式的地图"""
    mapbox_token = os.getenv("MAPBOX_TOKEN")
    
    url = (
        f"https://api.mapbox.com/styles/v1/{style}/static/"
        f"{lon},{lat},{zoom}/1280x1280"
        f"?access_token={mapbox_token}"
    )
    
    print(f"\n{description}")
    print(f"  样式: {style}")
    print(f"  URL: {url[:80]}...")
    
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        # 保存图片
        image_dir = Path("images/poi_comparison")
        image_dir.mkdir(parents=True, exist_ok=True)
        
        image_path = image_dir / filename
        with open(image_path, "wb") as f:
            f.write(response.content)
        
        file_size = image_path.stat().st_size
        print(f"  ✓ 下载成功")
        print(f"  文件: {image_path}")
        print(f"  大小: {file_size / 1024:.2f} KB")
        return True
    except Exception as e:
        print(f"  ✗ 下载失败: {e}")
        return False

def main():
    print("=" * 70)
    print("测试Mapbox不同样式的POI显示")
    print("=" * 70)
    
    # 测试位置：东京站（繁华商业区，POI丰富）
    test_lat = 35.6812
    test_lon = 139.7671
    zoom = 17
    
    print(f"\n测试位置: 东京站 ({test_lat}, {test_lon})")
    print(f"Zoom级别: {zoom}")
    
    # Mapbox官方样式
    styles = [
        {
            "style": "mapbox/satellite-v9",
            "filename": "1_satellite_v9.png",
            "description": "1. Satellite v9 - 纯卫星图（无任何标注）"
        },
        {
            "style": "mapbox/satellite-streets-v12",
            "filename": "2_satellite_streets_v12.png",
            "description": "2. Satellite Streets v12 - 卫星图 + 路网 + 主要地标"
        },
        {
            "style": "mapbox/streets-v12",
            "filename": "3_streets_v12.png",
            "description": "3. Streets v12 - 标准街道地图（包含POI）"
        },
        {
            "style": "mapbox/light-v11",
            "filename": "4_light_v11.png",
            "description": "4. Light v11 - 浅色地图（包含POI）"
        },
        {
            "style": "mapbox/dark-v11",
            "filename": "5_dark_v11.png",
            "description": "5. Dark v11 - 深色地图（包含POI）"
        },
        {
            "style": "mapbox/outdoors-v12",
            "filename": "6_outdoors_v12.png",
            "description": "6. Outdoors v12 - 户外地图（包含地形和POI）"
        }
    ]
    
    print("\n" + "-" * 70)
    print("开始下载不同样式...")
    print("-" * 70)
    
    success_count = 0
    for style_info in styles:
        if download_style(
            test_lat, test_lon, zoom,
            style_info['style'],
            style_info['filename'],
            style_info['description']
        ):
            success_count += 1
    
    print("\n" + "=" * 70)
    print(f"下载完成！成功 {success_count}/{len(styles)} 个样式")
    print("请查看 images/poi_comparison/ 目录对比效果")
    print("=" * 70)
    
    print("\n样式说明:")
    print("  - satellite-streets-v12: 卫星图 + 路网 + 主要地标")
    print("    优点: 真实卫星图像，显示主要道路和地标")
    print("    缺点: POI标注较少")
    print()
    print("  - streets-v12: 标准街道地图")
    print("    优点: 丰富的POI标注（商店、餐厅、设施等）")
    print("    缺点: 非卫星图像，是绘制的地图")
    print()
    print("建议:")
    print("  如果需要真实卫星图像 → 使用 satellite-streets-v12")
    print("  如果需要丰富POI信息 → 使用 streets-v12")
    print("  如果需要两者结合 → 可能需要使用Mapbox叠加图层功能")

if __name__ == "__main__":
    main()
