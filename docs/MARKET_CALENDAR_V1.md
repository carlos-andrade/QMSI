# QMSI — Contrato de calendário de negociação V1

**Estado:** contrato e integração inicial com o escopo de eventos e janelas contínuas implementados; calendário B3 oficial ainda não integrado.  
**Mercado-alvo:** derivativos B3, inicialmente WIN.  
**Timezone de referência:** `America/Sao_Paulo`.  
**Dados de calendário usados nos testes:** exclusivamente sintéticos.

## 1. Objetivo

Representar um calendário de negociação versionado sem codificar horários fixos no motor. O contrato distingue a sessão de negociação e seus segmentos intradiários, evitando classificar leilões, pausas e períodos não contínuos como negociação contínua.

O módulo não contém horários oficiais da B3 e não os infere.

## 2. Modelo

### TradingCalendar

Metadados obrigatórios:
- `market`: mercado ao qual o calendário se aplica;
- `timezone_name`: identificador IANA validado com `zoneinfo`;
- `calendar_version`: versão imutável do conjunto;
- `source`: entidade/documento que fornece os dados;
- `source_reference`: referência verificável à publicação/arquivo;
- `sessions`: sequência cronológica de sessões.

### CalendarSession

- `session_id`: identificador único;
- `session_date`: data de negociação declarada pela fonte;
- `open_timestamp` e `close_timestamp`: limites globais da sessão;
- `segments`: intervalos classificados dentro da sessão.

### NonTradingDay

- `session_date`: data local de negociação/mercado sem sessão;
- `reason`: motivo documentado;
- `source_reference`: referência da publicação que sustenta a exceção.

Datas sem sessão são armazenadas explicitamente, em vez de criar sessões artificiais com duração zero. `TradingCalendar.classify()` continua retornando `OUTSIDE_SESSION`, mas informa `non_trading_reason` quando a data local possui exceção documentada. Datas sem sessão cadastrada e fora de todas as sessões continuam sem motivo inferido.

### TradingSegment

Tipos suportados:
- `CONTINUOUS`: negociação contínua;
- `AUCTION`: leilão;
- `BREAK`: pausa explícita;
- `OTHER`: período identificado pela fonte, mas sem classificação operacional mais específica.

Os intervalos seguem a convenção semiaberta `[início, fim)`. Um timestamp exatamente no fim de um segmento não pertence a esse segmento.

## 3. Classificação de eventos

`TradingCalendar.classify(timestamp)` retorna:
- `CONTINUOUS`, `AUCTION`, `BREAK` ou `OTHER` quando o timestamp pertence a um segmento;
- `OUTSIDE_SEGMENT` quando está dentro dos limites globais da sessão, mas não pertence a segmento declarado;
- `OUTSIDE_SESSION` quando não pertence a nenhuma sessão.

Somente `CONTINUOUS` é marcado como elegível para features de preço que dependam de negociação contínua. O módulo não altera eventos brutos.

## 4. Validações bloqueantes

- timestamps devem ser timezone-aware e são normalizados para UTC;
- `timezone_name` deve ser um identificador IANA válido e representa o fuso civil da bolsa para interpretar/consultar horários locais; ele não substitui nem altera o instante absoluto;
- conversões entre UTC e o fuso da bolsa devem usar `zoneinfo`/IANA, nunca offset fixo; timestamps sem offset continuam inválidos;
- a data de negociação (`session_date`) é campo explícito da fonte e não deve ser inferida apenas da data UTC;
- abertura deve anteceder fechamento;
- segmentos devem estar dentro dos limites da sessão;
- segmentos devem estar ordenados, sem sobreposição e com IDs únicos por sessão;
- toda sessão deve conter pelo menos um segmento contínuo;
- sessões devem estar ordenadas, sem sobreposição e com IDs únicos no calendário;
- payload JSON deve passar novamente pelas mesmas validações ao ser carregado.

