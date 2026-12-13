# QMSI — Canal F (Flow) V1

**Status:** proposta operacional provisória para o candidato de canal F = Flow; features descritivas implementadas para agressor explicitamente classificado pela fonte. A semântica definitiva dos cinco canais ainda depende de consolidação na especificação global. Sem estimativa de agressor, score, amplitude ou previsão.

## 1. Objetivo

Medir a composição do fluxo de negócios por lado agressor quando a fonte fornece uma classificação documentada. O canal F não deduz agressão a partir da variação do preço, de OHLC, de regras tick-test ou de heurísticas de cotação.

O contrato `TickEvent` usa `AggressorSide.UNKNOWN` como padrão. Eventos desconhecidos permanecem desconhecidos e suas quantidades são contabilizadas separadamente.

## 2. Entrada e escopo

A interface estrita `calculate_scoped_flow_features(events, window_size=N)`:
- seleciona os últimos N negócios por meio do seletor de janela já validado;
- exige escopo de calendário completo;
- aceita somente segmento CONTINUOUS;
- não mistura sessão, versão de calendário, segmento, símbolo ou contrato;
- rejeita eventos CORRECTION/CANCEL até existir reconciliação explícita;
- exige ordenação cronológica e sequence_number crescente para timestamps iguais.

Para agressor BUY/SELL, o contrato TickEvent exige `aggressor_method`. O método é preservado na saída para permitir detectar janelas com classificadores heterogêneos.

## 3. Definições

Para cada negócio (i), quantidade (q_i > 0) e agressor (s_i in {BUY, SELL, UNKNOWN}):

[
Q_B = \sum_{i:s_i=BUY} q_i
]

[
Q_S = \sum_{i:s_i=SELL} q_i
]

[
Q_U = \sum_{i:s_i=UNKNOWN} q_i
]

[
Q_C = Q_B + Q_S
]

[
Q_T = Q_B + Q_S + Q_U
]

[
Q_{signed} = Q_B - Q_S
]

Imbalance classificado:

[
I_C =
\begin{cases}
(Q_B-Q_S)/Q_C, & Q_C > 0 \\
\text{None}, & Q_C = 0
\end{cases}
]

Cobertura de agressor:

[
C_A = Q_C/Q_T
]

Participação de quantidade desconhecida:

[
U_Q = Q_U/Q_T
]

Como todas as quantidades de negócio aceitas são positivas, (Q_T > 0), (C_A) e (U_Q) pertencem a [0,1], e (I_C), quando definido, pertence a [-1,1].

## 4. Interpretação

- (Q_{signed}) é quantidade líquida classificada na janela, não saldo de posição nem previsão.
- (I_C) compara somente quantidades com agressor conhecido.
- (C_A) informa a fração da quantidade total cuja agressão foi classificada.
- (U_Q) mostra quanto do fluxo permanece sem lado conhecido.
- Se toda a quantidade for UNKNOWN, (I_C) é `None`, não zero. Zero sugeriria equilíbrio entre compra e venda classificada, o que não foi observado.
- O método de classificação é registrado; métodos diferentes na mesma janela são reportados em `aggressor_methods` e exigem análise antes de comparação estatística.

A saída é descritiva. Não detecta absorção, exaustão ou reversão isoladamente. Essas classes exigirão integração com preço, volume, localização e contexto, com critérios testáveis.

## 5. Ausências e limites

1. A função não estima agressor quando a fonte não o fornece.
2. Não converte UNKNOWN em BUY/SELL.
3. Não usa o sinal da variação do preço para inferir agressão.
4. Não usa volume financeiro; quantidade de contratos e valor financeiro são grandezas distintas.
5. Não calcula Cumulative Delta acumulado por sessão; esta entrega calcula totais na janela solicitada.
6. Não normaliza por duração, volatilidade, horário ou regime.
7. Não produz score, amplitude complexa ou probabilidade futura.
8. Testes sintéticos não validam a metodologia de um feed real.

## 6. Testes

`tests/test_channel_f.py` verifica:
- soma de quantidades BUY, SELL e UNKNOWN;
- signed quantity e imbalance classificado;
- cobertura e participação desconhecida;
- caso integralmente UNKNOWN, com imbalance indefinido;
- casos totalmente classificados BUY e SELL;
- registro de múltiplos métodos;
- rejeição de leilão, mistura de sessão/contrato e empate sem sequência;
- aceitação de empate com sequência crescente;
- validação do tamanho da janela.

Todos os resultados atuais são de fixtures sintéticas. Nenhum feed WIN foi validado empiricamente.

## 7. Próximas etapas

- formalizar Canal V (Volume) sem duplicar indevidamente quantidade já utilizada em F;
- definir política de compatibilidade e versionamento do classificador de agressor por fonte;
- avaliar a contribuição incremental de F sobre P e de F+P sobre baseline clássico;
- somente após dados reais: testar cobertura, estabilidade por horário/regime e sensibilidade a mudanças de classificação.


### Proveniência — aditivo 2026-12-13

`FlowFeatures` expõe `source_id`. O seletor compartilhado de janelas rejeita fluxos de entrada que misturem fontes, antes de calcular F. Não combinar feeds no mesmo fluxo canônico; reconciliação entre fornecedores exige etapa própria, documentada e auditável.
