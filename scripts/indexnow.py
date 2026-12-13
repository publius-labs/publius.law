#!/usr/bin/env python3
"""Notify IndexNow (Bing, Yandex, Seznam, Naver; Bing feeds ChatGPT search and Copilot)
that pages changed. Run after a deploy has gone live:

    python3 scripts/indexnow.py                 # every URL in sitemap.xml
    python3 scripts/indexnow.py /security/ /pricing/

The key file <KEY>.txt must stay at the site root; IndexNow fetches it to verify ownership.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "publius.law"
KEY = "e09757ba62be175a9e02fc39d80dadfa"


def urls():
    if len(sys.argv) > 1:
        return [f"https://{HOST}{p}" for p in sys.argv[1:]]
    return re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text())


def main():
    assert (ROOT / f"{KEY}.txt").read_text().strip() == KEY, "key file missing or wrong"
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls()}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=20) as r:
        print(r.status, "submitted", len(json.loads(body)["urlList"]), "URLs")  # 200 or 202 = accepted


if __name__ == "__main__":
    main()
