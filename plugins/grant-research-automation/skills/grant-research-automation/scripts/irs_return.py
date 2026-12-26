#!/usr/bin/env python3
"""Read a foundation's newest e-filed return straight from the IRS's own public e-file data. Free: no tool credits, no browser.

Usage: python3 -I irs_return.py EIN [EIN ...]
Prints one JSON line per EIN.

How: the IRS index CSVs (apps.irs.gov/pub/epostcard/990/xml/<year>/index_<year>.csv) list every e-filed return with its
batch zip. Only the needed file is read out of that zip with HTTP range requests (a few hundred KB, not the whole zip).
Indexes are cached in ~/.grant_finder_cache/efile and refreshed when older than 7 days.

For a 990-PF it reports: tax year, the "contributes only to preselected charitable organizations" box (Part XV line 2),
the application section (who to write to, form and contents, deadlines, restrictions), website, total grants paid and
the grants list (recipient, city, state, amount, purpose). For a 990 or 990-EZ it reports the basics only.
Not covered: paper filers (rare for recent years) and returns the IRS hasn't published yet (it posts monthly, months late);
those come back as found=false, and the skill falls back to its existing route.
Only Forms 990, 990-EZ and 990-PF are read. The index also lists Form 990-T (tax on business income), which has no
"preselected only" box and no grants list; about 1 in 90 foundations files one beside its 990-PF, and it must be skipped.
Exit 2 if an IRS index or return couldn't be downloaded: those records carry "unreachable": true, and stderr names the
URL, so "the IRS site can't be reached from here" is never mistaken for "no return posted yet".
"""
import csv, http.client, io, json, os, re, struct, sys, time, urllib.error, urllib.request, zipfile, zlib
import xml.etree.ElementTree as ET
try:  # some IRS batches use Deflate64, which plain zipfile can't open
    import zipfile_deflate64 as zipfile  # noqa: F811  (drop-in, patches zipfile)
except ImportError:
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "zipfile-deflate64"], capture_output=True)
    try:
        import zipfile_deflate64 as zipfile  # noqa: F811
    except ImportError:
        pass

BASE = "https://apps.irs.gov/pub/epostcard/990/xml"
CACHE = os.path.expanduser("~/.grant_finder_cache/efile")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (grant research; public IRS data)"}


NETWORK = (OSError, http.client.HTTPException)  # URLError and timeouts are OSErrors
FORMS = {"990", "990EZ", "990PF"}


def get(url, rng=None, timeout=120):
    h = dict(UA)
    if rng:
        h["Range"] = f"bytes={rng[0]}-{rng[1]}"
    return with_retry(lambda: _read(urllib.request.Request(url, headers=h), timeout))


def _read(req, timeout):
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def size(url):
    def head():
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA, method="HEAD"), timeout=60) as r:
            return int(r.headers["Content-Length"])
    return with_retry(head)


def is_404(ex):
    return isinstance(ex, urllib.error.HTTPError) and ex.code == 404


def with_retry(job):
    """Run a download, once more after a short wait if the connection failed. A 404 is an answer, so it isn't retried."""
    try:
        return job()
    except NETWORK as ex:
        if is_404(ex):
            raise
        time.sleep(2)
        return job()


def index(year):
    p = os.path.join(CACHE, f"index_{year}.csv")
    if not os.path.exists(p) or time.time() - os.path.getmtime(p) > 7 * 86400:
        try:
            data = get(f"{BASE}/{year}/index_{year}.csv", timeout=300)
            tmp = f"{p}.{os.getpid()}.tmp"  # write then rename, so agents reading at the same time never see half a file
            open(tmp, "wb").write(data)
            os.replace(tmp, p)
        except Exception as ex:
            if not os.path.exists(p):
                # A 404 only means the IRS hasn't posted that year's index yet; anything else means the site wasn't reached.
                if not is_404(ex):
                    UNREACHABLE.append(f"{BASE}/{year}/index_{year}.csv")
                return []
    return p


FOUND = {}
ZIPS = {}
UNREACHABLE = []  # URLs that couldn't be downloaded (an index with no cached copy, or a batch zip)


