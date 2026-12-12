# QMSI — Schedule Registry V2: modelo bitemporal

**Instrumento inicial:** FUT WIN  
**Bolsa:** B3  
**Timezone civil:** `America/Sao_Paulo`  
**Estado:** implementação bitemporal concluída; evidência histórica anterior a 03/11/2025 ainda não cadastrada.

## 1. Objetivo

O registro precisa responder duas perguntas diferentes:

1. Qual publicação rege o mercado na data de negociação solicitada?
2. Qual publicação o QMSI conhecia em uma determinada data de corte?

A primeira pergunta usa **valid time**. A segunda usa **transaction time** (tempo de conhecimento/registro). Misturar as duas datas distorce reconstruções históricas quando uma publicação posterior declara vigência retroativa.

## 2. Modelo temporal

### Valid time

- `effective_from`: primeiro dia de vigência, inclusivo.
- `effective_until`: último dia de vigência, inclusivo; `null` representa vigência sem término cadastrado.

### Transaction time

- `published_on`: data de publicação oficial da fonte.
- `recorded_from`: primeira data em que o registro considera a publicação conhecida; não pode anteceder `published_on`.
- `recorded_until`: primeiro dia em que o registro deixa de ser a versão conhecida para aquele intervalo; é exclusivo. `null` significa que o registro continua disponível na linha temporal de conhecimento.

Quando `recorded_from` é omitido em payload legado, o modelo usa `published_on` como compatibilidade. Para captura futura, o pipeline deverá preencher explicitamente `recorded_from` com a data efetiva de registro, sem reescrever a data de publicação.

## 3. Relação de substituição documental

`supersedes_schedule_ids` registra relações explícitas de substituição entre publicações:
- o identificador substituído precisa existir no mesmo registro;
- instrumento deve ser o mesmo;
- o registro substituto precisa ser conhecido depois do registro substituído;
- autorreferência e ciclos são proibidos.

A relação documental não apaga automaticamente a validade histórica do documento anterior. Uma nova circular pode substituir uma grade apenas a partir de uma data futura; a versão anterior continua aplicável ao seu intervalo de validade anterior. Por isso, não encerrar `recorded_until` apenas porque uma fonte foi substituída para um período futuro.

## 4. Resolução point-in-time

`ScheduleRegistry.resolve(instrument, trading_date, known_as_of=None)`:

- seleciona pelo instrumento exato e pela data de negociação dentro do intervalo válido;
- se `known_as_of` for fornecido, exige que a publicação já estivesse registrada nessa data;
- usa `[recorded_from, recorded_until)` para o tempo de conhecimento;
- se `known_as_of` for omitido, usa o conhecimento mais recente disponível;
- retorna exatamente uma versão ou lança `ScheduleUnavailableError`;
- não preenche lacunas e não infere grades.

A invariável de unicidade é bidimensional: para o mesmo instrumento, duas versões não podem sobrepor-se simultaneamente no valid time e no transaction time. Sobreposição de validade é permitida quando os intervalos de conhecimento são sequenciais, como ocorre numa correção retroativa.

## 5. Configuração FUT WIN atual

`config/calendars/b3_win_schedule_versions_2025_2026.json` foi atualizado para schema 2.0:
- 043/2025-VNC;
- 005/2026-PRE;
- 050/2026-VNC.

As sete versões agora incluem as circulares 014/2025-PRE, 040/2025-PRE, 017/2025-VNC, 040/2025-VNC, 043/2025-VNC, 005/2026-PRE e 050/2026-VNC, com publicação, registro, vigência e relação de substituição. As datas de conhecimento cadastradas usam a data de publicação como ponto inicial porque não existe histórico separado de ingestão do QMSI para esses documentos. Isso é uma convenção explícita de bootstrap, não uma afirmação de que o sistema os ingeriu naquele mesmo dia. As três primeiras publicações têm vigência retroativa declarada desde 10/03/2025 e intervalos de conhecimento sucessivos.

O registro permite reconstruir quando cada circular passou a ser publicamente conhecida e qual vigência foi publicada. A grade válida desde 10/03/2025 tem encerramento do contrato vincendo às 17:00 e janela de ajuste 17:00–17:15; a grade a partir de 03/11/2025 altera esses fatos para 18:00 e 18:00–18:15, respectivamente. A data final 02/11/2025 da grade anterior é derivada da vigência da nova grade a partir de 03/11/2025.

## 6. Testes

`tests/test_schedule_registry.py` verifica:
- vigência inclusiva e resolução por data de conhecimento;
- publicação retroativa sem distorcer `effective_from`;
- registro anterior à publicação rejeitado;
- sobreposição simultânea nas duas dimensões rejeitada;
- sobreposição de valid time permitida com transaction time sequencial;
- referências de substituição inexistentes rejeitadas;
- ciclos de substituição rejeitados;
- round-trip JSON;
- resolução point-in-time das três grades FUT WIN cadastradas.

Os testes demonstram o comportamento do contrato e do artefato local. Não validam a exatidão das circulares nem a completude histórica do calendário B3.

## 7. Limitações e próximos passos

- Não existe ainda carregador de calendário diário integrado a `TradingCalendar`.
- Não há classificação executável do término do call eletrônico.
- Não se inferem segmentos de leilão ou pausa a partir de fatos incompletos.
- A reconstrução anterior a 03/11/2025 permanece bloqueada até concluir a revisão documental bitemporal das circulares históricas.
- `recorded_from` deverá ser alimentado pelo evento de ingestão quando houver pipeline de aquisição; não usar data de commit Git como substituta automática.
- Correções de uma fonte, erratas e alterações de vigência devem gerar novos registros imutáveis e relações de supersessão auditáveis.

## 8. Referências

As publicações oficiais e a cronologia documental estão em `docs/B3_CALENDAR_EVIDENCE_QMSI_2026-12-12.md`.
