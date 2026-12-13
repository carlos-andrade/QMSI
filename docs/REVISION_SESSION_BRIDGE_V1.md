# Ponte de calendário para replay reconciliado — V1

## Objetivo

Atribuir sessão, versão de calendário e segmento intradiário às visões completas de negócios efetivos produzidas por `revision_replay`, mantendo a semântica point-in-time do ledger bitemporal.

## Interface

`scope_reconciled_trade_views(frames, calendar)` recebe uma sequência de `ReconciledReplayFrame` e um único `TradingCalendar`. Para cada decisão, devolve um `ReconciledSessionFrame` com:

- a visão completa de negócios ativos, agora encapsulados em `SessionScopedTickEvent`;
- `session_id`, `calendar_version`, segmento e estado do segmento;
- IDs de negócios inativos e revisões aplicadas, preservados como proveniência;
- contagem explícita de eventos em quarentena.

## Regras causais e de integridade

1. A decisão deve ser timezone-aware e normalizada em UTC.
2. Decisões devem ser não decrescentes.
3. Cada evento ativo deve ser do tipo `TRADE`, ter `receive_timestamp` e ser conhecido até a decisão.
4. `event_timestamp` posterior à decisão é rejeitado.
5. Uma chamada não pode misturar source, símbolo ou contrato.
6. Eventos fora de sessão, em breaks ou em segmentos não classificados são preservados e contabilizados como quarentena; não são descartados nem usados implicitamente como eventos contínuos.
7. A mesma versão imutável de calendário é aplicada a todas as decisões da chamada.

## Limites

- A ponte não interpreta payloads de correção/cancelamento da B3; recebe apenas eventos já reconciliados pelo ledger e por um adaptador de fonte validado.
- A ponte não prova que o calendário fornecido é oficial ou completo.
- A ponte não gera snapshots P/F/V/L/R. A saída é uma visão completa por decisão, não um fluxo incremental. O próximo componente deve consumir explicitamente essa semântica, sem fingir que toda a visão é composta apenas por novas chegadas.
- Não houve validação com dados reais WIN. Os testes são sintéticos.

## Testes

Os testes verificam atribuição de sessão/segmento, preservação e contagem de eventos fora de sessão, rejeição de informação recebida ou ocorrida após a decisão, identidade homogênea do stream e preservação da proveniência das revisões.
