# LLM预测失败排查指南

## 问题症状

API返回：
```json
{
  "reasoning": "LLM prediction failed, using similarity-based baseline.",
  "similar_stores": [...],
  "predicted_sales": null  // 所有店铺的predicted_sales都是null
}
```

## 可能原因

### 1. OpenAI API配置问题

**检查步骤**：
```bash
# 运行诊断脚本
python3 debug_llm_prediction.py
```

**常见问题**：
- ✗ API密钥未设置或错误
- ✗ Base URL配置错误
- ✗ 模型名称不支持vision功能
- ✗ API配额用尽或限流

**解决方案**：
```bash
# 检查.env文件
cat .env | grep OPENAI

# 确保配置正确
OPENAI_API_KEY=sk-xxx...
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o  # 或 gpt-4-vision-preview
```

### 2. 模型不支持Vision功能

**问题**：使用的模型不支持图片输入

**检查**：
- gpt-3.5-turbo ✗ 不支持
- gpt-4 ✗ 不支持（需要vision版本）
- gpt-4-vision-preview ✓ 支持
- gpt-4o ✓ 支持
- gpt-4o-mini ✓ 支持

**解决方案**：
```bash
# 更新.env文件
OPENAI_MODEL=gpt-4o
```

### 3. LLM响应格式解析失败

**问题**：LLM返回的JSON格式不符合预期

**检查服务器日志**：
```bash
tail -f api.log | grep "解析LLM输出失败"
```

**预期格式**：
```json
{
  "reasoning for the monthly average sales of the new store": [
    "sentence 1",
    "sentence 2"
  ],
  "predicted monthly average sales of the new store": 7500000
}
```

**常见问题**：
- LLM返回了额外的文本（不是纯JSON）
- 字段名称不匹配
- 数值格式错误（如包含逗号）

**解决方案**：
检查 `_parse_llm_output` 方法的日志输出，查看原始响应

### 4. 图片编码或路径问题

**问题**：卫星图片不存在或无法读取

**检查**：
```bash
# 检查卫星图片目录
ls -la data/raw/satellite/ | head -10

# 检查新生成的图片
ls -la data/satellite_images/ | tail -5
```

**解决方案**：
- 确保Mapbox token有效
- 检查图片下载是否成功
- 验证图片格式（应为PNG或JPEG）

### 5. API请求超时或失败

**问题**：OpenAI API请求超时或返回错误

**检查日志**：
```bash
grep -i "error\|timeout\|failed" api.log | tail -20
```

**常见错误**：
- `RateLimitError`: API调用频率超限
- `APIConnectionError`: 网络连接问题
- `AuthenticationError`: 认证失败
- `InvalidRequestError`: 请求参数错误

**解决方案**：
- 增加重试逻辑
- 降低并发请求数
- 检查网络连接
- 验证API密钥

## 快速诊断步骤

### 步骤1: 检查环境配置
```bash
python3 debug_llm_prediction.py
```

### 步骤2: 查看服务器日志
```bash
# 查看最近的错误
tail -100 api.log | grep -i "error\|failed"

# 实时监控
tail -f api.log
```

### 步骤3: 测试单个预测
```bash
# 使用curl测试
curl -X POST http://localhost:8000/api/v1/newstore/predict \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 34.75,
    "longitude": 134.02,
    "characteristics": {
      "population": 5000000,
      "storeLocation": "郊外",
      "storeType": "1",
      "complexFacilities": "有",
      "parkingAvailable": "有",
      "storefrontArea": 20.0,
      "rent": 200000
    },
    "poiCounts": {
      "office": 10,
      "industrialLogistics": 20,
      "educationCulture": 15,
      "tourism": 5,
      "retailDining": 25
    }
  }'
```

### 步骤4: 检查返回结果
```bash
# 查看最新的预测结果
ls -lt results/task2_predictions/ | head -5
cat results/task2_predictions/NS_*.json | jq '.similar_stores[0].predicted_sales'
```

## 临时解决方案

如果LLM预测持续失败，系统会自动回退到基于相似度的预测：

```python
# 使用相似店铺的平均销量作为预测值
top1_pred = similar_stores[0].avg_sales
top2_avg = np.mean([s.avg_sales for s in similar_stores[:2]])
# ...
```

这是一个合理的fallback策略，但预测精度会降低。

## 代码修复

### 已修复的问题

1. ✓ 日志格式化字符串缺少 `f` 前缀
   ```python
   # 修复前
   log_success("  ✓ [{i+1}] {pred['reference_store']}: ...")
   
   # 修复后
   log_success(f"  ✓ [{i+1}] {pred['reference_store']}: ...")
   ```

### 待验证的改进

1. 添加更详细的错误日志
2. 增加LLM响应的验证
3. 添加重试机制
4. 优化prompt以提高解析成功率

## 联系支持

如果问题持续存在，请提供：
1. 完整的错误日志
2. `.env` 配置（隐藏敏感信息）
3. `debug_llm_prediction.py` 的输出
4. 一个失败的预测请求示例
