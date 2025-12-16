import logging
from tqdm import tqdm
from src.discovery_hh import search_hh, hh_extract_companies
from src.evidence_extractor import extract_evidence
from src.enrich_rusprofile import find_company_inn_and_revenue
from src.normalize import normalize_company_row
from src.export_csv import export_companies

MIN_REVENUE = 100_000_000

def pipeline():
    logging.info("Step 1: Discover companies via HH API")
    search_hh(max_pages=12, per_page=100, out_path="data/raw_hh.jsonl")  # увеличили охват

    logging.info("Step 2: Extract unique employers")
    companies = hh_extract_companies("data/raw_hh.jsonl")

    logging.info("Step 3: Evidence (regex + LLM)")
    enriched = []
    for c in tqdm(companies, desc="Evidence"):
        evidence = extract_evidence(c["raw_vacancy"])
        if not evidence:
            continue
        enriched.append({
            "name": c["name"],
            "site": c.get("site") or "",
            "cat_evidence": evidence,
            "source": "hh_api",
        })

    logging.info("Step 4: INN + revenue enrichment")
    final = []
    for c in tqdm(enriched, desc="INN+Revenue"):
        finfo = find_company_inn_and_revenue(c["name"])
        if not finfo:
            continue
        row = normalize_company_row({**c, **finfo})
        if row["revenue"] >= MIN_REVENUE and row["inn"]:
            final.append(row)

    logging.info(f"Step 5: Export CSV with {len(final)} companies")
    export_companies(final, "data/companies.csv")

if __name__ == "__main__":
    pipeline()
