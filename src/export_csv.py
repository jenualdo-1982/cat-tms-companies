import csv
from typing import List, Dict

COLUMNS = ["inn", "name", "revenue", "site", "cat_evidence", "source"]

def export_companies(rows: List[Dict], path: str = "data/companies.csv") -> None:
    with open(path, "w", encoding="utf-8", newline="") as fout:
        writer = csv.DictWriter(fout, fieldnames=COLUMNS)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in COLUMNS})
