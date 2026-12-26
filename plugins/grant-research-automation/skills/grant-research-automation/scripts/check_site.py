#!/usr/bin/env python3
"""Read a charity's own website (free, no tool credits): emails, faith language, direct services, closure notices.

Usage: python3 -I check_site.py URL [--christian]
  --christian  also flag a site with little or no faith language (only when the pick must have a Christian mission)
Reads the home page plus up to 5 same-site pages whose links mention contact, about, mission, services,
programs, donate or help. Prints JSON. Exit 3 if the home page can't be read from this workspace; the run
then reads the same pages with WebFetch (free) and, only if that is refused, with Tavily extract.
"""
import html as H, json, re, sys, urllib.parse, urllib.request, datetime

CHRISTIAN = "--christian" in sys.argv
urls = [a for a in sys.argv[1:] if not a.startswith("--")]
url = urls[0] if urls else sys.exit(__doc__)
if not url.startswith("http"):
    url = "https://" + url
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
FAITH = re.compile(r"\b(Jesus|Christ|Christian|God|Gospel|Lord|ministry|ministries|scripture|Bible|church|churches|prayer|pray|faith-based|Kingdom|Matthew \d+|John \d+|Isaiah \d+|Proverbs \d+|Luke \d+|James \d+)\b", re.I)
SERVICE = re.compile(r"\b(food pantry|pantry|meals?|soup kitchen|shelter|homeless|housing|rent|utility|clothing|thrift|recovery|addiction|rehab\w*|pregnan\w*|diapers?|free clinic|medical|dental|home repair|emergency assistance|commodities|food boxes|backpack|warming|transitional)\b", re.I)
CLOSING = re.compile(r"(clos(e|ing) (our|its) doors|will (be )?clos(e|ing)|permanently closed|ceas(e|ing) operations|final day|last day of (service|operation)|shutting down|wind(ing)? down|unless we raise|need \$[\d,]+ by)", re.I)
BAD_EMAIL = re.compile(r"(\.png|\.jpg|\.gif|\.webp|example\.|sentry|wixpress|godaddy|domain\.com|yourname|email\.com|@2x)", re.I)


def get(u):
    req = urllib.request.Request(u, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.geturl(), r.read(2_000_000).decode("utf-8", "ignore")


def cf_decode(hexs):
    try:
        k = int(hexs[:2], 16)
        return "".join(chr(int(hexs[i:i + 2], 16) ^ k) for i in range(2, len(hexs), 2))
    except Exception:
        return None


def emails_in(raw):
    found = set()
    for m in re.findall(r'data-cfemail="([0-9a-fA-F]+)"', raw) + re.findall(r"/cdn-cgi/l/email-protection#([0-9a-fA-F]+)", raw):
        e = cf_decode(m)
        if e and "@" in e:
            found.add(e)
    txt = H.unescape(urllib.parse.unquote(raw))
    for e in re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", txt):
        if not BAD_EMAIL.search(e):
            found.add(e.strip(".").lower())
    return found


def text_of(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    return H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw)))


try:
    base, home = get(url)
except Exception as e:
    print(json.dumps(dict(url=url, ok=False, error=str(e)[:200])))
    sys.exit(3)

host = urllib.parse.urlparse(base).netloc.replace("www.", "")
links = []
for href, label in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', home, re.I | re.S):
    full = urllib.parse.urljoin(base, href)
    if urllib.parse.urlparse(full).netloc.replace("www.", "") != host:
        continue
    key = (href + " " + re.sub(r"<[^>]+>", " ", label)).lower()
    if re.search(r"contact|about|mission|who we are|services|programs|what we do|donate|give|help|get involved|our story", key):
        if full not in links and full.rstrip("/") != base.rstrip("/"):
            links.append(full)
pages = {base: home}
for l in links[:5]:
    try:
        u, raw = get(l)
        pages[u] = raw
    except Exception:
        pass

emails, faith, service, closing, facebook, years = set(), [], [], [], set(), []
for u, raw in pages.items():
    emails |= emails_in(raw)
    t = text_of(raw)
    faith += [m.group(0) for m in FAITH.finditer(t)]
    service += [m.group(0).lower() for m in SERVICE.finditer(t)]
    for m in CLOSING.finditer(t):
        closing.append(t[max(0, m.start() - 120): m.end() + 120].strip())
    facebook |= set(re.findall(r'https?://(?:www\.)?facebook\.com/[A-Za-z0-9_.\-/]+', raw))
    years += [int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(20\d\d)", raw, re.I)]
    years += [int(y) for y in re.findall(r"\b(202[3-9])\b", t)]

now = datetime.date.today().year
alltext = " ".join(text_of(r) for r in pages.values()).lower()
site_token = re.sub(r"[^a-z0-9]", "", host.split(".")[0].lower())
def email_rank(e):
    local, dom = e.split("@")[0].lower(), e.split("@")[1]
    if dom.replace("www.", "") in host or host.split(".")[0] in dom:
        return 0  # the charity's own domain
    if len(site_token) >= 5 and (site_token[:10] in re.sub(r"[^a-z0-9]", "", local)):
        return 0  # free-mail address named after the charity (e.g. examplepantryinc@gmail.com)
    i = alltext.find(e.lower())
    near = alltext[max(0, i - 200): i] if i >= 0 else ""
    return 1 if re.search(r"contact|email|e-mail|reach us|director|office", near) else 2
ranked = sorted(emails, key=lambda e: (email_rank(e), e))
out = dict(url=base, ok=True, pages_read=list(pages), emails=[e for e in ranked if email_rank(e) < 2],
           other_emails_check_before_use=[e for e in ranked if email_rank(e) == 2],
           facebook=sorted(facebook)[:3], faith_hits=len(faith), faith_sample=sorted(set(f.lower() for f in faith))[:12],
           service_hits=sorted(set(service))[:15], closing_mentions=closing[:3],
           newest_year_seen=max(years) if years else None)
flags = []
if not out["emails"]:
    flags.append("no email on these pages: try the Facebook page intro, then the 990's contact line")
if CHRISTIAN and len(faith) < 3:
    flags.append("little or no faith language: confirm the Christian mission before picking")
if not service:
    flags.append("no direct-service words: check it serves people directly (not a regrantor, school or preaching ministry)")
if closing:
    flags.append("closure language found: read it; skip if closing within 45 days")
if out["newest_year_seen"] and out["newest_year_seen"] < now - 1:
    flags.append(f"site looks stale (newest year seen {out['newest_year_seen']}): check Facebook for recent activity")
out["flags"] = flags
print(json.dumps(out, indent=1))
