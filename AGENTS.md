# AGENTS.md — EUDR GeoKit

Repo-level rules for AI coding agents working in `TrainStanding272/eudr-geo-kit`.

## 1. Strict Industry & Brand Isolation
- Completely standalone venture repository. Zero links, emails, slugs, or references to unrelated brands or repositories.
- Support URL: `https://github.com/TrainStanding272/eudr-geo-kit/issues`.

## 2. Zero-PII & Security Guardrails
- 100% client-side static tool (`site/`); no uploads, cookies, or personal tracking (privacy-first cookieless counts only), personal emails, Drive/Docs/Sheets links, or tokens committed to git.
- Keep non-legal planning disclaimer visible on the site, PDF, workbook, and Gumroad listing.

## 3. Workbook & Formula Quality
- Macro-free `.xlsx` only, recalculated via LibreOffice headless (`soffice --headless --convert-to xlsx`) with zero Excel error tokens (`#REF!`, `#NAME?`, `#VALUE!`, `#DIV/0!`, `#N/A`, `#NUM!`, `Err:`).
- Verify Reg. (EU) 2023/1115, 2025/1093, and 2025/2650 dates (`30 Dec 2026` large/medium + timber, `30 Jun 2027` micro/small) and `>4 ha` polygon rule accurately.

## 4. Plain English Copy & Listing Gate
- Zero em-dashes (`—`) in Gumroad name/summary; all Discover tags `<= 19` chars.

## 5. Token-Burn Hygiene
- Pipe verbose build/test output through `tail -n 30` or failure `grep`. Use `.antigravityignore` and git-ignored `HANDOFF.md`.
