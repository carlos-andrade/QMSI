# Evidência documental de vencimentos FUT WIN — 2026–2027

**Instrumento:** Futuro Mini de Ibovespa (FUT WIN)  
**Bolsa:** B3  
**Timezone de referência:** `America/Sao_Paulo`  
**Status:** datas de vencimento publicadas identificadas; cadastro completo de contratos ainda bloqueado por ausência de datas iniciais de negociação e de histórico de publicação/registro por contrato.

## 1. Fontes oficiais consultadas

1. **B3 — Calendário de vencimentos de contratos financeiros**, página institucional atualizada em 17/04/2026. A tabela apresenta FUT WIN sob os meses de vencimento e duas colunas identificadas como UDN e LF.  
   https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/para-participantes-e-traders/calendario-de-negociacao/vencimentos/calendario-de-vencimentos-de-contratos-financeiros/
2. **B3 — Futuro Mini de Ibovespa**, especificação do produto. Informa código WIN, vencimento nos meses pares, quarta-feira mais próxima do dia 15 e, se não houver sessão, vencimento na sessão subsequente. Também informa tick size de 5 pontos e valor de R$ 0,20 por ponto.  
   https://b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm

A página de vencimentos é uma tabela operacional e não deve ser substituída por cálculo próprio da regra de quarta-feira. A própria tabela define as siglas: **UDN = último dia de negociação** e **LF = liquidação financeira**. A regra contratual é uma referência de consistência; as datas tabuladas pela B3 são a evidência primária para as datas listadas.

## 2. Datas publicadas para FUT WIN

Transcrição da linha **Ibovespa mini (WIN)** na tabela da B3:

| Mês de vencimento | UDN publicado | LF publicado |
|---|---:|---:|
| Fev/2026 | 18/02/2026 | 19/02/2026 |
| Abr/2026 | 15/04/2026 | 16/04/2026 |
| Jun/2026 | 17/06/2026 | 18/06/2026 |
| Ago/2026 | 12/08/2026 | 13/08/2026 |
| Out/2026 | 14/10/2026 | 15/10/2026 |
| Dez/2026 | 16/12/2026 | 17/12/2026 |
| Fev/2027 | 17/02/2027 | 18/02/2027 |
| Abr/2027 | 14/04/2027 | 15/04/2027 |
| Jun/2027 | 16/06/2027 | 17/06/2027 |
| Ago/2027 | 18/08/2027 | 19/08/2027 |
| Out/2027 | 13/10/2027 | 14/10/2027 |
| Dez/2027 | 15/12/2027 | 16/12/2027 |

**Semântica confirmada:** a página define explicitamente UDN como último dia de negociação e LF como liquidação financeira. A especificação do produto informa que, para WIN, o último dia de negociação e a data de vencimento coincidem na quarta-feira mais próxima do dia 15 do mês par; se não houver sessão, a data de vencimento passa para a sessão seguinte. Portanto, para cada linha publicada, UDN pode alimentar `last_trading_date` e `expiry_date`, mantendo o valor bruto e a referência da tabela. LF deve permanecer um atributo separado de liquidação financeira, não um campo de vencimento nem uma data de negociação.

## 3. Código de vencimento

A página institucional do produto identifica os códigos mensais:
- Fevereiro: G
- Abril: J
- Junho: M
- Agosto: Q
- Outubro: V
- Dezembro: Z

Essa tabela permite identificar o sufixo mensal de símbolos como WING26, WINJ26, WINM26, WINQ26, WINV26 e WINZ26. A formação do símbolo completo é uma convenção de identificação; deve ser conferida com o cadastro/instrumento negociável fornecido pela fonte de dados antes de criar eventos.

## 4. Campos ainda não preenchíveis no FuturesContractRegistry

O registry atual exige:
- `expiry_date`;
- `first_trading_date`;
- `last_trading_date`;
- `published_on`;
- `recorded_from`;
- `source_reference`.

A página de vencimentos fornece as datas tabuladas UDN/LF; a especificação do produto confirma que UDN coincide com a data de vencimento do WIN. As fontes B3 consultadas não fornecem, no material recuperado, a primeira data de negociação de cada contrato, nem a data original de listagem/publicação individual de cada vencimento. A documentação de ajuda da Nelogica informa que o Calendário de Contratos do Profit exibe datas de emissão e vencimento e que, na data de vencimento do contrato vigente, começam as negociações do próximo. Essa fonte descreve uma funcionalidade da plataforma, mas não define a semântica contratual B3 nem fornece nesta consulta a tabela de datas; por isso, é uma pista para coleta complementar, não evidência suficiente para preencher `first_trading_date`. Fonte: https://ajuda.nelogica.com.br/hc/pt-br/articles/360047164712-S%C3%A9ries-hist%C3%B3ricas. Portanto:

- não preencher `first_trading_date` por aproximação;
- não tratar a data de captura atual da página como data de publicação original de cada contrato;
- não inventar `recorded_from` histórico do QMSI;
- não derivar o vencimento de todos os contratos futuros apenas por algoritmo quando a tabela B3 já publica datas;
- manter os registros de contrato fora do registry de produção até obter a evidência restante ou revisar formalmente o schema para permitir campos desconhecidos sem enfraquecer o gate de identidade.

## 5. Relação com a política de rolagem

As datas de vencimento não determinam, por si só, a data de rolagem de uma série contínua. O QMSI deve manter:
1. eventos e snapshots por contrato individual;
2. calendário de vencimento;
3. regra de rolagem separada, versionada e explicitamente escolhida;
4. série contínua derivada, se necessária, com contrato de origem, instante da troca, critério, fonte e método de ajuste.

Não usar a data de vencimento como substituto automático de uma regra de rolagem.

## 6. Próximas verificações

1. UDN e LF estão definidos pela própria página B3: UDN = último dia de negociação; LF = liquidação financeira. Essa lacuna está encerrada.
2. Obter evidência oficial de primeira data de negociação/listagem de cada vencimento, ou aprovar formalmente uma evolução de schema que represente esse campo como desconhecido e impeça resolução temporal antes de sua comprovação.
3. Identificar a publicação e a data de conhecimento de cada alteração do cadastro de contratos.
4. Conferir os símbolos de contrato efetivamente utilizados na fonte de negócios.
5. Só então construir o JSON de produção para `FuturesContractRegistry` e integrar a resolução de contrato ao replay.

## 7. Limitação

Esta nota registra uma extração documental de datas de vencimento e liquidação financeira 2026–2027. Não é um cadastro de contratos pronto para produção, não contém todos os vencimentos históricos e não estabelece política de rolagem.

## 8. Definições oficiais e proveniência

- A página de calendário define UDN = último dia de negociação e LF = liquidação financeira. Fonte: B3, Calendário de vencimentos de contratos financeiros, atualizado em 17/04/2026, https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/para-participantes-e-traders/calendario-de-negociacao/vencimentos/calendario-de-vencimentos-de-contratos-financeiros/.
- A página de produto define para WIN: código de negociação WIN; tick mínimo de 5 pontos; valor de R$ 0,20 por ponto; meses pares; último dia de negociação e data de vencimento na quarta-feira mais próxima do dia 15, com deslocamento para a sessão seguinte quando não houver sessão na data calculada. Fonte: B3, Futuro Mini de Ibovespa, https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm.

A data de atualização da página (17/04/2026) é metadado da página consultada, não deve ser usada como data original de publicação de cada contrato nem como `recorded_from` histórico do QMSI.