Gaps entre segmentos são permitidos, mas classificados como `OUTSIDE_SEGMENT`, nunca presumidos como negociação contínua.

## 5. Fonte, proveniência e versionamento

O calendário é um dado de referência, não uma constante do programa. Cada versão deve ser preservada com:
- fonte e referência documental;
- versão identificável;
- timezone;
- sessões e segmentos;
- hash do artefato publicado no processo de ingestão futuro.

Alterações históricas devem gerar nova versão, não sobrescrever silenciosamente o calendário anterior. Uma execução reproduzível deve registrar a versão exata utilizada.

## 6. Leilões, pausas e horários especiais

O contrato consegue representar leilões e pausas, mas a política operacional de cada segmento ainda exige decisão:
- leilões podem ser excluídos de features contínuas ou analisados em canal separado;
- pausas não geram eventos negociados e não podem ser preenchidas artificialmente;
- sessões especiais devem ser descritas por segmentos e limites efetivos publicados;
- barras que cruzem fronteiras entre segmentos não devem ser aceitas como barras contínuas sem regra explícita.

A função `scope_tick_events_with_calendar`, em `src/qmsi/session.py`, associa cada `TickEvent` à sessão e ao segmento, preservando a ordem e o evento bruto. A classificação fica em metadados derivados (`segment_id`, `segment_status` e limites do segmento). Os seletores do Canal P aceitam somente eventos `CONTINUOUS` quando essa classificação está presente; a janela é limitada a um único segmento contínuo. O aquecimento da janela por relógio começa na abertura do segmento, não na abertura global da sessão. Chamadas diretas a `calculate_scoped_price_features` também rejeitam eventos não contínuos. O caminho legado baseado em `scope_tick_events`/DataFrame permanece compatível, mas não possui classificação intradiária e não substitui a nova função.

## 7. Testes e limites

A suíte usa calendários sintéticos e cobre classificação, limites semiabertos, gaps, timezone, ordenação, sobreposição, IDs, serialização e desserialização. Testes sintéticos demonstram comportamento do contrato, não correspondência com o calendário real da B3.

## 8. Próxima etapa

Antes de usar este calendário com dados WIN:
1. obter fonte B3 autorizada e documentada; a evidência específica do FUT WIN publicada no Ofício Circular 050/2026-VNC está registrada em `docs/B3_CALENDAR_EVIDENCE_QMSI_2026-12-12.md`;
2. confirmar a cobertura histórica e as alterações de horário;
3. mapear os tipos de sessão e segmentos publicados;
4. criar fixture baseada em documento real, preservando referência e hash;
5. validar a integração com fixtures baseadas em documentos B3 reais e testar sessões especiais, mudanças históricas e lacunas de dados;
6. testar dias normais, feriados, sessões especiais e mudanças históricas.


## 9. Integração técnica inicial

A integração preserva a sessão como unidade diária de reinicialização, mas trata cada segmento contínuo como uma fronteira adicional de elegibilidade para as janelas de preço. Assim:
- leilões, pausas, OTHER e OUTSIDE_SEGMENT são mantidos e classificados, não apagados;
- apenas eventos CONTINUOUS podem compor features estritas do Canal P;
- janelas por negócios e por relógio não atravessam mudanças de segmento;
- o aquecimento por relógio é medido desde o início do segmento contínuo vigente;
- a passagem de um evento de leilão/pausa para o fluxo não cria continuidade artificial;
- eventos fora da sessão permanecem sem sessão atribuída e são rejeitados pelos seletores.

A suíte de integração usa horários e eventos sintéticos. Ela comprova as regras de software, não a exatidão do calendário real nem a semântica operacional da B3.


## 10. Evidência B3 localizada e limite de uso

Foi localizado o Ofício Circular B3 050/2026-VNC, de 13/10/2026, com grade de derivativos vigente a partir de 03/11/2026. Para FUT WIN, o documento indica negociação normal de 09:00 a 18:25, início do call eletrônico às 18:25 e pré-abertura cinco minutos antes da negociação. A nota de vencimento encerra o contrato vincendo às 18:00; a apuração do ajuste é indicada entre 18:00 e 18:15.

