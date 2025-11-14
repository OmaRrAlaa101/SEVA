# SEVA

SEVA is a small OSINT project for gathering company employee emails by crawling company pages and using GitHub lookups.

Usage

```powershell
python main.py <domain> [github_org] [github_token]
```

Examples

```powershell
python main.py spotify.com spotify
$env:GITHUB_TOKEN = "ghp_..."; python main.py shopify.com Shopify
```

Dependencies

- requests
- beautifulsoup4
- unidecode

See `IMPROVEMENTS.md` for more details.
