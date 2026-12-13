# B3 INSTRUMENT MASTER — WIN FIRST/LAST TRADING DATE SOURCE AUDIT

**QMSI phase:** FASE 1 — Data Engineering  
**Audit date:** 2026-12-13  
**Status:** source and field semantics identified; manual evidence acquisition required; no WIN rows imported.

## 1. Finding

The B3 instrument master is the strongest identified primary source for contract-level trading start/end dates.

B3's official instrument taxonomy defines:
- `TckrSymb` / ticker symbol: instrument trading symbol;
- `XprtnDt` / `ExpirationDate`: expiry date;
- `TradgStartDt` / `TradingStartDate`: date on which trading of the financial instrument begins;
- `TradgEndDt` / `TradingEndDate`: date on which trading of the financial instrument ends.

The B3 glossary specifies `TradgStartDt` and `TradgEndDt` as ISO dates. The official catalog page identifies the current file layout as **Cadastro de Instrumentos — BVBG.028.02 — InstrumentReport**.

Sources:
- B3 UP2DATA Taxonomy Catalog (Portuguese), instrument attributes: https://www.b3.com.br/data/files/99/04/3A/E5/38B80710E7BCA507DC0D8AA8/Catalogo%20de%20Taxonomia%20UP2DATA%20-%20Portugues.pdf
- B3 public-data glossary / InstrumentsConsolidatedFile (2023): https://www.b3.com.br/data/files/79/62/B2/71/8AA6A8103234E0A8AC094EA8/Glossario%20InstrumentsConsolidatedFile%202023.pdf
- B3 official file-layout index, entry “Cadastro de Instrumentos - BVBG.028.02 - InstrumentReport”: https://www.b3.com.br/main.jsp?doui_processActionId=setLocaleProcessAction&locale=pt_BR&lumA=1&lumII=8A80CB81633FBF0B016340D04088664F&lumPageId=8A68812D56B339A00156B3494A312820
- B3 public-data glossary: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/consultas/boletim-diario/dados-publicos-de-produtos-listados-e-de-balcao/glossario/

## 2. Historical retrieval route

B3's official **Pesquisa por pregão** page lists **Cadastro de instrumentos — BVBG.028.02 Instruments File** and states that users can select a date to retrieve historical files.

URL:
https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/boletins-diarios/pesquisa-por-pregao/

The page also shows the file's publication/update entry. A search-indexed page snapshot observed the BVBG.028.02 entry updated on 11/12/2026. This is a page/file update timestamp, not the issue date of each contract and not QMSI's historical `recorded_from`.

The official layout index links the BVBG.028.02 layout to the B3 participant network domain. The layout PDF was not retrievable through the present research interface; no assumptions about XML paths, element nesting, compression, or exact field hierarchy are made here.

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

Candidate transition dates derived from the Profit calendar remain separately documented in:
`docs/PROFIT_WIN_CONTRACT_CALENDAR_EVIDENCE_2026-12-13.md`

They must not be relabeled as B3-observed dates.

## 7. Gate

**Open:** manual acquisition of official BVBG.028.02 files and row-level verification for WIN contracts.

**Blocked:** production FuturesContractRegistry population until the exact contract row, field semantics, report-date provenance, and applicable usage rights are documented.

**No automated acquisition pipeline is authorized by this audit.**
