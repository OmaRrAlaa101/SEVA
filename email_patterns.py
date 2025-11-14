# email_patterns.py
import itertools
import re
from unidecode import unidecode

def normalize_name(name):
    if not name:
        return None
    name = unidecode(name).strip()
    parts = re.split(r'\s+', name)
    parts = [p.lower() for p in parts if p]
    return parts

def patterns_from_name(parts, domain):
    if not parts:
        return []
    first = parts[0]
    # If there's only one name part, treat `last` as empty string.
    last = parts[-1] if len(parts) > 1 else ""
    initials = "".join(p[0] for p in parts if p)
    # Safely compute first and last initials — avoid IndexError on empty strings
    f = first[0] if first else ""
    l = last[0] if last else ""
    candidates = set()
    variants = [
        "{first}.{last}",
        "{first}{last}",
        "{f}{last}",
        "{first}.{l}",
        "{first}",
        "{last}",
        "{first}_{last}",
        "{first}-{last}",
        "{f}.{last}",
        "{first}{l}"
    ]
    for v in variants:
        # Use the safe initials `f` and `l` when formatting to avoid indexing empty strings
        email_local = v.format(first=first, last=last, f=f, l=l)
        email_local = re.sub(r'\W+', '', email_local)
        candidates.add(f"{email_local}@{domain}")
    return sorted(candidates)

if __name__ == "__main__":
    print(patterns_from_name(normalize_name("Ahmed Ehab"), "example.com"))
