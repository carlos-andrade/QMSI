# Ponte de snapshots a partir de visões reconciliadas — V1

## Objetivo

Construir snapshots P/F/V/L/R a partir de `ReconciledSessionFrame`, que representa a visão completa dos negócios efetivos conhecidos em uma decisão temporal.

## Contrato

A função `build_snapshots_from_reconciled_session_views`:

1. recebe visões completas já reconciliadas e atribuídas a sessão/calendário;
2. exige decisões em ordem não decrescente;
3. valida novamente a atribuição de sessão contra a versão de calendário fornecida;
4. rejeita eventos recebidos depois da decisão e timestamps de negócio futuros;
5. processa cada visão isoladamente, sem transportar eventos de uma decisão para outra;
6. delega os cálculos de canais e a construção do snapshot ao orquestrador existente;
7. preserva `inactive_trade_ids` e `applied_revision_ids` no resultado.

## Semântica temporal

Esta ponte não interpreta a lista completa de negócios efetivos como uma lista incremental de novas chegadas. Para reutilizar os calculadores existentes, cada visão é encapsulada em um frame operacional isolado, processado em uma chamada independente. Não há ledger de chegada compartilhado entre decisões.

O `late_arrival_count` é retornado como `None`: a visão efetiva está ordenada por event-time e não contém necessariamente a sequência original de recepção. Calcular esse indicador exigiria preservar e reconciliar explicitamente o histórico de recepção, não inferi-lo da visão final.

## Limites

- A ponte não mapeia payloads B3 para `TradeRevision`; isso depende do adaptador de origem validado.
- A ponte não prova a veracidade de uma atestação de completude de sessão. O chamador continua responsável por fornecer evidência rastreável para L.
- O uso de um calendário único por chamada é obrigatório; a atribuição é revalidada.
- Testes sintéticos não demonstram compatibilidade com dados WIN reais nem equivalência com o Profit.
- A ponte não estima amplitudes, probabilidades, estados ou vantagem financeira.

## Testes

A suíte específica cobre construção de snapshot a partir de visão completa, preservação da proveniência das revisões, ausência de métrica inventada de chegada tardia e rejeição de evento recebido depois da decisão. O resultado de CI deve ser registrado no roadmap somente após confirmação do workflow.
