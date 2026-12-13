# QMSI — Point-in-Time Calendar Resolution V1

**Estado:** resolvedor bitemporal e integração com replay/snapshot implementados; validação exclusivamente sintética.

## Problema

O ScheduleRegistry mantém intervalos de validade de mercado e conhecimento do registro. O TradingCalendar contém sessões e segmentos explícitos. A seleção de um calendário estático por conveniência pode introduzir look-ahead quando uma publicação posterior corrige retroativamente uma grade anterior.

## API

Módulo: src/qmsi/validation/calendar_resolution.py

- resolve_calendar_for_decision(registry, calendars_by_schedule_id, instrument, decision_timestamp)
- resolve_calendar_for_timestamp(registry, calendars_by_schedule_id, instrument, valid_timestamp, knowledge_as_of_timestamp)
- ResolvedTradingCalendar
- CalendarResolutionError

O resolvedor:
1. exige timestamp de decisão com timezone;
2. deriva a data válida pelo timestamp do evento ou da decisão, no fuso IANA do ScheduleRegistry;
3. deriva o corte de conhecimento pelo timestamp da decisão, independentemente da data válida do evento;
4. resolve a versão válida para a data do evento e conhecida no corte de conhecimento;
5. seleciona o TradingCalendar associado ao schedule_id, sem confundir a identidade da grade de origem com a versão do artefato de calendário;
6. exige concordância de timezone, validade e proveniência da publicação;
7. exige exatamente uma sessão ou declaração de não negociação para a data válida.

## Regra conservadora de conhecimento

A publicação e o registro atuais têm precisão de **data**, não de hora. Não sabemos se uma circular publicada em determinada data estava disponível antes de uma decisão ocorrida mais tarde no mesmo dia. Portanto, o resolvedor usa:

knowledge_cutoff = exchange_local_decision_date - 1 day

Uma versão registrada no próprio dia da decisão só pode ser usada a partir do próximo dia local. Isso sacrifica disponibilidade, mas evita presumir um horário de publicação inexistente nos dados. Não é uma afirmação de que a publicação só se tornou conhecida no dia seguinte; é um limite conservador para reconstrução point-in-time.

## Limite importante: não gera segmentos

O ScheduleRegistry armazena fatos publicados, alguns dos quais são horários documentados ou derivados. Ele não contém necessariamente todos os limites de leilões, pausas, chamadas e segmentos. O resolvedor **não infere** essas fronteiras. Exige um TradingCalendar explícito, com a sessão associada ao mesmo schedule_id, e valida a referência da sessão contra a fonte do ScheduleVersion. O identificador calendar_version continua sendo a versão própria do artefato de calendário e não precisa ser igual ao schedule_id.

## Testes

tests/test_calendar_resolution.py verifica:
- seleção pela data local da bolsa;
- bloqueio de publicação no próprio dia;
- correção retroativa sem reescrever decisão anterior;
- incompatibilidade de versão e proveniência;
- timestamp ingênuo;
- conversão UTC para data local.

Fixtures sintéticas; não são evidência de funcionamento com feed real WIN. A resolução isolada passou na execução 276 (298 testes); a integração bitemporal completa passou na execução 305 (run ID 49134423658), com **309 testes aprovados em 1,00 s**.

## Integração implementada

A integração por decisão está documentada em [Bitemporal Replay → Snapshot V1](BITEMPORAL_REPLAY_SNAPSHOT_INTEGRATION_V1.md). O adaptador resolve cada evento pela sua data válida e pela informação conhecida na decisão; reclassifica o ledger quando o corte de conhecimento diário avança; e o Snapshot Orchestrator recebe apenas eventos da sessão ativa. A proveniência do ScheduleVersion e do TradingCalendar é preservada em ChannelSnapshot.calendar_provenance.
