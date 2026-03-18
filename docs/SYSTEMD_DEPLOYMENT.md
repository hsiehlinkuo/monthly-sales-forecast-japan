# Systemd 部署说明

本文用于 Linux 服务器（systemd）长期运行后端 API。

## 1. 前置条件

- 服务器已安装 `systemd`
- 代码已部署到固定目录（建议 `/opt/pkuscl-api`）
- 已准备好 `.env`
- 已准备好 Python 虚拟环境 `.venv`

如果尚未准备 `.venv`，先在项目目录执行一次：

```bash
./start_api_auto.sh
```

确认能启动后 `Ctrl+C` 停止，再安装 systemd 服务。

## 2. 一键安装（推荐）

在项目根目录执行：

```bash
sudo SERVICE_NAME=pkuscl-api APP_DIR=/opt/pkuscl-api RUN_USER=pkuscl RUN_GROUP=pkuscl ./scripts/install_systemd_service.sh
```

参数说明：

- `SERVICE_NAME`：systemd 服务名（默认 `pkuscl-api`）
- `APP_DIR`：项目目录
- `RUN_USER`：运行用户
- `RUN_GROUP`：运行用户组

安装脚本会自动：

1. 生成 `/etc/systemd/system/<SERVICE_NAME>.service`
2. `systemctl daemon-reload`
3. `systemctl enable --now <SERVICE_NAME>`

## 3. 常用运维命令

```bash
systemctl status pkuscl-api
journalctl -u pkuscl-api -f
systemctl restart pkuscl-api
systemctl stop pkuscl-api
systemctl disable pkuscl-api
```

## 4. 服务模板位置

- 模板文件：`deploy/systemd/pkuscl-api.service`
- 一键安装脚本：`scripts/install_systemd_service.sh`

## 5. 运行参数来源

服务会读取 `.env` 中这些变量（如未设置则使用默认值）：

- `API_HOST`（默认 `0.0.0.0`）
- `API_PORT`（默认 `8000`）
- `UVICORN_WORKERS`（默认 `1`）
- `UVICORN_TIMEOUT_KEEP_ALIVE`（默认 `900`）
- `UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN`（默认 `30`）
- `UVICORN_LOG_LEVEL`（默认 `info`）

## 6. 注意事项

- 生产环境不要使用 `--reload`（当前 service 已禁用）。
- 若你修改了 `.service` 文件，需执行：

```bash
sudo systemctl daemon-reload
sudo systemctl restart pkuscl-api
```
