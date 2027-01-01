#!/usr/bin/env python3
"""Idempotently publish or update EUDR GeoKit on Gumroad via API v2."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO_ROOT = Path(__file__).resolve().parent.parent
API_BASE = "https://api.gumroad.com/v2"

DESCRIPTION_HTML = (
    "<p><strong>Catch swapped lat/lon, unclosed rings, and 6-decimal TRACES NT truncation errors in your "
    "browser before uploading supplier plots.</strong> Zero uploads, zero PII; upgrade to the &pound;29.00 "
    "offline 6-sheet Excel DDS Traceability Pack for Reg. (EU) 2023/1115, 2025/1093, and 2025/2650.</p>"
    "<h3>What Is Included</h3>"
    "<ul>"
    "<li><strong>Dashboard:</strong> Live KPI summary, readiness counters, and statutory deadlines.</li>"
    "<li><strong>Country_Risk_Lookup:</strong> Low / Standard / High benchmark lookup table.</li>"
    "<li><strong>Supplier_Traceability:</strong> Automatic country-risk lookup and Article 13 simplified-vs-full DD formula.</li>"
    "<li><strong>Plot_Coordinate_Log:</strong> WGS84 6-decimal precision and &gt;4 ha Polygon rule checks.</li>"
    "<li><strong>DDS_Reference_Tracker:</strong> TRACES NT reference and verification number log.</li>"
    "<li><strong>Archive_5Yr_Log:</strong> Automatic 60-month retention expiry tracker.</li>"
    "</ul>"
    "<p>Free browser GeoJSON validator &amp; Art. 13 checker: "
    "<a href=\"https://trainstanding272.github.io/eudr-geo-kit/\">trainstanding272.github.io/eudr-geo-kit</a>.</p>"
    "<p><em>Disclaimer: Informational planning kit only; not legal, customs, or regulatory advice. "
    "Support: https://github.com/TrainStanding272/eudr-geo-kit/issues.</em></p>"
)


class GumroadClient:
    def __init__(self, token: str) -> None:
        self.token = token

    def request(self, method: str, path: str, params=None):
        headers = {"Authorization": f"Bearer {self.token}"}
        data = None
        url = API_BASE + path
        if method in ("GET", "DELETE") and params:
            url += "?" + urllib.parse.urlencode(params)
        elif params:
            data = urllib.parse.urlencode(params).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:400]
            raise RuntimeError(f"Gumroad {method} {path} -> HTTP {exc.code}: {body}") from exc

    def list_products(self) -> list[dict]:
        out, pk = [], None
        while True:
            params = [("page_key", pk)] if pk else None
            r = self.request("GET", "/products", params)
            out.extend(r.get("products") or [])
            pk = r.get("next_page_key")
            if not pk:
                break
        return out

    def upload_downloadable_file(self, path: Path) -> str:
        raw = path.read_bytes()
        presign = self.request("POST", "/files/presign", [("filename", path.name), ("file_size", str(len(raw)))])
        upload_id = presign["upload_id"]
        parts = presign["parts"]
        if len(parts) != 1:
            raise RuntimeError("Multipart >1 chunk not expected for small ZIP")
        put_req = urllib.request.Request(parts[0]["presigned_url"], data=raw, method="PUT")
        with urllib.request.urlopen(put_req, timeout=120) as r:
            etag = r.headers.get("ETag", "").strip('"')
        done = self.request("POST", "/files/complete", [
            ("upload_id", upload_id),
            ("key", presign["key"]),
            ("parts[][part_number]", "1"),
            ("parts[][etag]", etag),
        ])
        return done["file_url"]

    def upload_direct_image(self, path: Path) -> str:
        raw = path.read_bytes()
        md5_b64 = base64.b64encode(hashlib.md5(raw).digest()).decode("ascii")
        du = self.request("POST", "/direct_uploads", [
            ("blob[filename]", path.name),
            ("blob[byte_size]", str(len(raw))),
            ("blob[checksum]", md5_b64),
            ("blob[content_type]", "image/png"),
        ])
        hdrs = dict(du["direct_upload"].get("headers") or {})
        hdrs.setdefault("Content-Type", "image/png")
        hdrs.setdefault("Content-MD5", md5_b64)
        hdrs["Content-Length"] = str(len(raw))
        put_req = urllib.request.Request(du["direct_upload"]["url"], data=raw, headers=hdrs, method="PUT")
        with urllib.request.urlopen(put_req, timeout=60) as _:
            pass
        return du["signed_id"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft-only", action="store_true")
    args = ap.parse_args()

    token = os.environ.get("GUMROAD_ACCESS_TOKEN", "").strip()
    if not token:
        raise RuntimeError("GUMROAD_ACCESS_TOKEN is not set")
    meta = json.loads((REPO_ROOT / "product_meta.json").read_text(encoding="utf-8"))
    slug = meta["slug"]
    assert all(len(t) <= 19 for t in meta["tags"]), "Tag exceeds 19 chars"
    assert "\u2014" not in meta["name"] and "\u2014" not in meta["custom_summary"], "Em-dash forbidden"

    dist = REPO_ROOT / "dist"
    zip_path = dist / "eu-eudr-2026-geolocation-due-diligence-kit-v1.0.zip"
    cover_main = dist / "cover_main.png"
    cover_preview = dist / "cover_preview.png"
    thumb_path = dist / "thumbnail.png"

    client = GumroadClient(token)
    existing = next((p for p in client.list_products() if (p.get("custom_permalink") or "").strip() == slug), None)

    if existing:
        pid = existing["id"]
        client.request("PUT", f"/products/{pid}", [
            ("name", meta["name"]),
            ("price", str(meta["price_pence"])),
            ("custom_summary", meta["custom_summary"]),
            ("description", DESCRIPTION_HTML),
            ("custom_receipt_text", meta["custom_receipt_text"]),
        ])
    else:
        file_url = client.upload_downloadable_file(zip_path)
        params = [
            ("draft", "true"),
            ("published", "false"),
            ("native_type", "digital"),
            ("name", meta["name"]),
            ("custom_permalink", slug),
            ("price", str(meta["price_pence"])),
            ("price_currency_type", meta["currency"]),
            ("category", meta["category"]),
            ("custom_summary", meta["custom_summary"]),
            ("description", DESCRIPTION_HTML),
            ("custom_receipt_text", meta["custom_receipt_text"]),
            ("files[][url]", file_url),
            ("files[][name]", zip_path.name),
        ]
        for tg in meta["tags"]:
            params.append(("tags[]", tg))
        created = client.request("POST", "/products", params)
        pid = created["product"]["id"]
        if created["product"].get("published"):
            client.request("PUT", f"/products/{pid}/disable")
        for cp in (cover_main, cover_preview):
            client.request("POST", f"/products/{pid}/covers", [("signed_blob_id", client.upload_direct_image(cp))])
        client.request("POST", f"/products/{pid}/thumbnail", [("signed_blob_id", client.upload_direct_image(thumb_path))])

    client.request("PUT", f"/products/{pid}/{'disable' if args.draft_only else 'enable'}")
    final = client.request("GET", f"/products/{pid}")["product"]
    assert args.draft_only or final.get("published") is True
    assert int(final.get("price", -1)) == int(meta["price_pence"])
    print(json.dumps({
        "status": "DRAFT STAGED" if args.draft_only else "LIVE PASS",
        "id": pid,
        "slug": slug,
        "published": bool(final.get("published")),
        "short_url": final.get("short_url"),
        "price_pence": final.get("price"),
        "covers": len(final.get("covers") or []),
        "tags": final.get("tags") or [],
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
