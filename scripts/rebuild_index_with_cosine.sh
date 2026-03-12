#!/bin/bash

# 重新构建FAISS索引（使用余弦相似度）

echo "============================================================"
echo "重新构建FAISS索引（使用余弦相似度）"
echo "============================================================"
echo ""
echo "原因: 之前使用L2距离导致相似度计算不准确"
echo "修复: 改用余弦相似度（内积），更适合归一化向量"
echo ""

# 备份旧索引
if [ -f "vector_db/faiss_index.faiss" ]; then
    echo "备份旧索引..."
    cp vector_db/faiss_index.faiss vector_db/faiss_index.faiss.backup_l2
    cp vector_db/store_metadata.csv vector_db/store_metadata.csv.backup_l2
    echo "✓ 备份完成"
    echo ""
fi

# 重新构建索引
echo "开始重新构建索引..."
echo ""
python scripts/build_vector_index.py

echo ""
echo "============================================================"
echo "索引重建完成！"
echo "============================================================"
echo ""
echo "现在可以重新测试预测API，相似度应该会显示正常的值（0-1之间）"
