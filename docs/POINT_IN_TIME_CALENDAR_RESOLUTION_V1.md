# QMSI — Point-in-Time Calendar Resolution V1

**Estado:** resolvedor bitemporal implementado; integração por decisão com replay e orquestrador ainda é o próximo gate. Testes exclusivamente sintéticos.

## Problema

O ScheduleRegistry mantém intervalos de validade de mercado e conhecimento do registro. O TradingCalendar contém sessões e segmentos explícitos. A seleção de um calendário estático por conveniência pode introduzir look-ahead quando uma publicação posterior corrige retroativamente uma grade anterior.

## API

Módulo: src/qmsi/validation/calendar_resolution.py

- resolve_calendar_for_decision(registry, calendars_by_schedule_id, instrument, decision_timestamp)
- ResolvedTradingCalendar
- CalendarResolutionError

O resolvedor:
1. exige timestamp de decisão com timezone;
2. deriva a data de negociação no fuso IANA declarado pelo ScheduleRegistry;
3. resolve a versão válida para essa data e conhecida no corte de conhecimento;
4. seleciona o TradingCalendar associado ao schedule_id, sem confundir a identidade da grade de origem com a versão do artefato de calendário;
5. exige concordância de timezone, versão, bolsa, data de sessão e proveniência da publicação;
6. exige exatamente uma sessão ou declaração de não negociação para a data local.

## Regra conservadora de conhecimento

A publicação e o registro atuais têm precisão de **data**, não de hora. Não sabemos se uma circular publicada em determinada data estava disponível antes de uma decisão ocorrida mais tarde no mesmo dia. Portanto, o resolvedor usa:

knowledge_cutoff = exchange_local_trading_date - 1 day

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

Fixtures sintéticas; não são evidência de funcionamento com feed real WIN. GitHub Actions, execução 276 (run ID 49133039800), commit 344cb097c193f54d6611421c59a988282a2f5e6c: **298 testes aprovados em 1,13 s**.

## Próximo gate

Integrar o resolvedor por frame ao pipeline completo. O desenho atual de scope_operational_replay e build_snapshots_from_replay recebe um único TradingCalendar para toda a sequência. Para múltiplas sessões ou versões, a próxima alteração deve carregar a resolução point-in-time em cada decisão e preservar a versão do calendário no snapshot, sem reclassificar eventos históricos com uma versão futura.
