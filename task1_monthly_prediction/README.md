# HokkaHokkaTei Sales Forecasting System

This module implements a LangGraph-based monthly sales-level forecasting workflow for HokkaHokkaTei stores. It uses LLM reasoning, historical data, and reflection records to improve future predictions.

## Quick Start

### 1. Clone the repository

This project uses Git LFS for large files such as satellite imagery and Excel workbooks.

```bash
# Install Git LFS first
brew install git-lfs
git lfs install

git clone https://github.com/hsiehlinkuo/MonthlySalesForecastMaterialsforJapan-PkuScl-.git
cd MonthlySalesForecastMaterialsforJapan-PkuScl-
```

### 2. Configure API keys

```bash
cp .env.example .env
```

Then edit the project-root `.env` with your LLM credentials.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run a forecast

```bash
python task1_monthly_prediction/run.py --shop-id 330155
```

## What This Module Does

This system forecasts monthly sales levels for HokkaHokkaTei stores in Japan.

Core characteristics:
- LangGraph orchestrates a multi-stage forecasting workflow
- supports multiple data sources such as sales, traffic, satellite imagery, and promotions
- dynamically selects prompt templates based on actual monthly data availability
- learns from historical forecast mistakes through reflection records
- supports a full train -> predict -> evaluate cycle

Prediction goal:
- input: current-month sales data, historical trend, and optional map / traffic / promotion data
- output: next-month sales level on a 1-20 scale

## Architecture

```text
task1_monthly_prediction/
├── config.py              # API, path, and experiment configuration
├── state.py               # LangGraph state definitions
├── graph.py               # Workflow graph and routing
├── run.py                 # CLI entrypoint
├── .env                   # Environment variables
├── requirements.txt       # Python dependencies
├── nodes/
│   ├── data_check.py      # Data validation and auto-generation
│   ├── data_prepare.py    # Store-level initialization
│   ├── load_month.py      # Monthly data loading
│   ├── predict.py         # Initial and reflection-aware prediction
│   ├── reflect.py         # Reflection generation
│   └── evaluate.py        # Metric calculation
└── utils/
    ├── data_loader.py     # Data loading and prompt-type selection
    ├── prompt_builder.py  # Prompt assembly
    └── llm_client.py      # LLM API client and retry logic
```

## Installation and Configuration

### Dependencies

```bash
pip install -r requirements.txt
```

Key packages:
- `langgraph`
- `langchain-core`
- `openai`
- `pandas`
- `numpy`
- `openpyxl`
- `python-dotenv`

### API configuration

Example `.env`:

```env
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat

LLM_ENABLE_THINKING=true
LLM_THINKING_BUDGET=4096
```

Supported providers:
- DeepSeek API
- MiMo-compatible API endpoints
- any OpenAI-compatible API

Thinking mode:
- `LLM_ENABLE_THINKING=true` enables deeper reasoning before answering
- `LLM_ENABLE_THINKING=false` disables the thinking path for faster responses
- `LLM_THINKING_BUDGET` controls the token budget for the thinking phase

### Data prerequisites

Expected structure:

```text
data/
├── raw/
│   ├── sales/
│   ├── traffic/
│   │   └── matched_with_meshdata_results.csv
│   ├── promotion/
│   │   └── HokaTwitter_filtered_marked_with_shop.csv
│   ├── satellite/
│   │   └── {shop_id}.png
│   └── shop_sales_stats.xlsx
├── processed/
│   └── task1_monthly_features.parquet
└── scripts/
    └── build_task1_monthly_feature_table.py
```

## Usage

### Basic usage

```bash
# Full flow: 24 months of training + 11 months of prediction
python task1_monthly_prediction/run.py --shop-id 330155

# By store ID
python task1_monthly_prediction/run.py --shop-id 330155
```

### Custom month ranges

```bash
python task1_monthly_prediction/run.py --shop-id 330155 \
  --train-months 202204 202205 202206 202207 202208 \
  --predict-months 202404 202405 202406

python task1_monthly_prediction/run.py --shop-id 330155 --skip-train
```

### Output files

Results are written under `results/`:

```text
results/
├── predictions/
│   ├── {shop_id}_evaluation.json
│   └── {shop_id}_annual_report.json
└── reflections/
    ├── {shop_id}_{month}_reflection.json
    └── {shop_id}_{month}_true.json
```

Notes:
- terminal reports display the target forecast month (`next_month`), not the source month
- actual sales values come from `shop_sales_stats.xlsx`
- evaluation JSON includes both initial predictions and reflection-adjusted predictions

## Workflow Summary

High-level flow:

1. `check_data`
   - validates raw inputs such as sales, traffic, promotion, and satellite imagery
   - checks existing generated JSON files
   - auto-generates missing JSON payloads when needed
2. `prepare_data`
   - resolves store ID
   - determines which data sources are available
   - loads satellite imagery and actual sales labels
3. training loop
   - `load_month`
   - `predict_initial`
   - `reflect`
   - move to the next training month
4. prediction loop
   - `load_month`
   - `predict_initial`
   - `predict_with_reflection`
   - move to the next prediction month
5. `evaluate`
   - calculates QWK and business metrics
   - emits the evaluation report

## Data Validation and Auto-generation

Before forecasting, the system checks:
- raw sales data
- traffic CSV availability
- promotion CSV availability
- satellite image availability
- already-generated monthly JSON files

If generated JSON is missing, the system can automatically build it from the source data.

## Data Formats

