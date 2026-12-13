# NTSL 4.4 — Achados aprofundados para integração QMSI

**Fonte primária:** Manual NTSL V4.4, 03/08/2026, PDF recebido nesta conversa.  
**Referência no repositório:** `docs/NTSL_MANUAL_V4.4_REFERENCE.md`.  
**Auditoria relacionada:** `docs/PROFIT_ONE_NTSL_COMPATIBILITY_AUDIT_V1.md`.

## 1. Backtest OHLC versus Tick a Tick

A seção 10.1 (página impressa 26) afirma expressamente que:
- OHLC avalia ordens Limit e Stop usando somente abertura, máxima, mínima e fechamento do candle; não representa o fluxo intrabar.
- Tick a Tick usa o fluxo completo de negócios dentro do candle para simular com maior granularidade o momento de execução.
- Tick a Tick tem menor disponibilidade histórica.
- A disponibilidade do modo Tick a Tick é atribuída no manual ao Profit Ultra.

**Decisão QMSI:** não considerar Tick a Tick como recurso disponível no Profit One com base neste manual. O teste operacional do QMSI deve usar replay/execução que realmente exponha o fluxo necessário e registrar a modalidade utilizada. Um backtest OHLC não valida microestrutura nem sequência intrabar.

A seção 10.2 (página impressa 27) adverte que gráficos atemporais, incluindo Renko, podem apresentar discrepância entre abertura lógica do candle e preço cronológico vigente. O manual recomenda preferir Tick a Tick, validar em Replay, aplicar slippage/custos e evitar dependência exclusiva da abertura de candles atemporais.

## 2. Séries e contexto posicional

A seção 4.5 diferencia histórico de séries de preços/indicadores do histórico de execução e livro. O manual adverte que, na automação em tempo real, não há histórico posicional para estado de posição, preço médio, ordens e dados do livro. Exemplos como `HasPosition[1]`, `AvgPrice[1]`, `BidPrice[1]` e `AskPrice[1]` podem produzir resultados inconsistentes.

**Decisão QMSI:** nunca usar acesso posicional em funções de execução ou livro como mecanismo de memória temporal. Se um estado anterior for necessário, armazená-lo explicitamente em variável no instante em que ocorrer. Essa advertência é especialmente relevante para evitar discrepância backtest/automação.

A seção 4.6 também alerta que variáveis e funções compartilham espaço de nomes; uma variável com o mesmo identificador de uma função sombreia a função. Nomes de variáveis no protótipo devem usar prefixos claros e não colidir com funções nativas.

## 3. Agressão e volume

### AccAgressSaldo

A seção 20.3 (página impressa 237) documenta disponibilidade em Pro, Ultra ou módulo Scalper. O parâmetro Tipo admite 0 financeiro, 1 quantidade e 2 negócios.

### AgressionVolBalance / Buy / Sell

As seções 20.7–20.9 (páginas impressas 241–243) documentam disponibilidade em Pro, Ultra ou módulo Scalper. São indicadores TR desenvolvidos pela Scalper Trader.

**Decisão:** não são dependências admissíveis para um artefato que precisa funcionar no Profit One sem comprovação de licença. Tampouco se deve presumir que os indicadores disponibilizem eventos individuais ou metadados de captura.

### QuantityVol

A seção 20.102 (página impressa 372) documenta disponibilidade em todas as versões. Retorna o indicador Volume Quantidade. O manual é explícito: o parâmetro `SoAgressores` só é considerado quando contratado o opcional Plugin Tape Reading; sem o opcional, o indicador é calculado como False independentemente do argumento.

**Decisão:** para compatibilidade ampla, usar `QuantityVol(False, False)` somente como medida agregada de quantidade e não denominá-la agressão.

### Trades

A seção 20.147 (página impressa 431) documenta disponibilidade em todas as versões e descreve o retorno como valor do indicador Negócios.

**Decisão:** útil para diagnóstico agregado do gráfico. Não prova acesso a cada negócio individual, trade_id, sequência, event timestamp, receive timestamp ou correções/cancelamentos.

## 4. Livro de ofertas

As seções 21.1 e seguintes documentam funções de topo e agregações do livro:
- `AskPrice`: melhor oferta de venda;
- `BidPrice`: melhor oferta de compra;
- `BookSpread`: diferença entre melhores preços;
- `TotalBuyQtd` / `TotalSellQtd`: quantidades de compra/venda conforme níveis considerados.

Essas funções fornecem estado do livro ou agregações, não um histórico completo de eventos de profundidade. A seção 4.5 adverte que o histórico posicional de dados do livro não está disponível na automação em tempo real.

**Decisão QMSI:** não calcular absorção a partir de uma leitura isolada do topo do livro. Não usar `BidPrice[1]` ou `AskPrice[1]` para reconstruir o passado na automação.

## 5. Volume at Price

A seção 20.158 (página impressa 442) declara que `VolumeAtPrice` é exclusivo do Profit Ultra e Automações Premium ou superior. O manual ainda alerta que os dados do Volume Profile não oferecem histórico extenso, limitando o backtest.

**Decisão:** excluído do protótipo Profit One e não elegível como fonte histórica primária do QMSI.

## 6. Matriz de aptidão revisada

| Recurso | Declaração do manual | Papel possível | Status QMSI |
|---|---|---|---|
| `Close`, `Open`, `High`, `Low` | Séries de preço | Diagnóstico em barras | Candidato, testar localmente |
| `VWAP(1)` | Todas exceto Vector Basic/BA One | Referência diária agregada | Candidato, testar localmente |
| `Trades` | Todas as versões | Contagem agregada de negócios | Candidato, não tick feed |
| `QuantityVol(False, False)` | Todas as versões | Quantidade agregada | Candidato, não agressão |
| `AccAgressSaldo` | Pro/Ultra/Scalper | Saldo agressor agregado | Bloqueado para Profit One até prova |
| `AgressionVolBalance/Buy/Sell` | Pro/Ultra/Scalper | Indicadores de agressão agregados | Bloqueados para Profit One até prova |
| `VolumeAtPrice` | Ultra e Automações Premium ou superior | Perfil por preço | Excluído do Profit One |
| `AskPrice/BidPrice/BookSpread` | Todas as versões | Snapshot do topo do livro | Contexto apenas; sem histórico posicional na automação |
| Backtest Tick a Tick | Profit Ultra | Simulação intrabar baseada em negócios | Não presumir disponível no Profit One |
| Backtest OHLC | Backtest | Simulação por quatro preços | Insuficiente para validar microestrutura |

## 7. Protótipo de diagnóstico

Foi preparado um fonte mínimo para testar três funções documentadas como amplamente disponíveis:
- `Close` (série de preço);
- `VWAP(1)` (VWAP diária);
- `Trades` (indicador agregado de negócios).

O fonte é apenas uma prova de compilação/plotagem. Não envia ordens, não classifica estado de mercado e não é um canal QMSI. A compilação e a semântica em tempo real precisam ser confirmadas no Profit One local.

## 8. Limitações que permanecem

O manual NTSL não documenta uma API de exportação de negócios individuais para Python, nem campos de receive timestamp, sequência de captura, identificador único de negócio ou protocolo de reconciliação de correções/cancelamentos. Portanto, não resolve o bloqueio de dados tick do QMSI.

A capacidade de uma função compilar no editor não demonstra, isoladamente, sua semântica, granularidade, estabilidade intrabar ou disponibilidade em replay. Essas propriedades exigem testes instrumentados no ambiente real.
