import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from .utils import get

# HH public API search endpoint
HH_SEARCH_URL = "https://api.hh.ru/vacancies"

KEYWORDS = [
    "локализация", "localization", "перевод", "translation",
    "CAT", "TMS", "Translation Memory", "терминология",
    "Smartcat", "Crowdin", "Lokalise", "Phrase", "Trados", "memoQ",
    "QA LQA", "Language QA", "глоссарий"
]

AREAS = [1, 2, 3, 4, 2019]  # крупные регионы РФ (Москва, СПб и др.) + Россия в целом

def search_hh(max_pages: int = 10, per_page: int = 100, out_path: str = "data/raw_hh.jsonl") -> None:
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fout:
        for kw in KEYWORDS:
            for area in AREAS:
                for page in range(max_pages):
                    params = {
                        "text": kw,
                        "area": area,
                        "per_page": per_page,
                        "page": page,
                        "search_field": "name,description"
                    }
                    try:
                        resp = get(HH_SEARCH_URL, params=params)
                        data = resp.json()
                    except Exception as e:
                        logging.warning(f"HH fetch error: {e}")
                        break
                    items = data.get("items", [])
                    if not items:
                        break
                    for it in items:
                        fout.write(json.dumps(it, ensure_ascii=False) + "\n")
            logging.info(f"Done keyword: {kw}")

def hh_extract_companies(raw_path: str = "data/raw_hh.jsonl") -> List[Dict[str, Any]]:
    companies = []
    seen = set()
    with open(raw_path, "r", encoding="utf-8") as fin:
        for line in fin:
            v = json.loads(line)
            emp = v.get("employer") or {}
            name = emp.get("name")
            site = (emp.get("alternate_url") or "").strip()
            vacancy_url = v.get("alternate_url")
            if not name:
                continue
            key = (name, site)
            if key in seen:
                continue
            seen.add(key)
            companies.append({
                "name": name,
                "site": site,
                "vacancy_url": vacancy_url,
                "raw_vacancy": v
            })
    return companies
