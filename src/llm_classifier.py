import os
import json
import hashlib
import logging
from typing import Dict, Any, Optional, Tuple
from jsonschema import validate, ValidationError
from .utils import SESSION, REQUEST_TIMEOUT

LLM_ENABLE = os.getenv("LLM_ENABLE", "true").lower() == "true"
LLM_API_BASE = os.getenv("LLM_API_BASE", "https://api.openai.com/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "25"))

SCHEMA = {
    "type": "object",
    "properties": {
        "has_cat": {"type": "boolean"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "evidence_label": {"type": "string"},
        "evidence_quote": {"type": "string"},
        "cat_features": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["TM", "Terminology", "Segmentation", "QA/LQA", "Collaboration", "Workflow/roles", "Integrations", "TMS"]
            }
        },
        "notes": {"type": "string"}
    },
    "required": ["has_cat", "confidence", "evidence_label", "evidence_quote", "cat_features"],
    "additionalProperties": False
}

PROMPT_SYSTEM = """You are a precise classifier for CAT/TMS evidence in Russian companies.
Task:
Given a text snippet (vacancy, company page, blog, case, tender), decide if it contains credible evidence that the company uses a CAT system / TMS / localization platform (as defined below), and extract a short explanation.

Definition of CAT/TMS evidence (at least one is enough):
- Translation Memory (TM), терминологические базы/глоссарии
- Сегментация/редактирование переводов на уровне сегментов
- QA/LQA для переводов
- Совместная работа переводчиков, роли/workflow
- Интеграции/платформа локализации (Smartcat, Crowdin, Lokalise, Phrase, Trados, memoQ, собственная TMS)
- Управление процессом локализации, включая интеграции CI/CD локализации

Output strictly in JSON with keys:
{
  "has_cat": true|false,
  "confidence": 0..1,
  "evidence_label": "short label",
  "evidence_quote": "short quote",
  "cat_features": ["TM", "Terminology", "Segmentation", "QA/LQA", "Collaboration", "Workflow/roles", "Integrations", "TMS"],
  "notes": "brief context"
}

Rules:
- Be conservative: require explicit features/platforms or clearly described CAT/TMS functionality.
- If ambiguous or generic (“мы используем переводы”), return has_cat=false.
- Prefer short, audit-friendly quotes.
"""

PROMPT_USER_TEMPLATE = "Text:\n```\n{text}\n```"

CACHE: Dict[str, Dict[str, Any]] = {}

def _cache_key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def classify_text(text: str) -> Optional[Dict[str, Any]]:
    if not LLM_ENABLE or not LLM_API_KEY:
        return None

    key = _cache_key(text)
    if key in CACHE:
        return CACHE[key]

    payload = {
        "model": LLM_MODEL,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": PROMPT_SYSTEM},
            {"role": "user", "content": PROMPT_USER_TEMPLATE.format(text=text[:8000])}
        ]
    }
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json"
    }
    url = f"{LLM_API_BASE}/chat/completions"
    try:
        resp = SESSION.post(url, headers=headers, json=payload, timeout=LLM_TIMEOUT or REQUEST_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        obj = json.loads(content)
        validate(instance=obj, schema=SCHEMA)
        CACHE[key] = obj
        return obj
    except (json.JSONDecodeError, KeyError, ValidationError) as e:
        logging.warning(f"LLM output invalid: {e}")
        return None
    except Exception as e:
        logging.warning(f"LLM classify error: {e}")
        return None

def decide_cat_with_llm(text: str) -> Tuple[bool, str]:
    """
    Returns (has_cat, cat_evidence_label)
    """
    result = classify_text(text)
    if not result:
        return (False, "")
    if result.get("has_cat"):
        label = result.get("evidence_label") or ""
        quote = result.get("evidence_quote") or ""
        features = result.get("cat_features") or []
        features_str = ", ".join(features)
        cat_evidence = f"{label} | {features_str} | «{quote}»"
        return (True, cat_evidence[:300])  # краткость для CSV
    return (False, "")
