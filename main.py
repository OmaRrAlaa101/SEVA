# main.py
import csv
from company_scraper import crawl_domain_for_people
from github_lookup import get_org_members, get_user_profile
from email_patterns import normalize_name, patterns_from_name
from smtp_verify import verify_email

def harvest(domain, github_org=None, gh_token=None, verify=False, out="seva_employees.csv"):
    records = []
    # 1. Crawl company pages
    print("[*] Crawling company pages...")
    people = crawl_domain_for_people(domain)
    print(f"[*] Found {len(people)} people/items from crawler")
    for p in people:
        name = p.get("name")
        title = p.get("title")
        email = p.get("email")
        rec = {"name": name, "title": title, "email": email, "source": p.get("source"), "verified": None}
        if verify and email:
            r = verify_email(email)
            rec["verified"] = r.get("deliverable")
        records.append(rec)

    # 2. GitHub lookup
    if github_org:
        print("[*] Querying GitHub org members...")
        members = get_org_members(github_org, token=gh_token)
        print(f"[*] GitHub returned {len(members)} members for org '{github_org}'")
        for m in members:
            profile = get_user_profile(m["login"], token=gh_token)
            name = profile.get("name") if profile else None
            email = profile.get("email") if profile else None
            rec = {"name": name, "title": None, "email": email, "source": m["html_url"], "verified": None}
            if verify and email:
                r = verify_email(email)
                rec["verified"] = r.get("deliverable")
            records.append(rec)

    # 3. Generate candidate emails from extracted names
    candidate_set = set()
    for rec in list(records):
        if rec["name"] and not rec["email"]:
            parts = normalize_name(rec["name"])
            patterns = patterns_from_name(parts, domain)
            if patterns:
                print(f"[*] Generated {len(patterns)} patterns for {rec['name']}")
            for e in patterns:
                if e in candidate_set:
                    continue
                candidate_set.add(e)
                v = None
                if verify:
                    v = verify_email(e).get("deliverable")
                records.append({"name": rec["name"], "title": rec["title"], "email": e, "source": "pattern", "verified": v})

    # write CSV
    with open(out, "w", newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["name","title","email","source","verified"])
        writer.writeheader()
        for r in records:
            writer.writerow(r)
    print(f"[*] Done. Saved {len(records)} rows to {out}")
    return records

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python main.py domain [github_org]")
        sys.exit(1)
    domain = sys.argv[1]
    github_org = sys.argv[2] if len(sys.argv) > 2 else None
    # Optional third CLI argument: GitHub token (or set GITHUB_TOKEN env var instead)
    gh_token = sys.argv[3] if len(sys.argv) > 3 else None
    if gh_token:
        print("[*] Using GitHub token passed on the command line (also supports GITHUB_TOKEN env var)")
    harvest(domain, github_org=github_org, gh_token=gh_token, verify=False)
