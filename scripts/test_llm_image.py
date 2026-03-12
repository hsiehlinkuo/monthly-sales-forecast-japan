#!/usr/bin/env python3
"""
测试LLM服务是否能正确发送和处理图片
"""

import os
import sys
import base64
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# 加载环境变量
load_dotenv()

def test_llm_image_support():
    """测试LLM是否支持图片"""
    print("=" * 60)
    print("测试LLM图片支持")
    print("=" * 60)
    
    # 检查环境变量
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.gptsapi.net/v1")
    
    if not api_key:
        print("✗ OPENAI_API_KEY环境变量未设置")
        return
    
    print(f"\n✓ API配置:")
    print(f"  API Key: {api_key[:20]}...")
    print(f"  Base URL: {base_url}")
    
    # 使用测试图片
    test_image = "images/new_store/test_tokyo_station.png"
    if not Path(test_image).exists():
        print(f"\n✗ 测试图片不存在: {test_image}")
        print("  请先运行: python scripts/test_mapbox_download.py")
        return
    
    print(f"\n✓ 测试图片: {test_image}")
    
    # 编码图片
    print("\n编码图片为base64...")
    try:
        with open(test_image, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")
        print(f"✓ 图片编码成功，大小: {len(image_data)} 字符")
    except Exception as e:
        print(f"✗ 图片编码失败: {e}")
        return
    
    # 初始化OpenAI客户端
    print("\n初始化OpenAI客户端...")
    try:
        client = OpenAI(api_key=api_key, base_url=base_url)
        print("✓ 客户端初始化成功")
    except Exception as e:
        print(f"✗ 客户端初始化失败: {e}")
        return
    
    # 测试1: 简单的图片描述请求
    print("\n" + "=" * 60)
    print("测试1: 发送图片并请求描述")
    print("=" * 60)
    
    try:
        print("\n发送请求到LLM...")
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Please describe what you see in this satellite image in one sentence."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=300
        )
        
        result = response.choices[0].message.content
        print(f"\n✓ LLM响应成功！")
        print(f"\nLLM描述:")
        print(f"  {result}")
        
        # 检查token使用情况
        if hasattr(response, 'usage'):
            print(f"\nToken使用:")
            print(f"  Prompt tokens: {response.usage.prompt_tokens}")
            print(f"  Completion tokens: {response.usage.completion_tokens}")
            print(f"  Total tokens: {response.usage.total_tokens}")
        
    except Exception as e:
        print(f"\n✗ LLM请求失败: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 测试2: 发送两张图片（模拟实际预测场景）
    print("\n" + "=" * 60)
    print("测试2: 发送两张图片（参考店铺 + 新店铺）")
    print("=" * 60)
    
    try:
        print("\n发送请求到LLM...")
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Reference store satellite image:"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        },
                        {
                            "type": "text",
                            "text": "New store satellite image:"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        },
                        {
                            "type": "text",
                            "text": "Compare these two locations and tell me if they look similar. Answer in one sentence."
                        }
                    ]
                }
            ],
            max_tokens=300
        )
        
        result = response.choices[0].message.content
        print(f"\n✓ LLM响应成功！")
        print(f"\nLLM比较:")
        print(f"  {result}")
        
        if hasattr(response, 'usage'):
            print(f"\nToken使用:")
            print(f"  Prompt tokens: {response.usage.prompt_tokens}")
            print(f"  Completion tokens: {response.usage.completion_tokens}")
            print(f"  Total tokens: {response.usage.total_tokens}")
        
        print("\n" + "=" * 60)
        print("✓ 所有测试通过！LLM可以正确处理图片")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ LLM请求失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_llm_image_support()
