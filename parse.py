#!/usr/bin/env python3
"""Parse a Bahamut thread into JSONL, one object per floor.

Usage: parse.py "https://forum.gamer.com.tw/C.php?bsn=60535&snA=28366" > posts.jsonl
"""
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
CACHE = pathlib.Path(__file__).parent / "cache"


def thread_id(url):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    try:
        return int(q["bsn"][0]), int(q["snA"][0])
    except (KeyError, ValueError):
        sys.exit(f"URL must contain bsn and snA: {url}\n"
                 "Quote the URL so the shell does not split it at '&'.")


def get(bsn, sna, page):
    path = CACHE / f"{bsn}_{sna}_p{page}.html"
    if path.exists():
        return path.read_text(encoding="utf-8")
    url = f"https://forum.gamer.com.tw/C.php?page={page}&bsn={bsn}&snA={sna}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    CACHE.mkdir(exist_ok=True)
    path.write_text(html, encoding="utf-8")
    time.sleep(1)
    return html


def pages(bsn, sna):
    first = get(bsn, sna, 1)
    last = max((int(m) for m in re.findall(r"\?page=(\d+)&bsn", first)), default=1)
    for p in range(1, last + 1):
        yield p, (first if p == 1 else get(bsn, sna, p))


def posts(html):
    soup = BeautifulSoup(html, "html.parser")
    for sec in soup.select("section.c-section[id^=post_]"):
        floor = sec.select_one("a.floor")
        body = sec.select_one("div.c-article__content")
        if not floor or not body:
            continue
        user = sec.select_one("a.username")
        uid = sec.select_one("a.userid")
        yield {
            "floor": int(floor["data-floor"]),
            "username": user.get_text(strip=True) if user else "",
            "userid": uid.get_text(strip=True) if uid else "",
            "html": body.decode_contents().strip(),
        }


def main(argv):
    # Windows consoles default to a legacy codepage and CRLF line endings
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    url = argv[1] if len(argv) > 1 else "https://forum.gamer.com.tw/C.php?bsn=60535&snA=28366"
    bsn, sna = thread_id(url)
    n = 0
    for page, html in pages(bsn, sna):
        for post in posts(html):
            print(json.dumps(post, ensure_ascii=False))
            n += 1
        print(f"page {page} done ({n} posts)", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
