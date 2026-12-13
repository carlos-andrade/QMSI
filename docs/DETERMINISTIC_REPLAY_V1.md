# QMSI — REPLAY DETERMINÍSTICO POINT-IN-TIME V1

**Estado:** implementação inicial, independente de fornecedor.  
**Instrumento-alvo:** WIN, futuro de Mini-Índice B3.  
**Módulo:** `src/qmsi/validation/replay.py`.  
**Dados usados nos testes:** exclusivamente sintéticos.

## 1. Objetivo

Reconstruir, para cada instante de decisão, quais negócios já poderiam estar visíveis segundo uma base temporal explicitamente escolhida. O replay deve preservar chegadas tardias e impedir que a ordenação por horário de execução apague o que o sistema efetivamente recebeu.

O módulo é infraestrutura temporal. Não calcula features, estados de mercado, amplitudes, probabilidades ou sinais.

## 2. Duas bases temporais

### EVENT_TIME

O evento torna-se visível quando `event_timestamp <= decision_timestamp`.

Interpretação: replay orientado ao instante atribuído à execução pela fonte. Não prova que o sistema operacional já havia recebido o negócio naquele instante. Mesmo quando receive_timestamp está presente no payload histórico, consumidores de EVENT_TIME não podem usar esse campo como informação disponível na decisão; o payload original permanece intacto para auditoria. `represents_operational_availability` retorna False neste modo.

Regras:
- eventos de entrada devem estar ordenados por event_timestamp;
- timestamps iguais exigem sequence_number presente e estritamente crescente;
- nenhum evento é ordenado silenciosamente pelo módulo.

### RECEIVE_TIME

O evento torna-se visível quando `receive_timestamp <= decision_timestamp`.

Interpretação: replay orientado à disponibilidade observada pelo processo de captura. É a base preferível para avaliar o que o sistema poderia saber em tempo real, desde que os relógios, a captura e os timestamps sejam confiáveis.

Regras:
- todos os eventos devem possuir receive_timestamp;
- a entrada deve estar ordenada por receive_timestamp;
- timestamps de recepção iguais preservam a ordem original de captura;
- event_timestamp pode regredir em relação a eventos já recebidos. Isso é uma chegada tardia, não uma razão para reordenar o histórico observado.

O módulo não presume sincronização perfeita entre relógio da bolsa e relógio de captura. Não compara os dois timestamps para rejeitar diferenças de relógio.

## 3. Semântica das decisões

- Decisões devem ser timestamps timezone-aware normalizados para UTC.
- A sequência de decisões deve ser não decrescente.
- A fronteira é inclusiva: um evento com disponibilidade exatamente igual à decisão já está visível.
- Cada frame contém apenas `newly_available_events`, isto é, os eventos que entraram desde a decisão anterior.
- `available_event_count` é o total cumulativo de eventos visíveis até aquela decisão.
- O consumidor reconstrói o estado acumulando os eventos incrementais. O módulo não duplica o prefixo histórico dentro de cada frame.

A representação incremental evita custo de memória quadrático em replay com muitos instantes de decisão. Para N eventos e M decisões, o volume de eventos emitidos nos frames é O(N), além do custo de percorrer as decisões O(M).

## 4. Chegadas tardias

No modo RECEIVE_TIME, uma chegada é marcada como tardia quando seu event_timestamp é anterior ao maior event_timestamp já observado no replay.

O frame informa:
- `late_arrival_count`: total cumulativo de chegadas tardias;
- `max_event_timestamp_seen`: maior event_timestamp recebido até a decisão;
- `max_receive_timestamp_seen`: maior receive_timestamp observado até a decisão.

Esse contador é diagnóstico de ordenação temporal. Não identifica sozinho perda de feed, atraso de rede, correção de bolsa ou erro de relógio. Não é uma medida de latência completa. `represents_operational_availability` é True apenas no modo RECEIVE_TIME.

## 5. Integridade e limites

A implementação inicial:
- exige um único source_id, symbol e contract por chamada;
- rejeita eventos CORRECTION e CANCEL até haver reconciliação específica da fonte;
- não deduplica trade_id, pois o escopo e as garantias de unicidade dependem da fonte;
- não interpreta gaps de sequence_number;
- não atribui session_id nem segmento de negociação;
- não valida completude do feed;
- não altera eventos ou timestamps;
- não ordena os eventos automaticamente.

A sequência de entrada precisa estar previamente ordenada pela base temporal escolhida. Em modo RECEIVE_TIME, essa ordem representa a ordem observada pelo capturador; empates preservam a ordem do array de entrada.

A chamada valida todo o stream antes de produzir frames. Portanto, um evento inválido mesmo posterior à última decisão solicitada bloqueia a execução completa. Essa escolha favorece validação integral e reprodutibilidade do lote; não é ainda um processador streaming incremental de produção.

## 6. API

```python
from qmsi.validation.replay import ReplayClock, replay_at_decisions

frames = replay_at_decisions(
    events,
    decision_timestamps,
    clock=ReplayClock.RECEIVE_TIME,
)

for frame in frames:
    # Acrescente somente os eventos recém-disponíveis ao estado do consumidor.
    update_state(frame.newly_available_events)
    # available_count é o total cumulativo visível até a decisão.
```

A API exportada pelo pacote `qmsi.validation` inclui `ReplayClock`, `ReplayFrame` e `replay_at_decisions`.

## 7. Testes

A suíte sintética cobre:
- fronteira inclusiva e exclusão de eventos futuros;
- event-time e receive-time;
- chegada tardia sem reordenação retrospectiva;
- timestamp de recepção ausente;
- entrada fora de ordem;
- empate de event-time com sequência;
- empate de receive-time com ordem de captura;
- identidade mista;
- correções/cancelamentos bloqueados;
- decisões fora de ordem ou fora de UTC;
- stream vazio;
- contagem cumulativa e eventos incrementais.

A CI GitHub Actions run 246 (`49130451816`), associada ao commit de testes `3bc8afe`, concluiu com sucesso: **278 testes aprovados em 1,04 s**. A execução cobre toda a suíte do repositório, com fixtures sintéticas.

Esses testes verificam regras do software. Não demonstram sincronização de relógios, qualidade de captura, latência real, completude ou comportamento de um feed WIN.

## 8. Próximos gates

1. Definir o contrato de captura de receive_timestamp para uma fonte concreta.
2. Associar eventos a calendário e segmentos versionados sem reordenar a ordem de recepção.
3. Definir reconciliação de correções/cancelamentos por fonte.
4. Adicionar replay com fixture real autorizada.
5. Integrar frames ao cálculo de snapshots, com decision_timestamp explícito.
6. Comparar event-time e receive-time para quantificar a diferença entre histórico de mercado e informação operacional disponível.

**Conclusão:** o replay inicial fornece uma base causal e determinística para testes sintéticos. Não representa ainda um pipeline operacional WIN nem autoriza inferências estatísticas de mercado.
