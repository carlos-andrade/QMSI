# QMSI — Contrato de calendário de negociação V1

**Estado:** contrato implementado; integração com a atribuição de sessões existente ainda não concluída.  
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
- timezone deve ser um identificador IANA válido;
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

O código atual apenas classifica os segmentos. Não implementa parser de calendário B3, regras de leilão, nem integração com `scope_tick_events` e seletores do Canal P.

## 7. Testes e limites

A suíte usa calendários sintéticos e cobre classificação, limites semiabertos, gaps, timezone, ordenação, sobreposição, IDs, serialização e desserialização. Testes sintéticos demonstram comportamento do contrato, não correspondência com o calendário real da B3.

## 8. Próxima etapa

Antes de usar este calendário com dados WIN:
1. obter fonte B3 autorizada e documentada;
2. confirmar a cobertura histórica e as alterações de horário;
3. mapear os tipos de sessão e segmentos publicados;
4. criar fixture baseada em documento real, preservando referência e hash;
5. integrar a classificação aos eventos e impedir que leilões/pausas entrem inadvertidamente nas features contínuas;
6. testar dias normais, feriados, sessões especiais e mudanças históricas.
