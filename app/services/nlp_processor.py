
import re
import unicodedata

try:
    import spacy
except ModuleNotFoundError:
    spacy = None


# Load spaCy model
nlp = spacy.load("en_core_web_sm") if spacy is not None else None


def clean_text(text: str) -> str:
    """Clean extracted document text."""

    # Remove private-use characters from PDF icon fonts
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Co"
    )

    # Normalize whitespace
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_dates(text: str) -> list:
    """Extract dates in commonly used formats."""

    date_pattern = re.compile(
        r"\b(?:"
        r"\d{4}-\d{1,2}-\d{1,2}"
        r"|"
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
        r"|"
        r"\d{1,2}(?:st|nd|rd|th)?\s+"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\.?,?\s+\d{4}"
        r"|"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|"
        r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?"
        r")\b",
        re.IGNORECASE
    )

    return [
        {
            "text": match.group(),
            "type": "DATE"
        }
        for match in date_pattern.finditer(text)
    ]


def extract_money(text: str) -> list:
    """Extract common currency amounts."""

    money_pattern = re.compile(
        r"(?<!\w)(?:"
        r"(?:₹|Rs\.?|INR)\s*[\d,]+(?:\.\d{1,2})?"
        r"|"
        r"[\d,]+(?:\.\d{1,2})?\s*(?:rupees|INR)"
        r"|"
        r"(?:\$|USD)\s*[\d,]+(?:\.\d{1,2})?"
        r"|"
        r"(?:€|EUR)\s*[\d,]+(?:\.\d{1,2})?"
        r"|"
        r"(?:£|GBP)\s*[\d,]+(?:\.\d{1,2})?"
        r")",
        re.IGNORECASE
    )

    return [
        {
            "text": match.group().strip(),
            "type": "MONEY"
        }
        for match in money_pattern.finditer(text)
    ]


def extract_tasks_and_events(text: str) -> dict:
    """Identify possible tasks and events using keyword rules."""

    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)

    task_keywords = [
        "need to",
        "have to",
        "must",
        "should",
        "remember to",
        "todo",
        "to-do",
        "submit",
        "complete",
        "finish",
        "send",
        "prepare",
        "pay",
        "attend"
    ]

    event_keywords = [
        "meeting",
        "appointment",
        "interview",
        "conference",
        "webinar",
        "workshop",
        "event",
        "scheduled",
        "appointment",
        "call with"
    ]

    tasks = []
    events = []

    for sentence in sentences:
        sentence = sentence.strip()

        if not sentence:
            continue

        lower_sentence = sentence.lower()

        if any(keyword in lower_sentence for keyword in task_keywords):
            tasks.append({
                "text": sentence,
                "type": "TASK"
            })

        if any(keyword in lower_sentence for keyword in event_keywords):
            events.append({
                "text": sentence,
                "type": "EVENT"
            })

    return {
        "tasks": tasks,
        "events": events
    }


def analyze_text(text: str) -> dict:
    """Analyze text and extract structured information."""

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    cleaned_text = clean_text(text)

    # Named Entity Recognition
    if nlp is not None:
        doc = nlp(cleaned_text)

        entities = []

        for entity in doc.ents:
            entities.append({
                "text": entity.text,
                "label": entity.label_,
                "description": spacy.explain(entity.label_)
            })
    else:
        entities = []

    # Count entity categories
    entity_counts = {}

    for entity in entities:
        label = entity["label"]
        entity_counts[label] = entity_counts.get(label, 0) + 1

    # Structured information extraction
    dates = extract_dates(cleaned_text)
    money = extract_money(cleaned_text)
    task_event_results = extract_tasks_and_events(cleaned_text)

    return {
        "success": True,
        "original_characters": len(text),
        "cleaned_characters": len(cleaned_text),

        "entity_count": len(entities),
        "entity_counts": entity_counts,
        "entities": entities,

        "dates": dates,
        "date_count": len(dates),

        "money": money,
        "money_count": len(money),

        "tasks": task_event_results["tasks"],
        "task_count": len(task_event_results["tasks"]),

        "events": task_event_results["events"],
        "event_count": len(task_event_results["events"]),

        "cleaned_text_preview": cleaned_text[:1000]
    }