def find_all(eins):
    """Newest return for each EIN across the last three index years, in one pass per index."""
    want = set(eins)
    y0 = time.gmtime().tm_year
    for year in (y0, y0 - 1, y0 - 2):
        todo = want - set(FOUND)
        if not todo:
            break
        p = index(year)
        if not p:
            continue
        with open(p, newline="", encoding="utf-8", errors="ignore") as fh:
            for row in csv.DictReader(fh):
                e = row["EIN"].zfill(9)
                if e in todo and row.get("XML_BATCH_ID") and row["RETURN_TYPE"] in FORMS:
                    key = (row["TAX_PERIOD"], row["OBJECT_ID"])
                    old = FOUND.get(("tmp", e))
                    if not old or key > old[0]:
                        FOUND[("tmp", e)] = (key, row, year)
        for e in todo:  # newer index years hold newer returns, so stop looking once found
            if ("tmp", e) in FOUND:
                FOUND[e] = FOUND.pop(("tmp", e))


def find(ein):
    if ein not in FOUND:
        find_all([ein])
    return FOUND.get(ein)


class RangeFile(io.RawIOBase):
    """Lets zipfile read a remote zip through HTTP range requests."""
    def __init__(self, url):
        self.url, self.pos, self.len = url, 0, size(url)
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.len + off
        return self.pos
    def read(self, n=-1):
        if n is None or n < 0:
            n = self.len - self.pos
        if n == 0 or self.pos >= self.len:
            return b""
        end = min(self.pos + n, self.len) - 1
        data = get(self.url, (self.pos, end))
        self.pos += len(data)
        return data
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)


def strip_ns(root):
    for el in root.iter():
        if "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def txt(root, path):
    el = root.find(path)
    return (el.text or "").strip() if el is not None and el.text else ""


