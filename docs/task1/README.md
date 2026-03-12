# 任务1：月度销量预测

## 功能概述

基于LangGraph构建的智能月度销量预测系统，通过多节点工作流实现：

1. **数据检查与准备** - 验证店铺数据完整性
2. **历史数据加载** - 加载店铺历史销售数据
3. **LLM预测** - 使用大语言模型进行销量预测
4. **结果评估** - 评估预测结果的合理性
5. **反思优化** - 基于评估结果进行反思和优化

## API端点

### 获取店铺列表

```
GET /api/v1/monthly/stores
```

响应：

```json
[
  {
    "store_id": "271122",
    "store_name": "示例店铺",
    "location": "东京都"
  }
]
```

### 获取店铺信息

```
GET /api/v1/monthly/stores/{store_id}
```

响应：

```json
{
  "store_id": "271122",
  "store_name": "示例店铺",
  "location": "东京都",
  "opening_date": "2022-04-01"
}
```

### 获取预测报告

```
GET /api/v1/monthly/prediction/{store_id}
```

响应：

```json
{
  "status": "exists",
  "store_id": "271122",
  "predictions": [
    {
      "month": "202403",
      "predicted_sales": 5000000,
      "confidence": "high"
    }
  ]
}
```

### 触发新预测

```
POST /api/v1/monthly/prediction/{store_id}/predict-now
```

响应：

```json
{
  "status": "completed",
  "store_id": "271122",
  "predictions": [...]
}
```

### 批量预测

```
POST /api/v1/monthly/prediction/batch
```

请求：

```json
{
  "store_ids": ["271122", "281092"]
}
```

## 配置要求

在根目录的 `.env` 文件中配置以下环境变量：

```env
# LLM API配置 - DeepSeek
LLM_API_KEY=your_deepseek_api_key_here
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

## LangGraph工作流

任务1使用LangGraph构建了一个多节点的预测工作流：

```
开始
  ↓
数据检查 (data_check)
  ↓
数据准备 (data_prepare)
  ↓
加载历史数据 (load_month)
  ↓
LLM预测 (predict)
  ↓
评估结果 (evaluate)
  ↓
反思优化 (reflect)
  ↓
结束
```

每个节点都有明确的职责：

- **data_check**: 检查店铺数据是否完整
- **data_prepare**: 准备预测所需的数据
- **load_month**: 加载指定月份的历史数据
- **predict**: 调用LLM进行销量预测
- **evaluate**: 评估预测结果的合理性
- **reflect**: 基于评估结果进行反思

## 测试

运行测试脚本：

```bash
python scripts/test_task1_api.py
```

## 使用示例

### 命令行运行

```bash
# 进入任务1目录
cd task1_monthly_prediction

# 运行预测
python run.py --store_id 271122
```

### API调用

```python
import requests

# 获取店铺列表
response = requests.get("http://localhost:8000/api/v1/monthly/stores")
stores = response.json()

# 获取预测报告
store_id = "271122"
response = requests.get(f"http://localhost:8000/api/v1/monthly/prediction/{store_id}")
report = response.json()

print(f"店铺 {store_id} 的预测报告:")
print(report)
```

## 技术栈

- **LangGraph** - 工作流引擎
- **DeepSeek API** - LLM预测
- **Pandas** - 数据处理
- **FastAPI** - API服务

## 故障排查

### 问题1：LLM API密钥未设置

错误信息：`LLM_API_KEY未设置`

解决方案：
1. 在根目录创建 `.env` 文件
2. 添加 `LLM_API_KEY=your_api_key_here`

### 问题2：店铺数据不存在

错误信息：`店铺数据文件不存在`

解决方案：
1. 确认 `data/TotalStoreDataTable.xlsx` 文件存在
2. 检查店铺ID是否正确

### 问题3：预测报告未生成

解决方案：
1. 使用 `/predict-now` 端点触发新预测
2. 检查LLM API是否正常工作
3. 查看日志了解详细错误信息

## 相关文档

- [部署文档](../../api/DEPLOYMENT.md)
- [项目总览](../../README.md)
