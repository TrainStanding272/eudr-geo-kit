"""Deterministic smoke, isolation, formula, and JS tests for EUDR GeoKit."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

import openpyxl

REPO_ROOT = Path(__file__).resolve().parent.parent
BANNED = (
    "uk finance", "ukfinancetemplates", "cbam-calc-kit", "agent-rules-kit",
    "docs.google.com", "drive.google.com", "antigravity_bridge",
)
ERR_TOKENS = ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A", "#NUM!", "Err:")


class TestEudrGeoKit(unittest.TestCase):
    def test_meta_and_isolation(self) -> None:
        meta = json.loads((REPO_ROOT / "product_meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["slug"], "eu-eudr-2026-geolocation-due-diligence-kit")
        self.assertEqual(meta["price_pence"], 2900)
        self.assertTrue(all(len(t) <= 19 for t in meta["tags"]))
        self.assertNotIn("\u2014", meta["name"])
        self.assertNotIn("\u2014", meta["custom_summary"])

        for p in REPO_ROOT.rglob("*"):
            if p.is_dir() or ".git" in p.parts or "dist" in p.parts:
                continue
            if p.name == "test_smoke.py" or p.suffix not in (".py", ".js", ".html", ".css", ".md", ".json", ".txt", ".xml", ".yml"):
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore").lower()
            for term in BANNED:
                self.assertNotIn(term, txt, f"Banned term '{term}' in {p}")

    def test_build_and_libreoffice_parity(self) -> None:
        subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "build_pack.py")], check=True)
        zp = REPO_ROOT / "dist" / "eu-eudr-2026-geolocation-due-diligence-kit-v1.0.zip"
        self.assertTrue(zp.exists())
        with zipfile.ZipFile(zp) as zf:
            names = set(zf.namelist())
        self.assertIn("EU_EUDR_2026_Geolocation_DDS_Kit.xlsx", names)
        self.assertIn("QuickStart_EUDR_GeoKit.pdf", names)

        if shutil.which("soffice"):
            with tempfile.TemporaryDirectory() as td:
                src = REPO_ROOT / "dist" / "EU_EUDR_2026_Geolocation_DDS_Kit.xlsx"
                subprocess.run(
                    ["soffice", "--headless", "--convert-to", "xlsx", "--outdir", td, str(src)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                wb = openpyxl.load_workbook(Path(td) / src.name, data_only=True)
                for ws in wb.worksheets:
                    for row in ws.iter_rows(values_only=True):
                        for val in row:
                            if isinstance(val, str):
                                for tok in ERR_TOKENS:
                                    self.assertNotIn(tok, val, f"Formula error {tok} in {ws.title}: {val}")
                dash = wb["Dashboard"]
                self.assertEqual(dash["B5"].value, 4)   # Tracked suppliers
                self.assertEqual(dash["B6"].value, 2)   # Low-risk (Finland, Canada)
                self.assertEqual(dash["B9"].value, 4)   # Plots ready
                self.assertEqual(dash["B10"].value, 0)  # Plots needing fix
                self.assertEqual(dash["B12"].value, 1)  # Active 5-yr archive

    def test_js_geojson_validator(self) -> None:
        js = f"""
        const m = require({json.dumps(str(REPO_ROOT / 'site' / 'app.js'))});
        const r1 = m.validateGeoJSON(m.SAMPLES.point);
        if (r1.reports[0].errs !== 0) process.exit(2);
        const r2 = m.validateGeoJSON(m.SAMPLES.poly);
        if (r2.reports[0].errs !== 0 || r2.reports[0].areaHa <= 4) process.exit(3);
        const r3 = m.validateGeoJSON(m.SAMPLES.flawed);
        if (r3.reports[0].errs === 0) process.exit(4);
        console.log('JS_OK areaHa=' + r2.reports[0].areaHa.toFixed(2));
        """
        res = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)
        self.assertIn("JS_OK", res.stdout)


if __name__ == "__main__":
    unittest.main()
