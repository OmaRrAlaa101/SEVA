# company_scraper.py
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
import time

# Suppress urllib3 SSL warnings (we're using verify=False)
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

EMAIL_RE = re.compile(r'[\w\.-]+@[\w\.-]+\.\w+')

# Local-part patterns that usually indicate role-based/generic addresses we want to skip
ROLE_LOCAL_RE = re.compile(r'^(?:info|contact|office|support|sales|admin|help|hello|contactus|careers|press|security|jobs|hr|webmaster|noreply|no-reply|privacy|compliance)(?:[\d_-].*)?$', re.I)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

# Create a session with reduced connection pooling
SESSION = requests.Session()
SESSION.verify = False
SESSION.timeout = 3


def fetch(url, timeout=3):
    """
    Fetch a URL with comprehensive error handling.
    Returns HTML text or None on failure.
    """
    try:
        r = SESSION.get(url, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        time.sleep(0.3)  # polite delay (reduced)
        return r.text
    except requests.exceptions.Timeout:
        print(f"[scraper] Timeout fetching {url}")
        return None
    except requests.exceptions.SSLError as e:
        print(f"[scraper] SSL error for {url}")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"[scraper] Connection error for {url}")
        return None
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            pass  # Silently skip 404s
        else:
            print(f"[scraper] HTTP {e.response.status_code} for {url}")
        return None
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as e:
        print(f"[scraper] Error fetching {url}: {type(e).__name__}")
        return None

def find_candidate_pages(domain):
    """Return a short list of likely pages to check for team/people info."""
    candidates = [
        f"https://{domain}/",
        f"https://www.{domain}/",
        f"https://{domain}/team",
        f"https://{domain}/about",
        f"https://{domain}/about-us",
        f"https://{domain}/our-team",
        f"https://{domain}/team.html",
        f"https://{domain}/about.html",
        f"https://{domain}/people",
        f"https://{domain}/leadership",
        f"https://{domain}/careers"
    ]
    return candidates

def extract_names_and_emails(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    emails = set(m.group(0) for m in EMAIL_RE.finditer(text))
    results = []
    # Try to detect simple name/title blocks - heuristic-based
    # Look for common classes
    for card in soup.select(".team-member, .employee, .person, .team-card, .member"):
        name_el = card.find(class_=re.compile("name", re.I)) or card.find("h3") or card.find("h4")
        title_el = card.find(class_=re.compile("title", re.I)) or card.find("p")
        name = name_el.get_text(" ", strip=True) if name_el else None
        title = title_el.get_text(" ", strip=True) if title_el else None
        card_text = card.get_text(" ", strip=True)
        card_emails = set(m.group(0) for m in EMAIL_RE.finditer(card_text))
        for e in card_emails:
            results.append({"name": name, "title": title, "email": e, "source": base_url})
    # fallback: parse paragraphs/links for "name - title" patterns
    # Add fallback emails but skip role-based/generic addresses
    for e in emails:
        local = e.split("@", 1)[0].lower()
        if ROLE_LOCAL_RE.match(local):
            # skip common role addresses
            continue
        results.append({"name": None, "title": None, "email": e, "source": base_url})
    return results

def _is_internal(url, domain):
    try:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        return host.endswith(domain.lower())
    except Exception:
        return False


def crawl_domain_for_people(domain, max_pages=20):
    """
    Crawl a small set of likely pages and follow internal links (breadth-first)
    up to `max_pages` pages. Returns list of found people/email dicts.
    """
    seen = set()
    found = []
    queue = []

    # Seed with candidate pages (including homepage)
    queue.extend(find_candidate_pages(domain))

    while queue and len(seen) < max_pages:
        p = queue.pop(0)
        if p in seen:
            continue
        seen.add(p)
        html = fetch(p)
        if not html:
            continue
        # extract people/emails from this page
        found += extract_names_and_emails(html, p)

        # parse links and enqueue internal links we haven't seen yet
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all('a', href=True):
            href = a['href']
            # Normalize relative links
            try:
                full = urljoin(p, href)
            except Exception:
                continue
            # Only follow internal links and simple HTML pages
            if full in seen or full in queue:
                continue
            if _is_internal(full, domain) and (full.startswith('http') or full.startswith('https')):
                # avoid big assets (pdfs, images) and common static file types
                if re.search(r'\.(?:jpg|jpeg|png|gif|svg|pdf|zip|tar|gz|exe)(?:\?|$)', full, re.I):
                    continue
                queue.append(full)

    return found

if __name__ == "__main__":
    import sys, json
    if len(sys.argv) < 2:
        print("Usage: python company_scraper.py example.com")
        sys.exit(1)
    domain = sys.argv[1]
    items = crawl_domain_for_people(domain)
    print(json.dumps(items, indent=2))
