import requests

API_URL = "https://api.deepseek.com/user/balance"


def fetch_balance(api_key):
    resp = requests.get(
        API_URL,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    info = data["balance_infos"][0]
    return float(info["total_balance"]), info["currency"]


def fetch_first_balance(api_keys):
    for key in api_keys:
        key = key.strip()
        if key:
            return fetch_balance(key)
    raise ValueError("No valid API keys")
