# QMSI — Metodologia de Janelas Temporais do Canal P V1

**Estado:** especificação metodológica para pesquisa; não altera o cálculo atual do canal P.  
**Escopo:** WIN, eventos individuais (trade-by-trade), processamento causal por sessão.  
**Decisão:** comparar janelas por quantidade de negócios e por tempo de relógio; não selecionar parâmetros por rentabilidade retrospectiva.

## 1. Problema metodológico

Uma janela de N negócios não representa uma duração constante. Em períodos de elevada atividade, N negócios podem ocorrer em poucos segundos; em períodos de baixa atividade, podem ocupar vários minutos. Portanto, uma mesma feature calculada sobre N negócios pode representar horizontes temporais diferentes.

A janela de relógio controla a duração nominal, mas produz quantidade variável de negócios. As duas definições observam escalas diferentes e devem ser tratadas como variantes metodológicas, não como parâmetros intercambiáveis.

## 2. Variantes a comparar

### 2.1 Janela por quantidade de negócios — TRADE_COUNT

No instante de decisão associado ao negócio k, utilizar os últimos N negócios executados do mesmo contrato e da mesma sessão, incluindo o negócio k:

\[
W_N(k)=\{e_{k-N+1},\ldots,e_k\}
\]

A janela só é válida quando existem N eventos elegíveis desde o início da sessão. Não completar a janela com eventos do pregão anterior.

Metadados obrigatórios: N, quantidade efetiva de eventos, timestamp inicial, timestamp final e duração efetiva \(\Delta t=t_k-t_{k-N+1}\).

### 2.2 Janela móvel por tempo de relógio — CLOCK_TIME

No instante de decisão t, definido pelo timestamp do evento corrente, utilizar negócios do mesmo contrato e sessão com timestamp no intervalo:

\[
W_{\Delta}(t)=\{e_i: t-\Delta < t_i \leq t\}
\]

A convenção é intervalo aberto à esquerda e fechado à direita. O evento corrente está incluído. A seleção preserva a ordem original da fonte; não ordenar nem fabricar sequência.

A janela só é válida quando:
- decorreu pelo menos a duração \(\Delta\) desde a abertura oficial da sessão;
- há pelo menos \(m_{min}\) negócios elegíveis;
- todos os eventos pertencem ao mesmo contrato, sessão e versão do calendário;
- empates de timestamp estão ordenados por sequence_number documentado; se a ordem não puder ser comprovada, a janela é rejeitada.

Metadados obrigatórios: duração-alvo \(\Delta\), quantidade efetiva de eventos, timestamp inicial e final, duração observada e motivo de eventual rejeição.

### 2.3 Tempo de atividade — ACTIVITY_TIME (pesquisa futura)

Não implementar nesta etapa. “Tempo de atividade” ainda não tem definição operacional aprovada. Poderia ser construído a partir de contagem de negócios, quantidade negociada ou volume financeiro, mas essas medidas não são equivalentes. A definição dependerá de semântica, unidade, disponibilidade e qualidade confirmadas na fonte WIN. Não escolher uma delas por conveniência.

## 3. Regras comuns obrigatórias

1. **Causalidade:** a janela no instante t usa somente eventos recebidos/observáveis até t. Nenhum evento posterior pode participar.
2. **Sessão:** nenhuma janela atravessa a abertura ou o encerramento da sessão. O calendário deve ser versionado e validado.
3. **Contrato:** não misturar vencimentos. Rolagem não é continuidade automática de uma série negociável.
4. **Ordenação:** preservar a ordem da fonte. Timestamps iguais exigem sequência documentada para a interface estrita.
5. **Eventos não executados:** correções e cancelamentos não podem ser tratados como novos negócios sem uma política explícita de reconstrução do estado do livro de negócios. A implementação atual de P recebe TickEvent e ainda não aplica semântica de correção/cancelamento; essa limitação deve ser respeitada.
6. **Aquecimento:** janelas incompletas no início da sessão são indisponíveis. Não reduzir silenciosamente N ou Δ para produzir um valor parcial comparável.
7. **Dados ausentes:** lacunas, sequência ausente e eventos em quarentena devem ser reportados; não interpolar preços ou timestamps.
8. **Auditoria:** cada resultado deve carregar a especificação da janela, versão do calendário, contrato, sessão e limites temporais efetivamente usados.

## 4. Features e comparabilidade

As fórmulas atuais de P permanecem inalteradas: deslocamento líquido, caminho absoluto, eficiência assinada/direcional, retorno logarítmico, variação realizada em tempo de eventos e contagem de mudanças nulas.

A quantidade de eventos e a duração efetiva devem acompanhar todas as features. Em particular, a variação realizada atual é uma soma de retornos quadráticos por evento; seu valor depende tanto da trajetória quanto da quantidade de observações. Não comparar diretamente somas de janelas com exposições diferentes como se fossem medidas equivalentes de risco por unidade de tempo.

Qualquer versão normalizada (por evento, segundo ou outra exposição) será uma feature nova, com fórmula, interpretação, tratamento de janelas vazias e testes próprios. Não alterar retroativamente a definição de RV.

## 5. Protocolo de comparação

