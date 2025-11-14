# github_lookup.py
import requests
import time
import os

HEADERS = {"User-Agent": "SEVA-OSINT-Agent/1.0"}
GITHUB_API = "https://api.github.com"

def get_org_members(org, token=None, max_pages=3):
    # Allow passing a token explicitly, or provide one via the GITHUB_TOKEN env var.
    if token is None:
        token = os.getenv("GITHUB_TOKEN")
    headers = HEADERS.copy()
    if token:
        headers["Authorization"] = f"token {token}"
    else:
        # Warn the caller: unauthenticated requests are subject to low rate limits.
        print("[github] No token provided; requests will be unauthenticated and may be rate-limited.")
    members = []
    page = 1
    while page <= max_pages:
        url = f"{GITHUB_API}/orgs/{org}/members?page={page}&per_page=100"
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code != 200:
            print(f"[github] Failed to fetch members page {page} for org '{org}': {r.status_code} {r.text[:200]}")
            break
        data = r.json()
        if not data:
            break
        for m in data:
            members.append({
                "login": m.get("login"),
                "html_url": m.get("html_url"),
                "type": m.get("type")
            })
        page += 1
        time.sleep(0.6)
    return members

def get_user_profile(login, token=None):
    if token is None:
        token = os.getenv("GITHUB_TOKEN")
    headers = HEADERS.copy()
    if token:
        headers["Authorization"] = f"token {token}"
    else:
        print("[github] No token provided for user profile request; this may be rate-limited.")
    r = requests.get(f"{GITHUB_API}/users/{login}", headers=headers, timeout=10)
    if r.status_code != 200:
        return None
    return r.json()

if __name__ == "__main__":
    import sys, json
    if len(sys.argv) < 2:
        print("Usage: python github_lookup.py org_name")
        sys.exit(1)
    org = sys.argv[1]
    print(json.dumps(get_org_members(org), indent=2))
