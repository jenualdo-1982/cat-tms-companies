import os
import time
import random
import logging
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import requests

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": os.getenv("USER_AGENT", "Mozilla/5.0"),
    "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
})

if os.getenv("PROXY_URL"):
    SESSION.proxies.update({"http": os.getenv("PROXY_URL"), "https": os.getenv("PROXY_URL")})

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "15"))

class HttpError(Exception):
    pass

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8),
       retry=retry_if_exception_type(HttpError))
def get(url, params=None, headers=None):
    resp = SESSION.get(url, params=params, headers=headers, timeout=REQUEST_TIMEOUT)
    if resp.status_code >= 400:
        raise HttpError(f"HTTP {resp.status_code} for {url}")
    # мягкая задержка, чтобы не шуметь
    time.sleep(random.uniform(0.7, 1.6))
    return resp
