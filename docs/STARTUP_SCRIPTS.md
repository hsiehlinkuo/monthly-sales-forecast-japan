# Startup Scripts Guide

## Available Startup Scripts

The project provides four startup scripts for different scenarios:

### 1. `start_api.sh` (recommended for interactive development)

**Features**
- Checks environment variables
- Checks key dependencies (`FastAPI`, `PyTorch`, `langgraph`)
- Prompts before installing missing dependencies
- Best for local development

**Best for**
- Local development
- Cases where you want control over dependency installation
- Investigating the current runtime state

**Usage**

```bash
./start_api.sh
```

**Typical behavior**

```text
1. Checking environment variables... OK
2. Checking Python environment... OK
3. Checking virtual environment... OK
4. Checking key dependencies...
   Warning: langgraph is not installed (required for Task 1 forecasting)
   Install missing dependencies? (y/n) _
```

### 2. `start_api_auto.sh` (recommended for servers / production)

**Features**
- Checks environment variables
- Checks all key dependencies
- Automatically installs missing dependencies
- Production defaults with no `--reload`
- Enables a long keep-alive timeout by default: `900s`
- Best for long-running servers, containers, and CI/CD

**Best for**
- Server deployments
- Docker containers
- CI/CD pipelines
- Automation scripts

**Usage**

```bash
./start_api_auto.sh
```

**Typical behavior**

```text
1. Checking environment variables... OK
2. Checking Python environment... OK
3. Checking virtual environment... OK
4. Checking key dependencies...
   Warning: langgraph is not installed (required for Task 1 forecasting)
   Installing missing dependencies automatically...
   [running pip install -r requirements.txt]
   Dependencies installed successfully
5. Starting API service...
```

### 3. `start_api_extended_timeout.sh` (compatibility entrypoint)

**Features**
- Preserves the historical script name for older deployment tooling
- Internally redirects to `start_api_auto.sh`
- Keeps the extended timeout default (`keep-alive=900s`)

**Best for**
- Backward compatibility with older commands
- New deployments should prefer `start_api_auto.sh`

**Usage**

```bash
./start_api_extended_timeout.sh
```

**Notes**

```bash
./start_api_extended_timeout.sh
# Equivalent to start_api_auto.sh with the default timeout environment injected
```

### 4. `start_api_frontend_compatible.sh` (frontend integration mode)

**Features**
- Compatibility-oriented startup flow for frontend integration work
- Checks baseline dependencies before startup
- Keeps common frontend-integration prompts and defaults

**Best for**
- Frontend/backend integration testing
- Quickly validating request flows from the frontend

**Usage**

```bash
./start_api_frontend_compatible.sh
```

## Dependency Installation Comparison

| Script | First run | Later runs with missing deps | User interaction |
|---|---|---|---|
| `start_api.sh` | Auto-installs | Prompts the user | Yes |
| `start_api_auto.sh` | Auto-installs | Auto-installs | No |
| `start_api_extended_timeout.sh` | Reuses `start_api_auto.sh` | Reuses `start_api_auto.sh` | No |
| `start_api_frontend_compatible.sh` | Installs baseline deps | Auto-installs baseline deps | No |

## Dependency Checks

### `start_api.sh` checks
- `FastAPI`
- `PyTorch`
- `langgraph`

### `start_api_auto.sh` checks
- `FastAPI`
- `PyTorch`
- `langgraph`
- `transformers`
- `faiss`

### `start_api_extended_timeout.sh`
- Does not perform its own checks
- Reuses the logic from `start_api_auto.sh`

## Recommended Usage

### Development

```bash
./start_api.sh
```

### Production / servers

```bash
./start_api_auto.sh
```

### Docker

```dockerfile
CMD ["./start_api_auto.sh"]
```

### CI/CD

```yaml
- name: Start API
  run: ./start_api_auto.sh
```

### Long-running forecasting jobs

```bash
./start_api_auto.sh
```

## Manual Dependency Installation

If you prefer not to rely on the startup scripts for dependency installation:

### Install everything

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### Task 1 only

```bash
pip install langgraph langchain langchain-openai
```

### Task 2 only

```bash
pip install torch transformers faiss-cpu pillow
```

### Minimal install

```bash
pip install fastapi uvicorn python-dotenv pandas
```

## FAQ

### Why are there four startup scripts?

Because each scenario has different needs:
- `start_api.sh` for interactive local development
- `start_api_auto.sh` for automation and deployments
- `start_api_extended_timeout.sh` for backward compatibility
- `start_api_frontend_compatible.sh` for frontend/backend integration

### Which script should I use?

- **Local development**: `start_api.sh`
- **Server deployment**: `start_api_auto.sh`
- **Long-running predictions**: `start_api_auto.sh`
- **Frontend/backend integration**: `start_api_frontend_compatible.sh`

### Will automatic installation be slow?

- First install: roughly 5-10 minutes depending on network speed
- Later starts: only a few seconds when dependencies are already present
- Installation only happens when a required dependency is missing

### Can I skip dependency checks?

Yes, by running `uvicorn` directly:

```bash
source .venv/bin/activate
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

That said, it is not recommended because missing dependencies can break features in less obvious ways.

### How do I run it in the background?

```bash
# Option 1: nohup
nohup ./start_api_auto.sh > api.log 2>&1 &

# Option 2: screen
screen -S api
./start_api_auto.sh

# Option 3: a process manager such as systemd/supervisor/pm2
```

For `systemd`, use the installer in this repo:
`docs/SYSTEMD_DEPLOYMENT.md`

### How do I stop the service?

```bash
# If running in the foreground
Ctrl+C

# If running in the background
pkill -f "uvicorn api.main:app"
```
