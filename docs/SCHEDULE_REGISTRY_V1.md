# QMSI — Registro versionado de grades de negociação V1

> **Obsoleto para novas implementações:** o contrato V1 foi substituído pelo modelo bitemporal V2. Consulte [SCHEDULE_REGISTRY_V2_BITEMPORAL.md](SCHEDULE_REGISTRY_V2_BITEMPORAL.md). Este documento permanece como histórico da primeira versão.

**Instrumento inicial:** FUT WIN  
**Bolsa:** B3  
**Timezone civil:** America/Sao_Paulo  
**Estado:** registro documental versionado implementado; não constitui calendário diário operacional.

## 1. Objetivo

Separar a publicação de horários da geração de sessões concretas. Uma grade descreve fatos e regras publicados para um instrumento em um intervalo de vigência. Um calendário diário transforma esses fatos em sessões e segmentos apenas quando todos os limites necessários estiverem documentados.

O registro não cria horários de negociação, não classifica fases sem evidência e não substitui o calendário de feriados.

## 2. Modelo

### ScheduleVersion

Cada versão contém:
- identificador único;
- bolsa e código exato do instrumento;
- timezone IANA;
- data inicial e final de vigência, ambas inclusivas;
- data de publicação;
- título e URL da fonte;
- conjunto de fatos publicados ou derivados.

### ScheduleFact

Cada fato possui chave, status, valor opcional, significado e nota de fonte.

| Status | Semântica | Valor |
|---|---|---|
| DOCUMENTED | Valor expresso na publicação | Obrigatório |
| DERIVED | Valor calculado por regra expressa na publicação | Obrigatório, com derivação explicada |
| NOT_SCHEDULED | A tabela apresenta explicitamente traço para a fase/campo | Proibido |
| NOT_SPECIFIED | A publicação não fornece o campo/limite necessário | Proibido |

Não converter NOT_SPECIFIED em NOT_SCHEDULED. Não converter traço explícito em horário nulo sem semântica. Ausência documental e ausência de programação são estados diferentes.

## 3. Resolução temporal

ScheduleRegistry.resolve(instrument, trading_date):
- exige código exato do instrumento;
- usa datas de vigência inclusivas;
- retorna uma única versão;
- rejeita sobreposição de vigências;
- lança ScheduleUnavailableError quando há lacuna ou instrumento sem cobertura;
- não herda automaticamente uma versão anterior para preencher lacunas.

As versões devem ser ordenadas por instrumento e data inicial. Mudanças geram uma nova versão; registros antigos não são sobrescritos.

## 4. Grade FUT WIN cadastrada

O arquivo config/calendars/b3_win_schedule_versions_2025_2026.json contém:

| Vigência inclusiva | Fonte | Abertura normal | Fechamento normal | Início call |
|---|---|---:|---:|---:|
| 03/11/2025–08/03/2026 | 043/2025-VNC | 09:00 | 18:25 | 18:25 |
| 09/03/2026–02/11/2026 | 005/2026-PRE | 09:00 | 18:25 | 18:25 |
| Desde 03/11/2026 | 050/2026-VNC | 09:00 | 18:25 | 18:25 |

A pré-abertura 08:55 é derivada da regra explícita de cinco minutos antes da abertura normal. A tabela FUT WIN registra traços para cancelamento de ofertas, negociação estendida D0 e after-hours D+1; esses campos estão representados como NOT_SCHEDULED. O fim do call não possui campo explícito e está como NOT_SPECIFIED.

A exceção de vencimento às 18:00 e a janela de ajuste são fatos separados. A janela de ajuste 18:00–18:15 é DOCUMENTED nas versões 043/2025-VNC e 050/2026-VNC, mas NOT_SPECIFIED na versão 005/2026-PRE: a nota (4) desta última trata de correções de negócios de after-market, não da janela de ajuste. A janela de ajuste não é um segmento de pausa por inferência.

## 5. Limites e proibições

O registro:
- não produz CalendarSession;
- não presume o término do call;
- não classifica o call como leilão ou segmento contínuo;
- não constrói calendário de feriados;
- não resolve automaticamente vencimentos de cada contrato/série;
- não prova que o timestamp de um feed esteja no timezone declarado;
- não valida a semântica de dados de negócios.

A integração com TradingCalendar só poderá ocorrer quando as fronteiras de todos os segmentos necessários estiverem comprovadas por documentação aplicável à data e ao instrumento.

## 6. Testes

tests/test_schedule_registry.py verifica:
- seleção da versão nos limites de vigência;
- rejeição de intervalos sobrepostos;
- detecção de lacunas;
- correspondência exata de instrumento;
- distinção entre documentado, derivado, não programado e não especificado;
- validação da data de publicação;
- serialização determinística;
- leitura do artefato oficial de grades.

Os testes demonstram a lógica do registro, não a exatidão empírica do feed nem a completude de calendário B3.

## 7. Fontes

As URLs oficiais, datas de publicação, trechos e ressalvas estão em docs/B3_CALENDAR_EVIDENCE_QMSI_2026-12-12.md.


## 8. Bloqueio para reconstrução histórica anterior a 03/11/2025

A auditoria localizou publicações de 2025 que declaram uma grade em vigor desde 10/03/2025, embora algumas tenham sido publicadas posteriormente (040/2025-PRE em 25/03 e 017/2025-VNC em 26/06). O registro atual rejeita `published_on > effective_from`, portanto não pode representar essas fontes sem distorcer a cronologia.

Não alterar artificialmente a data de vigência para a data de publicação. A próxima versão do contrato deve separar:
- tempo de validade no mercado (`valid time`);
- tempo em que a publicação passou a ser conhecida/registrada (`transaction time`);
- relação de substituição entre circulares.

A cobertura anterior a 03/11/2025 permanece bloqueada até essa revisão bitemporal. Evidências e URLs estão na seção 16 de `docs/B3_CALENDAR_EVIDENCE_QMSI_2026-12-12.md`.
