# QMSI × Profit One — Auditoria inicial do Manual NTSL 4.4

**Base documental:** Nelogica, *Documentação — Módulo Estratégias — Todos os Tópicos*, versão 4.4, 03/08/2026.  
**Referência de proveniência:** `docs/NTSL_MANUAL_V4.4_REFERENCE.md`.  
**Escopo:** inspeção inicial das funções relevantes ao protótipo QMSI. Não substitui testes na instalação Profit One do utilizador.

## 1. Achados documentais

### 1.1 Funções de agressão — restrição de licença/edição

O manual declara explicitamente que as seguintes funções estão disponíveis nos produtos Pro ou Ultra ou no módulo Scalper:
- `AccAgressSaldo(Tipo)`: saldo acumulado de agressão; Tipo 0 financeiro, 1 quantidade, 2 negócios.
- `AgressionVolBalance()`: indicador TR — Acúmulo de Agressão — Saldo.
- `AgressionVolBuy()`: indicador TR — Volume de Agressão — Compra.
- `AgressionVolSell()`: indicador TR — Volume de Agressão — Venda.

**Implicação:** não podemos assumir que essas funções compilam ou entregam dados no Profit One. Como o projeto não deve depender de funções exclusivas do módulo Scalper, o primeiro indicador precisa evitar essas chamadas até que a edição/licença real seja confirmada. O manual também não demonstra que os valores dessas funções equivalham a negócios individuais com timestamp de recepção e método de classificação documentado.

### 1.2 Quantidade negociada

`QuantityVol(VolumeProjetado, SoAgressores)` é descrita como disponível em todas as versões. Porém, o parâmetro `SoAgressores` só é considerado quando o opcional Plugin Tape Reading está contratado; sem esse opcional, o indicador é calculado como se o parâmetro fosse False.

**Implicação:** não usar `QuantityVol(..., True)` como garantia de volume exclusivamente agressor. Sem o opcional e confirmação operacional, o argumento não produz a semântica pretendida.

### 1.3 Contagem de negócios

`Trades()` é descrita como disponível em todas as versões e retorna o valor do indicador “Negócios”, isto é, negócios realizados durante as negociações.

**Limite:** o texto documenta uma série/indicador agregado ao contexto gráfico; não documenta uma API que entregue cada negócio individual, trade_id, sequence_number, event timestamp, receive timestamp ou ações de correção/cancelamento. Portanto, `Trades()` não satisfaz o requisito de feed tick-by-tick do núcleo Python.

### 1.4 VWAP

`VWAP(Periodo)` é documentada em todas as versões, exceto Vector Basic e BA One. Periodicidades:
- 0: barra;
- 1: diária;
- 2: semanal;
- 3: mensal.

**Implicação:** pode ser candidata a linha de referência no protótipo, mas é necessário confirmar disponibilidade no Profit One e confrontar o cálculo com uma implementação independente. A função não fornece, por si só, a proveniência e a política de segmentos exigidas pelo canal L.

### 1.5 Livro de ofertas

O sumário documenta funções como `AskPrice`, `AskSize`, `BidPrice`, `BidSize`, `BookSpread`, `TotalBuyQtd` e `TotalSellQtd`. A seção de `AskPrice` declara disponibilidade em todas as versões e descreve o melhor preço de venda.

**Limite:** melhor bid/ask e quantidades exibidas não equivalem ao histórico completo do livro, nem a eventos de profundidade com timestamps e sequência. Não inferir fluxo agressor ou absorção a partir de uma fotografia do topo do livro.

## 2. Matriz de aptidão preliminar

| Recurso NTSL | Situação documental | Uso permitido nesta fase |
|---|---|---|
| OHLC e séries históricas | Estrutura de séries documentada no manual | Cálculos diagnósticos de barras, sujeitos a teste |
| `Trades()` | Todas as versões; indicador de negócios | Contexto agregado, não feed individual |
| `QuantityVol()` | Todas as versões; semântica de SoAgressores depende de opcional | Quantidade agregada, com parâmetro explicitado |
| `VWAP()` | Exceto Vector Basic e BA One | Referência de preço após teste de equivalência |
| `AccAgressSaldo()` | Pro/Ultra ou módulo Scalper | Bloqueada até confirmação de licença; não usar como dependência do Profit One |
| `AgressionVolBalance/Buy/Sell()` | Pro/Ultra ou módulo Scalper | Bloqueadas até confirmação de licença |
| Topo do livro | Funções de melhor oferta documentadas | Contexto de book; não substitui histórico de eventos |
| Plot/PlotN | Funções gráficas documentadas | Visualização, após compilação local |
| Python externo | Não documentado como integração direta NTSL neste manual | Não presumir comunicação bidirecional |

## 3. Decisão para o primeiro protótipo

Criar um indicador diagnóstico NTSL independente de agressão licenciada e sem envio de ordens. O candidato inicial deve usar somente séries elementares do gráfico e funções cuja disponibilidade seja confirmada no Profit One instalado.

O primeiro protótipo não deve ser chamado de QMSI completo e não deve classificar absorção, exaustão, transição ou reversão. Ele servirá para:
1. validar o ciclo de execução e a sintaxe NTSL;
2. validar plots e parâmetros;
3. verificar comportamento em histórico e tempo real;
4. criar fixtures de referência para equivalência Python/NTSL.

## 4. Verificações pendentes no ambiente real

- Confirmar edição/licença exata do Profit (One/Pro/Ultra e opcionais contratados).
- Criar indicador mínimo com parâmetros e um único plot; compilar localmente.
- Verificar se `Trades()`, `QuantityVol()` e `VWAP()` compilam e qual série entregam.
- Verificar se as funções de agressão são rejeitadas na edição instalada ou exigem pacote adicional.
- Comparar valores em candles fechados e em candle em formação para detectar atualização intrabar/repaint.
- Registrar modo de backtest OHLC ou Tick a Tick e diferenças observadas.
- Não afirmar que `Trades()` ou `QuantityVol()` disponibilizam negócios individuais.

## 5. Conclusão

O manual permite começar um indicador de diagnóstico baseado em barras e séries agregadas. Ele não comprova que Profit One exponha ao NTSL o fluxo individual de negócios, timestamps de recepção ou dados necessários para reproduzir o replay operacional do QMSI.

O principal achado de compatibilidade é a restrição de licença das funções de agressão: não devem ser dependência do primeiro artefato até confirmação explícita da edição/opcionais. A especificação do protótipo deve priorizar recursos elementares e testáveis, mantendo o motor Python como referência.
