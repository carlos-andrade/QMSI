# Protocolo de dependência entre canais — V1

**Estado:** protocolo metodológico e diagnóstico descritivo implementados; sem amostra real WIN e sem conclusão empírica de redundância.  
**Canais:** P (Price), F (Flow), V (Volume), L (Location), R (Risk).  
**Código:** `src/qmsi/validation/channel_dependence.py`  
**Testes:** `tests/test_channel_dependence.py`

## 1. Objetivo

Medir a dependência estatística entre features dos canais antes de definir amplitudes complexas, fases ou interferência. A matriz não decide sozinha se dois canais são redundantes. Correlação baixa não prova informação incremental; correlação alta não prova inutilidade preditiva.

O protocolo separa:

1. **dependência descritiva:** associação entre features sincronizadas;
2. **redundância algébrica:** uma feature é função matemática de outra sob as mesmas observações;
3. **contribuição incremental:** uma feature melhora previsão fora da amostra em comparação controlada;
4. **causalidade:** não é inferida por correlação nem por este módulo.

## 2. Auditoria do que existe hoje

| Canal | Janela atual | Features centrais | Base |
|---|---|---|---|
| P | Últimos N negócios | deslocamento, caminho, eficiência, retorno log, variação realizada | preço |
| F | Últimos N negócios | quantidade compradora/vendedora/desconhecida, imbalance classificado, cobertura | quantidade e classificação de agressor da fonte |
| V | Últimos N negócios | quantidade total, média/mediana/máximo, participação máxima, HHI | quantidade |
| L | Cumulativa desde a abertura da sessão | VWAP ponderada por quantidade, distância absoluta/relativa, posição ABOVE/BELOW/AT | preço e quantidade |
| R | Janela de tempo `(t-Δt,t]` | semivariâncias, semideviações, downside share, drawdown e maior retorno absoluto | preço |

As janelas não são equivalentes. P/F/V usam contagem de negócios; R usa tempo de relógio; L é cumulativa desde a abertura. Comparar arrays calculados em instantes diferentes ou com alinhamento implícito produziria uma matriz sem interpretação segura.

## 3. Protocolo obrigatório de sincronização

Cada linha da matriz deve representar um **instante de decisão** \(t_k\), identificado por timestamp UTC único e crescente.

Para cada \(t_k\):

- todas as features devem usar somente eventos com timestamp de ocorrência menor ou igual a \(t_k\);
- guardar o timestamp do último evento efetivamente consumido por cada canal;
- guardar o tipo e a extensão efetiva da janela de cada canal;
- registrar símbolo, contrato, sessão, versão de calendário, fonte, versão do código e parâmetros;
- registrar cobertura e motivo de ausência;
- não preencher features ausentes com zero;
- não deslocar valores para frente nem usar interpolação que introduza observações futuras;
- não misturar feeds, contratos, sessões ou calendários;
- evitar que uma feature calculada em \(t_k\) incorpore negócios recebidos depois da decisão, se o sistema for simular disponibilidade em tempo real. Nesse caso, usar também receive_timestamp e definir a política de latência.

O índice do DataFrame de entrada do módulo deve ser um `DatetimeIndex` UTC, único e crescente. Uma linha é uma observação sincronizada; NaN representa indisponibilidade, não neutralidade.

### 3.1 Exposição temporal

O alinhamento no mesmo instante não significa que todos os canais tenham o mesmo lookback. O horizonte de cada feature deve acompanhar a observação. O modelo posterior deverá receber metadados de janela ou trabalhar com janelas harmonizadas, decisão ainda pendente.

Para uma comparação estrita P versus R da variação realizada e das semivariâncias, as duas métricas precisam ser recalculadas sobre **a mesma sequência exata de retornos**, com o mesmo primeiro e último negócio. A igualdade algébrica não pode ser inferida entre as janelas atuais diferentes.

## 4. Features candidatas à primeira matriz

A primeira matriz deve evitar variáveis redundantes dentro do mesmo canal e escalas de preço não estacionárias.

| Canal | Features prioritárias | Observação |
|---|---|---|
| P | signed_efficiency, directional_efficiency, log_return, realized_variation | net_displacement e path_length brutos não devem ser comparados entre níveis de preço sem transformação |
| F | signed_imbalance_classified, aggressor_coverage, unknown_quantity_share | imbalance não existe quando quantidade classificada é zero; manter NaN |
| V | largest_trade_share, quantity_hhi, log(total_quantity), log(mean_trade_quantity) | trade_count é constante quando a janela fixa N e não deve entrar como feature |
| L | relative_distance_ratio | location categórica deve ser codificada separadamente; distância em pontos depende do nível de preço |
| R | downside_share, maximum_drawdown, maximum_absolute_log_return | semivariâncias devem ser mantidas para análise de decomposição, mas verificar identidade com P |

Transformações, normalização e seleção final precisam ser ajustadas apenas no conjunto de treino de cada fold temporal. Não estimar médias, desvios, quantis, winsorization ou escaladores usando validação/teste.

## 5. Relações algébricas conhecidas e riscos de redundância

### 5.1 P e R — variação realizada versus semivariâncias

Para a mesma sequência de retornos logarítmicos \(r_i\):

