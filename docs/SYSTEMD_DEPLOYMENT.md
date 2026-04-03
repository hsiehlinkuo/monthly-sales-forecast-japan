# Systemd Deployment Guide

This guide explains how to run the backend API as a long-lived `systemd` service on Linux.

## 1. Prerequisites

- `systemd` is installed on the server
- The code has been deployed to a stable directory, ideally `/opt/pkuscl-api`
- `.env` is ready
- The Python virtual environment `.venv` is ready

If `.venv` is not ready yet, run this once from the project root:

```bash
./start_api_auto.sh
```

After the service starts successfully, stop it with `Ctrl+C` and then install the `systemd` service.

## 2. One-command installation

Run this from the project root:

```bash
sudo SERVICE_NAME=pkuscl-api APP_DIR=/opt/pkuscl-api RUN_USER=pkuscl RUN_GROUP=pkuscl ./scripts/install_systemd_service.sh
```

Parameters:

- `SERVICE_NAME`: systemd service name, default `pkuscl-api`
- `APP_DIR`: application directory
- `RUN_USER`: runtime user
- `RUN_GROUP`: runtime group

The installer will automatically:

1. Generate `/etc/systemd/system/<SERVICE_NAME>.service`
2. Run `systemctl daemon-reload`
3. Run `systemctl enable --now <SERVICE_NAME>`

## 3. Common Operations

```bash
systemctl status pkuscl-api
journalctl -u pkuscl-api -f
systemctl restart pkuscl-api
systemctl stop pkuscl-api
systemctl disable pkuscl-api
```

## 4. Service Template Locations

- Template file: `deploy/systemd/pkuscl-api.service`
- Installer script: `scripts/install_systemd_service.sh`

## 5. Runtime Parameters

The service reads these values from `.env`, falling back to defaults when absent:

- `API_HOST` (default `0.0.0.0`)
- `API_PORT` (default `8000`)
- `UVICORN_WORKERS` (default `1`)
- `UVICORN_TIMEOUT_KEEP_ALIVE` (default `900`)
- `UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN` (default `30`)
- `UVICORN_LOG_LEVEL` (default `info`)

## 6. Notes

- Do not use `--reload` in production. The service template already disables it.
- If you edit the `.service` file, reload and restart:

```bash
sudo systemctl daemon-reload
sudo systemctl restart pkuscl-api
```
