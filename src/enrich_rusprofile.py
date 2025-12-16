import re
import logging
from typing import Optional, Dict
from bs4 import BeautifulSoup
from .utils import get

# Примеры URL; структура у площадок меняется, код писан с запасом:
RUSPROFILE_SEARCH = "https://www.rusprofile.ru/search"
LISTORG_SEARCH = "https://www.list-org.com/search"

def parse_revenue_text(txt: str) -> Optional[int]:
    # Нормализация чисел: "1 234 567 ₽", "1,234,567 руб.", "1.23 млрд ₽"
    txt = txt.replace("\xa0", " ").replace("руб.", " ").replace("₽", " ").lower()
    m_bln = re.search(r"([\d\.,]+)\s*млрд", txt)
    m_mln = re.search(r"([\d\.,]+)\s*млн", txt)
    if m_bln:
        val = float(m_bln.group(1).replace(",", "."))
        return int(val * 1_000_000_000)
    if m_mln:
        val = float(m_mln.group(1).replace(",", "."))
        return int(val * 1_000_000)
    m_num = re.search(r"([\d\s]+)", txt)
    if m_num:
        return int(re.sub(r"\s+", "", m_num.group(1)))
    return None

def find_company_inn_and_revenue(name: str) -> Optional[Dict]:
    # Сначала Rusprofile
    try:
        rp = get(RUSPROFILE_SEARCH, params={"search": name})
        soup = BeautifulSoup(rp.text, "lxml")
        card = soup.select_one(".company-item")
        if card:
            inn_el = card.find(string=re.compile(r"ИНН"))
            inn = None
            if inn_el:
                m = re.search(r"ИНН[:\s]+(\d+)", inn_el)
                inn = m.group(1) if m else None
            title_el = card.select_one(".company-item__title a")
            full_name = title_el.get_text(strip=True) if title_el else name
            revenue_el = card.find(string=re.compile(r"Выручка", re.IGNORECASE))
            revenue = None
            if revenue_el:
                # соседний элемент с числом
                next_txt = revenue_el.parent.get_text(" ", strip=True)
                revenue = parse_revenue_text(next_txt)
            site = None
            site_el = card.select_one("a[href^='http']")
            if site_el:
                site = site_el.get("href")
            if inn and revenue:
                return {"inn": inn, "name": full_name, "revenue": revenue, "site": site or ""}
    except Exception as e:
        logging.warning(f"Rusprofile error for {name}: {e}")

    # fallback: List-Org
    try:
        lo = get(LISTORG_SEARCH, params={"val": name})
        soup = BeautifulSoup(lo.text, "lxml")
        row = soup.select_one(".org_list .row")
        if row:
            text = row.get_text(" ", strip=True)
            inn_m = re.search(r"ИНН[:\s]+(\d+)", text)
            inn = inn_m.group(1) if inn_m else None
            full_name = re.sub(r"\s{2,}", " ", text.split("ИНН")[0]).strip()
            # На странице организации обычно есть выручка; простой вариант — перейти по ссылке:
            link = row.select_one("a[href]")
            revenue = None
            site = ""
            if link and link["href"]:
                detail = get("https://www.list-org.com" + link["href"])
                dsoup = BeautifulSoup(detail.text, "lxml")
                rev_el = dsoup.find(string=re.compile(r"Выручка", re.IGNORECASE))
                if rev_el:
                    revenue = parse_revenue_text(rev_el.parent.get_text(" ", strip=True))
                site_el = dsoup.select_one("a[href^='http']")
                if site_el:
                    site = site_el.get("href")
            if inn and revenue:
                return {"inn": inn, "name": full_name, "revenue": revenue, "site": site}
    except Exception as e:
        logging.warning(f"List-Org error for {name}: {e}")

    return None