\[
RV=\sum_{i=1}^{n}r_i^2
\]

\[
SV^-+SV^+=\frac{1}{n}\sum_{i=1}^{n}r_i^2=\frac{RV}{n}
\]

Logo, a soma das semivariâncias é exatamente a variação realizada média por retorno. Não deve ser contada como nova informação independente. O possível conteúdo adicional de R está na decomposição negativa/positiva e no drawdown, que depende da ordem da trajetória.

A identidade deve ser verificada por teste numérico sobre a mesma amostra, não por correlação de janelas diferentes.

### 5.2 F e V — quantidade compartilhada

F e V usam a mesma quantidade dos negócios. F separa BUY/SELL/UNKNOWN quando a fonte documenta agressor; V mede distribuição de tamanho. Imbalance, cobertura, HHI e participação do maior negócio podem apresentar dependência mecânica ou contextual. Não contar esses campos como cinco confirmações independentes.

### 5.3 P e L — preço e VWAP

L é uma transformação cumulativa de preço ponderada por quantidade, enquanto P descreve deslocamento e caminho numa janela recente. Distância da VWAP pode estar associada a tendência intradiária, mas a relação depende do histórico desde a abertura e da quantidade. A dependência deve ser medida em timestamps sincronizados e estratificada por horário/regime.

### 5.4 R e P — trajetória

Drawdown e maior retorno absoluto são funções da mesma trajetória de preços usada por P. A pergunta não é se são correlacionados, mas se carregam informação incremental para um alvo futuro predefinido, além das features P.

## 6. Diagnóstico implementado

A função `calculate_pairwise_dependence(features, min_observations=30)` produz para cada par:

- número de observações completas;
- cobertura em relação às linhas disponíveis;
- correlação de Pearson;
- correlação de Spearman, calculada como Pearson sobre postos médios (*average ranks*) para tratar empates sem exigir SciPy;
- status `OK`, `INSUFFICIENT_OBSERVATIONS` ou `CONSTANT_FEATURE`.

Valida índice temporal timezone-aware, crescente e único; exige nomes únicos, colunas numéricas, pelo menos duas features e ausência de infinitos. Dados ausentes são tratados par a par e a cobertura fica explícita.

O parâmetro `min_observations` é somente uma proteção computacional. **30 observações não constituem prova de suficiência estatística.** O módulo não calcula p-valores nem intervalos de confiança.

## 7. O que ainda falta para inferência válida

Dados intradiários são autocorrelacionados, heterocedásticos, sujeitos a mudança de regime e frequentemente construídos com janelas sobrepostas. Por isso, correlações e p-valores IID convencionais podem subestimar a incerteza.

Antes de qualquer inferência:

1. definir frequência de decisão e política de amostragem;
2. medir autocorrelação e dependência temporal das features;
3. avaliar resultados por horário, sessão, vencimento e regime;
4. utilizar block bootstrap ou método compatível com dependência serial para intervalos;
5. corrigir múltiplas comparações quando muitas features forem testadas;
6. congelar hipóteses e métricas antes do teste final;
7. avaliar contribuição incremental em walk-forward, fora da amostra, com ablação;
8. comparar com baselines clássicos usando exatamente os mesmos dados e instantes.

Não selecionar features somente porque exibem correlação baixa ou alta no conjunto completo.

## 8. Hipóteses específicas de redundância

- **D1:** (SV^-+SV^+=RV/n) quando P e R recebem os mesmos retornos. Esperado por identidade algébrica; critério: igualdade numérica dentro da tolerância computacional.
- **D2:** features F e V compartilham quantidade por negócio. Critério: medir dependência e testar contribuição incremental, mantendo a origem e cobertura de agressor.
- **D3:** distância relativa da VWAP em L acrescenta contexto além de P. Critério: melhora fora da amostra em baseline controlado.
- **D4:** drawdown e downside_share de R acrescentam informação além de P. Critério: ablação temporal e ganho fora da amostra.
- **D5:** features de volume V acrescentam informação além de F quando a classificação agressora tem cobertura variável. Critério: avaliar estratos de cobertura e ablação.

D1 é identidade matemática condicional; D2–D5 são hipóteses empíricas ainda não testadas.

## 9. Critério para liberar a etapa de amplitudes

Não avançar para mapeamento definitivo de amplitudes complexas até:

- o contrato de snapshot sincronizado estar definido;
- a matriz poder ser construída sem look-ahead;
- as dependências algébricas conhecidas estarem cobertas por testes;
- a disponibilidade e a cobertura dos canais serem mensuráveis;
- a seleção de features ser documentada e reproduzível.

Mesmo depois disso, amplitudes e fases continuarão sendo hipóteses de modelagem. A matriz de dependência não as determina matematicamente nem valida interferência.


### Controle de fonte — aditivo 2026-12-13

O seletor comum de janelas agora rejeita mistura de `source_id` em todo o fluxo recebido. P também rejeita mistura de fontes e eventos não `TRADE`; F e V incluem `source_id` nas saídas; R exige segmento `CONTINUOUS` explícito. L já exigia fonte única. Essa uniformização é necessária para que snapshots sincronizados preservem proveniência por canal.
