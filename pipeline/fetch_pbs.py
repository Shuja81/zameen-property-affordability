"""Downloads official PBS files from the Internet Archive (the old pbs.gov.pk links are dead):
one weekly SPI annex per month (Oct 2018 to Sep 2022) and the CPI annexes. Every file is
recorded in data/external/pbs_sources.csv. Run: python pipeline/fetch_pbs.py
"""
import collections
import csv
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw/pbs"
BASE = "pbs.gov.pk/sites/default/files/price_statistics/"


def get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (student research)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def listing(folder):
    f = RAW / f"cdx_{folder}.txt"
    if not f.exists():
        q = ("http://web.archive.org/cdx/search/cdx?url=" + BASE + folder + "/&matchType=prefix&filter=statuscode:200"
             "&filter=mimetype:application/pdf&collapse=urlkey&fl=timestamp,original&limit=3000")
        f.write_bytes(get(q))
    return [l.split() for l in f.read_text().splitlines() if len(l.split()) == 2]


def save(ts, url, dest, log):
    if not dest.exists():
        for attempt in range(5):
            try:
                data = get(f"https://web.archive.org/web/{ts}id_/{url}")
                if data[:4] != b"%PDF":
                    raise ValueError("not a PDF")
                dest.write_bytes(data)
                break
            except Exception as e:
                print("retry", dest.name, e, flush=True)
                time.sleep(60 if "429" in str(e) else 10 * (attempt + 1))
        time.sleep(7)
    if dest.exists():
        log.append([dest.relative_to(ROOT).as_posix(), url, ts, dest.stat().st_size])
        print("ok", dest.name, flush=True)


def main():
    log = []
    spi, cpi = RAW / "spi", RAW / "cpi_annex"
    spi.mkdir(parents=True, exist_ok=True)
    cpi.mkdir(parents=True, exist_ok=True)
    months = collections.defaultdict(list)
    for ts, u in listing("weekly_spi"):
        name = urllib.parse.unquote(u.split("/")[-1])
        m = re.search(r"(\d{2})[.\-_]?(\d{2})[.\-_]?(20\d{2})", name)
        if m and "annex" in name.lower():
            d, mo, y = map(int, m.groups())
            if (2018, 10) <= (y, mo) <= (2022, 9):
                months[(y, mo)].append((abs(d - 15), ts, u))
    for (y, mo), c in sorted(months.items()):
        _, ts, u = min(c)
        save(ts, u, spi / f"spi_{y}_{mo:02d}.pdf", log)
    want = re.compile(r"cpi_annex.*(june|july|august|september|december)_?(2019|2022)", re.I)
    for ts, u in listing("cpi"):
        name = urllib.parse.unquote(u.split("/")[-1]).replace(" ", "")
        if want.search(name):
            save(ts, u, cpi / name.lower(), log)
    with open(ROOT / "data/external/pbs_sources.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "original_url", "archive_timestamp", "bytes"])
        w.writerows(log)
    print("DONE", len(log))


main()
