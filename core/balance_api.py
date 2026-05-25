import logging
import requests

logger = logging.getLogger(__name__)

API_URL = "https://api.deepseek.com/user/balance"


def fetch_balance(api_key, retries=2):
    for attempt in range(retries + 1):
        try:
            resp = requests.get(
                API_URL,
                headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            balance_infos = data.get("balance_infos")
            if not balance_infos:
                raise ValueError(f"balance_infos is empty or missing in API response: {data}")
            info = balance_infos[0]
            balance = info.get("total_balance")
            currency = info.get("currency", "CNY")
            if balance is None:
                raise KeyError("total_balance missing in balance_infos[0]")
            return float(balance), currency
        except (requests.RequestException, ValueError, KeyError, IndexError) as e:
            logger.warning("API attempt %d/%d failed: %s", attempt + 1, retries + 1, e)
            if attempt == retries:
                raise
    raise RuntimeError("unreachable")


def fetch_first_balance(api_keys):
    if not api_keys:
        raise ValueError("No API keys configured")
    for key in api_keys:
        key = key.strip()
        if key:
            return fetch_balance(key)
    raise ValueError("No valid API keys")
