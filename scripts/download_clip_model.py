#!/usr/bin/env python3
"""
CLIP模型下载脚本

用于预先下载CLIP模型，避免首次运行时下载失败
支持使用镜像站点加速下载
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def download_clip_model():
    """下载CLIP模型"""
    print("=" * 60)
    print("CLIP模型下载工具")
    print("=" * 60)
    
    # 检查环境变量
    hf_endpoint = os.getenv("HF_ENDPOINT")
    if hf_endpoint:
        print(f"✓ 使用Hugging Face镜像: {hf_endpoint}")
    else:
        print("⚠️  未设置HF_ENDPOINT，将使用官方源（可能较慢）")
        print("   建议在.env中添加: HF_ENDPOINT=https://hf-mirror.com")
    
    print("\n开始下载CLIP模型...")
    print("模型: openai/clip-vit-base-patch32")
    print("大小: 约600MB")
    print("位置: ~/.cache/huggingface/hub/\n")
    
    try:
        from transformers import CLIPModel, CLIPProcessor
        
        model_name = "openai/clip-vit-base-patch32"
        
        # 下载模型
        print("[1/2] 下载CLIP模型权重...")
        model = CLIPModel.from_pretrained(model_name)
        print("✓ 模型下载成功")
        
        # 下载处理器
        print("\n[2/2] 下载CLIP处理器...")
        processor = CLIPProcessor.from_pretrained(model_name)
        print("✓ 处理器下载成功")
        
        # 验证
        print("\n验证模型...")
        cache_dir = Path.home() / ".cache" / "huggingface" / "hub" / "models--openai--clip-vit-base-patch32"
        if cache_dir.exists():
            print(f"✓ 模型已缓存到: {cache_dir}")
            
            # 显示文件大小
            total_size = sum(f.stat().st_size for f in cache_dir.rglob('*') if f.is_file())
            size_mb = total_size / (1024 * 1024)
            print(f"✓ 缓存大小: {size_mb:.1f} MB")
        
        print("\n" + "=" * 60)
        print("✓ CLIP模型下载完成！")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print("\n" + "=" * 60)
        print("✗ 下载失败！")
        print("=" * 60)
        print(f"\n错误信息: {e}")
        print("\n可能的解决方案：")
        print("1. 检查网络连接")
        print("2. 设置镜像: export HF_ENDPOINT=https://hf-mirror.com")
        print("3. 检查磁盘空间（需要至少1GB）")
        print("4. 查看详细文档: docs/SERVER_CLIP_MODEL_FIX.md")
        
        return False


def check_model_exists():
    """检查模型是否已存在"""
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub" / "models--openai--clip-vit-base-patch32"
    
    if cache_dir.exists():
        # 检查是否有必要的文件
        snapshots_dir = cache_dir / "snapshots"
        if snapshots_dir.exists() and any(snapshots_dir.iterdir()):
            total_size = sum(f.stat().st_size for f in cache_dir.rglob('*') if f.is_file())
            size_mb = total_size / (1024 * 1024)
            print(f"✓ CLIP模型已存在")
            print(f"  位置: {cache_dir}")
            print(f"  大小: {size_mb:.1f} MB")
            return True
    
    print("✗ CLIP模型未找到")
    return False


def main():
    """主函数"""
    print("\n检查CLIP模型状态...\n")
    
    if check_model_exists():
        print("\n模型已存在，无需重新下载。")
        print("如需强制重新下载，请删除缓存目录：")
        print("  rm -rf ~/.cache/huggingface/hub/models--openai--clip-vit-base-patch32")
        return 0
    
    print("\n模型不存在，开始下载...\n")
    
    if download_clip_model():
        return 0
    else:
        return 1


if __name__ == "__main__":
    sys.exit(main())
