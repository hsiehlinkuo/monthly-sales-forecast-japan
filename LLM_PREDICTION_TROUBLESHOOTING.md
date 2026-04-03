# LLM Prediction Troubleshooting Guide

## Symptom

The API returns:

```json
{
  "reasoning": "LLM prediction failed, using similarity-based baseline.",
  "similar_stores": [...],
  "predicted_sales": null
}
```

In this state, every `predicted_sales` value is `null`.

## Possible Causes

### 1. OpenAI API configuration issues

**Check**

```bash
python3 debug_llm_prediction.py
```

**Common problems**
- API key is missing or incorrect
- Base URL is wrong
- Model name does not support vision input
- API quota is exhausted or rate-limited

**Fix**

```bash
cat .env | grep OPENAI

OPENAI_API_KEY=sk-xxx...
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
```

### 2. The selected model does not support vision

**Problem**: The configured model cannot accept image input.

**Check**
- `gpt-3.5-turbo` - no vision support
- `gpt-4` - no vision support unless using a vision-capable variant
- `gpt-4-vision-preview` - supported
- `gpt-4o` - supported
- `gpt-4o-mini` - supported

**Fix**

```bash
OPENAI_MODEL=gpt-4o
```

### 3. LLM response parsing fails

**Problem**: The LLM does not return JSON in the expected schema.

**Check logs**

```bash
tail -f api.log | grep "Failed to parse LLM output"
```

**Expected format**

```json
{
  "reasoning for the monthly average sales of the new store": [
    "sentence 1",
    "sentence 2"
  ],
  "predicted monthly average sales of the new store": 7500000
}
```

**Common parsing issues**
- The LLM returns explanatory prose around the JSON
- Field names do not match
- Numbers include commas or other invalid formatting

**Fix**

Inspect the raw output logged by `_parse_llm_output`.

### 4. Image encoding or path issues

**Problem**: The satellite image is missing or unreadable.

**Check**

```bash
ls -la data/raw/satellite/ | head -10
ls -la data/satellite_images/ | tail -5
```

**Fix**
- Make sure the Mapbox token is valid
- Confirm the image download step succeeded
- Verify the file format is PNG or JPEG

### 5. API timeout or request failure

**Problem**: The OpenAI API request times out or returns an error.

**Check logs**

```bash
grep -i "error\|timeout\|failed" api.log | tail -20
```

**Common errors**
- `RateLimitError`
- `APIConnectionError`
- `AuthenticationError`
- `InvalidRequestError`

**Fix**
- Add or tune retry logic
- Reduce concurrency
- Verify network connectivity
- Recheck the API key

## Quick Diagnostic Flow

### Step 1: Check environment config

```bash
python3 debug_llm_prediction.py
```

### Step 2: Inspect server logs

```bash
tail -100 api.log | grep -i "error\|failed"
tail -f api.log
```

### Step 3: Test a single prediction

```bash
curl -X POST http://localhost:8000/api/v1/newstore/predict \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 34.75,
    "longitude": 134.02,
    "characteristics": {
      "population": 5000000,
      "storeLocation": "suburban",
      "storeType": "1",
      "complexFacilities": "yes",
      "parkingAvailable": "yes",
      "storefrontArea": 20.0,
      "rent": 200000
    },
    "poiCounts": {
      "office": 10,
      "industrialLogistics": 20,
      "educationCulture": 15,
      "tourism": 5,
      "retailDining": 25
    }
  }'
```

### Step 4: Inspect saved results

```bash
ls -lt results/task2_predictions/ | head -5
cat results/task2_predictions/NS_*.json | jq '.similar_stores[0].predicted_sales'
```

## Temporary Fallback

If LLM prediction keeps failing, the system falls back to similarity-based estimates:

```python
top1_pred = similar_stores[0].avg_sales
top2_avg = np.mean([s.avg_sales for s in similar_stores[:2]])
```

This is a reasonable fallback, but it usually reduces accuracy.

## Code Fixes Already Applied

1. Fixed log format strings that were missing the `f` prefix

```python
# Before
log_success("  ✓ [{i+1}] {pred['reference_store']}: ...")

# After
log_success(f"  ✓ [{i+1}] {pred['reference_store']}: ...")
```

## Improvements Still Worth Verifying

1. Add more detailed error logs
2. Add stricter validation of LLM responses
3. Improve retry behavior
4. Refine prompts to increase parse success

## What to Include When Escalating

If the issue persists, collect:
1. The full error log
2. Your `.env` values with secrets redacted
3. The output from `debug_llm_prediction.py`
4. One example failed prediction request
