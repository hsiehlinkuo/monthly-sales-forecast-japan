#!/usr/bin/env python3
"""
检查OpenAI API配额和连接状态
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import requests

# 加载环境变量
root_dir = Path(__file__).resolve().parent.parent
env_file = root_dir / ".env"
load_dotenv(env_file)

def check_openai_api():
    """检查OpenAI API状态"""
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    
    if not api_key:
        print("❌ OPENAI_API_KEY 未设置")
        return False
    
    print("=" * 70)
    print("OpenAI API 配额检查")
    print("=" * 70)
    print()
    print(f"API Key: {api_key[:20]}...")
    print(f"Base URL: {base_url}")
    print()
    
    # 测试简单的API调用
    print("测试API连接...")
    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "gpt-3.5-turbo",
                "messages": [{"role": "user", "content": "Hi"}],
                "max_tokens": 5
            },
            timeout=10
        )
        
        if response.status_code == 200:
            print("✓ API连接正常")
            print(f"  响应时间: {response.elapsed.total_seconds():.2f}秒")
            return True
        elif response.status_code == 401:
            print("❌ API密钥无效")
            print(f"  错误: {response.json()}")
            return False
        elif response.status_code == 403:
            print("❌ API配额已用尽或密钥被限制")
            print(f"  错误: {response.json()}")
            return False
        elif response.status_code == 429:
            print("⚠ API速率限制")
            print(f"  错误: {response.json()}")
            print("  建议: 等待几分钟后重试")
            return False
        else:
            print(f"⚠ API返回异常状态码: {response.status_code}")
            print(f"  响应: {response.text[:200]}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ API请求超时")
        print("  可能原因: 网络问题或API服务不可用")
        return False
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到API")
        print(f"  URL: {base_url}")
        print("  可能原因: 网络问题或Base URL配置错误")
        return False
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        return False

def check_llm_api():
    """检查LLM API状态（任务1使用）"""
    api_key = os.getenv("LLM_API_KEY")
    base_url = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
    model = os.getenv("LLM_MODEL", "deepseek-chat")
    
    if not api_key:
        print("\n⚠ LLM_API_KEY 未设置（任务1需要）")
        return False
    
    print()
    print("=" * 70)
    print("LLM API 配额检查（任务1）")
    print("=" * 70)
    print()
    print(f"API Key: {api_key[:20]}...")
    print(f"Base URL: {base_url}")
    print(f"Model: {model}")
    print()
    
    print("测试API连接...")
    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": "Hi"}],
                "max_tokens": 5
            },
            timeout=10
        )
        
        if response.status_code == 200:
            print("✓ API连接正常")
            return True
        elif response.status_code == 401:
            print("❌ API密钥无效")
            return False
        elif response.status_code == 403:
            print("❌ API配额已用尽")
            return False
        elif response.status_code == 429:
            print("⚠ API速率限制")
            return False
        else:
            print(f"⚠ API返回状态码: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        return False

if __name__ == "__main__":
    print()
    openai_ok = check_openai_api()
    llm_ok = check_llm_api()
    
    print()
    print("=" * 70)
    print("检查结果")
    print("=" * 70)
    print(f"OpenAI API (任务2): {'✓ 正常' if openai_ok else '❌ 异常'}")
    print(f"LLM API (任务1):    {'✓ 正常' if llm_ok else '❌ 异常'}")
    print()
    
    if not openai_ok:
        print("建议:")
        print("1. 检查API密钥是否正确")
        print("2. 检查API配额是否充足")
        print("3. 访问API提供商网站查看账户状态")
        print("4. 如果使用代理服务，确认代理服务可用")
    
    sys.exit(0 if (openai_ok and llm_ok) else 1)
