import re
from typing import Dict

def normalize_company_row(row: Dict) -> Dict:
    name = re.sub(r"\s{2,}", " ", (row.get("name") or "").strip())
    site = (row.get("site") or "").strip()
    if site and not site.startswith(("http://", "https://")):
        site = "https://" + site
    if site.endswith("/"):
        site = site[:-1]
    return {
        "inn": (row.get("inn") or "").strip(),
        "name": name,
        "revenue": int(row.get("revenue") or 0),
        "site": site,
        "cat_evidence": (row.get("cat_evidence") or "").strip(),
        "source": (row.get("source") or "").strip(),
    }
