# QMSI — Snapshot Orchestrator V1

**Estado:** implementação inicial integrada; testes sintéticos. Não representa validação de feed WIN real.

## Objetivo

Orquestrar os calculadores P/F/V/L/R a cada decisão operacional e produzir um `ChannelSnapshot` sincronizado, usando somente eventos já recebidos.

## API

- `SnapshotParameters`: tamanho da janela P/F/V, duração e mínimo de eventos R, versão das features.
- `SessionCompletenessAttestation`: declaração externa tipada para L.
- `build_snapshots_from_replay(frames, calendar, parameters, completeness_attestations=...)`.
- `SnapshotBuildResult`: snapshot ou motivo de indisponibilidade, quantidade de eventos em quarentena e chegadas tardias.

## Semântica

1. Só aceita replay `RECEIVE_TIME`.
2. Acumula eventos em ordem de recepção no ledger.
3. Para cada decisão, classifica o próprio instante no calendário. Fora de segmento CONTINUOUS, não emite snapshot.
4. Filtra a sessão e o segmento vigentes.
5. Constrói uma visão cronológica por `event_timestamp` somente sobre o conjunto já recebido até aquela decisão. O ledger original não é reordenado nem alterado.
6. P/F/V usam os últimos N negócios do segmento contínuo corrente.
7. R usa janela ((t-Delta,t]) e respeita aquecimento do segmento corrente.
8. L recebe o histórico da sessão, incluindo leilões explicitamente classificados; sua VWAP exclui leilões e exige evidência externa de completude desde a abertura.
9. Cada canal é adaptado e validado individualmente. Falha de um canal gera observação UNAVAILABLE com motivo explícito; não se converte ausência em zero.
10. O snapshot é construído somente quando pelo menos um canal está disponível e todos compartilham identidade e decision_timestamp.
11. Cada frame é revalidado: contagem cumulativa, disponibilidade receive-time, causalidade event-time e atribuição ao calendário fornecido. O ledger deve reconciliar exatamente com a contagem cumulativa do replay.
12. O adaptador recebe os eventos exatos de cada janela, não o histórico inteiro. Leilões são aceitos para o acumulado L e não entram na contagem de quarentena; BREAK, OTHER, OUTSIDE_SEGMENT e OUTSIDE_SESSION são contabilizados como quarentena.

## Evidência de completude para L

A classe `SessionCompletenessAttestation` exige fonte, símbolo, contrato, sessão, versão do calendário, abertura, timestamp até o qual a reconciliação foi verificada e referência do artefato. A referência deve ser fornecida pelo chamador.

O orquestrador verifica consistência desses metadados e cobertura temporal até a decisão. Ele não abre o artefato nem prova que a declaração é verdadeira. Sem atestado, L fica UNAVAILABLE. Isso não impede a emissão de snapshot parcial com os demais canais disponíveis.

## Chegadas tardias

O replay preserva a ordem de recepção. Para calcular janelas, o orquestrador ordena por event time apenas o conjunto visível naquele instante, exigência dos calculadores existentes. Um evento que chega tarde nunca aparece em decisões anteriores. O conjunto de uma decisão posterior pode incluir esse evento e recalcular as features daquela decisão, sem reescrever snapshots anteriores.

Empates de event time exigem sequence_number estritamente crescente. Nenhum número é fabricado.

## Limites

- Não reconcilia CORRECTION/CANCEL nem deduplica identificadores além dos gates existentes.
- Não prova completude do feed nem sincronização dos relógios.
- Não resolve a seleção bitemporal do calendário; o chamador deve fornecer a versão correta.
- Não calcula amplitudes, coerência, entropia ou probabilidades.
- Não demonstra vantagem estatística.
- Não foi testado com negócios reais WIN.

## Testes

Fixtures sintéticas verificam sincronização dos cinco canais, ausência de evidência para L, aquecimento incompleto de R, decisão durante leilão, chegada tardia, incompatibilidade de identidade do atestado e contabilização de leilões. CI GitHub Actions: execução 264, **291 testes aprovados** (0,79 s), commit `9383549b60a955c72ae0691c9f68bd58b5cd7e41`. Resultado exclusivamente de testes sintéticos.
