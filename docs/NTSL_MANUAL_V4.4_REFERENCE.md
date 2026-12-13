# Referência NTSL — Manual Nelogica V4.4

**Documento recebido:** Manual NTSL — Documentação do Módulo Estratégias, todos os tópicos.  
**Versão indicada na capa:** 4.4  
**Data indicada na capa:** 03/08/2026  
**Extensão:** 565 páginas  
**Tamanho do arquivo recebido:** 21.078.803 bytes  
**SHA-256 do arquivo recebido:** `1f2a93d4bdc814f665df10932b7546f86a24a6c692e5ef0dce193616454caec6`

## Situação de armazenamento

O PDF original foi recebido nesta conversa e sua integridade foi identificada pelo SHA-256 acima. Este repositório não recebe uma cópia integral do PDF nesta etapa: trata-se de documentação técnica da Nelogica e a publicação de uma cópia integral em repositório GitHub pode constituir redistribuição de material protegido por direitos autorais. A referência, os metadados e as análises técnicas autorais derivadas para o QMSI podem ser versionadas aqui. O PDF original deve permanecer no acervo local/licenciado do utilizador, salvo autorização expressa de redistribuição.

**Importante:** este registro não afirma que o PDF foi anexado ao GitHub. Ele registra a versão exata recebida e permite conferir posteriormente se o arquivo local é o mesmo.

## Índice de assuntos relevantes para o QMSI

A tabela abaixo é um roteiro de inspeção do manual, não uma afirmação de que todas as funções estão disponíveis em toda edição/licença do Profit.

| Assunto | Seção/páginas impressas indicadas no sumário | Relevância |
|---|---:|---|
| Estrutura de estratégia, parâmetros, variáveis e fluxo de execução | 2–4 | Sintaxe e ciclo de execução |
| Tipos, séries, arrays e histórico | 5–15 | Estado, memória e janelas |
| Controle de fluxo, funções e procedures | 16–23 | Implementação algorítmica |
| Backtesting OHLC e Tick a Tick | 26–27 | Limitações e semântica do teste |
| Funções gráficas e plots | 191–233 | Visualização do indicador |
| Indicadores e funções de volume/agressão | 234–443 | Avaliação de insumos disponíveis |
| Funções de livro | 444–471 | Bid/ask e profundidade |
| Funções matemáticas | 472 em diante | Viabilidade de cálculos numéricos |

## Funções que merecem auditoria específica

O sumário do manual lista, entre outras:
- `AccAgressSaldo`, `AgressionVolBalance`, `AgressionVolBuy`, `AgressionVolSell`;
- `Trades`, `QuantityVol`, `VWAP`, `VWAPDate`;
- `BidAsk`, `BidPrice`, `BidSize`, `AskPrice`, `AskSize`, `BookSpread`;
- `TotalBuyQtd`, `TotalSellQtd`;
- `CurrentDate`, `CurrentTime`, `TimeExchange`;
- `Plot`, `PlotN`, `PlotText`, `PaintBar`.

A presença de uma função no manual não prova, por si só, que:
1. ela esteja habilitada na edição Profit One instalada;
2. retorne dados tick individuais em vez de agregados;
3. tenha semântica compatível com os canais P/F/V/L/R do QMSI;
4. esteja disponível no modo de replay/backtest escolhido;
5. ofereça receive-time, sequência de captura ou reconciliação de correções/cancelamentos.

Cada função deverá ser verificada em sua seção integral e testada no ambiente real antes de ser usada.

## Próxima auditoria técnica

1. Extrair e analisar as seções de tipos/séries, execução, backtest, indicadores de agressão, Trades/QuantityVol, VWAP e livro.
2. Classificar cada recurso como: documentado, dependente de edição/licença, disponível em replay, disponível em tempo real, ou não comprovado.
3. Criar uma matriz de compatibilidade Profit One × NTSL × QMSI.
4. Implementar primeiro um indicador diagnóstico sem ordens, usando somente entradas comprovadamente disponíveis.
5. Validar sintaxe e compilação no editor da instalação do utilizador; a compilação não pode ser atestada remotamente.

## Proveniência

- Fornecedor/documentação: Nelogica.
- Título visível: *Documentação — Módulo Estratégias — Todos os Tópicos*.
- Versão/data conforme capa: 4.4 / 03/08/2026.
- Arquivo original recebido: `Manual NTSL_VERSÃO 4.4 - 03-08-2026.pdf`.
- Hash calculado sobre o PDF recebido; preservar o arquivo original para futuras verificações.
