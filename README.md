# EUDR GeoKit

Catch swapped lat/lon, unclosed rings, and 6-decimal TRACES NT truncation errors in your browser before uploading supplier plots. Zero uploads, zero PII; upgrade to the £29.00 offline Excel DDS Traceability Pack.

- **Live tool:** https://trainstanding272.github.io/eudr-geo-kit/
- **Companion Excel DDS Traceability Pack (£29.00 one-off):** https://gumroad.com/l/eu-eudr-2026-geolocation-due-diligence-kit
- **Support & issues:** https://github.com/TrainStanding272/eudr-geo-kit/issues

## Features
- 100% client-side GeoJSON validator (no server uploads, zero PII).
- Checks WGS84 bounds, 6-decimal coordinate precision, geodesic area (`>4 ha` Polygon vs `<=4 ha` Point rule), ring closure, and RFC 7946 winding order, with 1-click clean GeoJSON export.
- Article 13 simplified vs full Due Diligence checker with 30 Dec 2026 (large/medium + timber) and 30 Jun 2027 (micro/small) application deadlines.
- Macro-free 6-sheet Excel kit verified via LibreOffice Calc recalculation.

## Run Tests Locally
```bash
python3 scripts/build_pack.py
python3 -m unittest discover -s tests -q | tail -n 20
```

Disclaimer: Informational planning utility only. Not legal, customs, or regulatory advice.
