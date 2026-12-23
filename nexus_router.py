"""Free-first model ranking helpers for NEXUS AI."""
from __future__ import annotations


def rank_free_models(models, task="GENERAL", requires_vision=False):
    """Return free catalog entries ordered for a task without mutating the input.

    The preferred model remains the caller's first choice. This function only
    orders fallback candidates and never assumes a model capability not in metadata.
    """
    task_name = str(task or "GENERAL").upper()
    items = [item for item in (models or []) if isinstance(item, dict) and item.get("id")]
    if requires_vision:
        vision_items = [
            item for item in items
            if "image" in (item.get("input_modalities") or [])
        ]
        if vision_items:
            items = vision_items

    def score(item):
        name = str(item.get("name") or item.get("id") or "").lower()
        model_id = str(item.get("id") or "").lower()
        context = item.get("context_length") or 0
        try:
            context = int(context)
        except (TypeError, ValueError):
            context = 0
        points = 0
        if task_name == "CODING":
            if any(token in name or token in model_id for token in ("code", "coder", "devstral")):
                points += 100
        elif task_name == "ANALYSIS":
            points += min(context // 8192, 30)
            if any(token in name or token in model_id for token in ("reason", "thinking", "deep")):
                points += 40
        elif task_name == "CREATIVE":
            if any(token in name or token in model_id for token in ("creative", "writer", "prose")):
                points += 30
        points += min(context // 32768, 10)
        return (-points, -context, model_id)

    return sorted(items, key=score)
