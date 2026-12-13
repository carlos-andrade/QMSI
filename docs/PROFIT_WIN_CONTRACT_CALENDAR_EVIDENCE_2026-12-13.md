# PROFIT WIN CONTRACT CALENDAR EVIDENCE — 2026-12-13

## Purpose

Record the contract calendar visible in the user's Profit platform screenshot and distinguish the platform's **Emissão** field from the first trading date.

## Source evidence

- Source: user-provided screenshot of Profit > Ferramentas > Calendário de Contratos > WIN.
- Observation date: 2026-12-13 (conversation date).
- Scope visible: WIN contracts 2026, 2027 and the first visible 2028 contract.
- Screenshot filename in the conversation: `image(2).png`.
- Evidence type: platform UI capture; not an official B3 publication and not an independently authenticated export.

## Transcription

| Status shown | Contract | Emissão | Vencimento |
|---|---|---:|---:|
| Vencido | WING26 | — | 18/02/2026 |
| Vencido | WINJ26 | — | 15/04/2026 |
| Vencido | WINM26 | — | 17/06/2026 |
| Vencido | WINQ26 | — | 12/08/2026 |
| Vencido | WINV26 | 16/12/2024 | 14/10/2026 |
| Atual | WINZ26 | 16/12/2024 | 16/12/2026 |
| Próximo | WING27 | 12/08/2026 | 17/02/2027 |
| Aberto | WINJ27 | 22/09/2026 | 14/04/2027 |
| Aberto | WINM27 | 16/06/2025 | 16/06/2027 |
| Aberto | WINQ27 | 18/08/2025 | 18/08/2027 |
| Aberto | WINV27 | 15/10/2025 | 13/10/2027 |
| Aberto | WINZ27 | 11/11/2026 | 15/12/2027 |
| Aberto | WING28 | 26/01/2026 | 16/02/2028 |

A dash in Emissão means no date was displayed in the captured UI; it must not be interpreted as a null issuance date in an authoritative source.

## Semantics and interpretation

Nelogica's public help article **Calendário de Contratos** states that the calendar displays contract status and dates of issuance and expiry. It explicitly states that negotiations in the next contract begin on the expiry date of the current contract (article section shown at lines 37–46).

Source: https://ajuda.nelogica.com.br/hc/pt-br/articles/7513138671387-Calend%C3%A1rio-de-Contratos

The Nelogica article **Séries históricas** independently repeats the rule and gives a concrete WIN example: WINQ22's last trading day was 17/08/2022; from 17/08/2022 the continuous series FUTV received the new WINV22 contract. It also distinguishes FUT and FUTV roll behavior (lines 36–42).

Source: https://ajuda.nelogica.com.br/hc/pt-br/articles/360047164712-S%C3%A9ries-hist%C3%B3ricas

### Candidate first-trading dates derived from predecessor expiry

Applying the documented Nelogica operational rule to the expiry dates in the captured calendar produces the following candidate dates. These are **derived operational dates**, not dates independently published by B3 in the sources reviewed.

| Contract | Predecessor | Predecessor expiry | Candidate first trading date | Provenance |
|---|---|---:|---:|---|
| WING26 | WINZ25 | Not present in capture | Unknown | BLOCKED |
| WINJ26 | WING26 | 18/02/2026 | 18/02/2026 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINM26 | WINJ26 | 15/04/2026 | 15/04/2026 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINQ26 | WINM26 | 17/06/2026 | 17/06/2026 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINV26 | WINQ26 | 12/08/2026 | 12/08/2026 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINZ26 | WINV26 | 14/10/2026 | 14/10/2026 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WING27 | WINZ26 | 16/12/2026 | 16/12/2026 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINJ27 | WING27 | 17/02/2027 | 17/02/2027 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINM27 | WINJ27 | 14/04/2027 | 14/04/2027 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINQ27 | WINM27 | 16/06/2027 | 16/06/2027 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINV27 | WINQ27 | 18/08/2027 | 18/08/2027 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WINZ27 | WINV27 | 13/10/2027 | 13/10/2027 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |
| WING28 | WINZ27 | 15/12/2027 | 15/12/2027 | DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY |

Important: the predecessor expiry date is the date on which the next contract's negotiations begin according to Nelogica's platform documentation. This supports an operational candidate for a Profit-based dataset. It does not establish that the contract was first listed, issued, or made available by B3 on that date.

Therefore:

1. Preserve the screenshot's Emissão values as `platform_issuance_date`, with provenance identifying Nelogica Profit and this capture.
2. Do **not** map Emissão to `first_trading_date`.
3. Store the candidate dates above, if needed for platform replay, under a distinct field such as `platform_first_trading_date` or `candidate_first_trading_date`, with provenance `NELOGICA_RULE_DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY`.
4. Do not populate the canonical B3 `first_trading_date` field until independently verified against B3 instrument notices, instrument master data, or other authoritative listing/trading evidence.
5. The screenshot does not establish the historical date on which the platform first knew or displayed each contract. Do not populate bitemporal `recorded_from` from the Emissão field.
6. Keep expiry/last trading date semantics aligned with the B3 product specification and the B3 expiry calendar; keep financial settlement date separate.

## Cross-checks

B3's Mini Ibovespa futures product page states that the last trading day and expiry date are the Wednesday nearest the 15th of the expiry month, subject to the next trading session rule when there is no session on that date. The B3 calendar separately distinguishes UDN (último dia de negociação) and LF (liquidação financeira).

- B3 product: https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm
- B3 financial futures expiry calendar: https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/para-participantes-e-traders/calendario-de-negociacao/vencimentos/calendario-de-vencimentos-de-contratos-financeiros/

## Registry impact

No production `FuturesContractVersion` records are created or changed by this evidence alone. The canonical registry's `first_trading_date` remains subject to an authoritative evidence gate. The screenshot adds platform issuance observations and, through Nelogica's documented operational rule, candidate platform transition dates. These must remain separately typed and sourced.

## Status

- Profit UI values transcribed: COMPLETE.
- Emissão distinguished from first trading date: COMPLETE.
- Candidate platform transition dates derived for 12 of 13 visible contracts: COMPLETE; WING26 predecessor is outside the capture.
- Canonical first trading dates independently verified against B3: PENDING.
- Production contract registry populated: NOT AUTHORIZED BY THIS EVIDENCE.
