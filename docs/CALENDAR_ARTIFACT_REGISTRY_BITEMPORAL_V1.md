# Calendar Artifact Registry Bitemporal V1

**Status:** implementado, integrado ao resolvedor point-in-time e ao pipeline Replay → Snapshot; carga e auditoria de artefatos oficiais B3 permanecem pendentes.  
**Objetivo:** impedir que o conteúdo de um TradingCalendar seja alterado silenciosamente depois de usado em replay/snapshot.

## 1. Distinção de registros

O ScheduleRegistry guarda fatos de grade e publicações de horários por instrumento. O CalendarArtifactRegistry guarda o conteúdo serializado do TradingCalendar: sessões, segmentos, exceções de não negociação e proveniência.

Os registros são relacionados por schedule_id, mas não são o mesmo objeto. Uma nova versão do artefato pode corrigir segmentação sem alterar a identidade da publicação de grade; essa revisão precisa ter identidade e cronologia próprias.

## 2. Modelo temporal

Cada CalendarArtifactVersion registra:

- artifact_id: identidade única da revisão do artefato;
- schedule_id: publicação/grade associada;
- calendar_version: versão lógica do TradingCalendar;
- effective_from / effective_until: validade inclusiva por data de negociação;
- published_on: data da publicação da fonte;
- recorded_from / recorded_until: intervalo de conhecimento do registro, [from, until);
- source_reference: referência documental;
- calendar: payload imutável;
- content_sha256: hash SHA-256 calculado do JSON canônico serializado.

A resolução exige schedule_id, valid_date e known_as_of. Deve retornar exatamente um artefato. Zero ou múltiplos resultados geram CalendarArtifactUnavailableError; não há fallback nem preenchimento de lacunas.

## 3. Imutabilidade e hash

O hash é calculado a partir de TradingCalendar.to_json(), cuja serialização possui ordenação estável de chaves. Se um hash fornecido não corresponder ao payload, a construção falha.

Uma alteração de sessões, segmentos, exceções ou proveniência muda o hash e exige novo artifact_id/calendar_version e novo intervalo de conhecimento. Não editar nem substituir o artefato usado em decisões históricas.

O hash prova identidade dos bytes da representação canônica, não autenticidade da fonte, correção dos horários ou completude do calendário.

## 4. Invariantes

- artifact_id único no registry;
- calendar_version deve corresponder ao objeto embutido;
- timezone e estrutura são validados pelo TradingCalendar;
- datas cobertas pelo calendário devem estar dentro da validade declarada;
- sessões devem referenciar o schedule_id do artefato;
- declarações de não negociação devem apontar para a source_reference do artefato;
- não pode haver sobreposição simultânea de valid time e transaction time para o mesmo schedule_id;
- revisões podem sobrepor-se em valid time se seus intervalos de conhecimento forem sequenciais.

## 5. Integração implementada

O registry está integrado ao caminho point-in-time:

- `calendar_resolution.py` aceita CalendarArtifactRegistry e resolve o artefato por schedule_id, valid_date e knowledge_cutoff;
- `ResolvedTradingCalendar` mantém a versão de artefato resolvida e valida a correspondência entre artefato e TradingCalendar;
- `point_in_time_pipeline.py` aceita o registry e persiste `calendar_artifact_id`, `calendar_artifact_sha256`, `calendar_artifact_published_on` e `calendar_artifact_recorded_from/until` na proveniência do snapshot;
- teste de integração verifica resolução do artefato e persistência de ID/hash no snapshot.

CI confirmada para o conjunto de código integrado: execução 330, run ID 49146401777, **329 testes aprovados em 0,87 s**. Execução posterior 335, run ID 49146539221, após exports, confirmou **335 testes aprovados em 0,91 s**.

## 6. Limitações

O registry não valida a autenticidade da publicação B3, não preenche calendário ausente, não audita horário oficial e não prova que segmentos foram classificados corretamente. Os testes usam fixtures sintéticas e não demonstram cobertura nem exatidão do calendário real.

A carga oficial ainda exige documentos B3 preservados, hash do arquivo original, data de publicação, data de registro no QMSI, validade e evidência para cada sessão/segmento. Não gerar sessões diárias por extrapolação de uma grade parcial.

## 7. Próximos gates

1. Auditar cobertura histórica das publicações de grade FUT WIN.
2. Obter e versionar calendários oficiais de feriados e sessões especiais.
3. Esclarecer as fases do call eletrônico antes de classificá-las como AUCTION/OTHER.
4. Construir artefatos diários apenas para intervalos integralmente documentados.
5. Validar o calendário com amostras reais de eventos quando uma fonte autorizada estiver disponível.