### Monthly sales JSON

```json
{
  "current month": "202404",
  "sales level in current month": 16,
  "surrounding crowd flow volume in current month": 173807,
  "surrounding crowd flow volume in the next month": 177515,
  "menu items to be removed in the next month": ["item1", "item2"],
  "menu items to be added in the next month": ["item3", "item4"]
}
```

### Promotion JSON

```json
{
  "current month": "202404",
  "number of promotional posts in current month": 3,
  "number of promotional posts in the next month": 9,
  "promotional posts in current month": ["post1", "post2"],
  "promotional posts in the next month": ["post3", "post4"]
}
```

### Reflection record

```json
{
  "next month": "202405",
  "actual sales level in the next month": 16,
  "previous prediction": {
    "next month": "202405",
    "sales level in the next month": 18
  },
  "relative error": 2,
  "why wrong": "Overestimated the impact of promotions...",
  "revision process": "Should consider seasonal factors...",
  "revised reasoning": {
    "reasoning of the sales in the next month": ["reason1", "reason2"],
    "next month": "202405",
    "sales level in the next month": 16
  }
}
```

## Sales Level Definition

| Level | Sales range (JPY) | Interval mean |
|---|---|---|
| 1 | 0 - 10,000 | 5,000 |
| 2 | 10,000 - 100,000 | 55,000 |
| 3 | 100,000 - 300,000 | 200,000 |
| 4 | 300,000 - 900,000 | 600,000 |
| 5 | 900,000 - 1,500,000 | 1,200,000 |
| 6 | 1,500,000 - 2,100,000 | 1,800,000 |
| 7 | 2,100,000 - 2,700,000 | 2,400,000 |
| 8 | 2,700,000 - 3,000,000 | 2,850,000 |
| 9 | 3,000,000 - 3,300,000 | 3,150,000 |
| 10 | 3,300,000 - 3,600,000 | 3,450,000 |
| 11 | 3,600,000 - 3,900,000 | 3,750,000 |
| 12 | 3,900,000 - 4,500,000 | 4,200,000 |
| 13 | 4,500,000 - 5,100,000 | 4,800,000 |
| 14 | 5,100,000 - 5,700,000 | 5,400,000 |
| 15 | 5,700,000 - 6,300,000 | 6,000,000 |
| 16 | 6,300,000 - 6,900,000 | 6,600,000 |
| 17 | 6,900,000 - 7,500,000 | 7,200,000 |
| 18 | 7,500,000 - 8,100,000 | 7,800,000 |
| 19 | 8,100,000 - 10,000,000 | 9,050,000 |
| 20 | 10,000,000+ | 10,000,000 |

## Prompt-Type Selection

Prompt templates are selected dynamically based on available monthly data:

| Available data | Prompt type | Dimensions |
|---|---|---|
| core reasoning only | `11` | baseline, trend, time, menu |
| multi-angle reasoning only | `12` | baseline, trend, time, menu |
| + satellite image | `22` | baseline, trend, geography, time, menu |
| + satellite image + traffic | `42` | above + crowd flow |
| + satellite image + promotion | `52` | above + promotion |
| + satellite image + traffic + promotion | `32` | full feature set |

Only a subset of stores has promotion data, so promotion-aware prompt types apply only where that data exists.

The final template selection is managed centrally by `task1_monthly_prediction/utils/task1_prompt_registry.py`.

## Reflection Learning

During training:
- the system predicts one month
- compares the result with ground truth
- records either an error reflection or a confirmed correct pattern

During future prediction:
- the system loads historical reflections for the same month in prior years
- uses them to refine the next prediction

Reflection record types:
- `*_reflection.json`: error analysis and corrected reasoning
- `*_true.json`: successful patterns worth preserving

Trend rules:
- upward if all year-over-year comparisons rise
- downward if all comparisons fall
- fluctuating otherwise

## Evaluation Metrics

### QWK

Quadratic Weighted Kappa measures agreement on sales-level prediction:
- `1.0` means perfect agreement
- `0.0` is comparable to random guessing
- `< 0` is worse than random guessing

### Other metrics

| Metric | Meaning | Calculation basis |
|---|---|---|
| Accuracy | exact level match ratio | sales level |
| MAE | mean absolute error | actual sales amount |
| MAPE | mean absolute percentage error | actual sales amount |
| wMAPE | weighted mean absolute percentage error | actual sales amount |

Important note:
- training metrics focus on level prediction quality
- forecast-stage MAE, MAPE, and wMAPE are evaluated against actual business sales amounts

## Main Files

### Core files

| File | Purpose |
|---|---|
| `config.py` | API, path, and experiment config |
| `state.py` | LangGraph state definitions |
| `graph.py` | workflow graph construction |
| `run.py` | CLI entrypoint |

### Node files

| File | Purpose |
|---|---|
| `nodes/data_check.py` | source-data validation and JSON generation |
| `nodes/data_prepare.py` | data preparation and capability detection |
| `nodes/load_month.py` | monthly JSON loading and prompt selection |
| `nodes/predict.py` | initial and reflection-aware prediction |
| `nodes/reflect.py` | error analysis and reflection record generation |
| `nodes/evaluate.py` | metric computation |

### Utility files

| File | Purpose |
|---|---|
| `utils/data_loader.py` | data loading and prompt-type selection |
| `utils/prompt_builder.py` | prompt template loading and composition |
| `utils/llm_client.py` | LLM API calls, JSON parsing, and retry logic |
