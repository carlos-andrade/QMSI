# QMSI — Canal V (Volume) V1

**Status:** implementação descritiva provisória. A semântica global dos canais P/F/V/L/R ainda não está congelada. Não calcula volume financeiro, agressão, score, amplitude ou previsão.

## 1. Objetivo

Medir a atividade negociada e a distribuição do tamanho dos negócios em uma janela causal. O Canal V é independente da classificação BUY/SELL do Canal F: negócios com agressor UNKNOWN também contribuem para a quantidade e para as estatísticas de tamanho.

## 2. Entrada e escopo

A interface \`calculate_scoped_volume_features(events, window_size=N)\`:
- seleciona os últimos N negócios por meio do seletor de janela validado;
- exige escopo de calendário completo e segmento CONTINUOUS;
- não mistura sessão, versão de calendário, segmento, símbolo ou contrato;
- rejeita correções/cancelamentos até existir reconciliação explícita;
- exige ordenação cronológica e sequência crescente para timestamps iguais.

## 3. Definições

Para quantidades positivas \(q_i\), com \(N\geq2\):

\[
Q=\sum_{i=1}^{N}q_i
\]

\[
\bar q=Q/N
\]

A mediana \(q_{med}\) é o elemento central da amostra ordenada; para N par, é a média aritmética dos dois elementos centrais.

\[
q_{max}=\max_i(q_i)
\]

\[
S_{max}=q_{max}/Q
\]

Concentração por HHI da quantidade negociada:

\[
HHI_Q=\sum_{i=1}^{N}(q_i/Q)^2
\]

Como cada quantidade é positiva, \(1/N\leq HHI_Q\leq1\). Valores próximos de \(1/N\) representam quantidades semelhantes por negócio; valores próximos de 1 indicam concentração em poucos negócios. A estatística é dependente do tamanho da janela e não mede concentração de mercado ou de participantes.

## 4. Saída

\`VolumeFeatures\` contém:
- \`trade_count\`: número de negócios;
- \`total_quantity\`: soma das quantidades;
- \`mean_trade_quantity\`: quantidade média por negócio;
- \`median_trade_quantity\`: mediana;
- \`max_trade_quantity\`: maior quantidade individual;
- \`largest_trade_share\`: participação do maior negócio na quantidade total;
- \`quantity_hhi\`: concentração por negócio na janela;
- identificação do instrumento, contrato, sessão, calendário, segmento e limites temporais.

As quantidades permanecem como \`Decimal\` para evitar conversões prematuras para ponto flutuante.

## 5. Limites e decisões explícitas

1. Quantidade de contratos não é volume financeiro.
2. Não calcular notional como preço × quantidade sem confirmar unidade de preço, unidade de quantidade, multiplicador contratual e convenção monetária da fonte.
3. Não somar quantidade de F e V como se fossem variáveis independentes: F reutiliza quantidade para decompor fluxo por agressor; V caracteriza atividade e distribuição de tamanho.
4. Não interpretar negócio grande como institucional, absorção ou intenção.
5. HHI é uma estatística da distribuição de tamanhos dos negócios observados, não identifica participantes nem ordens-mãe.
6. Não normaliza por duração, horário, volatilidade ou regime.
7. Não produz score, amplitude complexa, classificação de estado ou probabilidade futura.
8. Testes sintéticos não validam a metodologia em feed real do WIN.

## 6. Testes

\`tests/test_channel_v.py\` verifica soma, média, mediana par/ímpar, máximo, participação do maior negócio, limites e comportamento do HHI, independência da classificação do agressor, rejeição de leilão, empate temporal sem sequência, janela incompleta e tamanho inválido.

Todos os testes usam fixtures sintéticas. Nenhum feed WIN foi validado empiricamente.


### Proveniência — aditivo 2026-12-13

`VolumeFeatures` expõe `source_id`. O seletor compartilhado de janelas rejeita fluxos de entrada que misturem fontes. Não combinar feeds no mesmo fluxo canônico; reconciliação entre fornecedores exige etapa própria, documentada e auditável.
