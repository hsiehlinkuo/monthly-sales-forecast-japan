# 启动脚本说明

## 可用的启动脚本

系统提供了4个启动脚本，适用于不同场景：

### 1. start_api.sh（推荐 - 交互式）

**特点**：
- ✓ 检查环境变量
- ✓ 检查关键依赖（FastAPI、PyTorch、langgraph）
- ⚠ 发现缺失依赖时**询问用户**是否安装
- ✓ 适合开发环境

**使用场景**：
- 本地开发
- 需要控制是否安装依赖
- 想要了解系统状态

**启动方式**：
```bash
./start_api.sh
```

**行为**：
```
1. 检查环境变量... ✓
2. 检查Python环境... ✓
3. 检查虚拟环境... ✓
4. 检查关键依赖...
   ⚠ langgraph未安装（任务1预测功能需要）
   是否安装缺失的依赖? (y/n) _
```

---

### 2. start_api_auto.sh（推荐 - 生产/服务器）

**特点**：
- ✓ 检查环境变量
- ✓ 检查所有关键依赖
- ✓ **自动安装**缺失依赖（无需交互）
- ✓ 生产默认配置：**不使用 `--reload`**
- ✓ 默认启用长连接超时：`keep-alive=900s`
- ✓ 适合服务器常驻、容器与CI/CD

**使用场景**：
- 服务器部署
- Docker容器
- CI/CD流水线
- 自动化脚本

**启动方式**：
```bash
./start_api_auto.sh
```

**行为**：
```
1. 检查环境变量... ✓
2. 检查Python环境... ✓
3. 检查虚拟环境... ✓
4. 检查关键依赖...
   ⚠ langgraph未安装（任务1预测功能需要）
   自动安装缺失的依赖...
   [自动执行 pip install -r requirements.txt]
   ✓ 依赖安装完成
5. 启动API服务...
```

---

### 3. start_api_extended_timeout.sh（兼容入口）

**特点**：
- ✓ 保留历史脚本名，避免旧部署脚本失效
- ✓ 内部重定向到 `start_api_auto.sh`
- ✓ 默认沿用扩展超时（`keep-alive=900s`）

**使用场景**：
- 仅用于兼容旧命令
- 新部署建议直接使用 `start_api_auto.sh`

**启动方式**：
```bash
./start_api_extended_timeout.sh
```

**说明**：
```bash
./start_api_extended_timeout.sh
# 等价于执行 start_api_auto.sh（并注入默认超时环境变量）
```

---

### 4. start_api_frontend_compatible.sh（前端联调模式）

**特点**：
- ✓ 面向前端联调的兼容启动流程
- ✓ 启动前做基础依赖检查
- ✓ 保留前端开发期常用配置与提示

**使用场景**：
- 前后端联调
- 需要快速验证前端请求链路

**启动方式**：
```bash
./start_api_frontend_compatible.sh
```

---

## 依赖安装行为对比

| 脚本 | 首次运行 | 后续运行（缺少依赖） | 用户交互 |
|------|----------|---------------------|----------|
| start_api.sh | 自动安装 | 询问用户 | 需要 |
| start_api_auto.sh | 自动安装 | 自动安装 | 不需要 |
| start_api_extended_timeout.sh | 复用 start_api_auto.sh | 复用 start_api_auto.sh | 不需要 |
| start_api_frontend_compatible.sh | 自动安装基础依赖 | 自动补齐基础依赖 | 不需要 |

## 检查的依赖

### start_api.sh 检查：
- FastAPI
- PyTorch
- **langgraph**（新增）

### start_api_auto.sh 检查：
- FastAPI
- PyTorch
- langgraph
- transformers
- faiss

### start_api_extended_timeout.sh：
- 不单独检查，复用 `start_api_auto.sh` 的检查逻辑

## 使用建议

### 开发环境
```bash
# 推荐使用交互式脚本
./start_api.sh
```

### 生产环境 / 服务器
```bash
# 推荐：统一使用自动脚本（无 --reload）
./start_api_auto.sh
```

### Docker容器
```dockerfile
# Dockerfile
CMD ["./start_api_auto.sh"]
```

### CI/CD流水线
```yaml
# .github/workflows/deploy.yml
- name: Start API
  run: ./start_api_auto.sh
```

### 长时间预测任务
```bash
# 直接使用生产脚本（默认已是 900s keep-alive）
./start_api_auto.sh
```

## 手动安装依赖

如果不想使用启动脚本自动安装，可以手动安装：

### 安装所有依赖
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 只安装任务1依赖
```bash
pip install langgraph langchain langchain-openai
```

### 只安装任务2依赖
```bash
pip install torch transformers faiss-cpu pillow
```

### 最小化安装
```bash
pip install fastapi uvicorn python-dotenv pandas
```

## 常见问题

### Q: 为什么有4个启动脚本？

A: 不同场景有不同需求：
- 开发时需要控制（start_api.sh）
- 部署时需要自动化（start_api_auto.sh）
- 历史兼容保留（start_api_extended_timeout.sh）
- 联调时需要前端兼容模式（start_api_frontend_compatible.sh）

### Q: 哪个脚本最适合我？

A: 
- **本地开发**: `start_api.sh`
- **服务器部署**: `start_api_auto.sh`
- **长时间预测**: `start_api_auto.sh`
- **前后端联调**: `start_api_frontend_compatible.sh`

### Q: 自动安装会不会很慢？

A: 
- 首次安装：5-10分钟（下载所有依赖）
- 后续启动：如果依赖完整，几秒钟即可启动
- 只有缺失依赖时才会安装

### Q: 可以跳过依赖检查吗？

A: 可以，直接使用uvicorn：
```bash
source .venv/bin/activate
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

但不推荐，因为缺少依赖会导致功能异常。

### Q: 如何在后台运行？

A: 
```bash
# 方法1：使用nohup
nohup ./start_api_auto.sh > api.log 2>&1 &

# 方法2：使用screen
screen -S api
./start_api_auto.sh

# 方法3：使用进程管理器（systemd/supervisor/pm2等）
```

推荐直接使用仓库内的 systemd 安装脚本，见：
`docs/SYSTEMD_DEPLOYMENT.md`

### Q: 如何停止服务？

A: 
```bash
# 方法1：如果在前台运行
Ctrl+C

# 方法2：如果在后台运行
pkill -f "uvicorn api.main:app"

# 方法3：查找进程ID
ps aux | grep uvicorn
kill <PID>
```

## 脚本选择流程图

```
开始
  ↓
是否在生产环境/CI/CD？
  ├─ 是 → start_api_auto.sh
  └─ 否 ↓
是否需要控制依赖安装？
  ├─ 是 → start_api.sh
  └─ 否 → start_api_auto.sh
```

## 总结

| 需求 | 推荐脚本 |
|------|----------|
| 本地开发 | start_api.sh |
| 服务器部署 | start_api_auto.sh |
| Docker容器 | start_api_auto.sh |
| CI/CD | start_api_auto.sh |
| 长时间预测 | start_api_auto.sh |
| 前后端联调 | start_api_frontend_compatible.sh |
| 快速测试 | start_api.sh |

**默认推荐**: 如果不确定，使用 `start_api_auto.sh`，它会自动处理依赖并按生产方式启动。
