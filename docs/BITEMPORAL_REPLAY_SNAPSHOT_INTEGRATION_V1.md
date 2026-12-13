# QMSI — Integração Bitemporal Replay → Snapshot V1

**Estado:** implementação integrada; validação por fixtures sintéticas. Não representa validação com feed real WIN.

## Objetivo

Para cada decisão operacional, resolver:
- o calendário da sessão vigente no instante da decisão;
- o calendário válido para a data de cada evento recebido;
- a informação de calendário que já era conhecida na data da decisão.

O pipeline mantém a ordem de recepção e não permite que uma correção retroativa reescreva frames anteriores.

## API

Módulo: src/qmsi/validation/point_in_time_pipeline.py

- PointInTimeReplayCalendarFrame
- scope_point_in_time_replay(frames, registry, calendars_by_schedule_id, instrument)
- build_snapshots_from_point_in_time_replay(frames, parameters, completeness_attestations)

O resolvedor subjacente também expõe resolve_calendar_for_timestamp(registry, calendars_by_schedule_id, instrument, valid_timestamp, knowledge_as_of_timestamp). A validade do calendário é consultada pela data local do evento; a dimensão de conhecimento é consultada pela data local da decisão.

## Semântica bitemporal

1. Replay usa exclusivamente RECEIVE_TIME.
2. O calendário da decisão é resolvido pela data local da bolsa.
3. Cada evento é resolvido pela sua própria data de ocorrência, usando o conhecimento disponível na decisão que o está processando.
4. Como publicação e registro têm precisão diária, o corte de conhecimento é o dia local anterior à decisão. Uma publicação do próprio dia não é presumida disponível intradiariamente.
5. Novas chegadas são resolvidas incrementalmente.
6. Quando o corte de conhecimento avança, o adaptador emite uma reclassificação completa do ledger visível. O consumidor substitui as classificações antigas, sem alterar frames já emitidos.
7. Dentro do mesmo corte de conhecimento, eventos antigos não são reprocessados. Isso evita copiar e resolver todo o histórico a cada decisão.
8. O ledger bruto permanece em ordem de recepção. A indexação de sessão usa (session_id, calendar_version); os calculadores recebem apenas os eventos da sessão ativa.
9. Eventos de sessões anteriores são resolvidos pela sua própria validade temporal e não são misturados ao snapshot da sessão corrente.
10. Correções retroativas podem alterar a classificação de eventos antigos em decisões posteriores somente quando a correção já é conhecida no corte conservador daquela decisão.

## Proveniência no snapshot

ChannelSnapshot.calendar_provenance guarda:
- instrumento e bolsa;
- schedule_id, título e referência da fonte;
- datas de publicação, registro e validade;
- calendar_version e proveniência do artefato de calendário;
- timezone IANA;
- data válida da sessão, knowledge_cutoff e decision_timestamp.

A construção do ChannelSnapshot valida consistência do calendário, do timestamp da decisão, da validade e do corte de conhecimento. A versão do artefato de calendário não é confundida com o identificador da publicação.

## Reclassificação e eficiência

O pipeline não materializa uma cópia integral do ledger em cada frame. Ele mantém:
- ledger bruto incremental;
- ledger de eventos classificados;
- ledger de resoluções bitemporais;
- índice por sessão e versão do calendário;
- contador de quarentena atualizado incrementalmente e recalculado quando ocorre reclassificação.

A reclassificação integral ocorre somente quando muda o knowledge_cutoff diário. A seleção da sessão ativa usa o índice, mas os cálculos L e as janelas dos canais continuam sujeitos ao volume de eventos da sessão.

## Limites

- O calendário precisa conter sessões ou declarações de não negociação para as datas que serão resolvidas.
- O contrato atual recebe um artefato TradingCalendar por schedule_id e o trata como imutável. Revisões independentes do artefato (por exemplo, correção de segmentação sem nova publicação/schedule_id) ainda exigem um Calendar Artifact Registry bitemporal; não se deve substituir silenciosamente o conteúdo de um calendar_version já utilizado.
- O ScheduleRegistry não cria automaticamente os segmentos intradiários; os TradingCalendar devem ser fornecidos e atribuídos a fontes.
- A regra de corte diário é conservadora, não representa o horário real de publicação.
- O pipeline não prova a integridade nem a completude do feed.
- Corrections/cancels continuam bloqueados até existir reconciliação semântica da fonte.
- A referência de completude para L continua sendo uma atestação externa; o módulo não verifica o conteúdo do artefato.
- A seleção de contrato WIN e rolagem ainda depende da camada de identidade/proveniência da fonte.
- Testes sintéticos não demonstram validade de calendários oficiais nem vantagem estatística.

## Testes

tests/test_point_in_time_pipeline.py verifica:
- resolução por decisão;
- correção retroativa conhecida apenas em decisões posteriores;
- validade do evento separada do conhecimento da decisão;
- reclassificação de ledger ao avançar o corte;
- proveniência persistida no snapshot;
- rejeição de contagem inconsistente e ausência de calendário.

GitHub Actions, execução 305 (run ID 49134423658), commit 0165ce1f1b0df18f683a143911ee9aea183e098c: **309 testes aprovados em 1,00 s**. A execução validou o código e os testes; commits posteriores nesta etapa alteraram apenas documentação.

## Próximo gate

1. Auditar os artefatos de calendário disponíveis para confirmar cobertura histórica, sessões, feriados e segmentos.
2. Integrar resolução do calendário com identidade de contrato e rolagem do WIN.
3. Revalidar os limites de integridade e reconciliação do feed.
4. Só então considerar um feed WIN real autorizado e os cálculos empíricos dos canais.
