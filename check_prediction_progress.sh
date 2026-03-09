#!/bin/bash

echo "======================================"
echo "预测进度监控"
echo "======================================"
echo ""

# 检查进程
echo "1. 进程状态:"
if ps aux | grep "python3.*run.py" | grep -v grep > /dev/null; then
    echo "   ✅ 预测进程正在运行"
    ps aux | grep "python3.*run.py" | grep -v grep | awk '{print "   PID: "$2", CPU: "$3"%, MEM: "$4"%"}'
else
    echo "   ❌ 预测进程未运行"
fi
echo ""

# 检查反思记录
echo "2. 训练进度 (反思记录):"
reflection_count=$(ls -1 results/reflections/330155_*.json 2>/dev/null | wc -l)
echo "   已生成 $reflection_count 个反思记录"
echo "   最新 5 个:"
ls -lht results/reflections/330155_*.json 2>/dev/null | head -5 | awk '{print "   - "$9" ("$6" "$7" "$8")"}'
echo ""

# 检查预测报告
echo "3. 预测报告:"
if [ -f "results/predictions/330155_evaluation.json" ]; then
    echo "   ✅ 评估报告已生成"
    ls -lh results/predictions/330155_evaluation.json | awk '{print "   大小: "$5", 时间: "$6" "$7" "$8}'
else
    echo "   ⏳ 评估报告未生成（预测尚未完成）"
fi
echo ""

echo "======================================"
echo "提示: 完整预测需要 20-30 分钟"
echo "======================================"
