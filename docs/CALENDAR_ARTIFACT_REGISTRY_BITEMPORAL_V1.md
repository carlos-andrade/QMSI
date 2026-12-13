# Calendar Artifact Registry Bitemporal V1

**Status:** registry independente implementado; integração ao resolvedor principal e carga de calendários oficiais permanecem pendentes.  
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

## 5. Limitações e integração

A V1 entrega o registro bitemporal e serialização, mas ainda não substitui automaticamente o mapa calendars_by_schedule_id usado pelo resolvedor existente. A próxima alteração deve integrar a seleção do artefato por valid_date e knowledge_cutoff ao caminho point-in-time, persistindo artifact_id e content_sha256 na proveniência do snapshot.

O registry não valida a autenticidade da publicação B3, não preenche calendário ausente, não audita horário oficial e não prova que segmentos foram classificados corretamente.

## 6. Testes

Fixtures sintéticas verificam hash, detecção de adulteração, resolução temporal, correções retroativas, sobreposição, lacunas, identidade do schedule, cobertura temporal e round-trip JSON. Não representam calendário oficial B3.
