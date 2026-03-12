#!/usr/bin/env python3
"""
测试Mapbox卫星图下载功能
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 加载环境变量
load_dotenv()

from task2_newstore_prediction.services.satellite_service import SatelliteImageService

def test_mapbox_download():
    """测试Mapbox下载"""
    print("=" * 60)
    print("测试Mapbox卫星图下载")
    print("=" * 60)
    
    # 获取token
    mapbox_token = os.getenv("MAPBOX_TOKEN")
    if not mapbox_token:
        print("✗ MAPBOX_TOKEN环境变量未设置")
        return
    
    print(f"\n✓ MAPBOX_TOKEN已设置: {mapbox_token[:20]}...")
    
    # 测试位置：东京站
    test_lat = 35.6812
    test_lon = 139.7671
    test_store_id = "test_tokyo_station"
    
    print(f"\n测试位置: 东京站")
    print(f"  纬度: {test_lat}")
    print(f"  经度: {test_lon}")
    print(f"  店铺ID: {test_store_id}")
    
    # 初始化服务
    service = SatelliteImageService(mapbox_token)
    
    # 构建URL
    url = (
        f"https://api.mapbox.com/styles/v1/{service.style}/static/"
        f"{test_lon},{test_lat},{service.zoom}/{service.size}"
        f"?access_token={mapbox_token}"
    )
    
    print(f"\n请求URL:")
    print(f"  {url[:100]}...")
    
    # 尝试下载
    print(f"\n开始下载...")
    try:
        image_path = service.download_satellite_image(test_lat, test_lon, test_store_id)
        print(f"✓ 下载成功！")
        print(f"  保存路径: {image_path}")
        
        # 检查文件大小
        file_size = Path(image_path).stat().st_size
        print(f"  文件大小: {file_size / 1024:.2f} KB")
        
        if file_size < 1000:
            print(f"⚠ 警告: 文件太小，可能下载失败")
            # 读取文件内容看看是否是错误信息
            with open(image_path, 'r', errors='ignore') as f:
                content = f.read(500)
                if 'error' in content.lower() or 'invalid' in content.lower():
                    print(f"  错误内容: {content}")
        
    except Exception as e:
        print(f"✗ 下载失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_mapbox_download()
