# 如何启动API服务

## 🚀 最简单的方法（推荐）

在项目根目录（当前目录）运行：

```bash
./start_api.sh
```

就这么简单！脚本会自动：
- 检查Python环境
- 安装依赖（如果需要）
- 检查数据文件
- 启动服务

## 📝 手动启动方法

### 方法1：使用Python模块方式（推荐）

```bash
# 1. 安装依赖（首次运行）
pip3 install -r api/requirements.txt

# 2. 启动服务
python3 -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### 方法2：使用uvicorn命令

```bash
# 1. 安装依赖（首次运行）
pip3 install -r api/requirements.txt

# 2. 启动服务
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### 方法3：直接运行Python文件

```bash
# 1. 安装依赖（首次运行）
pip3 install -r api/requirements.txt

# 2. 启动服务
python3 -m api.main
```

## ✅ 验证服务是否启动成功

启动后，打开浏览器访问：

1. **API文档**: http://localhost:8000/docs
   - 应该看到Swagger UI界面
   - 可以直接测试所有接口

2. **健康检查**: http://localhost:8000/health
   - 应该返回JSON格式的健康状态
   - 显示数据文件是否存在

3. **根路径**: http://localhost:8000/
   - 应该返回欢迎信息

## 🔧 常见问题解决

### 问题1: ModuleNotFoundError: No module named 'api'

**原因**: 不在正确的目录运行命令

**解决方法**:
```bash
# 确保你在项目根目录
pwd
# 应该显示: /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3

# 如果不在根目录，先切换到根目录
cd /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3

# 然后运行
./start_api.sh
```

### 问题2: ModuleNotFoundError: No module named 'fastapi'

**原因**: 依赖未安装

**解决方法**:
```bash
pip3 install -r api/requirements.txt
```

### 问题3: 端口被占用 (Address already in use)

**原因**: 8000端口已被其他程序占用

**解决方法**:
```bash
# 查找占用端口的进程
lsof -i :8000

# 杀死进程（替换<PID>为实际进程ID）
kill -9 <PID>

# 或者使用其他端口
python3 -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8001
```

### 问题4: Permission denied: './start_api.sh'

**原因**: 脚本没有执行权限

**解决方法**:
```bash
chmod +x start_api.sh
./start_api.sh
```

### 问题5: 数据文件不存在

**现象**: 启动时显示"⚠ 数据文件不存在"

**说明**: 这不是错误！API会使用示例数据，可以正常运行，只是部分接口返回的是示例数据。

**如果需要真实数据**:
- 确保 `data/raw/traffic/matched_with_meshdata_results.csv` 存在
- 确保 `results/predictions/` 目录下有JSON文件

## 📊 测试API

### 方法1: 使用浏览器（最简单）

访问 http://localhost:8000/docs，在Swagger UI中测试：

1. 点击任意接口
2. 点击 "Try it out"
3. 填写参数（如果需要）
4. 点击 "Execute"
5. 查看响应结果

### 方法2: 使用curl命令

```bash
# 健康检查
curl http://localhost:8000/health

# 获取所有店铺
curl http://localhost:8000/api/stores

# 获取特定店铺
curl http://localhost:8000/api/stores/330155

# 搜索店铺
curl "http://localhost:8000/api/stores/search?q=店"
```

### 方法3: 使用测试脚本

```bash
# 确保API服务正在运行
python3 api/test_api.py
```

## 🎯 下一步

API启动成功后：

1. **发送给前端**:
   - API地址: `http://localhost:8000`
   - API文档: `http://localhost:8000/docs`
   - 前端对接文档: `api/FRONTEND_INTEGRATION.md`

2. **配置CORS**（如果前端在不同域名）:
   ```bash
   # 编辑 api/.env 文件
   CORS_ORIGINS=http://localhost:3000,http://localhost:5173
   ```

3. **查看完整文档**:
   - `api/README.md` - 项目说明
   - `api/DEPLOYMENT.md` - 部署指南
   - `api/FRONTEND_INTEGRATION.md` - 前端对接
   - `API_交付准备.md` - 交付清单

## 💡 提示

- 开发模式使用 `--reload` 参数，代码修改后自动重启
- 生产环境去掉 `--reload` 参数
- 可以修改端口号，只需改变 `--port` 参数
- 按 `Ctrl+C` 停止服务

## 📞 需要帮助？

如果遇到其他问题：
1. 查看终端的错误信息
2. 访问 http://localhost:8000/health 查看系统状态
3. 检查 `api/DEPLOYMENT.md` 中的故障排查章节
