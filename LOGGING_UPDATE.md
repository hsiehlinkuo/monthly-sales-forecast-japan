# 日志系统更新说明

## 更新时间
2026-03-14

## 更新内容

### 1. 创建统一日志工具

创建了 `api/logger.py`，提供统一的日志函数：

```python
from api.logger import log_info, log_warning, log_error, log_success, log_debug

log_info("这是一条信息日志")
log_success("✓ 操作成功")
log_warning("⚠ 警告信息")
log_error("✗ 错误信息")
log_debug("调试信息")
```

### 2. 日志格式

所有日志现在都包含时间戳：

```
[2026-03-14 12:53:21] [INFO] 这是一条INFO日志
[2026-03-14 12:53:21] [SUCCESS] ✓ 操作成功
[2026-03-14 12:53:21] [WARNING] ⚠ 警告信息
[2026-03-14 12:53:21] [ERROR] ✗ 错误信息
```

### 3. 已更新的文件

#### API层
- ✓ `api/services.py` - 业务逻辑服务
- ✓ `api/routers/task1_monthly.py` - 任务1路由
- ✓ `api/routers/task2_newstore.py` - 任务2路由

#### 任务1 - 月度销量预测
- ✓ `task1_monthly_prediction/nodes/predict.py` - 预测节点
- ✓ `task1_monthly_prediction/run.py` - 主运行脚本
- ✓ `task1_monthly_prediction/nodes/data_check.py` - 数据检查
- ✓ `task1_monthly_prediction/nodes/load_month.py` - 月度数据加载
- ✓ `task1_monthly_prediction/nodes/evaluate.py` - 评估节点
- ✓ `task1_monthly_prediction/nodes/data_prepare.py` - 数据准备
- ✓ `task1_monthly_prediction/nodes/reflect.py` - 反思节点
- ✓ `task1_monthly_prediction/api_adapter.py` - API适配器
- ✓ `task1_monthly_prediction/graph.py` - 工作流图
- ✓ `task1_monthly_prediction/utils/data_loader.py` - 数据加载器
- ✓ `task1_monthly_prediction/utils/llm_client.py` - LLM客户端
- ✓ `task1_monthly_prediction/utils/data_checker.py` - 数据检查器

#### 任务2 - 新店铺预测
- ✓ `task2_newstore_prediction/services/prediction_service.py` - 预测服务
- ✓ `task2_newstore_prediction/services/llm_service.py` - LLM服务
- ✓ `task2_newstore_prediction/services/clip_service.py` - CLIP服务
- ✓ `task2_newstore_prediction/services/faiss_service.py` - FAISS服务
- ✓ `task2_newstore_prediction/services/satellite_service.py` - 卫星图服务

### 4. 替换规则

| 原始代码 | 替换为 |
|---------|--------|
| `print(f"✓ {msg}")` | `log_success(f"✓ {msg}")` |
| `print(f"⚠ {msg}")` | `log_warning(f"⚠ {msg}")` |
| `print(f"✗ {msg}")` | `log_error(f"✗ {msg}")` |
| `print(f"错误: {msg}")` | `log_error(f"错误: {msg}")` |
| `print(f"警告: {msg}")` | `log_warning(f"警告: {msg}")` |
| `print(f"{msg}")` | `log_info(f"{msg}")` |

### 5. 使用示例

#### 基本用法
```python
from api.logger import log_info, log_success, log_error

# 信息日志
log_info("开始处理店铺数据...")

# 成功日志
log_success(f"✓ 店铺 {store_id} 处理完成")

# 错误日志
log_error(f"✗ 店铺 {store_id} 处理失败: {error}")
```

#### 在预测流程中
```python
log_info("=" * 70)
log_info("开始新店铺预测流程")
log_info("=" * 70)

log_info("[1/7] 生成新店铺ID...")
store_id = generate_store_id()
log_success(f"  ✓ 店铺ID: {store_id}")

log_info("[2/7] 下载卫星图像...")
log_info(f"  位置: ({lat:.4f}, {lon:.4f})")
# ... 处理 ...
log_success(f"  ✓ 卫星图已保存: {path}")
```

### 6. 测试

运行测试脚本验证日志功能：

```bash
python3 test_logger.py
```

预期输出：
```
[2026-03-14 12:53:21] [INFO] 这是一条INFO日志
[2026-03-14 12:53:21] [SUCCESS] 这是一条SUCCESS日志
[2026-03-14 12:53:21] [WARNING] 这是一条WARNING日志
[2026-03-14 12:53:21] [ERROR] 这是一条ERROR日志
```

### 7. 优势

1. **统一格式**：所有日志都有时间戳，便于追踪问题
2. **级别区分**：通过不同的日志级别快速识别问题
3. **易于调试**：时间戳帮助定位性能瓶颈
4. **生产就绪**：便于日志收集和分析

### 8. 后续改进建议

1. **日志文件输出**：将日志同时输出到文件
   ```python
   import logging
   logging.basicConfig(
       filename='api.log',
       level=logging.INFO,
       format='[%(asctime)s] [%(levelname)s] %(message)s'
   )
   ```

2. **日志轮转**：使用 `RotatingFileHandler` 避免日志文件过大
   ```python
   from logging.handlers import RotatingFileHandler
   handler = RotatingFileHandler('api.log', maxBytes=10*1024*1024, backupCount=5)
   ```

3. **结构化日志**：使用JSON格式便于日志分析
   ```python
   import json
   log_data = {
       "timestamp": datetime.now().isoformat(),
       "level": "INFO",
       "message": "操作完成",
       "store_id": store_id
   }
   print(json.dumps(log_data))
   ```

4. **集成日志服务**：接入ELK、Splunk等日志分析平台

### 9. 注意事项

1. 所有新代码应使用 `log_*` 函数而不是 `print`
2. 保持日志消息简洁明了
3. 敏感信息（如API密钥）不要记录到日志
4. 生产环境可以调整日志级别减少输出

### 10. 回滚方案

如果需要回滚到原来的print方式：

```bash
# 备份当前版本
git stash

# 恢复到之前的提交
git checkout <commit-hash>
```

或者简单地将 `log_*` 函数改回 `print`：
```python
# 临时禁用时间戳
def log_info(msg):
    print(msg)
```
