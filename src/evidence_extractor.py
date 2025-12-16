import re
from typing import Dict, Any
from .llm_classifier import decide_cat_with_llm

EVIDENCE_PATTERNS = [
    (r"\bSmartcat\b", "Вакансия/описание: Smartcat"),
    (r"\bCrowdin\b", "Вакансия/описание: Crowdin"),
    (r"\bLokalise\b", "Вакансия/описание: Lokalise"),
    (r"\bPhrase( App)?\b", "Вакансия/описание: Phrase"),
    (r"\b(RWS\s)?Trados\b", "Вакансия/описание: Trados"),
    (r"\bmemoQ\b", "Вакансия/описание: memoQ"),
    (r"\bCAT\b", "Вакансия/описание: CAT"),
    (r"\bTMS\b", "Вакансия/описание: TMS"),
    (r"Translation Memory|память перевод(ов|а)", "Признак TM/Translation Memory"),
    (r"терминолог(ия|ические базы)|glossary|терминологическая база", "Терминология/глоссарии"),
    (r"сегментаци(я|он)|segment(ation)?", "Сегментация/редактирование"),
    (r"\bLQA\b|Language QA|QA перевод", "QA/LQA"),
    (r"workflow|роль(и)|интеграци(я|и)", "Workflow/роли/интеграции"),
    (r"локализационн(ая|ые) платформ(а|ы)", "Платформа локализации"),
    (r"собственн(ая|ый) TMS|внутренн(ая|ий) TMS", "Собственная TMS"),
]

def extract_evidence(vacancy: Dict[str, Any]) -> str:
    text = " ".join([
        vacancy.get("name", ""),
        vacancy.get("snippet", {}).get("responsibility", "") or "",
        vacancy.get("snippet", {}).get("requirement", "") or "",
        vacancy.get("description", "") or ""
    ])

    # 1) быстрый матч
    for pattern, label in EVIDENCE_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return label

    # 2) семантическая классификация
    has_cat, cat_label = decide_cat_with_llm(text)
    return cat_label if has_cat else ""
