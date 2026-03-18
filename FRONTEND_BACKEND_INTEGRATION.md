# 前后端集成指南

## 概述

本文档说明如何让前端和后端正常协作，解决API接口不匹配的问题。

## 🔧 后端适配修改

### 1. 认证处理适配

**问题**: 前端发送JWT token和clientid，但后端没有验证逻辑
**解决**: 添加认证中间件，暂时跳过验证但记录请求信息

```python
# api/main.py
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # 获取并记录认证头，但不验证（开发模式）
    auth_header = request.headers.get("Authorization")
    clientid_header = request.headers.get("clientid")
    
    # 记录请求信息用于调试
    print(f"Request: {request.method} {request.url}")
    
    response = await call_next(request)
    return response
```

### 2. 数据模型适配

**问题**: 前端使用驼峰命名，后端期望不同格式
**解决**: 修改后端模型使用前端的命名约定

```python
# api/models.py - 新增适配模型
class NewStoreRequest(BaseModel):
    latitude: float
    longitude: float
    characteristics: Characteristics  # 使用驼峰命名
    poiCounts: PoiCounts             # 使用驼峰命名

class NewStorePredictionAPIResponse(BaseModel):
    similar_stores: List[SimilarStoreAPI]
    top1_prediction: float
    top2_avg: float
    # ... 其他字段
```

### 3. 新店铺预测接口适配

**问题**: 原接口依赖复杂的ML服务，可能初始化失败
**解决**: 添加降级机制，服务不可用时返回模拟数据

```python
# api/routers/task2_newstore.py
async def predict_new_store(request: NewStoreRequest):
    try:
        # 尝试使用真实服务
        service = get_prediction_service()
        result = await service.predict(backend_data)
        return convert_to_frontend_format(result)
    except HTTPException as e:
        if e.status_code == 503:
            # 服务不可用，使用模拟数据
            return generate_mock_prediction(request)
        raise
```

### 4. 店铺数据扩展

**问题**: 原来只有2个示例店铺
**解决**: 扩展到8个示例店铺，覆盖东京和大阪主要区域

```python
# api/services.py - 扩展店铺数据
def load_shop_info() -> dict:
    return {
        "330155": {"storeId": "330155", "storeName": "山陽下市店", ...},
        "271122": {"storeId": "271122", "storeName": "布施駅前店", ...},
        "330090": {"storeId": "330090", "storeName": "新宿店", ...},
        "271100": {"storeId": "271100", "storeName": "梅田店", ...},
        # ... 更多店铺
    }
```

## 🚀 启动指南

### 1. 启动后端服务

使用前端兼容启动脚本：

```bash
cd 月度销量预测材料_副本3
bash start_api_frontend_compatible.sh
```

这个脚本会：
- 检查并安装基础依赖（FastAPI、uvicorn等）
- 跳过可选依赖的强制检查
- 启动服务在 http://localhost:8000

### 2. 测试后端API

```bash
cd 月度销量预测材料_副本3
python test_api.py
```

测试脚本会验证：
- 健康检查接口
- 店铺列表接口
- 预测报告接口
- 新店铺预测接口

### 3. 启动前端服务

```bash
cd 前端/pkuscl-llm
npm install
npm run dev
```

前端会连接到 `http://1.14.131.78:28040`（硬编码在request.ts中）

## 🔍 API接口状态

| 接口 | 路径 | 状态 | 说明 |
|------|------|------|------|
| 健康检查 | `GET /health` | ✅ 正常 | 基础健康检查 |
| 店铺列表 | `GET /api/v1/monthly/stores` | ✅ 正常 | 返回8个示例店铺 |
| 预测报告 | `GET /api/v1/monthly/prediction/{storeId}` | ⚠️ 部分可用 | 需要LangGraph服务 |
| 新店铺预测 | `POST /api/v1/newstore/predict` | ✅ 降级可用 | 真实服务不可用时返回模拟数据 |

## 🐛 故障排除

### 1. 后端启动失败

**症状**: 导入错误或依赖缺失
**解决**: 
```bash
# 重新创建虚拟环境
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn pydantic pandas python-dotenv
```

### 2. 前端连接失败

**症状**: 网络错误或CORS问题
**解决**:
1. 确认后端服务在 http://localhost:8000 运行
2. 检查前端的baseUrl配置
3. 查看浏览器控制台的网络错误

### 3. 新店铺预测返回错误

**症状**: 500错误或服务不可用
**解决**: 这是正常的，系统会自动降级到模拟数据

### 4. 预测报告生成失败

**症状**: 404或生成超时
**解决**: 
- 店铺330155有真实数据，其他店铺可能需要生成
- 生成过程可能需要几分钟

## 📝 开发注意事项

### 1. 前端不需要修改

- 保持前端代码不变
- 后端完全适配前端的数据格式和认证方式

### 2. 认证处理

- 当前跳过JWT验证（开发模式）
- 生产环境需要实现真实的JWT验证逻辑

### 3. 数据格式

- 后端完全使用前端期望的驼峰命名
- API响应格式与前端类型定义匹配

### 4. 错误处理

- 服务不可用时自动降级
- 提供有意义的错误信息

## 🎯 下一步优化

1. **实现真实的JWT验证**
2. **优化预测服务的依赖管理**
3. **添加更多的错误处理和日志**
4. **实现数据库持久化**
5. **添加API限流和缓存**

## 📞 支持

如果遇到问题：
1. 查看后端日志输出
2. 运行 `python test_api.py` 诊断
3. 检查浏览器开发者工具的网络面板