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

A página de vencimentos é uma tabela operacional e não deve ser substituída por cálculo próprio da regra de quarta-feira. A regra contratual é uma referência de consistência; as datas tabuladas pela B3 são a evidência primária para as datas listadas.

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

**Cuidado semântico:** a página usa literalmente os cabeçalhos “UDN” e “LF”. O registro de evidência preserva os dois campos como publicados. A data UDN não deve ser renomeada no modelo como `last_trading_date` sem guardar a definição oficial da sigla ou validar a semântica em documentação B3 correspondente. A especificação do produto informa que o último dia de negociação é a data de vencimento, mas a correspondência entre o campo tabular e o atributo do registry precisa ser formalizada no adaptador documental.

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

A página de vencimentos fornece as datas tabuladas UDN/LF e a página de produto fornece a regra geral de vencimento. As fontes consultadas não fornecem, no material recuperado, a primeira data de negociação de cada contrato, nem o timestamp/data em que cada contrato foi originalmente listado. Portanto:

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

1. Obter documentação B3 que defina formalmente UDN e LF para essa tabela.
2. Obter evidência oficial de primeira data de negociação/listagem de cada vencimento.
3. Identificar a publicação e a data de conhecimento de cada alteração do cadastro de contratos.
4. Conferir os símbolos de contrato efetivamente utilizados na fonte de negócios.
5. Só então construir o JSON de produção para `FuturesContractRegistry` e integrar a resolução de contrato ao replay.

## 7. Limitação

Esta nota registra uma extração documental de datas de vencimento 2026–2027. Não é um cadastro de contratos pronto para produção, não contém todos os vencimentos históricos e não estabelece política de rolagem.
