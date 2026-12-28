# EUDR GeoKit — EU Deforestation Regulation 2026 Pack

Included files:
1. `EU_EUDR_2026_Geolocation_DDS_Kit.xlsx` — macro-free 6-tab workbook covering Reg. (EU) 2023/1115, Implementing Reg. (EU) 2025/1093 (country benchmarking), and Reg. (EU) 2025/2650 (application deadlines).
2. `QuickStart_EUDR_GeoKit.pdf` — 1-page setup and TRACES NT submission checklist.

Tabs:
- `Dashboard`: KPI summary, deadline tracker (30 Dec 2026 large/medium + timber; 30 Jun 2027 micro/small), readiness counts.
- `Country_Risk_Lookup`: Low / Standard / High benchmark lookup table (update whenever the European Commission revises country classifications).
- `Supplier_Traceability`: Supplier & commodity register (cattle, cocoa, coffee, oil palm, rubber, soya, wood) with automatic country-risk lookup and Article 13 eligibility formula.
- `Plot_Coordinate_Log`: WGS84 plot coordinates with 6-decimal precision checks and >4 ha Polygon vs <=4 ha Point validation formulas.
- `DDS_Reference_Tracker`: TRACES NT Due Diligence Statement reference numbers, verification codes, and validity tracking.
- `Archive_5Yr_Log`: Automatic 5-year retention expiry calculator (`=EDATE(SubmissionDate, 60)`).

Free browser GeoJSON validator & Article 13 checker: https://trainstanding272.github.io/eudr-geo-kit/
Support & bug reports: https://github.com/TrainStanding272/eudr-geo-kit/issues

Disclaimer: Informational planning tool only; not legal, customs, or regulatory advice. Verify obligations against the official EUR-Lex texts and TRACES NT portal.
