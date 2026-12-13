# B3 INSTRUMENT MASTER — WIN FIRST/LAST TRADING DATE SOURCE AUDIT

**QMSI phase:** FASE 1 — Data Engineering  
**Audit date:** 2026-12-13  
**Status:** source identified; manual evidence acquisition required; no WIN rows imported.

## 1. Finding

The B3 public-data glossary identifies the Listed Instruments Register (Cadastro de Instrumentos — Listados) and defines:

- `TckrSymb` / `TickerSymbol`: instrument trading symbol.
- `XprtnDt` / `ExpirationDate`: instrument expiry date.
- `TradgStartDt` / `TradingStartDate`: date on which trading of the financial instrument begins.
- `TradgEndDt` / `TradingEndDate`: date on which trading of the financial instrument ends.

The glossary for the InstrumentsConsolidatedFile states that the register identifies instruments and their characteristics, is published in CSV, and is disclosed before the market opens and after the market closes.

Sources:
- B3 Glossary — InstrumentsConsolidatedFile (2023): https://www.b3.com.br/data/files/79/62/B2/71/8AA6A8103234E0A8AC094EA8/Glossario%20InstrumentsConsolidatedFile%202023.pdf
- B3 public-data glossary: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/consultas/boletim-diario/dados-publicos-de-produtos-listados-e-de-balcao/glossario/
- B3 notice on public downloads: https://www.b3.com.br/pt_br/noticias/dados-para-download.htm

## 2. Stronger historical retrieval path

B3's official **Pesquisa por pregão** page lists the file **Cadastro de instrumentos — BVBG.028.02 Instruments File** and states that users can select a date to retrieve historical files.

URL:
https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/boletins-diarios/pesquisa-por-pregao/

This is the best identified route to obtain historical point-in-time instrument records for WIN contracts. The relevant file should be retrieved for the earliest practical date on which each contract is expected to appear and for nearby dates around the candidate first-trading date.

## 3. Important access and usage restriction

The B3 Pesquisa por pregão page explicitly states that the data are B3 property and for informational consultation under its Terms and Conditions of Use. It expressly prohibits automated collection, including by artificial-intelligence tools, for any purpose, commercial or non-commercial.

Consequently, this audit does **not** authorize or initiate automated scraping, scripted downloads, browser automation, or bulk extraction from that page. Acquisition must follow B3's permitted manual process and applicable terms. Before any further use, preserve the applicable terms and confirm whether the intended QMSI use is permitted.

## 4. Validation protocol for each WIN contract

For each candidate contract symbol:

1. Manually retrieve the official BVBG.028.02 file for the relevant date through the B3 page.
2. Preserve the original file unchanged, with retrieval date, selected trading date, filename, and SHA-256.
3. Inspect the row matching the exact contract symbol (not WINFUT or another continuous ticker).
4. Extract `TradgStartDt`, `TradgEndDt`, and `XprtnDt` exactly as supplied.
5. Check whether `TradgStartDt` and `TradgEndDt` remain stable across adjacent daily files, or whether the record is revised.
6. Compare `TradgStartDt` against the candidate date derived from the preceding contract's expiry under Nelogica's documented operational rule.
7. Record disagreements; do not silently substitute one value for another.
8. Keep file report date / observation date distinct from the original publication date and from QMSI's own `recorded_from`.

## 5. Provenance model

The eventual evidence record should preserve at least:

- source = B3 Listed Instruments Register / BVBG.028.02;
- exact contract symbol;
- report date / selected trading date;
- raw filename and SHA-256;
- source field name and raw field value;
- retrieval timestamp and retrieval method;
- applicable B3 terms/use authorization status;
- comparison result against Nelogica-derived candidate date.

A daily snapshot proves what the register reported on that report date. It does not, by itself, prove the exact first day the instrument was ever listed if the record was added before the first trading day or if earlier files are unavailable. The field's B3 definition is authoritative for its meaning, but its historical value must be recovered from an appropriate dated file.

## 6. Current contract coverage

No official WIN instrument rows have been acquired or inspected as part of this audit. Therefore no `first_trading_date` or `last_trading_date` value is populated from this source yet.

The candidate transition dates derived from the Profit calendar remain separately documented in:
`docs/PROFIT_WIN_CONTRACT_CALENDAR_EVIDENCE_2026-12-13.md`

They must not be relabeled as B3-observed dates.

## 7. Gate

**Open:** manual acquisition of official BVBG.028.02 files and row-level verification for WIN contracts.

**Blocked:** production FuturesContractRegistry population until the exact contract row, field semantics, report-date provenance, and applicable usage rights are documented.

**No automated acquisition pipeline is authorized by this audit.**
