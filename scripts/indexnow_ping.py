#!/usr/bin/env python3
"""Ping IndexNow API after GitHub Pages deploy for EUDR GeoKit."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

HOST = "trainstanding272.github.io"
KEY = "7b4d9e2a1f8c4630a5e2d8c9b1f0476a"
URLS = ["https://trainstanding272.github.io/eudr-geo-kit/"]


def main() -> None:
    payload = json.dumps({
        "host": HOST,
        "key": KEY,
        "keyLocation": f"https://{HOST}/eudr-geo-kit/{KEY}.txt",
        "urlList": URLS,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.indexnow.org/IndexNow",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"IndexNow status: {resp.status}")
    except urllib.error.HTTPError as exc:
        print(f"IndexNow HTTP {exc.code}")
        sys.exit(0)
    except Exception as exc:
        print(f"IndexNow warning: {exc}")
        sys.exit(0)


if __name__ == "__main__":
    main()