A comparação deve usar os mesmos eventos de origem, contratos, sessões e instantes finais de decisão. Para cada instante elegível, calcular as variantes disponíveis e registrar:
- cobertura: proporção de instantes em que a janela é válida;
- número de eventos e duração efetiva;
- distribuição das features e estabilidade por faixa horária;
- sensibilidade a mudanças de N, Δ e \(m_{min}\);
- proporção de janelas rejeitadas e respectivas causas;
- dependência entre observações sobrepostas.

Janelas móveis consecutivas compartilham grande parte dos eventos. Logo, observações não são independentes. Inferência estatística futura deverá tratar dependência temporal, agrupar por sessão quando apropriado e aplicar purging/embargo nos testes supervisionados quando houver sobreposição entre informação de entrada e horizonte do rótulo.

A seleção dos valores de N, Δ e \(m_{min}\) deve ser pré-registrada antes da avaliação fora da amostra. Não escolher a janela que maximiza lucro, acerto ou outra métrica no conjunto completo. Usar desenvolvimento cronológico, validação walk-forward e teste final intocado.

## 6. Critérios de decisão

A janela por negócios e a janela por relógio serão mantidas como alternativas até que a evidência permita decidir. Nenhuma é presumida superior.

Uma variante só poderá ser preferida se demonstrar, fora da amostra:
- cobertura e qualidade de dados suficientes;
- estabilidade por sessão e regime;
- contribuição incremental em relação à outra variante e a baselines simples;
- calibração adequada caso seja usada em previsão;
- ausência de deterioração material após custos, se houver avaliação financeira.

Se não houver ganho incremental robusto, manter a opção mais simples e transparente.

## 7. Parâmetros ainda não aprovados

Não estão definidos nesta versão:
- valores de N;
- duração Δ;
- mínimo \(m_{min}\);
- cadência de publicação/avaliação;
- faixas horárias de normalização;
- normalização de RV ou de outras features;
- tratamento completo de correções/cancelamentos;
- calendário oficial B3 aplicável ao WIN.

Esses itens dependem de especificação prévia e, para validação empírica, de fonte de dados real autorizada. Os testes sintéticos atuais validam apenas o comportamento do código, não a qualidade de dados WIN nem a utilidade preditiva.

## 8. Implementação concluída: seleção de janelas

Os seletores `select_trade_count_window` e `select_clock_time_window` foram implementados em `src/qmsi/channels/windows.py`. Ambos devolvem os eventos elegíveis e metadados de exposição, sem calcular scores, amplitudes ou previsões. Janelas ainda não disponíveis lançam `WindowUnavailableError`; entradas estruturalmente inválidas continuam lançando erros de validação e não são convertidas em ausência normal de dados.

## 9. Comparação pareada por instante de decisão

A função `compare_price_windows`, em `src/qmsi/channels/window_comparison.py`, avalia as duas variantes no mesmo evento final. Para cada variante, retorna:
- seleção e metadados da janela, quando disponível;
- features descritivas do canal P calculadas sobre exatamente os eventos selecionados;
- motivo explícito de indisponibilidade, quando o aquecimento ou o mínimo de eventos ainda não foi atingido.

Erros de ordenação, ausência de escopo ou outros defeitos estruturais são propagados. O comparador não encurta janelas, não compara decisões em timestamps diferentes e não produz score ou previsão.

**Limite atual:** a função compara um único instante por chamada. A agregação descritiva das comparações fornecidas é feita por `evaluate_session_windows`; ela não escolhe os instantes de decisão nem garante cobertura integral do pregão. Não há inferência estatística nem avaliação empírica sem dados reais.

## 10. Avaliação descritiva por sessão

A função `evaluate_session_windows`, em `src/qmsi/channels/window_evaluation.py`, recebe uma sequência de comparações já produzidas e exige que todas pertençam ao mesmo símbolo, contrato, sessão e versão do calendário. Os instantes de decisão devem ser estritamente crescentes.

Para cada variante, o resumo apresenta:
- quantidade de instantes de decisão fornecidos;
- quantidade de janelas disponíveis e cobertura relativa a esses instantes;
- contagem de motivos de indisponibilidade;
- distribuições de quantidade de eventos, duração observada, eficiência assinada/direcional, retorno logarítmico, variação realizada e mudanças nulas, com média, mediana e desvio-padrão populacional.

O avaliador não inventa instantes ausentes, não escolhe cadência, não calcula p-valores e não trata observações sobrepostas como independentes. A cobertura é relativa exclusivamente aos instantes de decisão fornecidos pelo chamador; não deve ser interpretada como cobertura integral do pregão sem um fluxo completo e uma política de amostragem declarada.

## 11. Evidência de engenharia

GitHub Actions run `49038931943`, commit `2d4719ab7f45047a3caeab76443c44be8927beee`: **79 testes aprovados em 0,58 s**. Inclui verificação das distribuições agregadas de quantidade de eventos e duração efetiva. Os testes usam eventos sintéticos e verificam a implementação; não validam a qualidade de dados reais WIN nem a utilidade preditiva das features.

## 12. Próxima etapa

Obter e validar uma fonte autorizada de negócios WIN, além do calendário oficial B3 e da semântica de sequência/correções. Só então executar o avaliador sobre sessões reais, com parâmetros N, Δ e mínimo de eventos pré-registrados. Não selecionar parâmetros por melhor resultado retrospectivo.