Esses fatos estão registrados com a fonte e suas ressalvas em `docs/B3_CALENDAR_EVIDENCE_QMSI_2026-12-12.md`. Eles ainda não formam um calendário diário completo. Em particular, não se deve inventar o fim do call eletrônico, tratar a apuração de ajuste como pausa, nem aplicar essa grade retroativamente. A geração de sessões oficiais aguarda a documentação complementar e o calendário de feriados/sessões especiais.


## 11. Representação explícita de dias sem sessão

O contrato agora aceita `TradingCalendar.non_trading_days`, uma tupla de `NonTradingDay` com data, motivo e referência documental. A classificação de um instante fora das sessões consulta a data no fuso IANA do mercado e retorna o motivo apenas quando há exceção cadastrada.

Essa estrutura não gera automaticamente os feriados de 2026 nem presume feriados futuros. Os registros devem ser construídos a partir das publicações oficiais aplicáveis ao segmento e à vigência. Datas sem evidência permanecem sem classificação de feriado.


## 12. Proveniência por sessão e sessões especiais

`CalendarSession` agora aceita:
- `session_kind`: `REGULAR` (padrão compatível) ou `SPECIAL`;
- `schedule_id`: identificador da grade horária que fundamenta a sessão;
- `source_reference`: referência documental específica da sessão.

Uma sessão `SPECIAL` exige `schedule_id` e `source_reference` não vazios. A validação não inventa limites horários nem modifica segmentos: os horários efetivos continuam sendo fornecidos explicitamente em `segments` e nas fronteiras da sessão.

Para sessões regulares, esses campos continuam opcionais por compatibilidade com fixtures e calendários anteriores. **Qualquer artefato oficial de produção deverá preenchê-los**, mesmo quando a fonte específica da sessão herdar a grade global do calendário. `source_reference` pode então apontar para a publicação da grade aplicável.

A serialização JSON inclui os três campos. A desserialização de payloads antigos sem eles assume `REGULAR`, mantendo compatibilidade. A sessão especial da Quarta-feira de Cinzas de 18/02/2026 pode ser identificada como `SPECIAL` e referenciar o Ofício 003/2026-VNC, mas não deve ser materializada como calendário operacional até a grade completa vigente naquela data estar confirmada.


## 13. Separação entre grade e calendário

O módulo src/qmsi/schedule_registry.py e o artefato config/calendars/b3_win_schedule_versions_2025_2026.json mantêm grades publicadas por instrumento e vigência. A grade não é uma sessão diária: ela contém fatos documentais, fatos derivados e estados de ausência explicitamente diferenciados.

A geração de CalendarSession permanece bloqueada quando faltarem fronteiras de segmentos, calendário de negociação ou regras de exceção. O registro de grade não autoriza converter o início do call em um segmento AUCTION sem limite final documentado.


## 14. Exceções oficiais WIN de 2026 — artefato documental

O arquivo `config/calendars/b3_win_2026_exceptions.json` registra 14 datas sem sessão de negociação para o segmento Listado, com motivo e referência oficial. Também registra:
- a sessão especial de 18/02/2026 apenas como fatos documentados;
- 09/07/2026 e 03/07/2026 como não fechamentos explicitamente documentados.

A sessão especial de 18/02 tem pré-abertura/call de 12:55 a 13:00 e início de negociação às 13:00 para derivativos financeiros e de commodities. O encerramento aplicável ao FUT WIN não está especificado no documento consultado; por isso, o registro é `FACTS_ONLY_NOT_EXECUTABLE` e não gera `CalendarSession`.

O artefato não é um calendário diário completo, não cria sessões para dias úteis por inferência e não substitui a grade horária versionada. A ausência de uma data no JSON não comprova que houve negociação. O carregador formal e a integração com `TradingCalendar` permanecem pendentes.
