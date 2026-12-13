# Trade-count Bar Builder V1 — QMSI

**Status:** implementação inicial no repositório; equivalência com o Profit ainda não validada.  
**Parâmetro operacional de referência:** 60.000 negócios por candle (WINZ26 60000T, conforme captura fornecida).

## 1. Objetivo

Construir candles OHLC a partir de eventos individuais canônicos, mantendo os eventos originais como fonte primária do QMSI. O agregador é independente de fornecedor e pode receber qualquer tamanho de barra; o valor operacional de referência é 60.000.

## 2. Contrato de entrada

A função recebe uma sequência ordenada de SessionScopedTickEvent, cuja origem é TickEvent e cuja atribuição de calendário já foi feita.

Cada evento aceito deve:
- ter event_action TRADE;
- estar classificado como CONTINUOUS;
- possuir session_id, calendar_version e segment_id;
- manter símbolo, fonte e identidade de contrato nos metadados do evento.

O agregador não atribui calendário, não corrige eventos, não deduplica trade_id e não cria sequence_number.

## 3. Semântica da agregação

Para N = trades_per_bar:
- cada evento TRADE válido incrementa a contagem em exatamente uma unidade;
- quantity é somada separadamente e não determina o fechamento da barra;
- open é o preço do primeiro evento;
- high e low são os extremos dos preços dos eventos;
- close é o preço do último evento;
- open_timestamp e close_timestamp são os event_timestamp do primeiro e último eventos;
- a barra é completa se e somente se trade_count = N.

A implementação padrão usa N = 60.000, mas aceita N menor para testes determinísticos.

## 4. Fronteiras

Nenhuma barra atravessa mudança de:
- sessão;
- versão de calendário;
- segmento contínuo;
- símbolo;
- contrato;
- fonte.

Ao ocorrer uma fronteira, a barra parcial anterior é emitida com is_complete=False (se emit_incomplete=True) ou descartada explicitamente (se False). O índice da barra reinicia no novo grupo.

Eventos de leilão, pausa, fora de segmento ou sem escopo não são silenciosamente ignorados: são rejeitados. A camada chamadora deve separá-los e colocá-los em quarentena ou tratá-los segundo o calendário.

## 5. Ordenação e integridade

- A sequência recebida é preservada; não há sort.
- event_timestamp regressivo é erro.
- Empates de event_timestamp exigem sequence_number presente nos dois eventos e estritamente crescente.
- CORRECTION e CANCEL são rejeitados até reconciliação upstream.
- A função não comprova completude do feed nem unicidade global de trade_id.
- O uso em replay operacional deve partir de eventos recebidos até a decisão (RECEIVE_TIME); a agregação não torna um evento disponível retroativamente.

## 6. Saída

TradeCountBar contém:
- identidade de fonte, símbolo, contrato, sessão, calendário e segmento;
- índice local da barra e trades_per_bar;
- trade_count e is_complete;
- OHLC, quantity;
- timestamps de abertura/fechamento;
- trade_id e sequence_number de primeira/última observação, quando fornecidos.

Os preços e quantidades permanecem Decimal. A saída é uma representação derivada; não substitui nem modifica o ledger de TickEvent.

## 7. Limitações e validação pendente

A captura do Profit comprova visualmente o identificador WINZ26 60000T, mas não especifica integralmente:
- se o contador da plataforma inclui exatamente o mesmo conjunto de eventos do contrato canônico;
- política de correções/cancelamentos;
- política de leilões e mudanças de segmento;
- comportamento de barras parciais no fim da sessão;
- ordenação interna quando timestamps coincidem;
- tratamento de negócios recebidos tardiamente.

Portanto, o código define uma semântica QMSI explícita, não uma reprodução já comprovada do construtor interno do Profit. A equivalência exige dados de origem autorizada e exportação comparável da plataforma.

## 8. Testes

Os testes unitários cobrem OHLC, soma de quantidade, barra parcial, opção de descarte, fronteiras de sessão/segmento/contrato, rejeição de leilões, correções/cancelamentos, timestamps regressivos e empates sem sequência estritamente crescente.

**Não há ainda teste com 60.000 negócios reais, fixture WIN autorizada, benchmark de desempenho ou comparação empírica com o Profit.**