def read(ein):
    ein = re.sub(r"\D", "", ein).zfill(9)
    hit = find(ein)
    if not hit:
        if UNREACHABLE:
            return {"ein": ein, "found": False, "unreachable": True,
                    "note": "the IRS e-file index couldn't be downloaded (apps.irs.gov unreachable from here), so this return was not checked: use the skill's existing route"}
        return {"ein": ein, "found": False, "note": "no e-filed return in the IRS index for the last 3 years: use the skill's existing route"}
    (_, obj), row, year = hit
    # The index's batch letter is sometimes off by one (tested: listed 05A, file was in 05B), so try siblings too.
    listed = row["XML_BATCH_ID"]
    m = re.match(r"(\d{4}_TEOS_XML_)(\d{2})([A-Z])$", listed)
    tries = [listed]
    if m:
        tries += [f"{m.group(1)}{m.group(2)}{c}" for c in "ABCDEF" if c != m.group(3)]
    zf = name = failed = None
    for batch in tries:
        try:
            key = f"{BASE}/{year}/{batch}.zip"
            down = [u for u in UNREACHABLE if u.endswith(".zip")]
            if key in down or (len(set(down)) >= 3 and key not in ZIPS):  # the site is down: don't wait on every return
                failed = key
                break
            if key not in ZIPS:  # one central-directory read per batch, shared by every EIN in this run
                ZIPS[key] = zipfile.ZipFile(io.BufferedReader(RangeFile(key), buffer_size=1 << 16))
            z = ZIPS[key]
        except NETWORK as ex:
            if is_404(ex):  # that sibling batch doesn't exist
                continue
            failed = key
            break
        except Exception:
            continue
        name = next((n for n in z.namelist() if n.endswith(f"{obj}_public.xml")), None)
        if name:
            zf, row = z, dict(row, XML_BATCH_ID=batch)
            break
    if failed:
        UNREACHABLE.append(failed)
        return {"ein": ein, "found": False, "unreachable": True,
                "note": f"the IRS has this return, but {failed} couldn't be downloaded, so it was not checked: use the skill's existing route"}
    if not name:
        return {"ein": ein, "found": False, "note": f"object {obj} not found in {listed}.zip or its sibling batches"}
    root = strip_ns(ET.fromstring(zf.read(name)))
    out = {"ein": ein, "found": True, "name": row["TAXPAYER_NAME"], "form": row["RETURN_TYPE"],
           "tax_period": row["TAX_PERIOD"], "object_id": obj,
           "source": f"IRS e-file data, {row['XML_BATCH_ID']}.zip, object {obj}",
           "propublica": f"https://projects.propublica.org/nonprofits/organizations/{ein}"}
    filer_ein = txt(root, ".//Filer/EIN")
    out["ein_matches"] = filer_ein == ein
    if any(u.endswith(".csv") for u in UNREACHABLE):
        out["note"] = "an IRS index couldn't be downloaded in this run, so a newer return may exist"
    out["website"] = txt(root, ".//WebsiteAddressTxt")
    out["city_state"] = f"{txt(root, './/Filer/USAddress/CityNm')}, {txt(root, './/Filer/USAddress/StateAbbreviationCd')}"
    def amt(path):
        v = txt(root, path)
        try:
            return int(float(v))
        except ValueError:
            return None
    if row["RETURN_TYPE"] in ("990", "990EZ"):
        # Money picture for a charity's own return (used by the finder and Step 1). In-kind gifts (noncash) are split out
        # because donated food passes through a pantry's books as both revenue and expense and makes it look bigger and
        # shorter of cash than it is.
        out["mission"] = (txt(root, ".//ActivityOrMissionDesc") or txt(root, ".//MissionDesc") or txt(root, ".//PrimaryExemptPurposeTxt"))[:400]
        out["revenue"] = amt(".//CYTotalRevenueAmt") if row["RETURN_TYPE"] == "990" else amt(".//TotalRevenueAmt")
        out["expenses"] = amt(".//CYTotalExpensesAmt") if row["RETURN_TYPE"] == "990" else amt(".//TotalExpensesAmt")
        out["noncash_contributions"] = amt(".//NoncashContributionsAmt") or 0
        cash = (amt(".//CashNonInterestBearingGrp/EOYAmt") or 0) + (amt(".//SavingsAndTempCashInvstGrp/EOYAmt") or 0)
        if row["RETURN_TYPE"] == "990EZ":
            cash = amt(".//CashSavingsAndInvestmentsGrp/EOYAmt") or 0
        out["cash_eoy"] = cash
        # Block A items (Step 1): grant income split, staff, board, policies, audit, programs
        out["government_grants"] = amt(".//GovernmentGrantsAmt")
        out["other_contributions"] = amt(".//AllOtherContributionsAmt")
        out["total_contributions"] = amt(".//TotalContributionsAmt") if row["RETURN_TYPE"] == "990" else amt(".//ContributionsGiftsGrantsEtcAmt")
        out["net_assets_eoy"] = amt(".//NetAssetsOrFundBalancesEOYAmt") if row["RETURN_TYPE"] == "990" else amt(".//NetAssetsOrFundBalancesGrp/EOYAmt")
        out["employees"] = amt(".//TotalEmployeeCnt")
        out["volunteers"] = amt(".//TotalVolunteersCnt")
        out["board_voting_members"] = amt(".//VotingMembersGoverningBodyCnt")
        yn = lambda tag: {"1": "yes", "true": "yes", "0": "no", "false": "no"}.get(txt(root, f".//{tag}").lower(), "not stated")
        out["policies"] = {"conflict_of_interest": yn("ConflictOfInterestPolicyInd"), "whistleblower": yn("WhistleblowerPolicyInd"),
                           "document_retention": yn("DocumentRetentionPolicyInd")}
        out["audit"] = "audited" if yn("FSAuditedInd") == "yes" else "compiled or reviewed" if yn("AccountantCompileOrReviewInd") == "yes" else ("none stated" if row["RETURN_TYPE"] == "990" else "not on a 990-EZ")
        progs = []
        for el in root.iter():
            if el.tag.startswith("ProgSrvcAccomActy") or el.tag == "ProgramSrvcAccomplishmentGrp":
                d = txt(el, "Desc") or txt(el, "DescriptionProgramSrvcAccomTxt")
                if d:
                    progs.append(d[:300])
        out["programs"] = progs[:4]
        nc = out["noncash_contributions"]
        if out["revenue"] is not None and out["expenses"]:
            cash_costs = max(out["expenses"] - nc, 1)
            out["cash_revenue"] = out["revenue"] - nc
            out["months_cash_cash_basis"] = round(cash / (cash_costs / 12), 2)
    if row["RETURN_TYPE"] == "990PF":
        pf = root.find(".//IRS990PF")
        box = pf.find(".//OnlyContriToPreselectedInd") if pf is not None else None
        out["preselected_only"] = box is not None and (box.text or "").strip().upper() in ("X", "1", "TRUE")
        app = []
        for g in root.iter("ApplicationSubmissionInfoGrp"):
            a = {"to": txt(g, "RecipientPersonNm") or txt(g, "RecipientBusinessName/BusinessNameLine1Txt"),
                 "address": " ".join(x for x in [txt(g, "RecipientUSAddress/AddressLine1Txt"), txt(g, "RecipientUSAddress/CityNm"),
                                                  txt(g, "RecipientUSAddress/StateAbbreviationCd"), txt(g, "RecipientUSAddress/ZIPCd")] if x),
                 "phone": txt(g, "RecipientPhoneNum"), "email": txt(g, "RecipientEmailAddressTxt"),
                 "form_and_contents": txt(g, "FormAndInfoAndMaterialsTxt"),
                 "deadlines": txt(g, "SubmissionDeadlinesTxt"),
                 "restrictions": txt(g, "RestrictionsOnAwardsTxt")}
            if any(a.values()):
                app.append(a)
        out["application"] = app
        out["application_blank"] = not app
        grants = []
        for g in root.iter("GrantOrContributionPdDurYrGrp"):
            grants.append({"to": txt(g, "RecipientBusinessName/BusinessNameLine1Txt") or txt(g, "RecipientPersonNm"),
                           "city": txt(g, "RecipientUSAddress/CityNm"), "state": txt(g, "RecipientUSAddress/StateAbbreviationCd"),
                           "amount": int(float(txt(g, "Amt") or 0)), "purpose": txt(g, "GrantOrContributionPurposeTxt")})
        out["grants_paid_total"] = int(float(txt(root, ".//TotalGrantOrContriPdDurYrAmt") or 0))
        out["grants_count"] = len(grants)
        out["grants"] = sorted(grants, key=lambda g: -g["amount"])
        # Verdict the skill can apply directly (its website-wins rule still comes first)
        if out["preselected_only"] and out["application_blank"]:
            out["verdict"] = "closed: preselected only, no application section (drop unless its own current website invites requests)"
        elif out["preselected_only"]:
            out["verdict"] = "unclear: preselected box ticked but an application section is filled in (watch list, ask first)"
        else:
            out["verdict"] = "accepts requests per its return" if not out["application_blank"] else "box unticked, no application details (letter to the foundation; watch list unless other evidence)"
    return out


if __name__ == "__main__":
    find_all([re.sub(r"\D", "", e).zfill(9) for e in sys.argv[1:]])
    unchecked = 0
    for e in sys.argv[1:]:
        try:
            rec = read(e)
        except NETWORK as ex:
            UNREACHABLE.append(BASE)
            rec = {"ein": re.sub(r"\D", "", e).zfill(9), "found": False, "unreachable": True, "error": f"{type(ex).__name__}: {ex}"[:300]}
        except Exception as ex:
            rec = {"ein": re.sub(r"\D", "", e).zfill(9), "found": False, "error": f"{type(ex).__name__}: {ex}"[:300]}
        unchecked += bool(rec.get("unreachable"))
        print(json.dumps(rec))
    if unchecked:
        print(f"DATA SOURCE UNREACHABLE: {UNREACHABLE[0]} ({unchecked} of {len(sys.argv) - 1} returns not checked)", file=sys.stderr)
        sys.exit(2)
