#!/usr/bin/env python3
"""Deterministically build the EUDR GeoKit 6-sheet Excel workbook, PDF guide, ZIP, and Gumroad images."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
import zipfile

import openpyxl
from openpyxl.styles import Font, PatternFill
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"
ZIP_NAME = "eu-eudr-2026-geolocation-due-diligence-kit-v1.0.zip"
XLSX_NAME = "EU_EUDR_2026_Geolocation_DDS_Kit.xlsx"
PDF_NAME = "QuickStart_EUDR_GeoKit.pdf"

HDR_FILL = PatternFill("solid", fgColor="0F172A")
HDR_FONT = Font(color="FFFFFF", bold=True)
ACCENT_FONT = Font(color="059669", bold=True)

COUNTRY_RISKS = [
    ("Brazil", "BR", "Standard", "Reg. 2025/1093 (verify updates on EUR-Lex)"),
    ("Colombia", "CO", "Standard", "Reg. 2025/1093"),
    ("Cote d'Ivoire", "CI", "Standard", "Reg. 2025/1093"),
    ("Ghana", "GH", "Standard", "Reg. 2025/1093"),
    ("Indonesia", "ID", "Standard", "Reg. 2025/1093"),
    ("Malaysia", "MY", "Standard", "Reg. 2025/1093"),
    ("Peru", "PE", "Standard", "Reg. 2025/1093"),
    ("Vietnam", "VN", "Standard", "Reg. 2025/1093"),
    ("Finland", "FI", "Low", "Reg. 2025/1093 — Art. 13 simplified DD eligible"),
    ("Sweden", "SE", "Low", "Reg. 2025/1093 — Art. 13 simplified DD eligible"),
    ("Canada", "CA", "Low", "Reg. 2025/1093 — Art. 13 simplified DD eligible"),
    ("United States", "US", "Low", "Reg. 2025/1093 — Art. 13 simplified DD eligible"),
    ("Australia", "AU", "Low", "Reg. 2025/1093 — Art. 13 simplified DD eligible"),
    ("Belarus", "BY", "High", "Reg. 2025/1093 — Full DD + enhanced scrutiny"),
    ("Myanmar", "MM", "High", "Reg. 2025/1093 — Full DD + enhanced scrutiny"),
    ("Russia", "RU", "High", "Reg. 2025/1093 — Full DD + enhanced scrutiny"),
    ("Democratic Republic of the Congo", "CD", "Standard", "Reg. 2025/1093"),
    ("Germany", "DE", "Low", "Reg. 2025/1093 — Art. 13 simplified DD eligible"),
]


def _style_header(ws, row: int, ncol: int) -> None:
    for col in range(1, ncol + 1):
        c = ws.cell(row=row, column=col)
        c.fill = HDR_FILL
        c.font = HDR_FONT


def build_workbook(out_path: Path) -> None:
    wb = openpyxl.Workbook()

    # 1. Dashboard
    ws = wb.active
    ws.title = "Dashboard"
    ws["A1"] = "EUDR GeoKit — EU Deforestation Regulation 2026 Compliance Workbook"
    ws["A1"].font = Font(size=14, bold=True, color="0F172A")
    ws["A2"] = "Scope: Reg. (EU) 2023/1115 | Country Benchmarking: Reg. (EU) 2025/1093 | Deadlines: Reg. (EU) 2025/2650"
    ws["A4"], ws["B4"] = "Metric", "Value"
    _style_header(ws, 4, 2)
    kpis = [
        ("Tracked Suppliers", "=COUNTA(Supplier_Traceability!A2:A201)"),
        ("Low-Risk Suppliers (Art. 13 Simplified)", '=COUNTIF(Supplier_Traceability!F2:F201,"Low")'),
        ("High-Risk Suppliers (Enhanced Scrutiny)", '=COUNTIF(Supplier_Traceability!F2:F201,"High")'),
        ("Tracked Plots", "=COUNTA(Plot_Coordinate_Log!A2:A201)"),
        ("Plots Ready for TRACES NT", '=COUNTIF(Plot_Coordinate_Log!I2:I201,"READY")'),
        ("Plots Needing Fix", '=COUNTIF(Plot_Coordinate_Log!I2:I201,"FIX")'),
        ("DDS References Logged", "=COUNTA(DDS_Reference_Tracker!A2:A201)"),
        ("5-Yr Archive Records Active", '=COUNTIF(Archive_5Yr_Log!E2:E201,"ACTIVE")'),
        ("Large/Medium & Timber Deadline", dt.date(2026, 12, 30)),
        ("Micro/Small Enterprise Deadline", dt.date(2027, 6, 30)),
    ]
    for idx, (label, formula) in enumerate(kpis, start=5):
        ws.cell(row=idx, column=1, value=label)
        cell = ws.cell(row=idx, column=2, value=formula)
        if isinstance(formula, dt.date):
            cell.number_format = "yyyy-mm-dd"
    ws["A17"] = "Disclaimer: Informational planning workbook only; not legal, customs, or regulatory advice."
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 22

    # 2. Country_Risk_Lookup
    wc = wb.create_sheet("Country_Risk_Lookup")
    wc.append(["Country", "ISO2", "Risk_Tier", "Source_Note"])
    _style_header(wc, 1, 4)
    for row in COUNTRY_RISKS:
        wc.append(list(row))
    for col, w in [("A", 34), ("B", 8), ("C", 14), ("D", 50)]:
        wc.column_dimensions[col].width = w

    # 3. Supplier_Traceability
    wsup = wb.create_sheet("Supplier_Traceability")
    wsup.append(["Supplier_ID", "Supplier_Name", "Commodity", "CN_Code", "Origin_Country", "Risk_Tier", "Art13_DD_Tier", "Deforestation_Free_Attested"])
    _style_header(wsup, 1, 8)
    samples_sup = [
        ("SUP-001", "Example Cooperative A", "Cocoa", "1801 00 00", "Ghana", "Yes"),
        ("SUP-002", "Example Roaster Supply B", "Coffee", "0901 11 00", "Brazil", "Yes"),
        ("SUP-003", "Example Timber Mill C", "Wood", "4407 11 90", "Finland", "Yes"),
        ("SUP-004", "Example Soy Exporter D", "Soya", "1201 90 00", "Canada", "Yes"),
    ]
    for r, (sid, sname, comm, cn, country, att) in enumerate(samples_sup, start=2):
        wsup.append([
            sid, sname, comm, cn, country,
            f'=IF(E{r}="","",IFERROR(INDEX(Country_Risk_Lookup!$C$2:$C$100,MATCH(E{r},Country_Risk_Lookup!$A$2:$A$100,0)),"Standard"))',
            f'=IF(F{r}="","",IF(F{r}="Low","Simplified (Art. 13)","Full DD (Art. 9-11)"))',
            att,
        ])
    for col, w in [("A", 13), ("B", 28), ("C", 14), ("D", 14), ("E", 20), ("F", 12), ("G", 24), ("H", 26)]:
        wsup.column_dimensions[col].width = w

    # 4. Plot_Coordinate_Log
    wp = wb.create_sheet("Plot_Coordinate_Log")
    wp.append(["Plot_ID", "Supplier_ID", "Area_Ha", "Geometry_Type", "Longitude_WGS84", "Latitude_WGS84", "Rule_4ha_Check", "Precision_Check", "Readiness"])
    _style_header(wp, 1, 9)
    samples_plot = [
        ("GH-001", "SUP-001", 2.4, "Point", -2.123456, 6.456789),
        ("BR-042", "SUP-002", 11.2, "Polygon", -46.633308, -23.550520),
        ("FI-007", "SUP-003", 18.5, "Polygon", 24.938379, 60.169856),
        ("CA-010", "SUP-004", 3.1, "Point", -97.138374, 49.895136),
    ]
    for r, (pid, sid, ha, gtype, lon, lat) in enumerate(samples_plot, start=2):
        wp.append([
            pid, sid, ha, gtype, lon, lat,
            f'=IF(C{r}="","",IF(AND(C{r}>4,D{r}<>"Polygon"),"FAIL_NEED_POLYGON","OK"))',
            f'=IF(E{r}="","",IF(AND(ABS(E{r}-ROUND(E{r},6))<0.0000001,ABS(F{r}-ROUND(F{r},6))<0.0000001,ABS(E{r})<=180,ABS(F{r})<=90),"OK","CHECK"))',
            f'=IF(A{r}="","",IF(AND(G{r}="OK",H{r}="OK"),"READY","FIX"))',
        ])
    for col, w in [("A", 12), ("B", 13), ("C", 11), ("D", 14), ("E", 18), ("F", 16), ("G", 20), ("H", 16), ("I", 12)]:
        wp.column_dimensions[col].width = w

    # 5. DDS_Reference_Tracker
    wd = wb.create_sheet("DDS_Reference_Tracker")
    wd.append(["DDS_Ref", "Verification_No", "Supplier_ID", "Submission_Date", "Commodity", "Risk_Tier", "Status", "Notes"])
    _style_header(wd, 1, 8)
    wd.append(["26EU-DDS-0001", "VER-88412", "SUP-001", dt.date(2026, 12, 15), "Cocoa", "Standard", "Submitted", "Example entry — replace with TRACES NT ref"])
    wd.cell(row=2, column=4).number_format = "yyyy-mm-dd"
    for col, w in [("A", 18), ("B", 16), ("C", 13), ("D", 16), ("E", 14), ("F", 12), ("G", 14), ("H", 38)]:
        wd.column_dimensions[col].width = w

    # 6. Archive_5Yr_Log
    wa = wb.create_sheet("Archive_5Yr_Log")
    wa.append(["Archive_ID", "DDS_Ref", "Submission_Date", "Retention_Until_5Yr", "Status", "Storage_Location"])
    _style_header(wa, 1, 6)
    wa.append([
        "ARC-001", "26EU-DDS-0001", dt.date(2026, 12, 15),
        '=IF(C2="","",EDATE(C2,60))',
        '=IF(D2="","",IF(D2>=DATE(2026,12,28),"ACTIVE","EXPIRED"))',
        "Encrypted local archive (no cloud PII)",
    ])
    wa.cell(row=2, column=3).number_format = "yyyy-mm-dd"
    wa.cell(row=2, column=4).number_format = "yyyy-mm-dd"
    for col, w in [("A", 12), ("B", 18), ("C", 16), ("D", 20), ("E", 12), ("F", 38)]:
        wa.column_dimensions[col].width = w

    wb.save(out_path)


def build_pdf(out_path: Path) -> None:
    c = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    c.setFillColorRGB(0.06, 0.09, 0.16)
    c.rect(0, h - 90, w, 90, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, h - 52, "EUDR GeoKit — Quick-Start Checklist")
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 72, "Reg. (EU) 2023/1115 | Reg. (EU) 2025/1093 | Reg. (EU) 2025/2650")

    c.setFillColorRGB(0.1, 0.1, 0.1)
    y = h - 130
    lines = [
        ("1. Confirm your deadline", "Large/medium operators & timber: 30 December 2026. Micro/small undertakings: 30 June 2027."),
        ("2. Validate GeoJSON locally", "Open https://trainstanding272.github.io/eudr-geo-kit/ to check 6-decimal WGS84 precision, >4 ha polygons, and ring winding."),
        ("3. Populate Supplier_Traceability", "Select origin country to auto-lookup Low/Standard/High risk and Article 13 simplified-vs-full DD eligibility."),
        ("4. Log Plot_Coordinate_Log", "Verify Rule_4ha_Check = OK and Precision_Check = OK so Readiness reports READY before TRACES NT upload."),
        ("5. Record DDS & 5-year archive", "Paste TRACES NT reference and submission date; Archive_5Yr_Log computes the 60-month retention date automatically."),
    ]
    for title, body in lines:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, y, title)
        y -= 18
        c.setFont("Helvetica", 10)
        c.drawString(52, y, body)
        y -= 34

    c.setFont("Helvetica-Oblique", 9)
    c.setFillColorRGB(0.35, 0.4, 0.45)
    c.drawString(40, 56, "Disclaimer: Informational planning guide only; not legal, customs, or regulatory advice.")
    c.drawString(40, 40, "Support & bug reports: https://github.com/TrainStanding272/eudr-geo-kit/issues")
    c.save()


def _font(size: int, bold: bool = False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def build_images(dist_dir: Path) -> None:
    # Main cover
    img = Image.new("RGB", (1280, 720), (15, 23, 42))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 14], fill=(16, 185, 129))
    d.rounded_rectangle([64, 62, 340, 102], radius=8, fill=(16, 185, 129))
    d.text((84, 72), "EUDR 2026 COMPLIANCE", fill=(15, 23, 42), font=_font(18, True))
    d.text((64, 140), "EUDR GeoKit", fill=(248, 250, 252), font=_font(58, True))
    d.text((64, 218), "EU Deforestation Regulation Geolocation", fill=(226, 232, 240), font=_font(34, True))
    d.text((64, 262), "& Due Diligence Statement Excel Kit", fill=(226, 232, 240), font=_font(34, True))
    bullets = [
        "6-tab macro-free Excel workbook + Quick-Start PDF",
        "Reg. 2023/1115, 2025/1093 & 2025/2650 deadlines",
        "Supplier risk lookup, >4 ha rule & 5-yr archive log",
        "Includes free browser GeoJSON validator companion",
    ]
    y = 355
    for b in bullets:
        d.ellipse([70, y + 8, 86, y + 24], fill=(16, 185, 129))
        d.text((106, y), b, fill=(203, 213, 225), font=_font(26))
        y += 58
    d.text((64, 648), "One-time purchase £29.00  |  Zero macros  |  Zero PII", fill=(52, 211, 153), font=_font(22, True))
    img.save(dist_dir / "cover_main.png", "PNG", optimize=True)

    # Preview image
    p = Image.new("RGB", (1280, 720), (15, 23, 42))
    dp = ImageDraw.Draw(p)
    dp.rectangle([0, 0, 1280, 12], fill=(16, 185, 129))
    dp.text((64, 54), "Inside the 6-Sheet Workbook", fill=(248, 250, 252), font=_font(40, True))
    tabs = [
        ("1. Dashboard", "Live KPIs, DDS counts & Dec 2026 / Jun 2027 deadlines"),
        ("2. Country_Risk_Lookup", "Low / Standard / High Reg. 2025/1093 reference table"),
        ("3. Supplier_Traceability", "INDEX/MATCH country risk & Art. 13 tier formula"),
        ("4. Plot_Coordinate_Log", ">4 ha Polygon rule & 6-decimal WGS84 check"),
        ("5. DDS_Reference_Tracker", "TRACES NT reference & verification log"),
        ("6. Archive_5Yr_Log", "EDATE(+60 months) retention expiry tracker"),
    ]
    y = 140
    for title, desc in tabs:
        dp.rounded_rectangle([64, y, 1216, y + 72], radius=10, fill=(30, 41, 59), outline=(51, 65, 85), width=2)
        dp.text((90, y + 20), title, fill=(52, 211, 153), font=_font(24, True))
        dp.text((440, y + 22), desc, fill=(226, 232, 240), font=_font(22))
        y += 88
    p.save(dist_dir / "cover_preview.png", "PNG", optimize=True)

    # Thumbnail 600x600
    t = Image.new("RGB", (600, 600), (15, 23, 42))
    dt_draw = ImageDraw.Draw(t)
    dt_draw.rectangle([0, 0, 600, 14], fill=(16, 185, 129))
    dt_draw.text((48, 120), "EUDR", fill=(52, 211, 153), font=_font(72, True))
    dt_draw.text((48, 205), "GeoKit", fill=(248, 250, 252), font=_font(72, True))
    dt_draw.text((48, 320), "2026 Geolocation", fill=(226, 232, 240), font=_font(32, True))
    dt_draw.text((48, 366), "& DDS Excel Kit", fill=(226, 232, 240), font=_font(32, True))
    dt_draw.rounded_rectangle([48, 460, 340, 520], radius=10, fill=(16, 185, 129))
    dt_draw.text((86, 476), "6 Tabs  |  £29.00", fill=(15, 23, 42), font=_font(26, True))
    t.save(dist_dir / "thumbnail.png", "PNG", optimize=True)


def main() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    xlsx_path = DIST_DIR / XLSX_NAME
    pdf_path = DIST_DIR / PDF_NAME
    zip_path = DIST_DIR / ZIP_NAME

    build_workbook(xlsx_path)
    build_pdf(pdf_path)
    build_images(DIST_DIR)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(xlsx_path, arcname=XLSX_NAME)
        zf.write(pdf_path, arcname=PDF_NAME)
        zf.write(REPO_ROOT / "PACK_README.md", arcname="PACK_README.md")

    print(f"Built {zip_path} ({zip_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
