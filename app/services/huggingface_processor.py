
MODEL_NAME = "dslim/bert-base-NER"
ner_pipeline = None


def get_ner_pipeline():
    global ner_pipeline

    if ner_pipeline is None:
        try:
            from transformers import pipeline

            ner_pipeline = pipeline(
                "token-classification",
                model=MODEL_NAME,
                aggregation_strategy="simple"
            )
        except Exception as error:
            raise RuntimeError(
                "Hugging Face entity analysis is unavailable."
            ) from error

    return ner_pipeline


def analyze_with_huggingface(text: str) -> dict:
    """Extract named entities using Hugging Face."""

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    results = get_ner_pipeline()(text[:5000])

    # Merge adjacent entity fragments with the same label
    merged_entities = []

    for item in results:
        start = item.get("start")
        end = item.get("end")
        label = item["entity_group"]

        if (
            merged_entities
            and start is not None
            and merged_entities[-1]["label"] == label
            and merged_entities[-1]["end"] == start
        ):
            merged_entities[-1]["end"] = end
            merged_entities[-1]["confidence"] = min(
                merged_entities[-1]["confidence"],
                float(item["score"])
            )
        else:
            merged_entities.append({
                "start": start,
                "end": end,
                "label": label,
                "confidence": float(item["score"])
            })

    entities = []

    for item in merged_entities:
        start = item["start"]
        end = item["end"]

        if start is None or end is None:
            continue

        entities.append({
            "text": text[start:end],
            "label": item["label"],
            "confidence": round(item["confidence"], 4)
        })

    return {
        "success": True,
        "model": MODEL_NAME,
        "entity_count": len(entities),
        "entities": entities
    }
