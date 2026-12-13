# QMSI — Roadmap de Engenharia V1

**Mercado inicial:** WIN / Mini-Índice B3  
**Plataforma:** Python  
**Finalidade:** Combined — análise de estados e investigação preditiva  
**Princípio:** matemática correta, implementação verificável, validação independente e vantagem estatística demonstrada.  
**Atualização:** 2026-12-13

## 1. Escopo e fronteira entre repositórios

O QMSI é responsável pelo modelo quantitativo: contratos de consumo, preparação causal das observações, canais P/F/V/L/R, núcleo matemático, estados de mercado, previsão, validação, diagnóstico e eventual integração operacional.

O repositório **B3** é responsável pela aquisição, preservação, parsing, reconciliação semântica, licenciamento, qualidade e publicação de datasets versionados. O QMSI não deve duplicar essas rotinas. Releases B3 são dependências externas; sua ausência bloqueia validação empírica com dados reais, mas não impede o desenvolvimento matemático, testes sintéticos e baselines.

O formato físico e o manifesto efetivamente publicados pelo B3 devem ser inspecionados antes de implementar o adaptador definitivo. Não presumir nomes de arquivos, colunas, formatos ou semântica ainda não confirmados.

## 2. Estado técnico verificado

Já existem no repositório:
- primitivas matemáticas para estado complexo bidimensional, normalização, matriz de densidade, pureza e entropias;
- extratores/contratos dos canais P, F, V, L e R e auditorias documentais;
- snapshots com proveniência, fronteira temporal e política explícita de indisponibilidade;
- replay causal e resolução temporal/bitemporal;
- integridade de eventos e infraestrutura de calendário/identidade de contrato;
- construtor de barras por contagem de negócios, com 60.000 como parâmetro de referência.

Os testes e fixtures sintéticos verificam propriedades de implementação, não desempenho de mercado. O construtor 60K ainda não tem equivalência com Profit demonstrada. Não existe vantagem estatística ou probabilidade preditiva calibrada demonstrada.

## 3. Fases e critérios de saída

### FASE 0 — Governança e especificação
**Estado: substancialmente concluída; manutenção contínua.**

Escopo, arquitetura, contratos, hipóteses H1–H7 e princípios anti-leakage documentados.

**Gate:** definições versionadas; hipótese, demonstração matemática e resultado empírico claramente separados.

### FASE 1 — Interface de dados e matriz causal de features
**Estado: infraestrutura interna parcial; integração com release B3 pendente.**

Entregas QMSI:
1. Inspecionar o manifesto e contrato efetivamente publicados pelo B3.
2. Implementar adaptador versionado, sem lógica de aquisição.
3. Validar identidade de instrumento/contrato, timestamps, ordenação, duplicidade, correções/cancelamentos, proveniência, checksum e semântica dos campos.
4. Preservar event time e receive time; usar receive time nos testes operacionais quando disponível.
5. Gerar snapshots causais e uma matriz de features com nomes, unidades, janelas, versão, disponibilidade e máscara de missingness.
6. Impedir mistura de contratos/sessões incompatíveis e qualquer preenchimento silencioso de ausências.

**Gate:** release B3 identificável e reproduzível; adaptador validado contra seu contrato real; nenhuma ambiguidade crítica de cronologia ou semântica.

### FASE 2 — Auditoria empírica dos canais
**Estado: contratos e auditoria estrutural implementados; auditoria em dados reais pendente.**

Medir cobertura, missingness, estabilidade, dependência, redundância e contribuição incremental. Considerar diferenças entre janelas TRADE_COUNT, CLOCK_TIME e SESSION_CUMULATIVE. Avaliar qualidade e cobertura da classificação agressora e a evidência externa de completude exigida por L.

**Gate:** relatório empírico rastreável; nenhuma independência ou contribuição incremental presumida.

### FASE 3 — Representação de features e Amplitude Mapping
**Estado: desenho matemático pendente; primitivas genéricas existentes.**

Entregas:
1. Definir catálogo de features, unidades, transformações, limites e política de ausências.
2. Ajustar normalizadores exclusivamente no conjunto de treino de cada fold.
3. Estabelecer baseline clássico com exatamente as mesmas entradas.
4. Avaliar dimensão do espaço de estados: C² não deve ser assumido suficiente para cinco canais.
5. Definir mapeamento real/complexo reproduzível e versionado.
6. Só introduzir fase quando houver definição observável, temporalmente causal e testável; fase livre ou peso manual não será aceito.
7. Comparar pure states, density matrices e representações clássicas/multidimensionais quando justificável.

