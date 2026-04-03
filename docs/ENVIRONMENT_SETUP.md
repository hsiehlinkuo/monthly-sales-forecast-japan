# Environment Variable Setup Guide

## Overview

This project uses a `.env` file to manage environment variables. The service loads `.env` automatically during startup.

## Quick Start

1. Copy the example config:

```bash
cp .env.example .env
```

2. Edit `.env` and fill in your API keys.

3. Validate the setup:

```bash
python scripts/check_env.py
```

4. Start the service:

```bash
./start_api.sh
# or run uvicorn directly
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

## Environment Variables

### Required variables

#### `MAPBOX_TOKEN`
- **Purpose**: Task 2 uses it to download satellite imagery for new store locations.
- **How to get it**:
  1. Visit https://www.mapbox.com/
  2. Create an account
  3. Generate an access token in the dashboard
- **Example**: `sk.eyJ1IjoieW91cl91c2VybmFtZSIsImEiOiJjbG1peGQ5bjMwMzZoMnFvcG5wOXdwd3BxIn0.example_token_string`

#### `OPENAI_API_KEY`
- **Purpose**: Task 2 uses it for LLM-driven new-store forecasting, and Task 1 can reuse it as well.
- **How to get it**:
  1. Visit https://platform.openai.com/
  2. Create an account
  3. Generate a key on the API Keys page
- **Example**: `sk-cTz4e398fa2937113d2914a82e465aefec7bf99bdf8qn6ZB`

#### `OPENAI_BASE_URL`
- **Purpose**: Base URL for an OpenAI-compatible API endpoint used by both Task 1 and Task 2.
- **Example**: `https://api.openai.com/v1` or your proxy endpoint

#### `OPENAI_MODEL`
- **Purpose**: Model name used by both Task 1 and Task 2.
- **Example**: `gpt-5.4`

### Optional variables

#### `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`
- **Purpose**: Task 1-specific override values. If omitted, Task 1 falls back to `OPENAI_*`.
- **Notes**: If `OPENAI_*` is already fully configured, you do not need to set `LLM_*` separately.

#### `FAISS_INDEX_PATH`
- **Purpose**: Path to the FAISS vector index file
- **Default**: `vector_db/faiss_index.faiss`

#### `METADATA_PATH`
- **Purpose**: Path to the store metadata CSV file
- **Default**: `vector_db/store_metadata.csv`

#### `API_HOST`
- **Purpose**: API host bind address
- **Default**: `0.0.0.0`

#### `API_PORT`
- **Purpose**: API port
- **Default**: `8000`

#### `NEWSTORE_FORCE_MOCK_PREDICT`
- **Purpose**: Emergency downgrade switch for Task 2 `/predict` to force mock responses
- **Default**: `false`

#### `TASK2_CLIP_ISOLATE_PROCESS`
- **Purpose**: Run CLIP in an isolated process so low-level inference failures do not crash the main API process
- **Default**: `true`

#### `TASK2_CLIP_MAX_IMAGE_SIDE`
- **Purpose**: Resize limit for the longest image side before Task 2 embedding
- **Default**: `1024`

#### `TASK2_CLIP_EMBED_TIMEOUT_SEC`
- **Purpose**: Timeout in seconds for a single embedding call
- **Default**: `45`

#### `TASK2_IMAGE_EMBED_FALLBACK_POLICY`
- **Purpose**: Fallback behavior when image embedding fails (`zero` or `raise`)
- **Default**: `zero`

## How `.env` is loaded

The system automatically loads `.env` in these places:

1. `api/main.py` - the main API entrypoint
2. `api/config.py` - configuration management
3. Startup scripts - `start_api.sh`, `start_api_auto.sh`, `start_api_extended_timeout.sh`, and `start_api_frontend_compatible.sh`

No matter which startup path you use, the environment variables are loaded consistently.

## Validate the Configuration

### Method 1: Use the check script

```bash
python scripts/check_env.py
```

### Method 2: Check API health

```bash
curl http://localhost:8000/api/v1/newstore/health
```

If the response includes `{"status":"healthy",...}`, the environment configuration is working.

## Common Issues

### Q: Missing environment variable

**Error**: `MAPBOX_TOKEN environment variable is not set`

**Fix**:
1. Make sure `.env` exists.
2. Make sure the required key is defined in `.env`.
3. Restart the API service.

### Q: Invalid API key

**Error**: `401 Unauthorized` or `Invalid API Key`

**Fix**:
1. Verify the API key was copied correctly, including whitespace.
2. Confirm the key is still active.
3. Confirm the account has enough quota.

### Q: Using a proxy endpoint

If you are using an OpenAI-compatible proxy such as GPTSapi:

```bash
OPENAI_BASE_URL=https://api.gptsapi.net/v1
OPENAI_API_KEY=your_proxy_service_key
```

## Security Recommendations

1. **Do not commit `.env` to Git**
   `.env` is already listed in `.gitignore`; only commit `.env.example`.

2. **Rotate API keys regularly**
   This is especially important after any suspected leak.

3. **Use environment variables instead of hardcoding**
   Never hardcode API keys in source files.

4. **Scope API key permissions narrowly**
   Grant only the permissions you need and use quota limits when possible.

## Example `.env`

```bash
# Mapbox API token (used to download satellite imagery)
MAPBOX_TOKEN=sk.your_mapbox_token_here

# OpenAI API settings shared by Task 1 and Task 2
OPENAI_API_KEY=sk-your_openai_key_here
OPENAI_BASE_URL=https://api.gptsapi.net/v1
OPENAI_MODEL=gpt-5.4

# Task 1 LLM overrides
LLM_API_KEY=sk-your_llm_key_here
LLM_BASE_URL=https://api.gptsapi.net/v1
LLM_MODEL=gpt-5.4

# FAISS and metadata paths
FAISS_INDEX_PATH=vector_db/faiss_index.faiss
METADATA_PATH=vector_db/store_metadata.csv

# Server settings
API_HOST=0.0.0.0
API_PORT=8000

# Optional Task 2 stability switches
NEWSTORE_FORCE_MOCK_PREDICT=false
TASK2_CLIP_ISOLATE_PROCESS=true
TASK2_CLIP_MAX_IMAGE_SIDE=1024
TASK2_CLIP_EMBED_TIMEOUT_SEC=45
TASK2_IMAGE_EMBED_FALLBACK_POLICY=zero
```
