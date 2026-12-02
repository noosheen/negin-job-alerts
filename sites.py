"""Extra Dutch job sites: yourdutchjob.nl, jobbird.com, magnet.me.

Sites that block automated access with a captcha (werkzoeken.nl, Nationale
Vacaturebank, Intermediair, Indeed, Glassdoor, JobLeads, Jooble) are not used.
"""
import html
import json
import re
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read(4_000_000).decode("utf-8", "replace")
    except Exception:
        return ""


def _t(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _job(source, jid, title, company, location, url, salary=""):
    return {"id": f"{source}:{jid}", "title": _t(title), "company": _t(company), "location": _t(location),
            "url": url, "salary": _t(salary), "posted": "", "desc": "", "source": source}


def yourdutchjob():
    """Latest English-speaking jobs in the Netherlands (about 200 per page)."""
    jobs = {}
    for path in ("/jobs", "/jobs/marketing", "/jobs/it", "/jobs/consulting"):
        page = _get("https://yourdutchjob.nl" + path)
        for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page, re.S):
            try:
                data = json.loads(block)
            except ValueError:
                continue
            if data.get("@type") != "ItemList":
                continue
            for item in data.get("itemListElement", []):
                name, url = item.get("name", ""), item.get("url", "")
                title, _, company = name.rpartition(" at ")
                jid = re.sub(r"\?.*", "", url).rstrip("/").split("/")[-1]
                jobs[jid] = _job("yourdutchjob", jid, title or name, company, "Netherlands", url)
        time.sleep(1)
    return list(jobs.values())


def jobbird(keyword):
    page = _get("https://www.jobbird.com/nl/vacature?" + urllib.parse.urlencode({"s": keyword, "ot": "date"}))
    out = []
    for card in page.split('job-search__result-list__result job-search__job-card')[1:]:
        m = re.search(r'href="(https://www\.jobbird\.com/nl/vacature/(\d+)-[^"]*)"[^>]*>(.*?)</a>', card, re.S)
        if not m:
            continue
        company = re.search(r'cro-recruiter-name"><span>(.*?)</span>', card, re.S)
        loc = re.search(r'cro-job-location"><span>(.*?)</span>', card, re.S)
        sal = re.search(r'cro-job-salary">.*?<span>(.*?)</span>', card, re.S)
        out.append(_job("jobbird", m.group(2), m.group(3), company.group(1) if company else "",
                        (loc.group(1) if loc else "") + " Nederland", m.group(1),
                        ("€ " + sal.group(1)) if sal else ""))
    return out


def magnet(keyword):
    page = _get("https://magnet.me/en/opportunities?" + urllib.parse.urlencode({"query": keyword}))
    out = []
    for chunk in page.split('itemProp="itemListElement"')[1:]:
        m = re.search(r'href="(/en/opportunity/(\d+)/[^"]*)"[^>]*><meta itemProp="name" content="([^"]*)"', chunk)
        if not m:
            continue
        before = chunk[: m.start()]
        company = re.findall(r'loading="lazy"/></div><div[^>]*><div[^>]*><div[^>]*>([^<]{2,80})</div>', before)
        lis = [_t(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', chunk[m.end(): m.end() + 1500], re.S)]
        location = lis[0] if lis else ""
        salary = next((x for x in lis if "€" in x), "")
        out.append(_job("magnet", m.group(2), m.group(3), company[0] if company else "",
                        location + " Netherlands", "https://magnet.me" + m.group(1), salary))
    return out


def site_jobs(keywords, deadline_minutes, started):
    """All jobs from the extra sites, stopping when the time budget is used."""
    jobs = yourdutchjob()
    for kw in keywords:
        if (time.time() - started) / 60 > deadline_minutes:
            break
        jobs += jobbird(kw)
        jobs += magnet(kw)
        time.sleep(1)
    return jobs