**Gate:** mapeamento matematicamente definido, estável, testado e sem parâmetros arbitrários não estimados; comparação clássica reproduzível.

### FASE 4 — Interferência, coerência e observáveis
**Estado: primitivas parciais; interpretação de mercado e contribuição incremental pendentes.**

Formalizar observáveis e medidas; testar H1–H5 por ablação e comparação controlada. Distinguir coerência matemática da matriz de densidade de persistência direcional do mercado. Entropia não será tratada automaticamente como incerteza preditiva.

**Gate:** cada medida tem definição, domínio, invariantes, interpretação limitada e teste de contribuição incremental.

### FASE 5 — Estados e previsão probabilística
**Estado: pendente.**

Formalizar continuidade, desaceleração, absorção, exaustão, transição e reversão. Definir horizonte, rótulos futuros, confirmação, invalidação, classes raras e casos ambíguos antes do treino. Transição não equivale a reversão.

Produzir probabilidades calibradas, não converter amplitudes ou scores diretamente em probabilidades futuras.

**Gate:** protocolo de rotulagem congelado antes dos testes; métricas probabilísticas e calibração OOS reportadas contra baselines.

### FASE 6 — Validação temporal, estatística e financeira
**Estado: pendente.**

- divisão cronológica e walk-forward;
- treino, validação e teste separados;
- purging/embargo quando os horizontes dos rótulos se sobrepuserem;
- transformações ajustadas apenas no treino;
- ablação por canal e componente;
- robustez por período, contrato e regime;
- controle de múltiplas tentativas e seleção retrospectiva;
- custos, slippage, liquidez, latência e regras de execução realistas.

Métricas estatísticas: Brier Score, Log Loss, ECE, precisão, recall e matriz de confusão.  
Métricas financeiras: expectativa líquida, Profit Factor, drawdown, Sharpe, Sortino, ganho/perda, giro e custos.

**Gate:** desempenho fora da amostra e incerteza documentados; ganho incremental demonstrado ou hipótese rejeitada.

### FASE 7 — Runtime e integração operacional
**Estado: não iniciada.**

Somente após aprovação dos gates anteriores: API de inferência, observabilidade, logs, integração opcional com Profit/NTSL, limites de risco, kill switch e piloto em simulação/paper.

**Gate:** falhas e degradação testadas; nenhuma execução real baseada apenas em score ou probabilidade não calibrada.

## 4. Dependências e paralelismo

O adaptador B3 depende do contrato real de publicação do repositório B3. A auditoria empírica dos canais depende de releases adequados. Enquanto isso, podem avançar em paralelo: formalização do catálogo de features, estudo dimensional do espaço de estados, baselines sintéticos, especificação de rótulos e testes matemáticos.

A validação empírica final depende de dados reais com proveniência e semântica suficientes. Fixtures sintéticas não substituem esse requisito.

## 5. Hipóteses de pesquisa

- H1: interferência entre canais acrescenta informação às mesmas entradas combinadas convencionalmente.
- H2: coerência relaciona-se mensuravelmente com persistência ou instabilidade.
- H3: divergência entre canais ajuda a detectar mudança de dinâmica.
- H4: fluxo, volume e deslocamento identificam absorção melhor que referências.
- H5: entropia acrescenta informação sobre incerteza ou transição.
- H6: o modelo melhora previsões probabilísticas frente a baselines.
- H7: o resultado generaliza para períodos e regimes não utilizados no desenvolvimento.

Cada hipótese requer hipótese nula, variáveis, horizonte, baseline, métrica e critério de rejeição definidos antes do teste. Resultados negativos são válidos.

## 6. Critérios de parada

Simplificar ou remover componentes se não houver dados adequados, cronologia demonstrável, contribuição incremental, calibração ou generalização. Se estruturas quantum-inspired não superarem baselines clássicos sob comparação justa, elas não devem permanecer apenas por elegância matemática.

**Regra central:** primeiro demonstrar; depois validar; finalmente executar.
