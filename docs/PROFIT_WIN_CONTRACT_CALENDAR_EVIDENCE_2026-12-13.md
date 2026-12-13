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

Nelogica's public help article **Calendário de Contratos** states that the calendar displays contract status and dates of issuance and expiry. It also states: negotiations in the next contract begin on the expiry date of the current contract.

Source: https://ajuda.nelogica.com.br/hc/pt-br/articles/7513138671387-Calend%C3%A1rio-de-Contratos

The Nelogica article **Séries históricas** gives an example in which the expiring WIN contract trades through its expiry date and the continuous historical symbol receives the new contract's quotes from that date onward:

https://ajuda.nelogica.com.br/hc/pt-br/articles/360047164712-S%C3%A9ries-hist%C3%B3ricas

Therefore:

1. Preserve the screenshot's Emissão values as `platform_issuance_date`, with provenance identifying Nelogica Profit and this capture.
2. Do **not** map Emissão to `first_trading_date`.
3. A candidate first-trading date for a contract may be derived from the preceding contract's expiry according to Nelogica's stated operational rule. Such a value must be marked `DERIVED_FROM_PREVIOUS_CONTRACT_EXPIRY`, not `DOCUMENTED_BY_B3`.
4. Before populating production contract-registry records, independently validate each transition against B3 instrument notices or other authoritative listing/trading evidence. The screenshot alone does not establish first trading date.
5. The screenshot does not establish the historical date on which the platform first knew or displayed each contract. Do not populate bitemporal `recorded_from` from the Emissão field.
6. Keep expiry/last trading date semantics aligned with the B3 product specification and the B3 expiry calendar; keep financial settlement date separate.

## Cross-checks

B3's Mini Ibovespa futures product page states that the last trading day and expiry date are the Wednesday nearest the 15th of the expiry month, subject to the next trading session rule when there is no session on that date. The B3 calendar separately distinguishes UDN (último dia de negociação) and LF (liquidação financeira).

- B3 product: https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm
- B3 financial futures expiry calendar: https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/para-participantes-e-traders/calendario-de-negociacao/vencimentos/calendario-de-vencimentos-de-contratos-financeiros/

## Registry impact

No production `FuturesContractVersion` records are created or changed by this evidence alone. The contract registry's `first_trading_date` remains subject to an authoritative evidence gate. The screenshot adds a separately named issuance-date observation and a useful lead for transition-date validation; it does not close the first-trading-date gate.

## Status

- Profit UI values transcribed: COMPLETE.
- Emissão distinguished from first trading date: COMPLETE.
- First trading dates independently verified against B3: PENDING.
- Production contract registry populated: NOT AUTHORIZED BY THIS EVIDENCE.
