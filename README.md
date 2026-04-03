# Store Sales Forecasting System

## Overview

This project contains two independent forecasting tasks:

1. **Task 1: Monthly Sales Forecasting** - Predict monthly sales for existing stores from historical data.
2. **Task 2: New Store Forecasting** - Predict sales for new stores from satellite imagery and store features.

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in the required values:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# Mapbox token (used to download satellite imagery)
MAPBOX_TOKEN=your_mapbox_token_here

# OpenAI API settings
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.gptsapi.net/v1
OPENAI_MODEL=gpt-5.4

METADATA_PATH=vector_db/store_metadata.csv
TASK2_RF_SOURCE_CSV=data/task2/df_final_with_variance_fixed_noemb.csv
TASK2_RF_IMAGE_DIR=data/task2/map
```

### 3. Start the API service

Development mode with hot reload:

```bash
./start_api.sh
```

Server / production mode for long-running processes:

```bash
./start_api_auto.sh
```

Endpoints:
- API docs: http://localhost:8000/docs
- Task 1: http://localhost:8000/api/v1/monthly
- Task 2: http://localhost:8000/api/v1/newstore

## Project Structure

```text
<project-root>/
├── api/                          # Unified FastAPI entrypoint
│   ├── main.py                   # Main API app
│   └── routers/                  # API routers
│       ├── task1_monthly.py      # Task 1 routes
│       └── task2_newstore.py     # Task 2 routes
│
├── task1_monthly_prediction/     # Task 1: monthly sales forecasting
│   ├── nodes/                    # LangGraph nodes
│   └── utils/                    # Helper utilities
│
├── task2_newstore_prediction/    # Task 2: new store forecasting
│   ├── models/                   # Data models
│   ├── services/                 # Business services
│   └── utils/                    # Helper utilities
│
├── data/                         # Data files
│   ├── TotalStoreDataTable.xlsx
│   └── task2/
│       ├── df_final_with_variance_fixed_noemb.csv
│       └── map/
│
├── vector_db/                    # Store metadata
│   └── store_metadata.csv
│
├── docs/                         # Documentation
│   ├── ENVIRONMENT_SETUP.md      # Environment setup guide
│   ├── STARTUP_SCRIPTS.md        # Startup script guide
│   └── API_SMOKE_CHECKLIST.md    # API smoke-test checklist
│
├── scripts/                      # Utility scripts
│   ├── check_env.py              # Env vars and key file checks
│   └── smoke_api_checks.py       # API smoke checks
│
├── requirements.txt              # Shared dependencies
├── start_api.sh                  # Startup script
└── README.md                     # This file
```

## Tasks

### Task 1: Monthly Sales Forecasting

An intelligent forecasting system built on LangGraph with a multi-stage workflow for:
- Data validation and preparation
- Historical data loading
- LLM-based forecasting
- Result evaluation and reflection

See also: [TASK1_REFACTOR_GUIDE.md](./TASK1_REFACTOR_GUIDE.md)

### Task 2: New Store Forecasting

A forecasting system for new stores based on satellite imagery and store features:
- Carto image generation
- ResNet18 image feature extraction
- PCA32 + RandomForest proximity search for similar stores
- LLM aggregation of the Top 5 similar stores with analysis generation

See also: [TASK2_REFACTOR_GUIDE.md](./TASK2_REFACTOR_GUIDE.md)

## API Documentation

### Full references
- **[Full API documentation](./API_DOCUMENTATION.md)** - Detailed API reference.
- **[Frontend/backend integration guide](./FRONTEND_BACKEND_INTEGRATION.md)** - Parameter mapping and integration notes.
- **[Release baseline (2026-03-18)](./docs/RELEASE_BASELINE_2026-03-18.md)** - Current refactor close-out and release verification results.
- **[Postman collection](./postman_collection.json)** - Importable API test collection.
- **[Online docs](http://localhost:8000/docs)** - Swagger UI (available after the service starts).

### API endpoint overview

#### Task 1: Monthly Sales Forecasting

```text
GET  /api/v1/monthly/stores                            # List stores
GET  /api/v1/monthly/stores/search?q={keyword}         # Search stores
GET  /api/v1/monthly/stores/{store_id}                 # Get store details
GET  /api/v1/monthly/prediction/{store_id}             # Get a forecast report
POST /api/v1/monthly/prediction/{store_id}/generate    # Trigger report generation (async)
GET  /api/v1/monthly/prediction/{store_id}/status      # Check generation status
POST /api/v1/monthly/prediction/batch                  # Batch forecasting
GET  /api/v1/monthly/runs/overview                     # Task 1 run overview (status + duration)
GET  /api/v1/monthly/runs/dashboard                    # Task 1 dashboard payload (timeline + failure summary)
GET  /api/v1/monthly/runs                              # List Task 1 runs
GET  /api/v1/monthly/runs/{run_id}/manifest            # Run config snapshot
GET  /api/v1/monthly/runs/{run_id}/progress            # Stage progress
GET  /api/v1/monthly/runs/{run_id}/events              # Structured events
GET  /api/v1/monthly/runs/{run_id}/checkpoints         # Available checkpoints
GET  /api/v1/monthly/runs/{run_id}/checkpoints/{stage} # Checkpoint payload for one stage
```

#### Task 2: New Store Forecasting

```text
POST /api/v1/newstore/predict                          # Predict a new store
GET  /api/v1/newstore/predictions                      # List prediction results
GET  /api/v1/newstore/predictions/{store_id}           # Get prediction result details
```

For detailed behavior, see [API_DOCUMENTATION.md](./API_DOCUMENTATION.md).

## Testing

### Unit tests

```bash
python -m unittest discover -s tests -v
```

### API smoke checks

```bash
python scripts/smoke_api_checks.py
```

Optional heavyweight checks that depend on external services:

```bash
python scripts/smoke_api_checks.py --run-task2-predict --run-task1-predict-now
```

See [docs/API_SMOKE_CHECKLIST.md](./docs/API_SMOKE_CHECKLIST.md) for details.

## Tech Stack

- **FastAPI**: Web framework
- **LangGraph**: Task 1 workflow engine
- **ResNet18 + PCA**: Image feature extraction and dimensionality reduction
- **RandomForest**: Similar-store retrieval
- **OpenAI API**: LLM forecasting
- **Carto / Mapbox**: Map imagery and geospatial data

## Development

### Adding new features

1. For Task 1 features, update `task1_monthly_prediction/` and `api/routers/task1_monthly.py`.
2. For Task 2 features, update `task2_newstore_prediction/` and `api/routers/task2_newstore.py`.

### Run tests

```bash
pytest tests/
```

## Deployment

See [docs/STARTUP_SCRIPTS.md](./docs/STARTUP_SCRIPTS.md).
For long-running `systemd` deployments, see [docs/SYSTEMD_DEPLOYMENT.md](./docs/SYSTEMD_DEPLOYMENT.md).

For servers, use a proper process supervisor such as `systemd`, `supervisor`, or Docker rather than relying on a foreground shell session.

## License

Internal project.
