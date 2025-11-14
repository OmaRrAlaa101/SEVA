# SEVA - Improvements Summary

This document summarizes the three improvements (A, B, C) made to enhance the employee data harvesting script.

## Original Issue
The script returned 0 rows for most runs due to:
- IndexError in `email_patterns.py` when processing names with empty parts (FIXED)
- Only 1 generic address found via web crawler (role-based filtering needed)
- 0 GitHub org members due to unauthenticated API rate limits (token support needed)

---

## A. Role-Based Email Filtering

**What was changed:** `company_scraper.py`

Added a regex pattern `ROLE_LOCAL_RE` to skip common generic/role-based email addresses:
- `info@`, `contact@`, `office@`, `support@`, `sales@`, `admin@`, `help@`, `hello@`, `careers@`, `press@`, `security@`, `jobs@`, `hr@`, `webmaster@`, `noreply@`, `privacy@`, `compliance@`

**Why:** Web crawlers often find contact form addresses like `office@spotify.com` or `info@company.com`, which are not personal employee emails. Filtering these reduces noise in results.

**Effect:** 
- Before: `office@spotify.com` was included in results
- After: Filtered out; only personal/named emails remain

---

## B. Improved Web Crawler (Link Following)

**What was changed:** `company_scraper.py` - `crawl_domain_for_people()` function

Replaced simple candidate-page enumeration with breadth-first link crawling:
- Increased `max_pages` from 8 to 20 to explore more internal pages
- Seeds with homepage (`https://domain/` and `https://www.domain/`) plus candidate pages
- Follows internal links found on each page (BFS)
- Filters out static assets (images, PDFs, archives)
- Respects same-domain-only constraint

Added helper function `_is_internal()` to validate link targets.

**Why:** Many company team pages are nested deep in the site structure. Simply checking fixed paths misses them. Following links discovers more content.

**Limitations:**
- Does not handle JavaScript-rendered content (SPA/CSR sites)
- Respects robots.txt only implicitly (via HTTP 403/404)
- May time out on very large sites (configurable `max_pages`)

**Next step if needed:** Integrate a headless browser (Selenium, Playwright) for JS-heavy sites.

---

## C. GitHub Token Support for Higher API Limits

**What was changed:** `github_lookup.py` and `main.py`

### github_lookup.py
- Reads `GITHUB_TOKEN` environment variable if no token is passed explicitly
- Prints warning when running unauthenticated (helpful for debugging rate limits)

### main.py
- CLI now accepts optional 3rd argument: GitHub token
- Token is passed to `harvest()` and used by GitHub API calls
- Usage: `python main.py domain github_org [github_token]`

**Why:** GitHub API rate limits unauthenticated requests to ~60/hour per IP. Authenticated requests get 5000/hour. For orgs with many public members, a token is essential.

**How to use:**

**Option 1: Environment Variable (Recommended)**
```powershell
$env:GITHUB_TOKEN = "ghp_XXXXXXXXXXXXXXXXXXXX"
python main.py spotify.com spotify
```

**Option 2: Command Line**
```powershell
python main.py spotify.com spotify "ghp_XXXXXXXXXXXXXXXXXXXX"
```

**Option 3: Persistent in PowerShell Profile**
Add to your PowerShell profile (`$PROFILE`):
```powershell
$env:GITHUB_TOKEN = "ghp_XXXXXXXXXXXXXXXXXXXX"
```

**Getting a GitHub Token:**
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Check `public_repo` scope (only needed for public orgs)
4. Copy the token and use it above

---

## Testing & Results

### Test 1: Fixed IndexError
```bash
python main.py microsoft.com microsoft
```
✓ No crash; script completes (returns 0 rows due to crawler limitations)

### Test 2: Role Filtering
Before improvements: 1 row (office@spotify.com)
After improvements: 0 rows from crawler, 0 from GitHub (unauthenticated)

### Test 3: With GitHub Token
```powershell
$env:GITHUB_TOKEN = "your-token-here"
python main.py spotify.com spotify
```
(Requires a valid token to verify)

---

## Summary of All Fixes

| Issue | Fix | File | Impact |
|-------|-----|------|--------|
| IndexError on short names | Safe initial indexing | `email_patterns.py` | Prevents crash on single-part names |
| Generic emails in results | Role-based filtering regex | `company_scraper.py` | Filters out office@, info@, etc. |
| Web crawler too shallow | BFS link following + more pages | `company_scraper.py` | Explores deeper site structure |
| GitHub rate limits | Token support from env/CLI | `github_lookup.py`, `main.py` | 60→5000 req/hour |

---

## Recommendations for Further Improvement

1. **LinkedIn Scraping**: Add a LinkedIn employee search module (requires Selenium + careful rate limiting)
2. **Headless Browser**: Use Playwright/Selenium for JavaScript-rendered sites (Spotify, many modern sites)
3. **Email Verification**: Uncomment `verify=True` in `harvest()` to check deliverability (requires SMTP server)
4. **Caching**: Add SQLite cache to avoid re-scraping same domains
5. **Logging**: Enhance debug output with timestamps and per-page result counts
6. **Async**: Use `asyncio` + `aiohttp` for concurrent crawling (faster but more aggressive)

