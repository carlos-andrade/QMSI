# Replay de visões reconciliadas — V1

## Objetivo

Fornecer uma ponte isolada entre o ledger bitemporal de revisões e os consumidores que calculam janelas de mercado. Para cada timestamp de decisão, produz a visão completa dos negócios ativos que eram conhecidos naquele instante.

## API

`qmsi.validation.revision_replay.replay_reconciled_trade_views(original_trades, revisions, decision_timestamps)`

Cada `ReconciledReplayFrame` contém:
- `decision_timestamp`;
- `active_events`: negócios ativos, após aplicar somente revisões conhecidas até a decisão;
- `inactive_trade_ids`: negócios cancelados já conhecidos;
- `applied_revision_ids`: revisões efetivamente aplicadas.

Cada frame é reconstruído a partir do histórico imutável; um frame posterior não modifica os anteriores. Os eventos ativos são ordenados por timestamp de evento para consumo em janelas event-time. Timestamps iguais exigem sequência estritamente crescente; se não for possível provar a ordem, a operação falha.

## Limites

- A função usa o contrato canônico QMSI `TradeRevision`; não interpreta mensagens brutas da B3.
- Não constrói `SessionScopedTickEvent`, não atribui calendário/sessão e não gera snapshots P/F/V/L/R.
- Não prova completude do feed nem autenticidade de `receive_timestamp`.
- Não está habilitada para produção até que um adaptador mapeie as revisões conforme documentação oficial da fonte.
- A ordenação por event-time serve para cálculos de janelas; não substitui replay operacional por receive-time.

## Testes sintéticos

Testa correção tardia, cancelamento, imutabilidade entre decisões, ordenação event-time, decisões não monotônicas e timestamps iguais sem sequência verificável. A CI deve ser verificada antes de declarar aprovação.
