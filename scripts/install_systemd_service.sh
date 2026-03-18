#!/usr/bin/env bash

# Install and start a systemd service for this API.
# Usage:
#   sudo SERVICE_NAME=pkuscl-api APP_DIR=/opt/pkuscl-api RUN_USER=pkuscl RUN_GROUP=pkuscl ./scripts/install_systemd_service.sh

set -euo pipefail

if ! command -v systemctl >/dev/null 2>&1; then
  echo "Error: systemctl not found. This script requires systemd."
  exit 1
fi

if [ "${EUID}" -ne 0 ]; then
  echo "Error: please run as root (e.g. with sudo)."
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

SERVICE_NAME="${SERVICE_NAME:-pkuscl-api}"
APP_DIR="${APP_DIR:-${REPO_ROOT}}"
RUN_USER="${RUN_USER:-${SUDO_USER:-$(id -un)}}"
RUN_GROUP="${RUN_GROUP:-$(id -gn "${RUN_USER}")}"
UNIT_PATH="/etc/systemd/system/${SERVICE_NAME}.service"

if [ ! -d "${APP_DIR}" ]; then
  echo "Error: APP_DIR does not exist: ${APP_DIR}"
  exit 1
fi

if [ ! -f "${APP_DIR}/.env" ]; then
  echo "Error: .env not found: ${APP_DIR}/.env"
  exit 1
fi

if [ ! -x "${APP_DIR}/.venv/bin/python" ]; then
  echo "Error: Python runtime not found: ${APP_DIR}/.venv/bin/python"
  echo "Please create venv and install deps first:"
  echo "  cd ${APP_DIR} && ./start_api_auto.sh"
  exit 1
fi

cat >"${UNIT_PATH}" <<EOF
[Unit]
Description=PKUSCL Sales Prediction API (FastAPI/Uvicorn)
After=network.target
Wants=network-online.target

[Service]
Type=simple
User=${RUN_USER}
Group=${RUN_GROUP}
WorkingDirectory=${APP_DIR}
Environment=APP_DIR=${APP_DIR}
Environment=PYTHONUNBUFFERED=1
Environment=KMP_DUPLICATE_LIB_OK=TRUE
EnvironmentFile=${APP_DIR}/.env
ExecStart=/usr/bin/env bash -lc 'cd "\$APP_DIR" && exec "\$APP_DIR/.venv/bin/python" -m uvicorn api.main:app --host "\${API_HOST:-0.0.0.0}" --port "\${API_PORT:-8000}" --workers "\${UVICORN_WORKERS:-1}" --timeout-keep-alive "\${UVICORN_TIMEOUT_KEEP_ALIVE:-900}" --timeout-graceful-shutdown "\${UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN:-30}" --log-level "\${UVICORN_LOG_LEVEL:-info}"'
Restart=always
RestartSec=5
TimeoutStopSec=35
KillMode=mixed
StandardOutput=journal
StandardError=journal
LimitNOFILE=65535

[Install]
WantedBy=multi-user.target
EOF

echo "Installed unit: ${UNIT_PATH}"
systemctl daemon-reload
systemctl enable --now "${SERVICE_NAME}"
systemctl status "${SERVICE_NAME}" --no-pager -l || true

echo
echo "Done. Useful commands:"
echo "  systemctl status ${SERVICE_NAME}"
echo "  journalctl -u ${SERVICE_NAME} -f"
echo "  systemctl restart ${SERVICE_NAME}"
