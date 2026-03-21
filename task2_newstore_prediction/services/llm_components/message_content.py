from __future__ import annotations

from typing import Dict, List, Optional

from ...models.store import SimilarStore


def compute_max_workers(total: int, parallelism: int) -> int:
    if total <= 0:
        return 1
    return min(max(1, parallelism), total)


def build_message_content(
    *,
    prompt: str,
    reference_store_name: str,
    reference_store_image_b64: Optional[str],
    new_store_image_b64: Optional[str],
) -> List[Dict]:
    content: List[Dict] = [
        {
            "type": "text",
            "text": f"Reference store satellite image ({reference_store_name}):",
        }
    ]
    if reference_store_image_b64:
        content.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{reference_store_image_b64}"
                },
            }
        )
    else:
        content.append(
            {
                "type": "text",
                "text": "Satellite evidence insufficient for reference store image.",
            }
        )

    content.append({"type": "text", "text": "New store satellite image:"})
    if new_store_image_b64:
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{new_store_image_b64}"},
            }
        )
    else:
        content.append(
            {
                "type": "text",
                "text": "Satellite evidence insufficient for new store image.",
            }
        )

    content.append({"type": "text", "text": f"\n\n{prompt}"})
    return content


def build_error_prediction(reference_store: SimilarStore, exc: Exception) -> dict:
    return {
        "reference_store": reference_store.store_name,
        "reference_sales": int(
            round(float(reference_store.ml_reference_prediction or reference_store.avg_sales or 0))
        ),
        "similarity_score": reference_store.similarity_score,
        "prediction_text": f"Error: {str(exc)}",
    }
