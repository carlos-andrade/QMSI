# QMSI — Integração Replay + Calendário V1

**Estado:** adaptador operacional implementado; validação exclusivamente sintética até existir feed WIN autorizado.

## 1. Objetivo

Conectar os frames incrementais do replay point-in-time à classificação de sessão e segmento do calendário versionado, sem alterar a ordem de chegada dos eventos.

## 2. Contrato implementado

Módulo: `src/qmsi/validation/replay_calendar.py`

API: `scope_operational_replay(frames, calendar)`

- Aceita somente `ReplayClock.RECEIVE_TIME`. EVENT_TIME não comprova disponibilidade operacional e não é aceito por esta camada.
- Preserva cada evento e a ordem incremental de chegada.
- Classifica sessão e segmento usando exclusivamente `event_timestamp`.
- Exige `receive_timestamp <= decision_timestamp`.
- Exige `event_timestamp <= decision_timestamp`; timestamps de evento no futuro são rejeitados.
- Eventos fora da sessão são preservados com escopo nulo e status OUTSIDE_SESSION para quarentena explícita.
- Frames sem novos eventos são preservados.
- Chegadas tardias continuam na posição em que foram recebidas; não reordenam frames anteriores.

## 3. Semântica temporal

Para um evento recebido na decisão (d), são exigidas as duas condições:

[
t_{receive} leq d
qquadlandqquad
t_{event} leq d
]

A primeira condição prova apenas que o registro estava disponível segundo o timestamp de recepção fornecido. Não prova que o feed estava completo nem que o relógio de captura estava sincronizado. A segunda impede que um evento futuro-datado contamine a decisão.

A atribuição de sessão usa (t_{event}), nunca (t_{receive}). Um evento atrasado pode pertencer a um segmento anterior, mas só passa a integrar o estado observado a partir da decisão em que foi recebido. Não se reescreve o passado.

## 4. Limites

Esta camada não:
- reconcilia CORRECTION/CANCEL;
- deduplica trade_id ou interpreta lacunas de sequence_number;
- comprova completude do feed;
- constrói as janelas P/F/V/R;
- calcula L desde a abertura;
- cria ChannelSnapshot/SynchronizedSnapshot;
- converte scores em probabilidades.

A sequência de eventos já foi validada pelo replay. O calendário deve ser uma versão explicitamente escolhida e documentada para o período; a camada não resolve por si só o ScheduleRegistry bitemporal.

## 5. Testes

`tests/test_replay_calendar.py` cobre:
- chegada tardia sem reordenação;
- classificação pelo event time;
- evento fora da sessão preservado para quarentena;
- rejeição de replay EVENT_TIME;
- rejeição de evento com timestamp futuro;
- preservação de frames vazios.

Os testes são fixtures sintéticas. Não constituem validação com dados reais da B3.

## 6. Próximo gate

Implementar um orquestrador por decisão que:
1. acumule incrementalmente os eventos RECEIVED;
2. segregue sessão e segmento sem reordenar a captura;
3. mantenha P/F/V/R limitados ao segmento contínuo corrente;
4. mantenha L cumulativo desde a abertura, incluindo os segmentos permitidos e exigindo evidência de completude;
5. gere as cinco observações com a mesma decisão e proveniência;
6. bloqueie snapshots quando a sessão, calendário ou evidência exigida não estiver disponível.
